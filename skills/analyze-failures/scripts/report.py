#!/usr/bin/env python3
"""Render report.html from af.py outputs. Stdlib only; charts are inline SVG.

  report.py OUT_DIR [--fixes shape_fixes.json] [--spotcheck spotcheck.json] [--method method.txt]

Reads OUT_DIR/aggregate.json, failures.jsonl, cheap_wins.json (optional); writes OUT_DIR/report.html.
"""
import argparse
import json
import sys
from html import escape as e
from pathlib import Path

from af import read_jsonl

COLORS = ["var(--c1)", "var(--c2)"]
CSS = """
:root{--fg:#1d1d1f;--muted:#6e6e73;--line:#e5e5ea;--bg:#fff;--c1:#3b6fd8;--c2:#a9c1f0;--hot:#d8553b}
body{font:15px/1.55 -apple-system,system-ui,sans-serif;color:var(--fg);background:var(--bg);max-width:1080px;margin:40px auto;padding:0 24px}
h1{font-size:26px}h2{margin-top:40px;border-bottom:1px solid var(--line);padding-bottom:6px}
.headline{font-size:19px;padding:16px 20px;border-left:4px solid var(--c1);background:#f5f7fc}
table{border-collapse:collapse;width:100%;font-size:13.5px;margin:12px 0}
th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
th{color:var(--muted);font-weight:600}td.n{text-align:right;font-variant-numeric:tabular-nums}
code,.q{font:12.5px ui-monospace,Menlo,monospace;background:#f4f4f6;padding:1px 4px;border-radius:3px}
nav a{margin-right:14px}.muted{color:var(--muted)}svg text{font:12px -apple-system,system-ui,sans-serif;fill:var(--fg)}
"""


def fmt(x):
    return f"{x:g}"


def hbar(rows, legend=(), note=lambda i: ""):
    """Horizontal (stacked) bars. rows = [(label, [v1, v2..])]."""
    if not rows:
        return '<p class="muted">No data.</p>'
    lw, bw, h = 300, 520, 24
    top = max(sum(v) for _, v in rows) or 1
    out = [f'<svg width="{lw + bw + 140}" height="{h * len(rows) + 30}" role="img">']
    for i, (label, vals) in enumerate(rows):
        y, x = i * h, lw
        out.append(f'<text x="{lw - 8}" y="{y + 16}" text-anchor="end">{e(label)}</text>')
        for j, v in enumerate(vals):
            w = bw * v / top
            out.append(f'<rect x="{x:.1f}" y="{y + 4}" width="{w:.1f}" height="{h - 8}" fill="{COLORS[j]}"/>')
            x += w
        out.append(f'<text x="{x + 6:.1f}" y="{y + 16}">{fmt(sum(vals))}{e(note(i))}</text>')
    ly = h * len(rows) + 20
    for j, name in enumerate(legend):
        out.append(f'<rect x="{lw + j * 140}" y="{ly - 10}" width="12" height="12" fill="{COLORS[j]}"/>'
                   f'<text x="{lw + j * 140 + 18}" y="{ly}">{e(name)}</text>')
    return "".join(out) + "</svg>"


def heatmap(hm):
    rows, cols, cells = hm["rows"], hm["cols"], hm["cells"]
    if not rows:
        return '<p class="muted">No data.</p>'
    lw, cw, ch, top = 160, 110, 34, 90
    mx = max(max(r) for r in cells) or 1
    out = [f'<svg width="{lw + cw * len(cols) + 10}" height="{top + ch * len(rows) + 10}" role="img">']
    for j, c in enumerate(cols):
        x = lw + j * cw + cw / 2
        out.append(f'<text x="{x}" y="{top - 8}" text-anchor="start" transform="rotate(-35 {x} {top - 8})">{e(c)}</text>')
    for i, r in enumerate(rows):
        y = top + i * ch
        out.append(f'<text x="{lw - 8}" y="{y + 21}" text-anchor="end">{e(r)}</text>')
        for j, v in enumerate(cells[i]):
            out.append(f'<rect x="{lw + j * cw}" y="{y}" width="{cw - 2}" height="{ch - 2}" fill="var(--hot)" '
                       f'fill-opacity="{0.06 + 0.9 * v / mx:.2f}"/>'
                       f'<text x="{lw + j * cw + cw / 2}" y="{y + 21}" text-anchor="middle">{fmt(v) if v else ""}</text>')
    return "".join(out) + "</svg>"


def table(head, rows, num=()):
    th = "".join(f"<th>{e(h)}</th>" for h in head)
    body = "".join("<tr>" + "".join(f'<td class="n">{c}</td>' if i in num else f"<td>{c}</td>"
                                    for i, c in enumerate(r)) + "</tr>" for r in rows)
    return f"<table><tr>{th}</tr>{body}</table>"


def ids(xs):
    return ", ".join(f"<code>{e(x)}</code>" for x in xs) or '<span class="muted">none</span>'


def render(agg, failures, wins, fixes, spotcheck, method):
    shapes, levers, prev = agg["shapes"], agg["levers"], agg["prev"]
    total = agg["points_lost_model"]
    by_id = {f["id"]: f for f in failures}
    cum, acc = [], 0.0
    for s in shapes:
        acc += s["points_lost"]
        cum.append(f"  ({round(100 * acc / total) if total else 0}% cumulative)")

    sec = []
    sec.append(("headline", "Headline", f'<p class="headline">{e(agg["headline"]["text"])}</p>'
                f'<p class="muted">Run <code>{e(str(agg["run"]))}</code>. {agg["n_samples"]} samples, '
                f'{agg["n_failed"]} failed, {agg["n_passing"]} passing. Model points lost: {fmt(total)}. '
                f'Label issues: {len(agg["label_issue_ids"])} samples, {fmt(agg["points_lost_label"])} points, not counted.</p>'
                + hbar([(s["key"], [s["points_lost"]]) for s in shapes], note=lambda i: cum[i])))
    sec.append(("shapes", "Shapes ranked by points lost", table(
        ["#", "info_location / model_did / lever", "n", "points", "share", "shared / new", "fix", "ids"],
        [[i + 1, e(s["key"]), s["n"], fmt(s["points_lost"]), f"{round(100 * s['share'])}%",
          f"{len(s['shared_ids'])} / {len(s['new_ids'])}" if prev else "n/a",
          e(fixes.get(s["key"], "")), ids(s["ids"])] for i, s in enumerate(shapes)], num=(0, 2, 3, 4))))
    sec.append(("levers", "Points recoverable per lever",
                hbar([(l["lever"], [l["recoverable_rescored"], l["recoverable_estimate"]]) for l in levers],
                     legend=("rescored", "estimate"))
                + table(["lever", "n", "points lost", "recoverable (rescored)", "recoverable (estimate)"],
                        [[e(l["lever"]), l["n"], fmt(l["points_lost"]), fmt(l["recoverable_rescored"]),
                          fmt(l["recoverable_estimate"])] for l in levers], num=(1, 2, 3, 4))))
    sec.append(("heatmap", "Where the info was × what the model did (points lost)", heatmap(agg["heatmap"])))
    if prev:
        sec.append(("prev", "Shared with previous run vs new",
                    hbar([(s["key"], [len(s["shared_ids"]), len(s["new_ids"])]) for s in shapes],
                         legend=("shared", "new"))
                    + f'<p>Fixed since previous run: {ids(prev["fixed_ids"])}</p>'))
    sec.append(("cheap", "Cheap wins", table(
        ["verified", "name", "kind", "fix", "points", "fires on failed", "fires on passing"],
        [["yes" if w["verified"] else "no", e(w["name"]), w["kind"], e(w["fix"]), fmt(w["points"]),
          ids(w["fires_failed"]), ids(w["fires_passing"])] for w in wins], num=(4,))
        if wins else '<p class="muted">No candidates checked.</p>'))
    labels = [by_id[i] for i in agg["label_issue_ids"]]
    sec.append(("labels", "Label issues", table(["id", "points", "why the gold looks wrong"],
                [[f"<code>{e(f['id'])}</code>", fmt(f["points_lost"]), e(f["gold_note"])] for f in labels], num=(1,))
                if labels else '<p class="muted">None flagged.</p>'))
    sec.append(("spot", "Spot-check", table(["id", "field", "subagent", "mine", "verdict"],
                [[f"<code>{e(str(r.get('id')))}</code>", e(str(r.get("field", ""))), e(str(r.get("agent", ""))),
                  e(str(r.get("mine", ""))), e(str(r.get("verdict", "")))] for r in spotcheck])
                if spotcheck else '<p class="muted">Not recorded.</p>'))
    sec.append(("method", "Method", "".join(f"<p>{e(p)}</p>" for p in method.split("\n\n") if p.strip())))
    sec.append(("appendix", "Appendix: every failed sample", table(
        ["id", "points", "shape", "root error quote", "counterfactual", "cf score", "prev"],
        [[f"<code>{e(f['id'])}</code>", fmt(f["points_lost"]), e(shape_of(f)),
          f'<span class="q">{e(f["root_error_quote"])}</span>', e(f["counterfactual"]),
          f"{fmt(f['cf_score'])} ({f['cf_score_source']})",
          {True: "shared", False: "new", None: ""}[f["shared_with_prev"]]]
         for f in sorted(failures, key=lambda f: (-f["points_lost"], f["id"]))], num=(1,))))

    nav = "".join(f'<a href="#{k}">{e(t.split(" ")[0])}</a>' for k, t, _ in sec)
    body = "".join(f'<h2 id="{k}">{e(t)}</h2>{html}' for k, t, html in sec)
    return (f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>Failure report {e(str(agg["run"]))}</title>'
            f"<style>{CSS}</style></head><body><h1>Failure report: {e(str(agg['run']))}</h1><nav>{nav}</nav>{body}</body></html>")


def shape_of(f):
    tag = " (label issue)" if f["gold_suspect"] else ""
    return f"{f['info_location']}/{f['model_did']}/{f['lever']}{tag}"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("out"); p.add_argument("--fixes"); p.add_argument("--spotcheck"); p.add_argument("--method")
    a = p.parse_args(argv)
    out = Path(a.out)
    load = lambda path, default: json.loads(Path(path).read_text()) if path and Path(path).exists() else default
    html = render(load(out / "aggregate.json", None), read_jsonl(out / "failures.jsonl"),
                  load(out / "cheap_wins.json", []), load(a.fixes, {}), load(a.spotcheck, []),
                  Path(a.method).read_text() if a.method else "")
    (out / "report.html").write_text(html)
    print(out / "report.html")
    return 0


if __name__ == "__main__":
    sys.exit(main())
