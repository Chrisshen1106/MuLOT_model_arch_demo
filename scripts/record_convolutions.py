#!/usr/bin/env python3
"""Record one filter per MFF layer for the interactive scan of preview A."""
import argparse
import json
import sys
from pathlib import Path

import torch
from PIL import Image
from torchvision.transforms.functional import to_tensor

from record_trace import FRONTEND, numbers


# Each branch reads the output of its parent *after* ReLU, BN and optional pooling.
PARENTS = {
    "conv1": None, "conv2": "conv1", "conv3": "conv2", "conv4": "conv3",
    "conv2f": "conv2", "conv3f": "conv3", "conv51": "conv4", "conv52": "conv4",
}


@torch.inference_mode()
def record(model, image, preview):
    features = {None: image[None]}
    channels = {None: 0}
    scans = {}
    for key, parent in PARENTS.items():
        block = getattr(model, key)
        conv = block[0]
        raw = conv(features[parent])
        # The in-place ReLU in MFF would otherwise overwrite the signed responses.
        output = block[1:](raw.clone())
        features[key] = output
        reference = preview["layers"][key]
        assert list(output.shape[1:]) == reference["shape"][1:]
        torch.testing.assert_close(output[0].square().mean(0).sqrt().flatten(),
                                   torch.tensor(reference["spatial"]), atol=0.001, rtol=0)

        # Pick a channel with visible spatial variation, avoiding nearly blank maps.
        variation = output[0].std(dim=(-2, -1))
        active = (raw[0] > 0).float().mean(dim=(-2, -1))
        coverage = 0.15 if parent is None else 0.6  # Ink is sparse on the original white page.
        channel = int((variation * active.clamp(max=coverage)).argmax())
        channels[key] = channel
        pool = next((m for m in block if isinstance(m, torch.nn.MaxPool2d)), None)
        scans[key] = {
            "parent": parent, "channel": channel + 1,
            "kernel": conv.kernel_size[0], "stride": conv.stride[0], "padding": conv.padding[0],
            "pool": {"kernel": pool.kernel_size, "stride": pool.stride} if pool else None,
            "weights": numbers(conv.weight[channel, channels[parent]].flatten()),
            "response": numbers(raw[0, channel].flatten(), 3),
        }
        if key in PARENTS.values():
            scans[key]["feature"] = numbers(output[0, channel].flatten(), 4)
    return scans


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--thesis", type=Path, default=Path.home() / "Thesis")
    parser.add_argument("--run", type=Path)
    args = parser.parse_args()
    source = args.thesis / "experiment/MFF_local_ot"
    sys.path.insert(0, str(source))
    import train

    torch.set_num_threads(4)
    trace = json.loads((FRONTEND / "public/trace.json").read_text())
    preview = trace["preview"]
    path = FRONTEND.parent / "data/local/signatures" / (preview["batch"][0]["key"] + "a.png")
    with Image.open(path) as image:
        view = to_tensor(image)

    run = args.run or source / "outputs/local_ot_seed26"
    state = torch.load(run / "final.pt", map_location="cpu", weights_only=True)
    assert state["epoch"] == preview["epoch"]
    model = train.MFF().eval()
    model.load_state_dict(state["ema"])
    capture = {"capture": trace["capture"], "layers": record(model, view, preview)}
    target = FRONTEND / "src/assets/convolutions.json"
    target.write_text(json.dumps(capture, allow_nan=False, separators=(",", ":")) + "\n")
    print(f"Recorded {len(capture['layers'])} filters for {trace['capture']}.")


if __name__ == "__main__":
    main()
