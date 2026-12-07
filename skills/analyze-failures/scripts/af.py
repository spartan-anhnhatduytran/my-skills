#!/usr/bin/env python3
"""analyze-failures core: validate subagent records, aggregate them, check cheap wins.

All inputs are the canonical shapes from ../canonical.md. Stdlib only.

  af.py validate   canonical.jsonl schema.lock.json records.jsonl [--partial]
  af.py aggregate  canonical.jsonl records.jsonl [--prev prev.jsonl] [--dominant 0.4] [--top3 0.6] --out DIR
  af.py cheap-wins canonical.jsonl failures.jsonl candidates.py --out cheap_wins.json
"""
import argparse
import importlib.util
import json
import sys
from collections import defaultdict
from pathlib import Path

LEVERS = ["training_data", "engine_rule", "prompt", "label", "scorer", "noise"]
CF_SOURCES = ["rescored", "estimate"]
FIELDS = ["id", "root_error_quote", "info_location", "model_did", "counterfactual", "cf_score",
          "cf_score_source", "lever", "gold_suspect", "gold_note", "fix_hint"]


def read_jsonl(path):
    return [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]


def write_jsonl(path, rows):
    Path(path).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


def points_lost(s):
    return round(s["max_score"] - s["score"], 6)


# ---------- validate ----------

def validate(canonical, lock, records, partial=False):
    """Return a list of human-readable errors; empty means the records are usable.

    The quote check is the important one: root_error_quote must appear verbatim in the
    sample's output, so a paraphrase or an invented quote fails mechanically.
    """
    by_id = {s["id"]: s for s in canonical}
    enums = {"info_location": lock["info_location"], "model_did": lock["model_did"],
             "lever": LEVERS, "cf_score_source": CF_SOURCES}
    errs, seen = [], set()
    for r in records:
        rid = r.get("id", "?")
        missing = [f for f in FIELDS if f not in r]
        errs += [f"{rid}: missing field {f}" for f in missing]
        if missing:
            continue
        if rid in seen:
            errs.append(f"{rid}: duplicate record")
        seen.add(rid)
        s = by_id.get(rid)
        if s is None or s["passed"]:
            errs.append(f"{rid}: not a failed sample in canonical")
            continue
        for field, allowed in enums.items():
            if r[field] not in allowed:
                errs.append(f"{rid}: {field}={r[field]!r} not in {allowed}")
        q = r["root_error_quote"]
        if not q or q not in s["output"]:
            errs.append(f"{rid}: root_error_quote not found verbatim in output")
        if not isinstance(r["cf_score"], (int, float)) or not 0 <= r["cf_score"] <= s["max_score"]:
            errs.append(f"{rid}: cf_score {r['cf_score']!r} outside [0, {s['max_score']}]")
        if r["gold_suspect"] and not r["gold_note"].strip():
            errs.append(f"{rid}: gold_note is empty but gold_suspect is true")
    if not partial:
        errs += [f"no record for failed sample {s['id']}" for s in canonical
                 if not s["passed"] and s["id"] not in seen]
    return errs


# ---------- aggregate ----------

def shape_key(r):
    return f"{r['info_location']}/{r['model_did']}/{r['lever']}"


def aggregate(canonical, records, prev=None, dominant=0.4, top3=0.6):
    """Group failures into shapes ranked by points lost. Returns (aggregate, enriched failures).

    Samples flagged gold_suspect are label issues: they are listed apart and kept out of
    every model-error total. O(n log n) time, O(n) space, n = failed samples.
    """
    by_id = {s["id"]: s for s in canonical}
    prev_failed = None if prev is None else {p["id"] for p in prev if not p["passed"]}
    failures = []
    for r in records:
        s = by_id[r["id"]]
        failures.append({**r, "points_lost": points_lost(s), "score": s["score"],
                         "shared_with_prev": None if prev_failed is None else r["id"] in prev_failed})
    model = [f for f in failures if not f["gold_suspect"]]
    labels = [f for f in failures if f["gold_suspect"]]
    total = round(sum(f["points_lost"] for f in model), 6)

    groups = defaultdict(list)
    for f in model:
        groups[shape_key(f)].append(f)
    shapes = []
    for key, fs in groups.items():
        info, did, lever = key.split("/")
        pts = round(sum(f["points_lost"] for f in fs), 6)
        ids = sorted(f["id"] for f in fs)
        shapes.append({"key": key, "info_location": info, "model_did": did, "lever": lever,
                       "n": len(fs), "points_lost": pts, "share": pts / total if total else 0.0,
                       "ids": ids,
                       "shared_ids": sorted(f["id"] for f in fs if f["shared_with_prev"]),
                       "new_ids": sorted(f["id"] for f in fs if f["shared_with_prev"] is False)})
    shapes.sort(key=lambda s: (-s["points_lost"], -s["n"], s["key"]))

    lv = defaultdict(lambda: {"n": 0, "points_lost": 0.0, "recoverable_rescored": 0.0, "recoverable_estimate": 0.0})
    for f in model:
        row = lv[f["lever"]]
        row["n"] += 1
        row["points_lost"] += f["points_lost"]
        row[f"recoverable_{f['cf_score_source']}"] += max(0.0, f["cf_score"] - f["score"])
    levers = sorted(({"lever": k, **{m: round(v, 6) if isinstance(v, float) else v for m, v in row.items()}}
                     for k, row in lv.items()), key=lambda l: (-l["points_lost"], l["lever"]))

    rows = sorted({f["info_location"] for f in model})
    cols = sorted({f["model_did"] for f in model})
    cells = [[0.0] * len(cols) for _ in rows]
    for f in model:
        cells[rows.index(f["info_location"])][cols.index(f["model_did"])] += f["points_lost"]

    agg = {
        "run": canonical[0]["run"] if canonical else None,
        "n_samples": len(canonical),
        "n_failed": sum(not s["passed"] for s in canonical),
        "n_passing": sum(s["passed"] for s in canonical),
        "points_lost_model": total,
        "points_lost_label": round(sum(f["points_lost"] for f in labels), 6),
        "label_issue_ids": sorted(f["id"] for f in labels),
        "shapes": shapes,
        "levers": levers,
        "heatmap": {"rows": rows, "cols": cols, "cells": [[round(c, 6) for c in row] for row in cells]},
        "prev": None if prev_failed is None else {
            "shared_ids": sorted(f["id"] for f in failures if f["shared_with_prev"]),
            "new_ids": sorted(f["id"] for f in failures if f["shared_with_prev"] is False),
            "fixed_ids": sorted(i for i in prev_failed if i in by_id and by_id[i]["passed"]),
        },
    }
    agg["headline"] = headline(shapes, levers, total, dominant, top3)
    return agg, failures


def headline(shapes, levers, total, dominant=0.4, top3=0.6):
    """Decide whether the run has a main root cause. Returns {"kind", "text"}.

    shapes: ranked by points_lost desc (dicts with info_location, model_did, lever, points_lost).
    levers: ranked by points_lost desc (dicts with lever, points_lost); label issues already excluded.
    kind is one of:
      "dominant"     top shape holds >= dominant of total points lost
      "concentrated" otherwise, top 3 shapes hold >= top3 of total
      "diffuse"      otherwise; text leads with the lever that lost the most points
      "none"         total is 0 (nothing to report)
    text must state the share as an integer percent, e.g. "50%".
    """
    if not total or not shapes:
        return {"kind": "none", "text": "No model points lost."}
    eps = 1e-9  # 0.4 * 10 in float must still count as 40%
    pct = lambda pts: f"{round(100 * pts / total)}%"
    name = lambda s: f"{s['info_location']}/{s['model_did']}/{s['lever']}"
    top, top3_pts = shapes[0], sum(s["points_lost"] for s in shapes[:3])
    if top["points_lost"] >= dominant * total - eps:
        return {"kind": "dominant", "text": f"Main root cause: {name(top)}, {pct(top['points_lost'])} of points lost."}
    if top3_pts >= top3 * total - eps:
        return {"kind": "concentrated", "text": f"No dominant cause. Top 3 shapes hold {pct(top3_pts)} of points lost: "
                                                + "; ".join(name(s) for s in shapes[:3]) + "."}
    lv = max(levers, key=lambda l: l["points_lost"])
    return {"kind": "diffuse", "text": f"Failures are spread out. Act by lever: {lv['lever']} holds "
                                       f"{pct(lv['points_lost'])} of points lost."}


# ---------- cheap wins ----------

def cheap_wins(canonical, failures, candidates):
    """Check each candidate rule/prompt change against every sample.

    A candidate's predicate(sample) says whether the change would trigger on that sample.
    It is a verified cheap win only if it triggers on >= 1 model failure and on 0 passing
    samples. The predicate gets the sample with id and gold hidden: a deployed rule sees
    neither, and a rule that lists failing ids would pass the passing-set check for free. O(c * n) time, c = candidates, n = samples.
    """
    lost = {f["id"]: f["points_lost"] for f in failures if not f["gold_suspect"]}
    out = []
    for c in candidates:
        if c["kind"] not in ("rule", "prompt"):
            raise ValueError(f"{c['name']}: kind must be rule or prompt")
        hits = [s for s in canonical if c["predicate"]({**s, "id": "<hidden>", "gold": "<hidden>"})]
        ff = sorted(s["id"] for s in hits if s["id"] in lost)
        fp = sorted(s["id"] for s in hits if s["passed"])
        out.append({"name": c["name"], "kind": c["kind"], "fix": c["fix"],
                    "fires_failed": ff, "fires_passing": fp,
                    "points": round(sum(lost[i] for i in ff), 6),
                    "verified": bool(ff) and not fp})
    return sorted(out, key=lambda w: (not w["verified"], -w["points"], w["name"]))


def load_candidates(path):
    spec = importlib.util.spec_from_file_location("candidates", path)
    assert spec and spec.loader, f"cannot load {path}"
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.CANDIDATES


# ---------- CLI ----------

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate")
    v.add_argument("canonical"); v.add_argument("lock"); v.add_argument("records", nargs="+")
    v.add_argument("--partial", action="store_true", help="skip the coverage check (one batch)")
    a = sub.add_parser("aggregate")
    a.add_argument("canonical"); a.add_argument("records", nargs="+")
    a.add_argument("--prev"); a.add_argument("--dominant", type=float, default=0.4)
    a.add_argument("--top3", type=float, default=0.6); a.add_argument("--out", required=True)
    c = sub.add_parser("cheap-wins")
    c.add_argument("canonical"); c.add_argument("failures"); c.add_argument("candidates")
    c.add_argument("--out", required=True)
    args = p.parse_args(argv)

    canonical = read_jsonl(args.canonical)
    if args.cmd == "validate":
        records = [r for f in args.records for r in read_jsonl(f)]
        errs = validate(canonical, json.loads(Path(args.lock).read_text()), records, args.partial)
        print("\n".join(errs) or f"OK: {len(records)} records valid")
        return 1 if errs else 0
    if args.cmd == "aggregate":
        records = [r for f in args.records for r in read_jsonl(f)]
        agg, failures = aggregate(canonical, records, read_jsonl(args.prev) if args.prev else None,
                                  args.dominant, args.top3)
        out = Path(args.out)
        (out / "aggregate.json").write_text(json.dumps(agg, indent=2, ensure_ascii=False))
        write_jsonl(out / "failures.jsonl", failures)
        print(f"{len(failures)} failures, {len(agg['shapes'])} shapes. {agg['headline']['text']}")
        return 0
    wins = cheap_wins(canonical, read_jsonl(args.failures), load_candidates(args.candidates))
    Path(args.out).write_text(json.dumps(wins, indent=2, ensure_ascii=False))
    print(f"{sum(w['verified'] for w in wins)}/{len(wins)} candidates verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())
