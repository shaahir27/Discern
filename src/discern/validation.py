"""Validation screen data: every number is read from a registered result, none is typed here."""
from __future__ import annotations

from html import escape
from pathlib import Path

import pandas as pd
import yaml

from .research import REPORTS, Reports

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


def _agree(row) -> dict:
    """One agreement row (E33 or E40 layout) as plain numbers."""
    return {"sens": float(row["sens"]), "spec": float(row["spec"]),
            "sens_lo": float(row["sens_lo"]), "sens_hi": float(row["sens_hi"]),
            "spec_lo": float(row["spec_lo"]), "spec_hi": float(row["spec_hi"]),
            "n_R": int(row["n_who_R"]), "n_S": int(row["n_who_S"])}


def _struggle(reports: Reports) -> dict:
    """Where the model struggles and the source correction: E38, E39 and E40, read as registered."""
    anat, syn, adj, live = (reports.observed(k) for k in ("error_anatomy", "synthetic_pipeline", "source_adjusted",
                                                         "source_adjusted_live"))
    within = reports.frame("error_anatomy", "within_source.csv")
    c11 = reports.frame("error_anatomy", "c11a_by_source.csv")
    c11 = c11[c11.group == "c-11a alone"]
    classes = reports.frame("error_anatomy", "class_by_source.csv")
    fp = reports.frame("error_anatomy", "s1_false_positives.csv")
    cells = reports.frame("source_adjusted", "within_source.csv")
    diffs = reports.frame("source_adjusted", "differences_vs_B0.csv")
    km = reports.frame("source_adjusted", "km_confirmation.csv")
    cal = reports.frame("source_adjusted", "calibration.csv")
    case = reports.frame("source_adjusted", "c11a_alone_case.csv")
    adj_who = reports.frame("source_adjusted", "who_agreement.csv")
    diag = reports.frame("synthetic_pipeline", "posthoc_diagnostic.csv")
    labels = {"B0": "Current model, pooled threshold", "B1": "Current model, balanced threshold (T1)",
              "M1T0": "Source-adjusted model (M1), pooled threshold",
              "M1T1": "Source-adjusted model (M1), balanced threshold (T1)"}
    grid = []
    for cell in ("B0", "B1", "M1T0", "M1T1"):
        un = cells[(cells.cell == cell) & (cells.source == "unselected")].iloc[0]
        en = cells[(cells.cell == cell) & (cells.source == "enriched")].iloc[0]
        k = km[km.cell == cell].iloc[0]
        d = diffs[(diffs.cell == cell) & (diffs.metric == "balanced_J")]
        grid.append({
            "cell": cell, "label": labels[cell], "J_un": float(un.J), "J_en": float(en.J),
            "bal": (float(un.J) + float(en.J)) / 2, "auc_un": float(un.auc), "auc_en": float(en.auc),
            "sens_un": float(un.flag_sens), "spec_un": float(un.flag_spec),
            "km_sens": float(k.flag_sens), "km_spec": float(k.flag_spec), "km_J": float(k.J),
            "km_false": int(k.n_false_alarms), "km_missed": int(k.n_missed_resistant),
            "delta": None if d.empty else {k2: float(d.iloc[0][k2]) for k2 in ("difference_vs_B0", "ci95_low", "ci95_high")},
            "supported": adj.get(f"{cell}_supported"),
        })
    synth_gap = {int(r.scale): r for r in diag[diag.scenario.str.startswith("S-1")].itertuples()}
    return {
        "anat": anat, "within": within.to_dict("records"), "c11": c11.to_dict("records"),
        "classes": classes[classes.SRC == "CRyPTIC"].to_dict("records"), "fp": fp.head(4).to_dict("records"),
        "grid": grid, "adj": adj, "live": live, "syn": syn, "cal": cal.to_dict("records"), "case": case.to_dict("records"),
        "adj_who": adj_who, "synth_gap": [{"scale": s, "n_resistant": float(r.n_resistant), "gap": float(r.gap_to_bayes)}
                                          for s, r in sorted(synth_gap.items())],
    }


def lof_rule_enabled(config_path: Path) -> bool:
    """Whether the live predictor applies the loss-of-function expert rule (read from the same config it reads)."""
    if not Path(config_path).is_file():
        return False
    config = yaml.safe_load(Path(config_path).read_text(encoding="utf-8")) or {}
    return bool(config.get("enhanced", {}).get("lof_expert_rule", False))


def _r2_rows(outputs: list[dict], options: list[dict], adj_who: pd.DataFrame, mark: float,
             lof_on: bool = False) -> list[dict]:
    """R2 at a glance: every Discern output against the WHO v2 call, held-out patients and external cohort."""
    c3 = options[2]["per"]

    def row(label: str, what: str, live: str, s1: dict, km: dict) -> dict:
        return {"label": label, "what": what, "live": live, "s1": s1, "km": km,
                "s1_met": bool(s1["sens"] >= mark and s1["spec"] >= mark),
                "km_met": bool(km["sens"] >= mark and km["spec"] >= mark)}

    def from_option(cohort: str, ref: dict) -> dict:
        c = c3[cohort]
        return {"sens": float(c["who_agree_sens"]), "spec": float(c["who_agree_spec"]),
                "sens_lo": float(c["who_agree_sens_lo"]), "sens_hi": float(c["who_agree_sens_hi"]),
                "spec_lo": float(c["who_agree_spec_lo"]), "spec_hi": float(c["who_agree_spec_hi"]),
                "n_R": ref["n_R"], "n_S": ref["n_S"]}

    a, b = outputs[0], outputs[1]
    a_s1, a_km = _agree(a["s1"]), _agree(a["km"])
    pick = lambda cell, grp: _agree(adj_who[(adj_who.cut == 0.75) & (adj_who.cell == cell) & (adj_who.group == grp)].iloc[0])
    return [
        row("Final call (catalogue only, rule off)", "R, S or U; a U counts as a disagreement.",
            "Live only if the rule is switched off" if lof_on else "Live, default", a_s1, a_km),
        row("Final call with the loss-of-function rule", "Adds the WHO's own frameshift/stop rule for Rv0678 and pepQ.",
            "Live, switched on in this build" if lof_on else "Live, opt-in (currently off)", from_option("S1 pooled", a_s1), from_option("External KM cohort", a_km)),
        row("Risk flag (current model)", "Two-class flag from the calibrated probability.", "Evaluation only",
            _agree(b["s1"]), _agree(b["km"])),
        row("Risk flag (source-adjusted model, research)", "Same flag after adjusting for the source (E40, cell M1T1).",
            "Optional switch, off by default (D013 not met)", pick("M1T1", "S1 pooled"), pick("M1T1", "External KM")),
    ]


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
    diag = reports.observed("deferral_diagnosis")
    diag_tables = {name: pd.read_csv(reports.paths[REPORTS["deferral_diagnosis"]].with_name(f"{name}.csv"))
                   for name in ("who_R_discern_U_by_class", "rv0678_truncating_rate_vs_ratio")}
    candidates = pd.read_csv(reports.paths[REPORTS["deferral_candidates"]].with_name("candidates.csv"))
    gates = reports.observed("deferral_candidates")
    lof_frame = pd.read_csv(reports.paths[REPORTS["lof_rule"]].with_name("candidates.csv"))
    lof_obs = reports.observed("lof_rule")

    def option(name: str, what: str, frame: pd.DataFrame, passed: bool, note: str | None) -> dict:
        per = {}
        for cohort in ("S1 pooled", "S1 CRyPTIC", "S1 NICD", "External KM cohort"):
            b = frame[(frame.cohort == cohort) & (frame.candidate == "current catalogue")].iloc[0]
            c = frame[(frame.cohort == cohort) & (frame.candidate == name)].iloc[0]
            per[cohort] = {**c.to_dict(), "base": b.to_dict(),
                           "added_R": int(c.n_R_calls - b.n_R_calls),
                           "added_R_resistant": int(c.R_calls_lab_resistant - b.R_calls_lab_resistant)}
        return {"name": name, "what": what, "per": per, "gates": passed, "note": note}

    options = [
        option("C1 WHO back-off",
               ("A deferred isolate takes the WHO v2 call (allele fraction 0.1). This copies the reference, so "
                "agreement with WHO becomes 100% by construction and says nothing about quality."),
               candidates, bool(gates["C1_all_gates_pass"]), None),
        option("C2 model resolves U",
               ("A deferred isolate becomes R if the model probability is at or above the high threshold, "
                "S if at or below the low one (thresholds fixed in advance, never tuned)."),
               candidates, bool(gates["C2_all_gates_pass"]), None),
        option("C3 loss-of-function rule",
               ("A deferred frameshift or stop in Rv0678 or pepQ becomes R (the rule the WHO catalogue also has), "
                "only where the catalogue has no variant-specific answer. A setting (enhanced.lof_expert_rule) turns it on or off."),
               lof_frame, bool(lof_obs["C3_lab_gates_G1_G3_pass"]),
               None if lof_obs["C3_all_gates_pass"] else "Passes the lab gates; fails the stricter R-definition check"),
    ]
    base_cryptic = lof_frame[(lof_frame.cohort == "S1 CRyPTIC") & (lof_frame.candidate == "current catalogue")].iloc[0]
    struggle = _struggle(reports)
    lof_on = lof_rule_enabled(reports.root.parent / "config.yaml")
    r2 = _r2_rows(outputs, options, struggle["adj_who"], mark, lof_on)
    return_extra = {"diag": diag, "diag_tables": diag_tables, "options": options, "lof": lof_obs,
                    "struggle": struggle, "r2": r2, "lof_on": lof_on,
                    "base_cryptic_R_share": base_cryptic.R_calls_lab_resistant / base_cryptic.n_R_calls,
                    "base_cryptic_R_calls": int(base_cryptic.n_R_calls),
                    "base_cryptic_R_resistant": int(base_cryptic.R_calls_lab_resistant)}
    return {
        "who": who, "outputs": outputs, "primary_cut": primary, "mark": mark, "by_source": by_source.to_dict("records"),
        "lab": lab, "cal": co, "cal_table": reliability.round(4).to_dict("records"),
        "svg_full": reliability_svg(reliability, 1.0, "Predicted against observed resistance rate, full range"),
        "svg_zoom": reliability_svg(reliability, 0.06, "Predicted against observed resistance rate, 0 to 0.06"),
        "pct": _pct,
        **return_extra,
    }
