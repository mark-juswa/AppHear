"""Guided demo v2 practice recordings: loading, validation and a summary.

Each recording is a JSONL file written by DemoTraceRecorder (schema 1):
  {"type":"session", "schema":1, "signer":..., "device":..., "started_ms":..., "pace":...}
  {"type":"event", "name":"turn", "turn":"ask|sign|speak|rest|handling|idle", "k":..., ...}
      a "sign" turn also has question, answer, gloss, signs (expected sign count), spell, pace
  {"type":"event", "name":"sign_end", "k":..., "reason":..., ...}
  {"type":"f", "i":frame index, "t":ms, "w":..., "h":..., "turn":..., "k":turn id,
   "hand":[[42 x/y]x2], "hv":[21-char 0/1 x2], "ho":[0/1 x2], "hp":[presence x2],
   "body":[16 x/y], "bv":8-char 0/1, "bs":[8 support]}

Usage: python tools/guided_demo/traces.py <file-or-folder> [...]
"""
from __future__ import annotations

import json
import statistics
import sys
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Turn:
    k: int
    kind: str
    info: dict
    frames: list = field(default_factory=list)
    end: dict | None = None

    @property
    def seconds(self) -> float:
        if len(self.frames) < 2:
            return 0.0
        return (self.frames[-1]["t"] - self.frames[0]["t"]) / 1000.0


@dataclass
class Recording:
    path: Path
    session: dict
    turns: list


def load(path: Path) -> Recording:
    session = None
    turns: dict[int, Turn] = {}
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as error:
            raise ValueError(f"{path.name}:{number}: not JSON ({error})") from error
        kind = row.get("type")
        if kind == "session":
            if row.get("schema") != 1:
                raise ValueError(f"{path.name}: unknown schema {row.get('schema')}")
            session = row
        elif kind == "event" and row.get("name") == "turn":
            turns[row["k"]] = Turn(row["k"], row["turn"], row)
        elif kind == "event" and row.get("name") == "sign_end":
            if row["k"] in turns:
                turns[row["k"]].end = row
        elif kind == "f":
            for key, size in (("hand", 2), ("hv", 2), ("ho", 2), ("hp", 2)):
                if len(row[key]) != size:
                    raise ValueError(f"{path.name}:{number}: {key} has {len(row[key])} entries")
            if any(len(side) != 42 for side in row["hand"]) or len(row["body"]) != 16 or len(row["bv"]) != 8:
                raise ValueError(f"{path.name}:{number}: wrong landmark sizes")
            turn = turns.get(row["k"])
            if turn is None:  # frames before the first turn event
                turn = turns.setdefault(row["k"], Turn(row["k"], row["turn"], {}))
            turn.frames.append(row)
    if session is None:
        raise ValueError(f"{path.name}: no session line")
    return Recording(path, session, [turns[k] for k in sorted(turns)])


def fps(frames: list) -> list[float]:
    gaps = [b["t"] - a["t"] for a, b in zip(frames, frames[1:]) if b["t"] > a["t"]]
    return [1000.0 / gap for gap in gaps]


def summary(recording: Recording) -> str:
    s = recording.session
    lines = [f"{recording.path.name}: signer {s['signer']}, device {s.get('device', '?')}"]
    all_frames = [f for t in recording.turns for f in t.frames]
    rates = fps(all_frames)
    if rates:
        q = statistics.quantiles(rates, n=20) if len(rates) >= 20 else [min(rates)] * 19
        lines.append(f"  frames {len(all_frames)}, fps p50 {statistics.median(rates):.1f}, p05 {q[0]:.1f}")
    signs = [t for t in recording.turns if t.kind == "sign"]
    lines.append(f"  signed answers {len(signs)} (finished {sum(1 for t in signs if t.end)})")
    for t in signs:
        sign_rates = fps(t.frames)
        rate = f"{statistics.median(sign_rates):.1f}" if sign_rates else "-"
        lines.append(f"    #{t.k} {t.info.get('pace', '?'):6} signs {t.info.get('signs')} "
                     f"frames {len(t.frames):4} {t.seconds:5.1f} s fps {rate:>4}  {t.info.get('gloss', '')}")
    for label in ("rest", "handling"):
        seconds = sum(t.seconds for t in recording.turns if t.kind == label)
        if seconds:
            lines.append(f"  {label}: {seconds:.0f} s")
    return "\n".join(lines)


def paths(arguments: list[str]) -> list[Path]:
    found = []
    for argument in arguments:
        path = Path(argument)
        found += sorted(path.glob("*.jsonl")) if path.is_dir() else [path]
    return found


def main(arguments: list[str]) -> int:
    files = paths(arguments)
    if not files:
        print(__doc__)
        return 2
    failed = 0
    for path in files:
        try:
            print(summary(load(path)))
        except (ValueError, KeyError) as error:
            failed += 1
            print(f"{path.name}: INVALID: {error}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
