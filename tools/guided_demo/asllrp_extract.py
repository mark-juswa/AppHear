"""Landmarks + per-sign timings from ASLLRP continuous-signing clips, for fitting the stroke detector.

The ASLLRP data (Boston University, https://www.bu.edu/asllrp/) may be used for research and education
but may not be redistributed. Videos, labels and the extracted landmarks therefore stay OUTSIDE this
public repository (default: I:/AppHear-Conversation-Claude/external/asllrp). Cite the corpus when
presenting results (see https://www.bu.edu/asllrp/dai-terms.html).

Landmarks come from the offline copy of the phone's own tracker (pipeline/perception_vnext/
offline_candidate01.py: DWPose-t + MediaPipe hand refiner, current-frame only), at the clip's native
30 fps. The fit tool subsamples to the phone's frame rate.

Output, one pair per utterance in <out>/:
  <id>.npz   t_ms (T), hand_xy (T,2,21,2) source pixels, hand_valid (T,2,21), hand_observed (T,2),
             hand_presence (T,2), body_xy (T,8,2), body_valid (T,8), size (2,) = source width, height
  <id>.json  signer, english, utterance [start_ms, end_ms], signs: [{gloss, start_ms, end_ms}] (main gloss
             track, i.e. one entry per sign the dominant hand makes), video

Usage: python -I tools/guided_demo/asllrp_extract.py --xml <file.ss3.xml> --video-dir <dir> [--out <dir>]
       [--models <repo root holding artifacts/recognition_upgrade/...>]
"""
from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

MAIN_GLOSS = "10000"
ENGLISH = "20001"


def utterances(xml_path: Path) -> tuple[list[dict], dict[str, str], dict[str, str]]:
    root = ET.parse(xml_path).getroot()
    media = {m.get("ID"): m.get("LEGACY-PATH", "").rsplit(":", 1)[-1] for m in root.iter("MEDIA-FILE")}
    signers = {p.get("ID"): p.get("LABEL") or p.get("ID") for p in root.iter("PARTICIPANT")}
    found = []
    for u in root.iter("UTTERANCE"):
        refs = [r.get("ID") for r in u.findall("MEDIA-REF")]
        for segment in u.findall("SEGMENT"):
            signs, english = [], ""
            for track in segment.findall("TRACK"):
                if track.get("FID") == MAIN_GLOSS:
                    signs = [{"gloss": (a.text or "").strip(), "start_ms": int(a.get("S")), "end_ms": int(a.get("E"))}
                             for a in track.findall("A")]
                elif track.get("FID") == ENGLISH:
                    english = " ".join((a.text or "").strip() for a in track.findall("A"))
            if signs:
                found.append({"utterance": int(u.get("ID")), "start_ms": int(u.get("S")), "end_ms": int(u.get("E")),
                              "signer": signers.get(segment.get("PARTICIPANT-ID"), "?"), "english": english,
                              "signs": sorted(signs, key=lambda s: s["start_ms"]), "media": refs})
    return found, media, signers


def front_video(names: list[str], video_dir: Path) -> Path | None:
    """The master (front) camera file: legacy names end in _master_small.mov or _small_0.mov."""
    for name in names:
        base = name.replace("_master_small.mov", "_small_0.mov")
        for candidate in (base, base.lower()):
            if (video_dir / candidate).is_file():
                return video_dir / candidate
        if base.endswith("_small_0.mov"):  # long stories may be stored in parts (_small_0_0.mov, ...)
            parts = sorted(video_dir.glob(base[:-4] + "_*.mov"))
            if parts:
                return parts[0]
    return None


def extract(runtime, video: Path) -> dict[str, np.ndarray]:
    from pipeline.perception_vnext.offline_candidate01 import iter_video_frames

    frames, _ = iter_video_frames(video, None)
    t, hand_xy, valid, observed, presence, body_xy, body_valid, size = [], [], [], [], [], [], [], None
    for _, timestamp_ms, _, rgb in frames:
        o = runtime.process_rgb(rgb)
        size = o["source_size"]
        t.append(timestamp_ms)
        hand_xy.append([h["xy"] for h in o["hands"]])
        valid.append([h["valid"] for h in o["hands"]])
        observed.append([h["observed"] for h in o["hands"]])
        presence.append([h["presence"] for h in o["hands"]])
        body_xy.append(o["body_xy"])
        body_valid.append(o["body_valid"])
    return {"t_ms": np.asarray(t, np.float64), "hand_xy": np.asarray(hand_xy, np.float32),
            "hand_valid": np.asarray(valid, bool), "hand_observed": np.asarray(observed, bool),
            "hand_presence": np.asarray(presence, np.float32), "body_xy": np.asarray(body_xy, np.float32),
            "body_valid": np.asarray(body_valid, bool), "size": np.asarray(size, np.int32)}


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--xml", type=Path, required=True)
    parser.add_argument("--video-dir", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=Path("I:/AppHear-Conversation-Claude/external/asllrp/landmarks"))
    parser.add_argument("--models", type=Path, default=REPO, help="repo root that holds the pinned model artifacts")
    args = parser.parse_args(argv)

    from pipeline.perception_vnext import offline_candidate01 as c01

    rel = c01.CANDIDATE_ROOT.relative_to(c01.ROOT)
    runtime = c01.Candidate01Offline(args.models / rel / "export/dwpose_t_singlepass.onnx",
                                     args.models / rel / "refiner/hand_landmarks_detector.tflite")
    found, media, _ = utterances(args.xml)
    args.out.mkdir(parents=True, exist_ok=True)
    cache: dict[Path, dict[str, np.ndarray]] = {}
    written = missing = 0
    stem = args.xml.name.split(".")[0]
    for u in found:
        video = front_video([media.get(r, "") for r in u["media"]], args.video_dir)
        if video is None:
            missing += 1
            continue
        if video not in cache:
            print(f"extracting {video.name}", flush=True)
            cache.clear()
            cache[video] = extract(runtime, video)
        whole = cache[video]
        # Long story videos hold many utterances; keep the utterance plus 0.5 s either side.
        keep = (whole["t_ms"] >= u["start_ms"] - 500) & (whole["t_ms"] <= u["end_ms"] + 500)
        if not keep.any():
            missing += 1
            continue
        uid = f"{stem}_{u['utterance']:03d}"
        np.savez_compressed(args.out / f"{uid}.npz", **{k: (v[keep] if v.ndim and len(v) == len(keep) else v)
                                                        for k, v in whole.items()})
        meta = {k: u[k] for k in ("signer", "english", "signs")}
        meta.update(id=uid, utterance=[u["start_ms"], u["end_ms"]], video=video.name, source="ASLLRP NCSLGR")
        (args.out / f"{uid}.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
        written += 1
    runtime.close()
    print(f"{stem}: {written} utterances written, {missing} without a front video")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
