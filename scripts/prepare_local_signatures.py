#!/usr/bin/env python3
"""Extract only the signature images referenced by the MuLOT recording."""
import base64
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"


def main():
    trace = json.loads((FRONTEND / "public/trace.json").read_text())
    pack = json.loads((FRONTEND / ".local/hansig-images.json").read_text())
    if trace["capture"] != pack["capture"]:
        raise SystemExit("The local HanSig pack belongs to a different capture.")

    keys = {
        sample["key"] + suffix
        for section in ("training", "preview")
        for sample in trace[section]["batch"]
        for suffix in ("", "a", "b")
    }
    keys.update(item["key"] for item in trace["inference"]["references"])
    keys.update(item["query"]["key"] for item in trace["inference"]["results"])
    keys = sorted(keys)
    images = {}
    for key in keys:
        value = pack["images"][key]
        header, separator, payload = value.partition(",")
        if header != "data:image/png;base64" or not separator:
            raise SystemExit(f"Expected a PNG for {key}.")
        images[key] = base64.b64decode(payload, validate=True)

    output = ROOT / "data/local/signatures"
    output.mkdir(parents=True, exist_ok=True, mode=0o700)
    for key, image in images.items():
        (output / f"{key}.png").write_bytes(image)
    manifest = output / "index.json"
    temporary = manifest.with_suffix(".tmp")
    temporary.write_text(json.dumps({"capture": trace["capture"], "keys": keys}) + "\n", encoding="utf-8")
    temporary.replace(manifest)
    print(f"Prepared {len(keys)} local signatures in {output.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
