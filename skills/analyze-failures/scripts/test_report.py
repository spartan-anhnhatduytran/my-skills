"""Smoke tests for report.py."""
import af
import report
from test_af import CANONICAL, PREV, RECORDS


def build(prev=PREV, **kw):
    agg, failures = af.aggregate(CANONICAL, RECORDS, prev=prev)
    agg["headline"] = {"kind": "dominant", "text": "Main root cause: request/ignored_info/prompt"}
    return report.render(agg, failures, kw.get("cheap", []), fixes={"request/ignored_info/prompt": "Copy dates verbatim"},
                         spotcheck=kw.get("spot", []), method="Read 5 failed samples.")


def test_report_has_sections_and_charts():
    html = build()
    for needle in ["Main root cause", "Copy dates verbatim", "Cheap wins", "Label issues",
                   "Method", "Appendix", "gold says A, request says B", "Read 5 failed samples."]:
        assert needle in html, needle
    assert html.count("<svg") == 4  # pareto, levers, heatmap, shared/new


def test_report_without_prev_has_three_charts():
    assert build(prev=None).count("<svg") == 3


def test_report_escapes_model_text():
    bad = [dict(r) for r in RECORDS]
    bad[0]["root_error_quote"] = "<script>alert(1)</script>"
    agg, failures = af.aggregate(CANONICAL, bad)
    agg["headline"] = {"kind": "none", "text": "x"}
    html = report.render(agg, failures, [], fixes={}, spotcheck=[], method="")
    assert "<script>alert" not in html and "&lt;script&gt;" in html
