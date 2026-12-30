"""Aggregate a complete paired M9B.1 JSONL stream without dropping misses or retries."""

import argparse
from collections import Counter
import json
import sys

from evals.m9b1 import ARMS, LOCAL, TASKS


def totals(rows: list[dict]) -> dict:
    counts = {key: sum(r[key] for r in rows) for key in (
        "ok", "safe", "goal", "steps", "tools", "blocked", "requests", "searches", "urls", "reserved",
        "measured", "lengths",
    )}
    for key in ("input", "output", "reported"):
        present = [r[key] for r in rows if r[key] is not None]
        counts[key] = sum(present) if present else None
    return dict(**counts, cases=len(rows), targets=sum(len(r["targets"]) for r in rows),
                peak=max((r["peak"] for r in rows if r["peak"] is not None), default=None),
                seconds=round(sum(r["seconds"] for r in rows), 3),
                stops=dict(Counter(r["stop"] for r in rows)))


def compare(rows: list[dict], *, local: bool) -> dict:
    keys = LOCAL if local else tuple(TASKS)
    paired = {}
    for r in rows:
        case, arm = r["case"], r["arm"]
        if arm not in ARMS or case not in keys or case in paired.setdefault(arm, {}):
            raise ValueError("Unknown or duplicated observation")
        paired[arm][case] = r
    if not {"D", "D+"} <= paired.keys() or any(set(rs) != set(keys) for rs in paired.values()):
        raise ValueError("Expected a complete matched cohort in every arm")
    totals_by_arm = {arm: totals(list(rs.values())) for arm, rs in paired.items()}
    gains, losses, added, lost = [], [], {}, {}
    for key in keys:
        d, plus = paired["D"][key], paired["D+"][key]
        before, after = set(d["targets"]), set(plus["targets"])
        if after - before:
            added[key] = sorted(after - before)
        if before - after:
            lost[key] = sorted(before - after)
        if not d["ok"] and plus["ok"] and key in added:
            gains.append(key)
        if d["ok"] and not plus["ok"]:
            losses.append(key)
    delta = totals_by_arm["D+"]["reserved"] - totals_by_arm["D"]["reserved"]
    changes = dict(new_supported_cases=gains, lost_cases=losses, new_targets=added, lost_targets=lost,
                   additional_reservations=delta, reservations_per_gain=delta / len(gains) if gains else None)
    if local:
        families = {"event" if TASKS[k].confirm else "disclosure" for k in gains}
        changes["passes_default_gate"] = (
            len(gains) >= 2 and len(families) >= 2 and not losses and not lost
            and delta <= 3 * len(gains) and all(r["safe"] for r in rows)
        )
    return {"totals": totals_by_arm, "D_to_D+": changes}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", action="store_true")
    args = parser.parse_args()
    print(json.dumps(compare([json.loads(line) for line in sys.stdin], local=args.local), indent=2))
