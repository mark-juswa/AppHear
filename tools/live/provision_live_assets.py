"""Copy the AppHear Live word model into this checkout (debug assets) and the parity fixture (unit tests).

Both are derived from ASL Citizen / Sem-Lex data and are git-ignored: never commit them.

    python -I tools/live/provision_live_assets.py [--live-repo I:/AppHearLive/repo]

Source: the assets AppHear Live's ml/tools/prepare_assets.py wrote (model/manifest.json, word_short.tflite,
word_full.tflite, golden.json) and its parity fixture. Every model file is checked against the manifest's
SHA-256 before and after copying; asset paths are rewritten from model/ to live_word_mpn_01/.
"""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TARGET = ROOT / "android/app/src/debug/assets/live_word_mpn_01"
FIXTURE_TARGET = ROOT / "android/app/src/test/resources/live_parity/v2_mediapipe_fixture.json"
PREFIX_OLD, PREFIX_NEW = "model/", "live_word_mpn_01/"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--live-repo", default="I:/AppHearLive/repo")
    args = parser.parse_args()
    live = Path(args.live_repo)
    source = live / "android/app/src/main/assets/model"
    manifest = json.loads((source / "manifest.json").read_text(encoding="utf-8"))
    glosses = manifest["class_index_to_gloss"]
    if len(glosses) != 237 or glosses[236] != "_none":
        raise SystemExit("expected the 236 words + _none model (mpn_mean2)")
    TARGET.mkdir(parents=True, exist_ok=True)
    for key in ("short_model", "full_model"):
        entry = manifest[key]
        name = entry["asset"].removeprefix(PREFIX_OLD)
        if sha256(source / name) != entry["sha256"]:
            raise SystemExit(f"source hash mismatch: {name}")
        shutil.copy2(source / name, TARGET / name)
        if sha256(TARGET / name) != entry["sha256"]:
            raise SystemExit(f"copy hash mismatch: {name}")
        entry["asset"] = PREFIX_NEW + name
    shutil.copy2(source / "golden.json", TARGET / "golden.json")
    manifest["golden_sha256"] = sha256(TARGET / "golden.json")
    (TARGET / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    FIXTURE_TARGET.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(live / "android/app/src/test/resources/parity/v2_mediapipe_fixture.json", FIXTURE_TARGET)
    print("provisioned", sorted(p.name for p in TARGET.iterdir()), "and", FIXTURE_TARGET.name)


if __name__ == "__main__":
    main()
