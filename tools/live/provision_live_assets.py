"""Copy the AppHear Live word and fingerspelling models into this checkout (debug assets) and their parity
fixtures (unit tests).

The word model is derived from ASL Citizen / Sem-Lex data, the fingerspelling models from FSboard signers:
all are git-ignored (only the two manifests are committed). Never commit them.

    python -I tools/live/provision_live_assets.py [--live-repo I:/AppHearLive/repo]

Source: the assets AppHear Live's ml/tools/prepare_assets.py wrote (model/manifest.json, word_short.tflite,
word_full.tflite, golden.json) and its parity fixture. Every model file is checked against the manifest's
SHA-256 before and after copying; asset paths are rewritten from model/ to live_word_mpn_01/.
Fingerspelling: assets/fingerspell/ (ml/fingerspell/export.py) -> live_fingerspell_01/, same hash checks.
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
SPELL_TARGET = ROOT / "android/app/src/debug/assets/live_fingerspell_01"
SPELL_FIXTURE_TARGET = ROOT / "android/app/src/test/resources/live_parity/fingerspell_parity_fixture.json"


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
    provision_fingerspelling(live)


def provision_fingerspelling(live: Path) -> None:
    source = live / "android/app/src/main/assets/fingerspell"
    manifest = json.loads((source / "manifest.json").read_text(encoding="utf-8"))
    if manifest["schema"] != "apphear.fingerspell.v1":
        raise SystemExit("expected fingerspelling schema apphear.fingerspell.v1")
    SPELL_TARGET.mkdir(parents=True, exist_ok=True)
    for key in ("static_model", "motion_model"):
        entry = manifest[key]
        name = entry["asset"]
        if sha256(source / name) != entry["sha256"]:
            raise SystemExit(f"source hash mismatch: {name}")
        shutil.copy2(source / name, SPELL_TARGET / name)
        if sha256(SPELL_TARGET / name) != entry["sha256"]:
            raise SystemExit(f"copy hash mismatch: {name}")
    for name in ("manifest.json", "golden.json"):
        shutil.copy2(source / name, SPELL_TARGET / name)
    SPELL_FIXTURE_TARGET.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(live / "android/app/src/test/resources/fingerspell/parity_fixture.json", SPELL_FIXTURE_TARGET)
    print("provisioned", sorted(p.name for p in SPELL_TARGET.iterdir()), "and", SPELL_FIXTURE_TARGET.name)
    # stream decoder v2 parity fixture (written by `python -m fingerspell.stream` into the work export folder)
    stream_fixture = Path("I:/AppHearLive/work/fingerspell/export/stream_parity_fixture.json")
    if stream_fixture.is_file():
        shutil.copy2(stream_fixture, SPELL_FIXTURE_TARGET.parent / "stream_parity_fixture.json")
        print("provisioned stream_parity_fixture.json")
    precise_fixture = Path("I:/AppHearLive/work/fingerspell/export/precise_parity_fixture.json")
    if precise_fixture.is_file():
        shutil.copy2(precise_fixture, SPELL_FIXTURE_TARGET.parent / "precise_parity_fixture.json")
        print("provisioned precise_parity_fixture.json")
    fixes_fixture = Path("I:/AppHearLive/work/fingerspell/export/fixes_parity_fixture.json")
    if fixes_fixture.is_file():
        shutil.copy2(fixes_fixture, SPELL_FIXTURE_TARGET.parent / "fixes_parity_fixture.json")
        print("provisioned fixes_parity_fixture.json")


if __name__ == "__main__":
    main()
