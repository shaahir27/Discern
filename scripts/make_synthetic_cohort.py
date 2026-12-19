"""Write a SYNTHETIC variant table with an answer key, for testing the software (no real patient data).

What this is for: checking that uploads, scoring, warnings and timing behave as designed, on hundreds of samples
instead of five. Each sample belongs to one scenario with a known intended outcome, written down BEFORE the app is
run on it. The answer key is built by construction from documented behaviour (the catalogue file, the grammar, the
allele-fraction floor, the loss-of-function rule), not copied from the app's output.

What this is NOT for: accuracy. Nothing here says anything about how well Discern predicts resistance, because the
"truth" is the scenario we chose. Never quote sensitivity or specificity from this file.

Usage: PYTHONPATH=src py -3.14 scripts/make_synthetic_cohort.py [n_samples] [seed] [out_dir]
Writes: <out_dir>/synthetic_cohort.csv      (sample_id, gene, mutation, frs)
        <out_dir>/synthetic_cohort_key.csv  (sample_id, scenario, expected calls, required warnings, note)
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from discern.decision import Predictor
from discern.mechanism import translate
from discern.vcf import genes

AMINO = "ACDEFGHIKLMNPQRSTVWY"
PUMP_DECOYS = [("mmpL5", "T794I"), ("mmpL5", "I948V"), ("mmpL5", "D767N")]   # pump-gene missense: never change a call
DEFAULT_N, DEFAULT_SEED = 300, 20261219

# scenario -> (weight, one-line note). Expected outcomes are set in the builders below.
SCENARIOS = {
    "silent_or_pump_only": (40, "Only a silent change or a pump-gene missense variant: nothing in the three core genes."),
    "catalogue_resistant": (60, "A variant the catalogue lists as resistant, sometimes with a pump-gene missense decoy."),
    "resistant_plus_unresolved": (30, "A listed resistant variant together with an unresolved one: any resistant variant wins."),
    "unresolved_only": (40, "Only variants the catalogue lists as unresolved and that are not truncations (for example c-11a)."),
    "unresolved_truncating": (15, "A frameshift or stop the catalogue lists as unresolved: the rule makes it resistant when on."),
    "novel_missense": (30, "A well-formed missense change the archive has never seen: unresolved, flagged as novel."),
    "unlisted_frameshift": (25, "A real, checkable frameshift or stop that the archive does not list."),
    "unverifiable_stop": (15, "A stop whose residue letter does not match the gene: must never become resistant."),
    "inframe_insertion": (10, "A 3-base insertion keeps the reading frame, so the rule must not apply."),
    "minor_allele_resistant": (20, "A listed resistant variant seen in only 30% of reads."),
    "below_floor": (15, "A listed resistant variant at 5% of reads, under the 10% floor: ignored."),
    "null_call": (15, "A position that could not be called (ends in Z): ignored, but flagged."),
}


def truncating_by_name(gene: str, name: str) -> bool:
    """Loss-of-function rule scope, read from the name alone: a stop, or an indel whose length is not a multiple of 3.

    Only Rv0678 and pepQ are in scope, and an indel must sit inside the gene (positive position).
    """
    if gene not in ("Rv0678", "pepQ"):
        return False
    if re.fullmatch(r"[A-Z]\d+!", name):
        return True
    indel = re.fullmatch(r"(\d+)_(?:ins|del)_([acgt]+)", name)
    return bool(indel) and len(indel.group(2)) % 3 != 0


class Context:
    """Real reference sequences and the archive, used to build names that are valid on purpose."""

    def __init__(self) -> None:
        self.predictor = Predictor()
        g = {x.name: x for x in genes()}
        self.cds = {name: g[name].cds for name in ("Rv0678", "atpE", "pepQ")}
        self.residues = {name: translate(cds, start_to_m=True).rstrip("*") for name, cds in self.cds.items()}
        cat = pd.read_csv("models/lr_model/catalogue_bdq.csv", usecols=["MUTATION", "PREDICTION"])
        core = cat[cat.MUTATION.str.match(r"^(Rv0678|atpE|pepQ)@") & ~cat.MUTATION.str.endswith("=")]
        self.names = set(cat.MUTATION)
        carriers = self.predictor.ev.df["n_carriers"]          # most common first, so real-world weighting is possible
        core = core.assign(n=core.MUTATION.map(carriers).fillna(0)).sort_values(["n", "MUTATION"], ascending=[False, True])
        self.resistant = [m.split("@") for m in core[core.PREDICTION == "R"].MUTATION]
        listed_u = [m.split("@") for m in core[core.PREDICTION == "U"].MUTATION]
        # Listed-unresolved names split by plain name pattern (not by the app's own helper), so the key stays independent.
        self.unresolved = [x for x in listed_u if not truncating_by_name(x[0], x[1])]
        self.unresolved_truncating = [x for x in listed_u if truncating_by_name(x[0], x[1])]
        self.rule_on = bool(self.predictor.lof_rule)

    def is_new(self, gene: str, name: str) -> bool:
        """Not in the archive or the catalogue, and not an equivalent spelling of a listed indel."""
        if f"{gene}@{name}" in self.names or self.predictor.ev.has(f"{gene}@{name}"):
            return False
        canonical, ambiguous = self.predictor.canonical_mutation(gene, name)
        return canonical == name and not ambiguous


def pick(rng, items):
    return items[int(rng.integers(0, len(items)))]


def residue(ctx: Context, rng, gene: str, lo: int = 5, hi_margin: int = 5) -> tuple[int, str]:
    seq = ctx.residues[gene]
    pos = int(rng.integers(lo, len(seq) - hi_margin))
    return pos, seq[pos - 1]


def ranked(rng, items, p: float) -> tuple[str, str]:
    """Pick from a list ordered by archive carriers, favouring the common entries (geometric weighting)."""
    return tuple(items[min(int(rng.geometric(p)) - 1, len(items) - 1)])


def resistant_variant(ctx: Context, rng) -> tuple[str, str]:
    return ranked(rng, ctx.resistant, 0.12)


def decoys(rng, p: float) -> list[tuple[str, str, float]]:
    return [(*pick(rng, PUMP_DECOYS), 1.0)] if rng.random() < p else []


def build_sample(ctx: Context, rng, scenario: str) -> tuple[list[tuple[str, str, float]], dict]:
    """Variants of one sample and its expectation: (call with rule on, call with rule off, warnings, warnings off)."""
    on = off = None
    warn_on: list[str] = []
    warn_off: list[str] = []
    if scenario == "silent_or_pump_only":
        if rng.random() < 0.5:
            pos, aa = residue(ctx, rng, "Rv0678")
            variants = [("Rv0678", f"{aa}{pos}{aa}", 1.0)]
        else:
            variants = [(*pick(rng, PUMP_DECOYS), 1.0)]
        on = off = "S"
    elif scenario == "catalogue_resistant":
        gene, name = resistant_variant(ctx, rng)
        variants = [(gene, name, 1.0), *decoys(rng, 0.3)]
        on = off = "R"
    elif scenario == "resistant_plus_unresolved":
        gene, name = resistant_variant(ctx, rng)
        ugene, uname = ranked(rng, ctx.unresolved, 0.08)
        variants = [(gene, name, 1.0), (ugene, uname, float(rng.choice([1.0, 0.8, 0.5])))]
        on = off = "R"
    elif scenario == "unresolved_only":
        ugene, uname = ranked(rng, ctx.unresolved, 0.08)
        variants = [(ugene, uname, 1.0), *decoys(rng, 0.3)]
        on = off = "U"
    elif scenario == "unresolved_truncating":
        gene, name = ranked(rng, ctx.unresolved_truncating, 0.15)
        variants = [(gene, name, 1.0), *decoys(rng, 0.3)]
        on, off = "R", "U"
        warn_on = ["LOF_EXPERT_RULE"]
    elif scenario == "novel_missense":
        for _ in range(200):
            gene = str(rng.choice(["Rv0678", "pepQ", "atpE"], p=[0.7, 0.2, 0.1]))
            pos, ref = residue(ctx, rng, gene)
            alt = pick(rng, [a for a in AMINO if a != ref])
            if ctx.is_new(gene, f"{ref}{pos}{alt}"):
                break
        variants = [(gene, f"{ref}{pos}{alt}", 1.0)]
        on = off = "U"
        warn_on = warn_off = ["NOVEL_VARIANT"]
    elif scenario == "unlisted_frameshift":
        for _ in range(500):
            gene = str(rng.choice(["Rv0678", "pepQ"], p=[0.75, 0.25]))
            cds = ctx.cds[gene]
            pos = int(rng.integers(30, len(cds) - 30))
            kind = rng.random()
            if kind < 0.4:
                name = f"{pos}_ins_{pick(rng, list('acgt'))}"
            elif kind < 0.7:
                name = f"{pos}_del_{cds[pos - 1].lower()}"
            else:
                rpos, ref = residue(ctx, rng, gene)
                name = f"{ref}{rpos}!"
            if ctx.is_new(gene, name):
                break
        variants = [(gene, name, 1.0)]
        on, off = "R", "U"
        warn_on, warn_off = ["NOVEL_VARIANT", "LOF_EXPERT_RULE"], ["NOVEL_VARIANT"]
    elif scenario == "unverifiable_stop":
        gene = str(rng.choice(["Rv0678", "pepQ"]))
        pos, ref = residue(ctx, rng, gene)
        wrong = pick(rng, [a for a in AMINO if a != ref])
        variants = [(gene, f"{wrong}{pos}!", 1.0)]
        on = off = "U"
        warn_on = warn_off = ["NOVEL_VARIANT"]
    elif scenario == "inframe_insertion":
        for _ in range(500):
            gene = str(rng.choice(["Rv0678", "pepQ"], p=[0.75, 0.25]))
            pos = int(rng.integers(30, len(ctx.cds[gene]) - 30))
            name = f"{pos}_ins_{''.join(rng.choice(list('acgt'), size=3))}"
            if ctx.is_new(gene, name):
                break
        variants = [(gene, name, 1.0)]
        on = off = "U"
        warn_on = warn_off = ["NOVEL_VARIANT"]
    elif scenario == "minor_allele_resistant":
        gene, name = resistant_variant(ctx, rng)
        variants = [(gene, name, 0.3)]
        on = off = "R"
        warn_on = warn_off = ["MINOR_ALLELE_ONLY"]
    elif scenario == "below_floor":
        gene, name = resistant_variant(ctx, rng)
        variants = [(gene, name, 0.05)]
        on = off = "S"
    elif scenario == "null_call":
        pos, ref = residue(ctx, rng, "Rv0678")
        variants = [("Rv0678", f"{ref}{pos}Z", 1.0)]
        on = off = "S"
        warn_on = warn_off = ["NULL_CALL"]
    else:  # pragma: no cover
        raise ValueError(scenario)
    return variants, {"expected_call_rule_on": on, "expected_call_rule_off": off,
                      "must_warn_rule_on": "|".join(warn_on), "must_warn_rule_off": "|".join(warn_off)}


def counts(n: int) -> dict[str, int]:
    """Scenario sizes proportional to the weights, summing to exactly n (largest remainder)."""
    total = sum(w for w, _ in SCENARIOS.values())
    raw = {k: n * w / total for k, (w, _) in SCENARIOS.items()}
    sizes = {k: int(v) for k, v in raw.items()}
    for k in sorted(raw, key=lambda k: raw[k] - sizes[k], reverse=True)[: n - sum(sizes.values())]:
        sizes[k] += 1
    return sizes


def build(n: int = DEFAULT_N, seed: int = DEFAULT_SEED, ctx: Context | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    ctx = ctx or Context()
    rng = np.random.default_rng(seed)
    rows, keys = [], []
    order = [name for name, size in counts(n).items() for _ in range(size)]
    rng.shuffle(order)
    for i, scenario in enumerate(order, 1):
        sample_id = f"SYN-{i:04d}"
        variants, expect = build_sample(ctx, rng, scenario)
        rows += [{"sample_id": sample_id, "gene": g, "mutation": m, "frs": f} for g, m, f in variants]
        keys.append({"sample_id": sample_id, "scenario": scenario, **expect, "note": SCENARIOS[scenario][1]})
    return pd.DataFrame(rows), pd.DataFrame(keys)


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_N
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_SEED
    out = Path(sys.argv[3]) if len(sys.argv) > 3 else Path("demo")
    cohort, key = build(n, seed)
    out.mkdir(parents=True, exist_ok=True)
    cohort.to_csv(out / "synthetic_cohort.csv", index=False)
    key.to_csv(out / "synthetic_cohort_key.csv", index=False)
    print(f"{len(key)} samples, {len(cohort)} rows -> {out}/synthetic_cohort.csv and _key.csv")
    print(key.scenario.value_counts().to_string())
