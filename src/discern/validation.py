"""Validation screen data: every number is read from a registered result, none is typed here."""
from __future__ import annotations

from html import escape

import pandas as pd

from .research import Reports

WHO_KEY = "who_agreement/e33_who_agreement"
CAL_KEY = "calibration/e34_calibration"

SERIES = (  # (group, colour, marker)
    ("Pooled", "#1d4ed8", "circle"),
    ("CRyPTIC", "#0f766e", "square"),
    ("NICD", "#b91c1c", "triangle"),
)


def _marker(kind: str, x: float, y: float, colour: str) -> str:
    if kind == "square":
        return f'<rect x="{x - 3.5:.1f}" y="{y - 3.5:.1f}" width="7" height="7" fill="{colour}"/>'
    if kind == "triangle":
        return f'<path d="M{x:.1f} {y - 4.5:.1f} L{x + 4:.1f} {y + 3.2:.1f} L{x - 4:.1f} {y + 3.2:.1f} Z" fill="{colour}"/>'
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.6" fill="{colour}"/>'


def reliability_svg(table: pd.DataFrame, limit: float = 1.0, title: str = "") -> str:
    """Predicted against observed resistance rate as inline SVG (no scripts, no external files)."""
    w = h = 360
    left, right, top, bottom = 52, 14, 30, 46
    pw, ph = w - left - right, h - top - bottom

    def px(v: float) -> float:
        return left + min(max(v / limit, 0), 1) * pw

    def py(v: float) -> float:
        return top + ph - min(max(v / limit, 0), 1) * ph

    parts = [(f'<svg viewBox="0 0 {w} {h}" role="img" aria-labelledby="cal-{int(limit * 100)}-t" '
              'xmlns="http://www.w3.org/2000/svg" class="reliability-chart">'),
             f'<title id="cal-{int(limit * 100)}-t">{escape(title)}</title>',
             f'<rect x="{left}" y="{top}" width="{pw}" height="{ph}" fill="#fff" stroke="#cbd5e1"/>']
    for i in range(6):
        v = limit * i / 5
        label = f"{v:.2f}" if limit <= 0.1 else f"{v:.1f}"
        parts.append(f'<line x1="{left}" x2="{left + pw}" y1="{py(v):.1f}" y2="{py(v):.1f}" stroke="#e2e8f0"/>')
        parts.append(f'<text x="{left - 6}" y="{py(v) + 4:.1f}" text-anchor="end" font-size="11" fill="#475569">{label}</text>')
        parts.append(f'<text x="{px(v):.1f}" y="{top + ph + 16}" text-anchor="middle" font-size="11" fill="#475569">{label}</text>')
    parts.append(f'<line x1="{px(0):.1f}" y1="{py(0):.1f}" x2="{px(limit):.1f}" y2="{py(limit):.1f}" '
                 'stroke="#64748b" stroke-dasharray="5 4"/>')
    for group, colour, marker in SERIES:
        t = table[table.group == group].sort_values("mean_predicted")
        pts = [(px(r.mean_predicted), py(r.observed_rate)) for r in t.itertuples()]
        if len(pts) > 1:
            parts.append('<polyline fill="none" stroke="{}" stroke-width="1.5" points="{}"/>'.format(
                colour, " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)))
        for r, (x, y) in zip(t.itertuples(), pts, strict=True):
            if r.mean_predicted <= limit * 1.0001:
                parts.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{py(r.obs_ci_low):.1f}" y2="{py(r.obs_ci_high):.1f}" '
                             f'stroke="{colour}" stroke-width="1" opacity=".7"/>')
                parts.append(_marker(marker, x, y, colour))
    parts.append(f'<text x="{left + pw / 2}" y="{h - 8}" text-anchor="middle" font-size="12" fill="#0f172a">'
                 'Predicted probability of resistance</text>')
    parts.append(f'<text transform="translate(14 {top + ph / 2}) rotate(-90)" text-anchor="middle" font-size="12" '
                 'fill="#0f172a">Observed resistance rate</text>')
    parts.append("</svg>")
    return "".join(parts)


def _pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def build(reports: Reports) -> dict:
    """Assemble the validation view from registered reports."""
    who = reports.get(WHO_KEY)
    agreement = pd.read_csv(reports.paths[WHO_KEY].with_name("agreement.csv"))
    cal = reports.get(CAL_KEY)
    reliability = pd.read_csv(reports.paths[CAL_KEY].with_name("reliability.csv"))
    catalogue, model, km = (reports.observed(k) for k in ("catalogue", "model", "km"))
    primary = float(who["observed"]["who_cut_primary"])
    mark = float(who["observed"]["pass_mark"])

    def pick(cut: float, group: str, output: str) -> dict:
        row = agreement[(agreement.cut == cut) & (agreement.group == group) & (agreement.output == output)].iloc[0]
        return {**row.to_dict(), "met": bool(row.sens >= mark and row.spec >= mark),
                "sens_met": bool(row.sens >= mark), "spec_met": bool(row.spec >= mark)}

    outputs = []
    for name, label, what in (
        ("A final call", "Discern final call (catalogue)",
         "R, S or U. A U (send for lab test) counts as a disagreement, so deferring costs sensitivity."),
        ("B risk model", "Discern risk model (R/S flag)",
         "Two-class flag from the calibrated probability at the study threshold. Never changes the final call."),
    ):
        outputs.append({"label": label, "what": what,
                        "s1": pick(primary, "S1 pooled", name), "km": pick(primary, "External KM cohort", name),
                        "s1_alt": pick(0.1, "S1 pooled", name)})
    by_source = agreement[agreement.cut == primary][["output", "group", "n_who_R", "n_who_S", "sens", "spec",
                                                     "sens_firm_only", "spec_firm_only"]]
    lab = {
        "catalogue": {"firm": catalogue["firm"], "sens": catalogue["sens_firm"], "spec": catalogue["spec_firm"],
                      "sens_U_as_S": catalogue["sens_U_as_S"], "spec_U_as_S": catalogue["spec_U_as_S"]},
        "model": {"sens": model["binary_sens"], "spec": model["binary_spec"], "auc": model["auc"],
                  "auprc": model["auprc"]},
        "km": {"cat_sens": km["cat_sens_firm"], "cat_spec": km["cat_spec_firm"], "model_auc": km["model_auc"],
               "n": km["n_isolates"], "n_resistant": km["n_resistant"]},
    }
    co = cal["observed"]
    return {
        "who": who, "outputs": outputs, "primary_cut": primary, "mark": mark, "by_source": by_source.to_dict("records"),
        "lab": lab, "cal": co, "cal_table": reliability.round(4).to_dict("records"),
        "svg_full": reliability_svg(reliability, 1.0, "Predicted against observed resistance rate, full range"),
        "svg_zoom": reliability_svg(reliability, 0.06, "Predicted against observed resistance rate, 0 to 0.06"),
        "pct": _pct,
    }
