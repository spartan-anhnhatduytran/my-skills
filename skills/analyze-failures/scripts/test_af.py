"""Tests for af.py. Run: python3 -m pytest skills/analyze-failures/scripts -q"""
import json
import subprocess
import sys
from pathlib import Path

import af

HERE = Path(__file__).parent


def sample(id, passed, score, output="", context=None):
    return {"id": id, "run": "r2", "passed": passed, "score": score, "max_score": 1.0,
            "gold": "g", "output": output, "context": context or []}


CANONICAL = [
    sample("s1", False, 0.0, "I will call search(date='2026-01-02')",
           [{"source": "request", "content": "fly on 2026-01-03"}]),
    sample("s2", False, 0.0, "Booking for date 2026-01-02 now"),
    sample("s3", False, 0.5, "set currency=USD"),
    sample("s4", False, 0.0, "The hotel id is H999"),
    sample("s5", True, 1.0, "fine"),
    sample("s6", True, 1.0, "also fine"),
    sample("s7", False, 0.0, "answer is B"),
]
PREV = [{"id": "s1", "passed": False}, {"id": "s3", "passed": True},
        {"id": "s5", "passed": False}, {"id": "s9", "passed": False}]
LOCK = {"info_location": ["request", "tool_result", "nowhere"],
        "model_did": ["ignored_info", "wrong_arg", "hallucinated", "other"]}


def rec(id, quote, info, did, lever, cf=1.0, src="rescored", suspect=False, note=""):
    return {"id": id, "root_error_quote": quote, "info_location": info, "model_did": did,
            "counterfactual": "change x", "cf_score": cf, "cf_score_source": src, "lever": lever,
            "gold_suspect": suspect, "gold_note": note, "fix_hint": "do y"}


RECORDS = [
    rec("s1", "search(date='2026-01-02')", "request", "ignored_info", "prompt"),
    rec("s2", "date 2026-01-02", "request", "ignored_info", "prompt", src="estimate"),
    rec("s3", "currency=USD", "tool_result", "wrong_arg", "engine_rule", cf=0.5),
    rec("s4", "H999", "nowhere", "hallucinated", "training_data"),
    rec("s7", "answer is B", "nowhere", "other", "label", suspect=True, note="gold says A, request says B"),
]


# ---------- validate ----------

def test_validate_clean():
    assert af.validate(CANONICAL, LOCK, RECORDS) == []


def test_validate_catches_each_problem():
    bad = [dict(RECORDS[0], root_error_quote="paraphrased words"),        # quote not verbatim
           dict(RECORDS[1], model_did="made_up"),                         # enum
           dict(RECORDS[2], lever="vibes"),                               # lever enum
           dict(RECORDS[3], cf_score=1.5),                                # out of range
           dict(RECORDS[4], gold_note=""),                                # suspect without note
           dict(RECORDS[0], id="s5"),                                     # passing sample
           dict(RECORDS[0])]                                              # duplicate id
    errs = "\n".join(af.validate(CANONICAL, LOCK, bad))
    for needle in ["s1: root_error_quote not found verbatim", "s2: model_did", "s3: lever",
                   "s4: cf_score", "s7: gold_note", "s5: not a failed sample", "s1: duplicate"]:
        assert needle in errs, needle


def test_validate_missing_field_and_coverage():
    r = dict(RECORDS[0]); del r["counterfactual"]
    errs = af.validate(CANONICAL, LOCK, [r])
    assert any("s1: missing field counterfactual" in e for e in errs)
    assert any("no record for failed sample s4" in e for e in errs)
    assert not any("no record for" in e for e in af.validate(CANONICAL, LOCK, [r], partial=True))


# ---------- aggregate ----------

def test_aggregate_shapes_ranked_by_points_lost_and_label_excluded():
    agg, failures = af.aggregate(CANONICAL, RECORDS, prev=PREV)
    assert agg["points_lost_model"] == 3.5
    assert agg["label_issue_ids"] == ["s7"]
    top = agg["shapes"][0]
    assert (top["info_location"], top["model_did"], top["lever"]) == ("request", "ignored_info", "prompt")
    assert top["n"] == 2 and top["points_lost"] == 2.0 and top["ids"] == ["s1", "s2"]
    assert round(top["share"], 3) == round(2.0 / 3.5, 3)
    assert all(s["lever"] != "label" for s in agg["shapes"])
    assert {f["id"]: f["points_lost"] for f in failures}["s3"] == 0.5


def test_aggregate_levers_recoverable_split_by_source():
    agg, _ = af.aggregate(CANONICAL, RECORDS)
    prompt = next(l for l in agg["levers"] if l["lever"] == "prompt")
    assert prompt["recoverable_rescored"] == 1.0 and prompt["recoverable_estimate"] == 1.0
    rule = next(l for l in agg["levers"] if l["lever"] == "engine_rule")
    assert rule["recoverable_rescored"] == 0.0  # cf_score 0.5 == score 0.5


def test_aggregate_prev_run_marks_shared_new_fixed():
    agg, failures = af.aggregate(CANONICAL, RECORDS, prev=PREV)
    by = {f["id"]: f["shared_with_prev"] for f in failures}
    assert by["s1"] is True and by["s2"] is False
    assert agg["prev"]["shared_ids"] == ["s1"]
    assert agg["prev"]["fixed_ids"] == ["s5"]
    assert agg["shapes"][0]["shared_ids"] == ["s1"] and agg["shapes"][0]["new_ids"] == ["s2"]
    _, no_prev = af.aggregate(CANONICAL, RECORDS)
    assert no_prev[0]["shared_with_prev"] is None


def test_aggregate_heatmap_cells_are_points():
    agg, _ = af.aggregate(CANONICAL, RECORDS)
    hm = agg["heatmap"]
    cell = hm["cells"][hm["rows"].index("request")][hm["cols"].index("ignored_info")]
    assert cell == 2.0


# ---------- headline ----------

def shape(points, lever="prompt", name="x"):
    return {"info_location": name, "model_did": "d", "lever": lever, "points_lost": points}


LEVERS = [{"lever": "prompt", "points_lost": 4.0}, {"lever": "engine_rule", "points_lost": 6.0}]


def test_headline_dominant():
    h = af.headline([shape(5), shape(3), shape(2)], LEVERS, 10.0)
    assert h["kind"] == "dominant" and "50%" in h["text"]


def test_headline_concentrated():
    h = af.headline([shape(3), shape(2), shape(2), shape(1), shape(1), shape(1)], LEVERS, 10.0)
    assert h["kind"] == "concentrated" and "70%" in h["text"]


def test_headline_diffuse_leads_with_top_lever():
    h = af.headline([shape(1)] * 10, LEVERS, 10.0)
    assert h["kind"] == "diffuse" and "engine_rule" in h["text"]


def test_headline_thresholds_configurable_and_empty():
    assert af.headline([shape(5), shape(5)], LEVERS, 10.0, dominant=0.6)["kind"] == "concentrated"
    assert af.headline([], [], 0.0)["kind"] == "none"


# ---------- cheap wins ----------

def test_cheap_wins_rejects_candidates_that_touch_passing():
    _, failures = af.aggregate(CANONICAL, RECORDS)
    cands = [
        {"name": "copy date", "kind": "prompt", "fix": "f", "predicate": lambda s: "2026-01-02" in s["output"]},
        {"name": "too broad", "kind": "rule", "fix": "f", "predicate": lambda s: "fine" in s["output"] or "H999" in s["output"]},
        {"name": "never", "kind": "rule", "fix": "f", "predicate": lambda s: False},
        {"name": "overfit on ids", "kind": "rule", "fix": "f", "predicate": lambda s: s["id"] in {"s1", "s2"}},
    ]
    wins = {w["name"]: w for w in af.cheap_wins(CANONICAL, failures, cands)}
    assert wins["overfit on ids"]["fires_failed"] == []  # predicates never see the real id
    peek = af.cheap_wins(CANONICAL, failures, [
        {"name": "peek", "kind": "rule", "fix": "f", "predicate": lambda s: s["gold"] == "g"}])
    assert peek[0]["fires_failed"] == []  # nor the gold
    assert wins["copy date"]["verified"] and wins["copy date"]["points"] == 2.0
    assert wins["copy date"]["fires_failed"] == ["s1", "s2"]
    assert not wins["too broad"]["verified"] and wins["too broad"]["fires_passing"] == ["s5", "s6"]
    assert not wins["never"]["verified"]


# ---------- CLI wiring ----------

def test_cli_end_to_end(tmp_path):
    def dump(name, rows):
        p = tmp_path / name
        p.write_text("\n".join(json.dumps(r) for r in rows))
        return str(p)
    can, prev, recs = dump("c.jsonl", CANONICAL), dump("p.jsonl", PREV), dump("r.jsonl", RECORDS)
    (tmp_path / "lock.json").write_text(json.dumps(LOCK))
    (tmp_path / "cands.py").write_text(
        "CANDIDATES=[{'name':'copy date','kind':'prompt','fix':'f',"
        "'predicate':lambda s:'2026-01-02' in s['output']}]")
    run = lambda *a: subprocess.run([sys.executable, str(HERE / "af.py"), *a],
                                    capture_output=True, text=True, cwd=tmp_path)
    assert run("validate", can, str(tmp_path / "lock.json"), recs).returncode == 0
    assert run("aggregate", can, recs, "--prev", prev, "--out", str(tmp_path)).returncode == 0
    assert len((tmp_path / "failures.jsonl").read_text().splitlines()) == 5
    r = run("cheap-wins", can, str(tmp_path / "failures.jsonl"), str(tmp_path / "cands.py"),
            "--out", str(tmp_path / "cheap_wins.json"))
    assert r.returncode == 0, r.stderr
    assert json.loads((tmp_path / "cheap_wins.json").read_text())[0]["verified"]
