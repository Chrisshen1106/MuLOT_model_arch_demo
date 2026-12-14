#!/usr/bin/env python3
"""Capture the Conv3 branch for the two Local OT examples in trace.json."""
import argparse
import json
import sys
from pathlib import Path

import torch
from PIL import Image
from torchvision.transforms.functional import to_tensor

from record_trace import FRONTEND, GRID, numbers


@torch.inference_mode()
def record(model, trace, components):
    pairs = trace["preview"]["local"]
    # Match the original enrollment batch, including its order and convolution backend.
    inference = trace["inference"]
    keys = [item["key"] for item in inference["references"]] + [row["query"]["key"] for row in inference["results"]]
    selected = {side["key"] for pair in pairs for side in pair["signatures"]}
    images = []
    for key in keys:
        with Image.open(FRONTEND.parent / "data/local/signatures" / (key + ".png")) as image:
            images.append(to_tensor(image))
    x = torch.stack(images).to(next(model.parameters()).device)
    # Capture the actual input and output of the local projection, before pooling.
    maps = {}

    def capture(_module, inputs, output):
        for name, tensor in (("conv3", inputs[0]), ("head", output)):
            maps[name] = tensor.square().mean(1).sqrt().flatten(1)

    hook = model.local_head.layers.register_forward_hook(capture)
    try:
        *_, tokens, masses = model(x)
    finally:
        hook.remove()

    assert tokens.shape[1:] == (32, 64)
    coords = components.grid_coordinates(GRID, x.device)
    spatial = trace["solver"]["spatialWeight"] * (coords[:, None] - coords[None, :]).square().mean(-1)
    for pair in pairs:
        a, b = [keys.index(side["key"]) for side in pair["signatures"]]
        for i, side in zip((a, b), pair["signatures"]):
            recorded = torch.tensor(side["descriptors"], device=x.device)
            torch.testing.assert_close(tokens[i, :, :8].flatten(), recorded, atol=1e-5, rtol=0)
            torch.testing.assert_close(masses[i], torch.tensor(side["mass"], device=x.device), atol=1e-6, rtol=0)
        cost = 1 - (tokens[a] @ tokens[b].T).clamp(-1, 1) + spatial
        torch.testing.assert_close(cost.flatten(), torch.tensor(pair["cost"], device=x.device), atol=1e-5, rtol=0)

    return {key: {"conv3": numbers(maps["conv3"][i], 5), "head": numbers(maps["head"][i], 5),
                  "tokens": numbers(tokens[i], 7)} for i, key in enumerate(keys) if key in selected}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--thesis", type=Path, default=Path.home() / "Thesis")
    parser.add_argument("--run", type=Path)
    parser.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    args = parser.parse_args()
    source = args.thesis / "experiment/MFF_local_ot"
    sys.path.insert(0, str(source))
    import components
    import train

    torch.set_num_threads(4)
    trace = json.loads((FRONTEND / "public/trace.json").read_text())
    run = args.run or source / "outputs/local_ot_seed26"
    state = torch.load(run / "final.pt", map_location="cpu", weights_only=True)
    assert state["epoch"] == trace["preview"]["epoch"]
    model = train.MFF().eval().to(args.device)
    model.load_state_dict(state["ema"])
    signatures = record(model, trace, components)
    data = {"capture": trace["capture"], "signatures": signatures}
    target = FRONTEND / "src/assets/local-features.json"
    target.write_text(json.dumps(data, allow_nan=False, separators=(",", ":")) + "\n")
    print(f"Verified Local OT features and costs for {list(signatures)} in {trace['capture']}.")


if __name__ == "__main__":
    main()
