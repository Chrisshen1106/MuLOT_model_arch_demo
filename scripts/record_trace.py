#!/usr/bin/env python3
"""Record one MuLOT update and a held-out HanSig enrollment draw for the Vue demo."""
import argparse
import base64
import csv
import hashlib
import io
import json
import math
import random
import sys
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import torch
from PIL import Image
from torch.nn import functional as F
from torchvision.transforms.functional import to_tensor


GRID = (4, 8)
STEPS = (1, 2, 5, 10, 20)
FRONTEND = Path(__file__).resolve().parents[1] / "frontend"
ENCODER_LAYERS = ("conv1", "conv2", "conv3", "conv4", "conv2f", "conv3f", "conv51", "conv52")
FUSION_LAYERS = ("conv2f", "conv3f", "conv51", "conv52")


def numbers(tensor, decimals=6):
    scale = 10 ** decimals
    return (tensor.detach().double().cpu().mul(scale).round().div(scale)).tolist()


def scalar(tensor):
    return float(tensor.detach().item())


def encode_image(image):
    buffer = io.BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")


def encode_tensor(tensor):
    return encode_image(Image.fromarray(tensor.squeeze(0).cpu().mul(255).round().byte().numpy()))


def ink_grid(images):
    return F.adaptive_avg_pool2d(1 - images.float(), GRID).flatten(1)


def feature_map(value, dense=False):
    energy = value[0].detach().float().square().mean(0).sqrt()
    result = {
        "shape": list(value.shape),
        "map": numbers(F.adaptive_avg_pool2d(energy[None, None], (6, 10)).flatten()),
    }
    if dense:
        result["spatial"] = numbers(energy.flatten(), 5)
    return result


def watch_encoder(model, layers, map_inputs):
    def save_layer(key):
        def hook(_module, _inputs, output):
            layers[key] = feature_map(output, dense=True)
            if key in FUSION_LAYERS:
                map_inputs[key] = output[:1].detach().clone()
        return hook

    return [getattr(model, key).register_forward_hook(save_layer(key)) for key in ENCODER_LAYERS]


@contextmanager
def record_affine_parameters(transform):
    params = []
    draw_params = transform.get_params

    def record(*values):
        angle, shift, scale, shear = draw_params(*values)
        params.append({"angle": angle, "shift": list(shift), "scale": scale, "shear": list(shear)})
        return angle, shift, scale, shear

    with patch.object(transform, "get_params", side_effect=record):
        yield params


def describe_fusion(map_inputs, gate, logits):
    shallow = map_inputs["conv2f"] * map_inputs["conv3f"]
    global_before = shallow * map_inputs["conv51"]
    _, channels, height, width = global_before.shape
    channel, flat = divmod(int(global_before.abs().argmax()), height * width)
    row, col = divmod(flat, width)
    index = (0, channel, row, col)
    global_gated = global_before * gate.to(global_before.dtype)[None, :, None, None]
    gap = global_gated[0].float().mean((1, 2))
    mff_example = {
        "channel": channel + 1, "row": row + 1, "column": col + 1,
        "f2": scalar(map_inputs["conv2f"][index]), "f3": scalar(map_inputs["conv3f"][index]),
        "s": scalar(shallow[index]), "g5": scalar(map_inputs["conv51"][index]),
        "r5": scalar(map_inputs["conv52"][index]), "gu": scalar(global_before[index]),
        "ru": scalar((shallow * map_inputs["conv52"])[index]),
        "logit": scalar(logits[channel]), "gate": scalar(gate[channel]),
        "gv": scalar(global_gated[index]),
        "gap": {"sum": scalar(global_gated[0, channel].float().sum()), "mean": scalar(gap[channel]),
                "norm": scalar(gap.norm()), "n": height * width},
        "maps": {key: numbers(value[0, channel].flatten(), 6) for key, value in
                 {"f2": map_inputs["conv2f"], "f3": map_inputs["conv3f"], "s": shallow,
                  "g5": map_inputs["conv51"], "r5": map_inputs["conv52"], "g": global_before,
                  "r": shallow * map_inputs["conv52"]}.items()},
        "channelPoint": {
            "g": numbers(global_before[0, :, row, col]),
            "r": numbers((shallow * map_inputs["conv52"])[0, :, row, col]),
            "gatedG": numbers(global_gated[0, :, row, col]),
            "gatedR": numbers((shallow * map_inputs["conv52"] * gate.to(shallow.dtype)[None, :, None, None])[0, :, row, col]),
            "logits": numbers(logits),
        },
    }
    fused_maps = {}
    for key, branch in (("global", "conv51"), ("regional", "conv52")):
        fused = shallow * map_inputs[branch]
        gated = fused * gate.to(fused.dtype)[None, :, None, None]
        fused_maps[key] = {"before": feature_map(fused)["map"], "after": feature_map(gated)["map"]}
    return fused_maps, mff_example


def summarize_transport(components, left, right, left_mass, right_mass, args):
    left, right = left.float(), right.float()
    a = left_mass / left_mass.sum(1, keepdim=True)
    b = right_mass / right_mass.sum(1, keepdim=True)
    coords = components.grid_coordinates(GRID, left.device)
    geometry = (coords[:, None] - coords[None, :]).square().mean(-1)
    costs = 1 - (left @ right.transpose(1, 2)).clamp(-1, 1) + args.spatial_weight * geometry
    frames = [[] for _ in range(len(costs))]
    for step in STEPS:
        forward = components._sinkhorn(costs, a, b, args.ot_epsilon, step)
        reverse = components._sinkhorn(costs.transpose(1, 2), b, a, args.ot_epsilon, step)
        plan = .5 * (forward + reverse.transpose(1, 2))
        errors = torch.maximum((plan.sum(2) - a).abs().amax(1), (plan.sum(1) - b).abs().amax(1))
        for index, (matrix, error) in enumerate(zip(plan, errors)):
            frames[index].append({
                "step": step,
                "plan": numbers(matrix.flatten(), 7),
                "error": scalar(error),
                "cost": scalar((matrix * costs[index]).sum()),
            })
    direct, _ = components.transport_distance(left, right, left_mass, right_mass, GRID,
                                              args.ot_epsilon, args.ot_iterations, args.spatial_weight)
    torch.testing.assert_close(direct.cpu(), torch.tensor([row[-1]["cost"] for row in frames]))
    result = []
    for index, (matrix, row, dist) in enumerate(zip(costs, frames, direct.cpu().tolist())):
        flat = int(plan[index].argmax())
        i, j = divmod(flat, matrix.shape[1])
        spatial = args.spatial_weight * geometry[i, j]
        result.append({
            "cost": numbers(matrix.flatten(), 5), "frames": row, "local": dist,
            "cell": {"i": i, "j": j, "cost": scalar(matrix[i, j]), "mass": scalar(plan[index, i, j]),
                     "spatial": scalar(spatial), "cosine": scalar(1 + spatial - matrix[i, j])},
        })
    return result


def vicreg_trace(z, expected, sample_ids=None):
    a, b = z.chunk(2)
    width = a.shape[1]
    inv = F.mse_loss(a, b)
    stds = [(v.var(0, unbiased=False) + 1e-4).sqrt() for v in (a, b)]
    var = sum(F.relu(1 - v).mean() for v in stds) / 2
    covs = [(v - v.mean(0)).T @ (v - v.mean(0)) / (len(v) - 1) for v in (a, b)]
    offdiag = ~torch.eye(width, device=z.device, dtype=torch.bool)
    cov = sum(c[offdiag].square().sum() for c in covs) / width
    torch.testing.assert_close(25 * inv + 25 * var + cov, expected)
    coordinate = int((a[0] - b[0]).abs().argmax())
    variance_index = int((stds[0] - .75).abs().argmin())
    covariance = covs[0].abs().masked_fill(~offdiag, 0)
    i, j = divmod(int(covariance.argmax()), width)
    # Keep one signature from each of five writer groups in the recorded batch.
    if sample_ids is None:
        sample_ids = list(range(0, 30, 6))
    spread = a[sample_ids].var(0, unbiased=False).argsort(descending=True).tolist()
    coordinates = list(dict.fromkeys([coordinate, variance_index, i, j, *spread]))[:5]
    return {
        "inv": scalar(inv), "var": scalar(var), "cov": scalar(cov),
        "total": scalar(expected),
        "demo": {"samples": sample_ids, "dimensions": [index + 1 for index in coordinates],
                 "a": numbers(a[sample_ids][:, coordinates], 8), "b": numbers(b[sample_ids][:, coordinates], 8)},
        "vectors": [numbers(v[0, :16]) for v in (a, b)],
        "std": [numbers(v[:24]) for v in stds],
        "covariance": [numbers(v[:12, :12].flatten()) for v in covs],
        "example": {
            "inv": {"dimension": coordinate + 1, "a": scalar(a[0, coordinate]), "b": scalar(b[0, coordinate]),
                    "value": scalar((a[0, coordinate] - b[0, coordinate]).square())},
            "var": {"dimension": variance_index + 1, "variance": scalar(a[:, variance_index].var(unbiased=False)),
                    "std": scalar(stds[0][variance_index]), "value": scalar(F.relu(1 - stds[0][variance_index])),
                    "samples": numbers(a[:, variance_index])},
            "cov": {"i": i + 1, "j": j + 1, "sum": scalar(covs[0][i, j] * (len(a) - 1)),
                    "cov": scalar(covs[0][i, j]), "value": scalar(covs[0][i, j].square()),
                    "samples": numbers(a[:, [i, j]])},
        },
    }


def rank_logits(logits, target, labels):
    probs = logits.softmax(0)
    values, indices = probs.topk(5)
    top = [{"label": labels[i], "p": p} for i, p in zip(indices.tolist(), values.tolist())]
    if target is None:
        return {"classes": len(logits), "top": top}
    log_probs = logits.log_softmax(0)
    return {
        "classes": len(logits),
        "target": labels[target],
        "probability": scalar(probs[target]),
        "logit": scalar(logits[target]),
        "cosine": scalar(logits[target] / 16),
        "logDenominator": scalar(torch.logsumexp(logits, 0)),
        "meanLog": scalar(log_probs.mean()),
        "loss": scalar(-.9 * log_probs[target] - .1 * log_probs.mean()),
        "top": top,
    }


def record_training(train, components, state, device, images, seed, preview_path):
    args = SimpleNamespace(**state["config"])
    records = state["manifest"]["records"]
    train.seed_all(seed)
    epoch = state["epoch"] + 1
    model = train.MFF().to(device)
    model.load_state_dict(state["model"])
    model.train()
    ema = train.MFF().to(device).eval().requires_grad_(False)
    ema.load_state_dict(state["ema"])
    heads = train.AuxiliaryHeads(state["manifest"]["name_count"], len(state["manifest"]["train_writer_ids"])).to(device)
    heads.load_state_dict(state["heads"])
    generator = train.NegativeVectorGenerator(state["generator"]["owners"].tolist()).to(device)
    generator.load_state_dict(state["generator"])
    scale = components.TrainScoreScale().to(device)
    scale.load_state_dict(state["score_scale"])
    parameters = [*model.parameters(), *heads.parameters()]
    optimizer = torch.optim.AdamW(parameters, lr=args.lr, weight_decay=args.weight_decay)
    optimizer.load_state_dict(state["optimizer"])
    progress = max(0., (epoch - 1 - args.warmup) / max(1, args.epochs - args.warmup - 1))
    lr = args.lr * (.01 + .99 * (1 + math.cos(math.pi * progress)) / 2)
    for group in optimizer.param_groups:
        group["lr"] = lr

    dataset = train.GenuineViews(args.genuine_dir, records, state["manifest"]["excluded_writer_ids"])
    sampler = train.MultiNameSampler(records, args.p, args.m, args.k, args.repeats, args.seed)
    sampler.epoch = epoch
    indices = next(iter(sampler))
    with record_affine_parameters(dataset.affine) as affine_params:
        examples = [dataset[i] for i in indices]
    views_a, views_b, name_ids, writer_ids = zip(*examples)
    first, second = torch.stack(views_a).to(device), torch.stack(views_b).to(device)
    names = torch.tensor(name_ids, device=device)
    writers = torch.tensor(writer_ids, device=device)
    batch_size = len(indices)
    assert batch_size == 48 and sorted(Counter(writer_ids).values()) == [6] * 8
    assert sorted(Counter(name_ids).values()) == [3] * 16
    writer_alias = {writer: f"W{i+1:02d}" for i, writer in enumerate(dict.fromkeys(writer_ids))}
    name_alias = {name: f"N{i+1:02d}" for i, name in enumerate(dict.fromkeys(name_ids))}
    batch = []
    ink_a, ink_b = numbers(ink_grid(first)), numbers(ink_grid(second))
    for i, (index, name, writer) in enumerate(zip(indices, name_ids, writer_ids)):
        key = f"b{i}"
        with Image.open(dataset.directory / records[index]["file"]) as original:
            raw_shape = list(original.size)
            processed = train.preprocess(original)
            if i == 0:
                images["scan"] = encode_image(original.convert("L"))
        images[key] = encode_image(processed)
        images[key+"a"], images[key+"b"] = encode_tensor(views_a[i]), encode_tensor(views_b[i])
        batch.append({
            "key": key, "writer": writer_alias[writer], "name": name_alias[name],
            "sample": i % 3 + 1, "rawShape": raw_shape,
            "ink": numbers(ink_grid(to_tensor(processed)[None])[0]), "aInk": ink_a[i], "bInk": ink_b[i],
            "affine": affine_params[i*2:i*2+2],
        })

    captured = {}
    layers = {}
    map_inputs = {}

    with Image.open(preview_path) as image:
        preview_input = to_tensor(train.preprocess(image))[None].to(device)
    with torch.no_grad():
        model.eval()
        anchor_before = model(first[:1])[1][0].float()
        preview_before = model(preview_input)[1][0].float()
        model.train()

    def save_tensor(key, sample_only=False):
        def hook(_module, _inputs, output):
            source = output[:1, :1] if sample_only else output
            captured[key] = source.detach().float().clone()
        return hook

    def save_main(_module, _inputs, output):
        captured["branches"] = train.branch_features(tuple(v.detach() for v in output))
        captured["tokens"], captured["masses"] = output[8].detach(), output[9].detach()

    hooks = watch_encoder(model, layers, map_inputs)
    hooks += [model.register_forward_hook(save_main), model.ca12.register_forward_hook(save_tensor("gate"))]
    hooks += [model.ca12[0].register_forward_hook(save_tensor("gate_logits")),
              model.conv1[0].register_forward_hook(save_tensor("conv1_linear", sample_only=True)),
              model.conv1[2].register_forward_hook(save_tensor("pool1_input", sample_only=True)),
              model.conv1[3].register_forward_hook(save_tensor("pool1_output", sample_only=True))]
    hooks += [getattr(heads, key).register_forward_hook(save_tensor(key)) for key in ("name", "writer", "projector")]
    generate = generator.generate
    randn_like = torch.randn_like

    def save_generated(*values, **kwargs):
        def save_noise(tensor, *noise_args, **noise_kwargs):
            noise = randn_like(tensor, *noise_args, **noise_kwargs)
            captured["noise"] = noise[0, 0, 0].detach().clone()
            return noise

        with patch.object(torch, "randn_like", side_effect=save_noise):
            result = generate(*values, **kwargs)
        captured["generated"] = result
        return result

    optimizer.zero_grad(set_to_none=True)
    local_weight = components.local_weight(epoch, args)
    amp = device.type == "cuda" and not args.no_amp
    with patch.object(generator, "generate", side_effect=save_generated):
        values, _, features, pairs, calibration = train.objectives(
            model, heads, generator, first, second, names, writers,
            args.generated_negatives, args.generator_noise, amp, args, True,
        )
    for hook in hooks:
        hook.remove()

    weights = {"cotuplet": 1., "name_ce": args.classification_weight, "writer_ce": args.classification_weight,
               "ssl": args.ssl_weight, "local": local_weight}
    loss = sum(weights[key] * values[key] for key in weights)
    assert torch.isfinite(loss)
    optimizer_params = {"conv1": model.conv1[0].weight, "local": model.local_head.layers[0].weight,
                        "name": heads.name.weight, "writer": heads.writer.weight, "projector": heads.projector[0].weight}
    before = {key: value.detach().clone() for key, value in optimizer_params.items()}
    conv_bias = model.conv1[0].bias[0].detach().clone()
    scaler = torch.amp.GradScaler("cuda", enabled=amp)
    if amp:
        scaler.load_state_dict(state["scaler"])
    scaler.scale(loss).backward()
    scaler.unscale_(optimizer)
    global_norm = torch.nn.utils.clip_grad_norm_(parameters, 5., error_if_nonfinite=True)
    gradients = {key: scalar(value.grad.float().norm()) for key, value in optimizer_params.items()}
    scaler.step(optimizer)
    scaler.update()
    train.update_ema(ema, model, args.ema_decay)
    generator.update(features, names)
    scale.update(calibration)
    deltas = {key: scalar((value.detach() - before[key]).norm()) for key, value in optimizer_params.items()}
    assert all(delta > 0 for delta in deltas.values())

    with torch.no_grad():
        model.eval()
        anchor_after = model(first[:1])[1][0].float()
        preview_after = model(preview_input)[1][0].float()
        kernel = before["conv1"][0, 0]
        # Conv1 has no padding and unit stride. Work an actual location in view A.
        px_y, px_x = 57, 74
        patch_pixels = first[0, 0, px_y:px_y + 11, px_x:px_x + 11]
        if amp:
            kernel, patch_pixels, conv_bias = kernel.half().float(), patch_pixels.half().float(), conv_bias.half().float()
        terms = (patch_pixels * kernel).flatten()
        picked = terms.abs().topk(2).indices
        conv_example = {
            "y": px_y, "x": px_x, "pixels": numbers(patch_pixels.flatten()[picked]),
            "weights": numbers(kernel.flatten()[picked]), "rest": scalar(terms.sum() - terms[picked].sum()),
            "bias": scalar(conv_bias), "out": scalar(captured["conv1_linear"][0, 0, px_y, px_x]),
        }
        y, x = (px_y - 1) // 2, (px_x - 1) // 2
        pool = captured["pool1_input"][0, 0, 2*y:2*y+3, 2*x:2*x+3].flatten()
        pooled = captured["pool1_output"][0, 0, y, x]
        torch.testing.assert_close(pooled, pool.max())
        conv_example["pool"] = {"y": y + 1, "x": x + 1, "values": numbers(pool), "out": scalar(pooled)}
        names_display = {i: name_alias.get(i, f"C{i+1:03d}") for i in range(heads.name.weight.shape[0])}
        writers_display = {i: writer_alias.get(i, f"C{i+1:03d}") for i in range(heads.writer.weight.shape[0])}
        real_distances = (features[0] - features).square().sum(-1)
        real_types = ["anchor" if i == 0 else "positive" if name_ids[i] == name_ids[0]
                      else "ignored" if writer_ids[i] == writer_ids[0] else "negative" for i in range(batch_size)]
        local_indices = real_distances.sum(1).masked_fill(writers == writers[0], torch.inf).topk(4, largest=False).indices
        generated, valid, labels = captured["generated"]
        gdist = (features[0] - generated[0]).square().sum(-1)
        donor_index = int(labels[0, 0])
        # Read the donor moments before the captured update.
        donor_mean = state["generator"]["mean"][donor_index, 0]
        donor_std = (state["generator"]["second"][donor_index, 0] - donor_mean.square()).clamp_min(0).sqrt()
        gaussian_coordinate = int(donor_std.argmax())
        raw_noise = captured["noise"][gaussian_coordinate]
        effective_noise = raw_noise.clamp(-2., 2.)
        gaussian_sample = generated[0, 0, 0, gaussian_coordinate]
        torch.testing.assert_close(gaussian_sample,
                                   donor_mean[gaussian_coordinate] + .15 * donor_std[gaussian_coordinate] * effective_noise)
        gaussian_example = {
            "coordinate": gaussian_coordinate + 1, "mean": scalar(donor_mean[gaussian_coordinate]),
            "std": scalar(donor_std[gaussian_coordinate]), "noise": scalar(raw_noise),
            "clipped": scalar(effective_noise), "sample": scalar(gaussian_sample),
        }
        donor_record = next(record for record in records if record["name_label"] == donor_index)
        with Image.open(dataset.directory / donor_record["file"]) as source:
            donor_image = train.preprocess(source)
        images["donor"] = encode_image(donor_image)
        gate = captured["gate"][0, :, 0, 0]
        fused_maps, mff_example = describe_fusion(map_inputs, gate, captured["gate_logits"][0, :, 0, 0])
        tokens = F.normalize(sum(captured["tokens"].chunk(2)) / 2, dim=-1, eps=1e-6)
        masses = sum(captured["masses"].chunk(2)) / 2
        selected_right = torch.tensor([1, int(local_indices[0])], device=device)
        transport = summarize_transport(components, tokens[:1].expand(2, -1, -1), tokens[selected_right],
                                        masses[:1].expand(2, -1), masses[selected_right], args)
        local_examples = []
        for sample_id, details in zip(selected_right.tolist(), transport):
            local_examples.append({
                **details, "sample": sample_id,
                "ink": [numbers((ink_grid(first)[i] + ink_grid(second)[i]) / 2) for i in (0, sample_id)],
                "mass": [numbers(masses[i]) for i in (0, sample_id)],
                "descriptors": [numbers(tokens[i, :, :8].flatten(), 5) for i in (0, sample_id)],
            })
        branches = captured["branches"]
        identity = [{
            "sample": i,
            "name": rank_logits(captured["name"][i], name_ids[i], names_display),
            "writer": rank_logits(captured["writer"][i], writer_ids[i], writers_display),
        } for i in (0, 1, 3, 6)]
        return {
            "epoch": epoch, "checkpointEpoch": state["epoch"], "seed": state["config"]["seed"],
            "captureSeed": seed, "precision": "AMP FP16" if amp else "FP32", "batch": batch,
            "layers": layers, "grca": fused_maps, "gate": numbers(gate), "features": numbers(branches[0, :, :20], 5),
            "branches": list(features.shape), "localShape": list(tokens.shape),
            "vicreg": vicreg_trace(captured["projector"], values["ssl"]),
            "identity": identity,
            "worked": {"conv": conv_example, "mff": mff_example, "gaussian": gaussian_example},
            "mining": {"real": numbers(real_distances), "types": real_types,
                       "fake": numbers(gdist[valid[0]]), "localIds": local_indices.tolist()},
            "gaussian": {"donor": names_display[donor_index], "mean": numbers(donor_mean[:20]),
                         "std": numbers(donor_std[:20]), "sample": numbers(generated[0, 0, 0, :20]),
                         "noise": numbers(captured["noise"][:20]),
                         "ink": numbers(ink_grid(to_tensor(donor_image)[None])[0])},
            "local": local_examples,
            "pairs": {key: value for key, value in pairs.items()},
            "loss": {"total": scalar(loss), "raw": {key: scalar(value) for key, value in values.items()},
                     "weights": weights, "gradient": gradients, "delta": deltas, "lr": lr,
                     "norm": scalar(global_norm), "emaDecay": args.ema_decay,
                     "anchor": {"before": numbers(anchor_before[:20]), "after": numbers(anchor_after[:20]),
                                "delta": scalar((anchor_after - anchor_before).norm())},
                     "heldOut": {"before": numbers(preview_before[:20]), "after": numbers(preview_after[:20]),
                                 "delta": scalar((preview_after - preview_before).norm())}},
        }


def describe_gaussian_neighbors(train, state, anchor, seed):
    generator = train.NegativeVectorGenerator(state["owners"].tolist())
    generator.load_state_dict(state)
    anchor = anchor.cpu()
    # A held-out writer has no corresponding owner in the generator's training classes.
    with torch.random.fork_rng(devices=[]):
        torch.random.default_generator.manual_seed(seed)
        generated, valid, labels = generator.generate(anchor[None], torch.tensor([-1]))
        if generated is None:
            return None
        torch.random.default_generator.manual_seed(seed)
        noise = torch.randn_like(generated).clamp(-2., 2.)[0, valid[0]]
    labels = labels[0, valid[0]]
    means = generator.mean[labels]
    std = (generator.second[labels] - means.square()).clamp_min(0.).sqrt()
    generated = generated[0, valid[0]]
    distances = (means - anchor).square().sum((1, 2))
    vectors = torch.cat([anchor[None], means]).flatten(1).double()
    u, s, _ = torch.linalg.svd(vectors - vectors.mean(0), full_matrices=False)
    points = u[:, :2] * s[:2]
    points -= points[:1].clone()
    return {
        "candidates": int(generator.seen.sum()),
        "explained": scalar(s[:2].square().sum() / s.square().sum().clamp_min(1e-12)),
        "donors": [
            {"id": f"C{int(label) + 1:03d}", "point": numbers(points[i + 1]),
             "distance": scalar(distances[i]), "sampleDistance": scalar((generated[i] - anchor).square().sum()),
             "mean": numbers(means[i, :, :20]), "std": numbers(std[i, :, :20]),
             "noise": numbers(noise[i, :, :20]), "sample": numbers(generated[i, :, :20])}
            for i, label in enumerate(labels)
        ],
    }


@torch.inference_mode()
def record_preview(train, model, state, genuine, anchor, images, seed, device):
    _, writer, name, _ = train.parse_name(anchor.name)
    candidates = sorted(genuine.glob(f"original_w{writer}_{name}_*"), key=lambda path: train.parse_name(path.name)[3])
    companions = [path for path in candidates if path != anchor][:2]
    paths = [anchor, *companions]
    manifest = state["manifest"]
    # Reuse the training transform while keeping the held-out images out of the training sampler.
    dataset = train.GenuineViews(genuine, manifest["records"][:1], manifest["excluded_writer_ids"])
    batch = []
    views_a, views_b = [], []
    with torch.random.fork_rng(devices=[]), record_affine_parameters(dataset.affine) as params:
        torch.random.default_generator.manual_seed(seed)
        for index, path in enumerate(paths):
            key = f"p{index}"
            with Image.open(path) as image:
                raw_shape = list(image.size)
                prepared = train.preprocess(image)
            a = to_tensor(dataset.affine(prepared))
            b = to_tensor(dataset.affine(prepared))
            views_a.append(a)
            views_b.append(b)
            images[key] = encode_image(prepared)
            images[key + "a"], images[key + "b"] = encode_tensor(a), encode_tensor(b)
            batch.append({
                "key": key, "writer": "T01", "name": "N01", "sample": index + 1,
                "rawShape": raw_shape, "ink": numbers(ink_grid(to_tensor(prepared)[None])[0]),
                "aInk": numbers(ink_grid(a[None])[0]), "bInk": numbers(ink_grid(b[None])[0]),
                "affine": params[index * 2:index * 2 + 2],
            })
    layers, map_inputs, captured = {}, {}, {}

    def save_channels(key):
        def hook(_module, _inputs, output):
            captured[key] = output[0, :, 0, 0].detach().float().clone()
        return hook

    hooks = watch_encoder(model, layers, map_inputs)
    hooks.append(model.ca12.register_forward_hook(save_channels("gate")))
    hooks.append(model.ca12[0].register_forward_hook(save_channels("logits")))
    try:
        outputs = model(torch.stack([*views_a, *views_b]).to(device))
    finally:
        for hook in hooks:
            hook.remove()
    grca, mff = describe_fusion(map_inputs, captured["gate"], captured["logits"])
    branches = train.branch_features(outputs)
    first, second = branches.chunk(2)
    average = (first + second) * .5
    heads = train.AuxiliaryHeads(manifest["name_count"], len(manifest["train_writer_ids"])).to(device).eval()
    heads.load_state_dict(state["heads"])
    name_scores = heads.name(average.flatten(1))
    writer_scores = heads.writer(average.mean(1))
    class_labels = {key: {i: f"C{i + 1:03d}" for i in range(scores.shape[1])}
                    for key, scores in (("name", name_scores), ("writer", writer_scores))}
    identity = [{"sample": i, "name": rank_logits(name_scores[i], None, class_labels["name"]),
                 "writer": rank_logits(writer_scores[i], None, class_labels["writer"])}
                for i in range(len(batch))]
    projection = heads.projector(branches[:, 0])
    return {
        "epoch": state["epoch"], "precision": "FP32", "batch": batch, "layers": layers,
        "grca": grca, "gate": numbers(captured["gate"]), "worked": {"mff": mff},
        "vicreg": vicreg_trace(projection, train.vicreg(*projection.chunk(2)), list(range(len(batch)))),
        "identity": identity, "sameNameDistances": numbers((average[1:] - average[0]).square().sum(-1)),
        "poolVectors": numbers(first[0, :, :20]),
        "neighbors": describe_gaussian_neighbors(train, state["generator"], average[0], seed),
    }


def draw_held_out_signatures(train, state, run, enroll_seed):
    with (run / "test_final/test_pairs.csv").open(newline="", encoding="utf-8") as handle:
        first = next(csv.DictReader(handle))["reference_file"]
    _, writer, name, _ = train.parse_name(first)
    assert writer in state["manifest"]["test_writer_ids"] and writer not in state["manifest"]["train_writer_ids"]
    genuine = Path(state["config"]["genuine_dir"])
    forged = genuine.parent / "forged_otsu"
    originals = sorted(genuine.glob(f"original_w{writer}_{name}_*"))
    imitations = sorted(forged.glob(f"forgery_w{writer}_{name}_*"))
    assert len(originals) == 20 and len(imitations) == 20
    draw = random.Random(enroll_seed)
    enrollment = draw.sample(originals, 12)
    queries = [draw.choice([path for path in originals if path not in enrollment]), draw.choice(imitations)]
    return genuine, originals, imitations, enrollment, queries


@torch.inference_mode()
def record_inference(train, components, state, run, device, images, enroll_seed, preview_seed):
    args = SimpleNamespace(**state["config"])
    model = train.MFF().to(device).eval()
    model.load_state_dict(state["ema"])
    scale = components.TrainScoreScale().to(device)
    scale.load_state_dict(state["score_scale"])
    genuine, originals, imitations, enrollment, queries = draw_held_out_signatures(train, state, run, enroll_seed)
    paths = enrollment[:10] + queries
    keys = [f"r{i}" for i in range(10)] + ["q0", "q1"]
    tensors = []
    for path, key in zip(paths, keys):
        with Image.open(path) as handle:
            image = train.preprocess(handle)
        images[key] = encode_image(image)
        tensors.append(to_tensor(image))
    x = torch.stack(tensors).to(device)
    embeddings, *_, tokens, masses = model(x)
    ink = numbers(ink_grid(x))
    signatures = [{"key": key, "ink": ink[i], "mass": numbers(masses[i]),
                   "descriptors": numbers(tokens[i, :, :8].flatten(), 5)}
                  for i, key in enumerate(keys)]
    scores = []
    for i in (10, 11):
        pairs = summarize_transport(components, tokens[:10], tokens[i:i+1].expand(10, -1, -1),
                                    masses[:10], masses[i:i+1].expand(10, -1), args)
        global_distance = (embeddings[:10] - embeddings[i]).square().sum(1)
        local_distance = torch.tensor([pair["local"] for pair in pairs], device=device)
        fused = scale.fuse(global_distance, local_distance, args.fusion_weight)
        norm = (torch.stack((global_distance, local_distance), dim=1) - scale.positive) / (scale.negative - scale.positive)
        for j, pair in enumerate(pairs):
            pair.update({"global": scalar(global_distance[j]), "zGlobal": scalar(norm[j, 0]),
                         "zLocal": scalar(norm[j, 1]), "score": scalar(fused[j])})
            if j == 0:
                cell = pair["cell"]["i"]
                row, col = divmod(cell, GRID[1])
                height, width = x.shape[-2:]
                start_y, end_y = row * height // GRID[0], math.ceil((row + 1) * height / GRID[0])
                start_x, end_x = col * width // GRID[1], math.ceil((col + 1) * width / GRID[1])
                pixels = x[0, 0, start_y:end_y, start_x:end_x]
                reference_ink = ink_grid(x[:1])[0]
                raw = (reference_ink * (reference_ink >= .05 * reference_ink.max())).clamp_min(1e-4)
                pair["cell"].update({"ink": scalar(reference_ink[cell]), "raw": scalar(raw[cell]),
                                     "total": scalar(raw.sum()), "a": scalar(masses[0, cell]),
                                     "pixel": scalar(pixels.flatten().median())})
        scores.append({"kind": "genuine" if i == 10 else "imitation", "query": signatures[i],
                       "pairs": pairs, "mean": scalar(fused.mean())})
    inference = {
        "epoch": state["epoch"], "seed": state["config"]["seed"], "drawSeed": enroll_seed,
        "references": signatures[:10], "results": scores, "positive": numbers(scale.positive),
        "negative": numbers(scale.negative), "weight": args.fusion_weight, "threshold": .25,
        "reserved": len(enrollment), "genuineQueries": len(originals) - len(enrollment), "imitations": len(imitations),
    }
    preview = record_preview(train, model, state, genuine, queries[0], images, preview_seed, device)
    comparison_ids = [0, 11]
    example_pairs = summarize_transport(components, tokens[10:11].expand(2, -1, -1), tokens[comparison_ids],
                                        masses[10:11].expand(2, -1), masses[comparison_ids], args)
    preview["local"] = [{**pair, "signatures": [signatures[10], signatures[i]]}
                        for pair, i in zip(example_pairs, comparison_ids)]
    return inference, preview


def write_capture(train, trace, images):
    trace = {key: value for key, value in trace.items() if key != "capture"}
    trace_text = json.dumps(trace, allow_nan=False, separators=(",", ":"))
    capture = hashlib.sha256(trace_text.encode()).hexdigest()[:16]
    trace["capture"] = capture
    (FRONTEND / "public").mkdir(parents=True, exist_ok=True)
    (FRONTEND / ".local").mkdir(parents=True, exist_ok=True)
    train.write_json(FRONTEND / ".local/hansig-images.json", {"capture": capture, "images": images})
    destination = FRONTEND / "public/trace.json"
    temp = destination.with_suffix(".tmp")
    temp.write_text(json.dumps(trace, allow_nan=False, separators=(",", ":")) + "\n", encoding="utf-8")
    temp.replace(destination)
    return capture


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--thesis", type=Path, default=Path.home() / "Thesis")
    parser.add_argument("--run", type=Path)
    parser.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    parser.add_argument("--capture-seed", type=int, default=314159)
    parser.add_argument("--draw-seed", type=int, default=33)
    opts = parser.parse_args()
    source = opts.thesis.resolve() / "experiment/MFF_local_ot"
    sys.path.insert(0, str(source))
    import train
    import components

    torch.set_num_threads(4)
    device = torch.device(opts.device)
    run = opts.run or source / "outputs/local_ot_seed26"
    with (run / "history.csv").open(newline="", encoding="utf-8") as handle:
        history = [{"epoch": int(row["epoch"]), "loss": float(row["loss"])} for row in csv.DictReader(handle)]
    images = {}
    state = torch.load(run / "epoch_020.pt", map_location="cpu", weights_only=True)
    manifest = state["manifest"]
    train_ids, test_ids = set(manifest["train_writer_ids"]), set(manifest["test_writer_ids"])
    assert not train_ids & test_ids and len(train_ids | test_ids) == 238
    data = {"writers": len(train_ids | test_ids), "trainWriters": len(train_ids), "testWriters": len(test_ids),
            "trainImages": len(manifest["records"]), "trainNames": manifest["name_count"],
            "names": 885, "genuine": 17700, "imitations": 17700,
            "splitSeed": 11, "dimensions": [1, 150, 220], "grid": list(GRID)}
    print(f"Recording one real training update on {device}.", flush=True)
    *_, queries = draw_held_out_signatures(train, state, run, opts.draw_seed)
    training = record_training(train, components, state, device, images, opts.capture_seed, queries[0])
    print(f"Optimizer updated the encoder and each head. Total loss {training['loss']['total']:.6f}.", flush=True)
    del state
    state = torch.load(run / "final.pt", map_location="cpu", weights_only=True)
    print("Scoring two held-out queries against ten enrolled references each.", flush=True)
    inference, preview = record_inference(train, components, state, run, device, images, opts.draw_seed, opts.capture_seed)
    trace = {"schema": 4, "data": data, "training": training, "inference": inference, "preview": preview, "history": history,
             "source": "experiment/MFF_local_ot", "solver": {"epsilon": .07, "spatialWeight": .05, "steps": list(STEPS)}}
    capture = write_capture(train, trace, images)
    print(f"Trace {capture} exported. Query scores: " + ", ".join(f"{q['mean']:.6f}" for q in inference["results"]))


if __name__ == "__main__":
    main()
