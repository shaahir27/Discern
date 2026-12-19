"""Tier A catalogue decision with the optional D011 veto and Tier B probability and ranking.
Offline; loads only local production artefacts. No request bodies are logged here.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import piezo
import yaml

from .catalogue import _aggregate, catalogue_digest
from .evidence import EvidenceStore
from .features import design, sample_tables
from .grammar import classify, is_truncating, mutation_position
from .indel_canon import RV0678_CDS, IndelIndex, apply_garc
from .mechanism import annotate_unlisted_truncation, apply_veto, live_veto_targets
from .model import score
from .panels import PANELS, audit_sample_panel
from .pillar1_context import Pillar1Context
from .prevalence import adjust, archived_predictive_values
from .source_adjust import score_reference
from .vcf import genes as vcf_genes

GENES = {"Rv0678", "atpE", "pepQ", "mmpL5", "mmpS5"}
CORE = {"Rv0678", "atpE", "pepQ"}
LABEL = {"R": "Resistant", "S": "Susceptible", "U": "Send for lab test"}
BANNER = ("Research use only - not a diagnostic test. Final call comes from the catalogue; "
          "the model only ranks unresolved samples and gives a probability.")


class CatalogueEvaluationError(RuntimeError):
    """The catalogue could not evaluate an eligible variant."""


class Predictor:
    def __init__(
        self, models_dir: Path = Path("models/lr_model"), results_dir: Path = Path("results"),
        *, config_path: Path = Path("config.yaml"),
    ):
        models_dir, results_dir = Path(models_dir), Path(results_dir)
        self.art = joblib.load(models_dir / "bdq_lr.joblib")
        self.rc = piezo.ResistanceCatalogue(str(models_dir / "catalogue_bdq.csv"))
        self.ev = EvidenceStore(models_dir / "evidence_store.csv")
        catalogue = pd.read_csv(models_dir / "catalogue_bdq.csv", usecols=["MUTATION", "PREDICTION"])
        gene_cds = {g.name: g.cds for g in vcf_genes()}
        self.indels_by_gene: dict[str, IndelIndex] = {}
        self.ambiguous_by_gene: dict[str, set[str]] = {}
        for gene_name, cds in gene_cds.items():
            counts = {
                mutation.split("@", 1)[1]: int(n)
                for mutation, n in self.ev.df["n_carriers"].items()
                if mutation.startswith(f"{gene_name}@")
            }
            named_grades: dict[str, set[str]] = {}
            prefix = f"{gene_name}@"
            for name, grade in catalogue.itertuples(index=False, name=None):
                if name.startswith(prefix):
                    suffix = name.split("@", 1)[1]
                    sequence = apply_garc(cds, suffix)
                    if sequence is not None:
                        named_grades.setdefault(sequence, set()).add(grade)
                        counts.setdefault(suffix, 0)
            self.indels_by_gene[gene_name] = IndelIndex(cds, counts, counts)
            self.ambiguous_by_gene[gene_name] = {seq for seq, grades in named_grades.items() if len(grades) > 1}
        self.indels = self.indels_by_gene["Rv0678"]
        self.ambiguous_indels = self.ambiguous_by_gene["Rv0678"]
        self.meta = json.loads((models_dir / "metadata.json").read_text(encoding="utf-8"))
        self.catver = json.loads((models_dir / "catalogue_version.json").read_text(encoding="utf-8"))
        self.pi_tr = float(self.art["pi_tr"])
        self.th = self.art["thresholds"]
        self.vocab = self.art["vocab"]
        e03 = json.loads((results_dir / "approaches/catalogue/e03_s1_catalogue_cv/results.json").read_text())["observed"]
        self.cat_metrics = e03
        self.cat_sens, self.cat_spec = float(e03["sens_firm"]), float(e03["spec_firm"])
        config_path = Path(config_path)
        config = {}
        if config_path.is_file():
            config = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
        # Descriptive Pillar 1 context on evidence cards. Off unless the config opts in; it never touches a call.
        self.pillar1 = (Pillar1Context.load(models_dir.parent / "transport/parameters.json")
                        if config.get("enhanced", {}).get("pillar1_context", False) else None)
        # Opt-in expert rule (D030, E37). Off by default, so calls stay exactly as the audited catalogue gives them.
        self.lof_rule = bool(config.get("enhanced", {}).get("lof_expert_rule", False))
        # Opt-in source-adjusted model (D033, E41). Off by default because it does not meet the D013 gate. It replaces
        # only the probability, its reference prevalence, the queue-rank scale and the MODEL_DISAGREES cut-offs.
        self.m1: dict | None = None
        if bool(config.get("enhanced", {}).get("source_adjusted_model", False)):
            m1_file = models_dir / "bdq_lr_m1.joblib"
            if not m1_file.is_file():
                raise FileNotFoundError(f"enhanced.source_adjusted_model is on but {m1_file} is missing "
                                        "(build it with: python eval/e41_source_adjusted_live.py)")
            self.m1 = joblib.load(m1_file)
            self.pi_tr = float(self.m1["pi_ref"])      # at this prevalence the adjusted probability equals the raw one
            self.th = self.m1["thresholds"]
        self.veto_high_conf: set[str] | None = None
        self.catalogue_policy = "golden"
        stats_file = results_dir / "approaches/verify_v3_fixes/statistics/results.json"
        self.use_anchored_prevalence = bool(
            stats_file.is_file() and json.loads(stats_file.read_text(encoding="utf-8"))["extra"]["promote_beta_anchor"]
        )
        self.lof_effects: dict[str, dict] = {}
        effects_path = models_dir.parent / "lr_mechanism/lof_effects.csv"
        if effects_path.is_file():
            eff_df = pd.read_csv(effects_path)
            for _, erow in eff_df.iterrows():
                self.lof_effects[erow["MUT"]] = erow.to_dict()
        if config.get("enhanced", {}).get("epistatic_veto", True):
            if effects_path.is_file():
                effects = pd.read_csv(effects_path, usecols=["MUT", "high_conf"])
                self.veto_high_conf = set(effects.loc[effects.high_conf, "MUT"])
            else:
                self.veto_high_conf = set()
            audited = results_dir / "approaches/verify_v3_fixes/veto_policy/results.json"
            if audited.is_file():
                policy = json.loads(audited.read_text(encoding="utf-8"))["extra"]
                cat_hash = catalogue_digest(models_dir / "catalogue_bdq.csv")
                if policy["promoted"] and policy["catalogue_sha256"] == cat_hash:
                    self.catalogue_policy = policy["policy"]
                    self.veto_high_conf = set(policy["high_conf"])
                    self.cat_metrics = policy["s1_metrics"]
                    self.cat_sens, self.cat_spec = self.cat_metrics["sens_firm"], self.cat_metrics["spec_firm"]
                    # The pinned annotation file predates the B8 repeat-quality correction. Show the corrected
                    # flag, so a card never contradicts the audited rule the predictor applies.
                    for mutation, effect in self.lof_effects.items():
                        if mutation.startswith("Rv0678@"):
                            effect["high_conf"] = mutation in self.veto_high_conf
                else:
                    self.veto_high_conf = set()
            else:
                self.veto_high_conf = set()
        replay = pd.read_parquet(results_dir / "oof_predictions.parquet")
        self.u_p = replay.loc[replay.cat_call == "U", "p"].values
        if self.m1 is not None:
            self.u_p = np.asarray(self.m1["u_p"], float)

    def _lof_name_is_real(self, gene: str, suffix: str) -> bool:
        """The loss-of-function rule applies only to a name that can be checked: one the archive has seen, or one
        whose stated residue or bases match the gene's reference sequence. A made-up stop such as a wrong residue
        stays unresolved, as in D019 item 2 (a name that cannot be verified is never turned into a resistant call)."""
        if self.ev.has(f"{gene}@{suffix}"):
            return True
        index = self.indels_by_gene.get(gene)
        return index is not None and annotate_unlisted_truncation(index.cds, suffix) is not None

    def canonical_mutation(self, gene: str, mutation: str) -> tuple[str, bool]:
        """Return the archive's name for an equivalent coding indel, and whether the spelling is ambiguous.

        One identity serves the catalogue, the features, the evidence lookup, and the reason codes. Any
        equivalent coding indel across all five BDQ genes resolves by edited CDS sequence to the
        highest-evidence archived spelling; sequences matching curated names with conflicting grades
        keep the submitted spelling and are flagged ambiguous.
        """
        suffix = mutation.split("@")[-1]
        index = self.indels_by_gene.get(gene)
        if index is None:
            return suffix, False
        sequence = apply_garc(index.cds, suffix)
        if sequence is None:
            return suffix, False
        ambiguous = self.ambiguous_indels if gene == "Rv0678" else self.ambiguous_by_gene.get(gene, set())
        if sequence in ambiguous:
            return suffix, True
        return index.by_seq.get(sequence, suffix), False

    def _mutation_rows(self, variants, sample_id):
        rows = {}
        submitted = {}
        for v in variants:
            gene, mut = v["gene"], v["mutation"]
            original = mut.split("@")[-1]
            frs = float(v.get("frs", 1.0))
            suf, ambiguous = self.canonical_mutation(gene, original)
            key = f"{gene}@{suf}"
            submitted.setdefault(key, set()).add(original)
            if key in rows and rows[key]["FRSf"] >= frs:
                continue
            flags = classify(suf)
            rows[key] = {"UNIQUEID": sample_id, "GENE": gene, "MUT": key,
                         "FRSf": frs, "suffix": suf, "ambiguous": ambiguous, **flags}
        if not rows:
            return pd.DataFrame(columns=["UNIQUEID", "GENE", "MUT", "FRSf", "suffix",
                                         "IS_SYN", "IS_NULL", "is_stop", "is_indel", "is_prom", "is_mis", "pos",
                                         "ambiguous", "submitted"])
        for key, row in rows.items():
            row["submitted"] = sorted(submitted[key] - {row["suffix"]})
        return pd.DataFrame(rows.values())

    def _truncation_annotation(self, row) -> tuple[dict | None, str | None]:
        """Return (annotation, status) for a row. Annotations describe a change; they never grade it.

        An archived annotation wins. An Rv0678 stop or indel the archive lacks is classified from the reference
        sequence when its notation resolves (B4). The catalogue still supplies the only grade, and the veto keeps
        using the audited annotation set, so a derived annotation can neither add a resistant call nor extend the
        audited downgrade rule.
        """
        listed = self.lof_effects.get(row.MUT)
        if listed is not None:
            return listed, None
        if row.GENE != "Rv0678" or not (row.is_stop or row.is_indel):
            return None, None
        derived = annotate_unlisted_truncation(RV0678_CDS, row.suffix)
        if derived is None:
            return None, "unverified_truncation" if row.is_stop else "unverified_indel"
        return {"MUT": row.MUT, **derived, "annotation_source": "reference_derived"}, "reference_derived"

    def _call_variant(self, mut: str, frs: float) -> str:
        if frs < self.art["frs_min"]:
            return "S"
        try:
            r = self.rc.predict(mut)
        except Exception:  # noqa: BLE001 — contain failures from the catalogue library
            raise CatalogueEvaluationError("Catalogue evaluation failed.") from None
        call = r.get("BDQ") if isinstance(r, dict) else r
        if not isinstance(call, str) or call not in LABEL:
            raise CatalogueEvaluationError("Catalogue returned an unsupported call.")
        return call

    def predict(
        self, variants, prevalence: float = 0.05, sample_id: str | None = None, assay: str = "wgs",
        *, metadata: dict[str, str] | None = None,
    ) -> dict:
        sid = sample_id or "input"
        mdf = self._mutation_rows(variants, sid)
        core, a = sample_tables(mdf, [sid], self.art["frs_min"], tuple(self.art["dbd"]))
        X = design(core, a, self.vocab, "F2").values

        variant_calls = []
        catalogue_failed = False
        rule_hits: list[str] = []
        for _, r in mdf.iterrows():
            c = "S"
            if r.GENE in CORE and not r.IS_SYN and not r.IS_NULL and r.FRSf >= self.art["frs_min"]:
                if r.ambiguous:
                    c = "U"
                else:
                    try:
                        c = self._call_variant(r.MUT, r.FRSf)
                        if (self.lof_rule and c == "U" and is_truncating(r.GENE, r.suffix)
                                and self._lof_name_is_real(r.GENE, r.suffix)):
                            c = "R"          # frameshift or stop in Rv0678 or pepQ with no variant-specific answer
                            rule_hits.append(r.MUT)
                    except CatalogueEvaluationError:
                        c = "U"
                        catalogue_failed = True
            record = {"variant": r.MUT, "gene": r.GENE, "frs": float(r.FRSf), "call": c}
            if r.submitted:
                record["submitted_mutations"] = r.submitted
            variant_calls.append(record)
        tier_a = {"variant_calls": variant_calls}
        calls = np.array([vc["call"] for vc in variant_calls], dtype=object)
        veto_applied = False
        panel = PANELS.get(assay)
        if not catalogue_failed and self.veto_high_conf and panel and "mmpL5" in panel.covered_genes and (calls == "R").any():
            retained = mdf[~mdf.IS_SYN & ~mdf.IS_NULL & mdf.FRSf.ge(self.art["frs_min"])]
            eligible = live_veto_targets(retained, self.veto_high_conf)
            veto_targets = (calls == "R") & eligible.reindex(mdf.index, fill_value=False).to_numpy()
            if veto_targets.any():
                calls = apply_veto(calls, veto_targets)
                tier_a["epistatic_veto_applied"] = True
                veto_applied = True
        call = "U" if catalogue_failed else _aggregate(pd.Series(calls))
        rule_drivers = [vc["variant"] for vc, v_call in zip(variant_calls, calls, strict=True)
                        if vc["variant"] in rule_hits and v_call == "R" and call == "R"]
        if rule_drivers:
            tier_a["lof_expert_rule_variants"] = rule_drivers

        reason_codes = []
        for vc, v_call in zip(variant_calls, calls, strict=True):
            if vc["call"] != v_call:
                role = "vetoed_R_to_U"
            elif call == "R" and v_call == "R":
                role = "driving_R"
            elif call == "U" and v_call == "U":
                role = "driving_U"
            else:
                role = "benign_or_below_frs"
            reason_codes.append({"variant": vc["variant"], "call": vc["call"], "role": role})
        tier_a["reason_codes"] = reason_codes

        clinical_reflex = []
        has_atpe_r_or_u = any(
            vc["gene"] == "atpE" and vc["call"] in ("R", "U") for vc in variant_calls
        )
        if has_atpe_r_or_u:
            clinical_reflex.append(
                "Target-site (atpE): typically confers high-level BDQ resistance that is CFZ-sparing (efflux-independent) and unaffected by mmpL5/mmpS5 loss-of-function."
            )

        has_rv_r_or_u = any(
            vc["gene"] == "Rv0678" and vc["call"] in ("R", "U") for vc in variant_calls
        )
        if has_rv_r_or_u:
            clinical_reflex.append(
                "Efflux-mediated (Rv0678): typically confers low-to-moderate/borderline BDQ MIC elevation with high likelihood of clofazimine (CFZ) cross-resistance. Reflex to MGIT960 BDQ MIC and monitor intermediate-growth tubes."
            )

        has_late_trunc = False
        for _, r in mdf.iterrows():
            if r.GENE == "Rv0678" and not r.IS_SYN and not r.IS_NULL and r.FRSf >= self.art["frs_min"]:
                lof_info, _ = self._truncation_annotation(r)
                if lof_info and (lof_info.get("first_stop_aa", 0) > 160 or lof_info.get("late_preserved")):
                    has_late_trunc = True
                    break
                if r.is_stop:
                    m_stop_pos = re.search(r"(\d+)", r.suffix)
                    if m_stop_pos and int(m_stop_pos.group(1)) > 160:
                        has_late_trunc = True
                        break

        if has_late_trunc:
            clinical_reflex.append(
                "Late Rv0678 truncation (first stop > aa 160): protein dimerization domain may be preserved (Snobre et al., AAC 2024), though susceptibility evidence is actively debated due to inter-lab MIC shifts (Schön et al., AAC 2025). Confirm with phenotypic DST."
            )

        if veto_applied:
            clinical_reflex.append(
                "The live modifier rule referred a catalogue finding for laboratory confirmation. "
                "Review the sequencing evidence and the phenotypic test together."
            )

        if self.m1 is not None:
            raw, p = score_reference(self.m1["final"], self.m1["platt"], X)
        else:
            raw, p = score(self.art["final"], self.art["platt"], X)
        raw, p = float(raw[0]), float(p[0])
        p_adj = float(adjust(p, self.pi_tr, prevalence))
        rank_pct = float((self.u_p < p).mean() * 100) if len(self.u_p) else 0.0

        veto_fired = bool(tier_a.get("epistatic_veto_applied", False))
        warnings = self._warnings(mdf, a, call, p, veto_fired=veto_fired)
        if catalogue_failed:
            warnings.append("CATALOGUE_EVALUATION_FAILED")
        if mdf.ambiguous.any():
            warnings.append("AMBIGUOUS_VARIANT_REPRESENTATION")
        if rule_drivers:
            warnings.append("LOF_EXPERT_RULE")

        panel_audit = audit_sample_panel(variants, assay, scoring_floor=self.art["frs_min"])
        for pw in panel_audit.get("warnings", []):
            if pw not in warnings:
                warnings.append(pw)

        evidence = []
        for mut in mdf.MUT.unique():
            card = self.ev.card(mut)
            if card is None:
                card = {"variant": mut, "n_carriers": 0, "n_resistant": 0, "pct_resistant": None,
                        "ci95_low": None, "ci95_high": None, "by_source": {}, "note": "Novel variant - not in evidence store."}
            else:
                card = dict(card)
            card["lof_annotation"], status = self._truncation_annotation(mdf.loc[mdf.MUT.eq(mut)].iloc[0])
            card["pos"] = mutation_position(mut.split("@", 1)[-1])
            if status:
                card["annotation_status"] = status
            if self.pillar1 is not None:
                context = self.pillar1.for_row(mdf.loc[mdf.MUT.eq(mut)].iloc[0])
                if context:
                    card["pillar1_context"] = context
            evidence.append(card)
        ppv, npv = archived_predictive_values(self.cat_metrics, prevalence)
        versions = {"package": self.meta.get("package_versions", {}), "catalogue": self.catver.get("version"),
                    "model_git_commit": self.meta.get("git_commit"),
                    "data_manifest_sha256": self.meta.get("data_manifest_sha256")}
        if self.m1 is not None:
            versions["model_variant"] = "source-adjusted (opt-in, D033)"
        return {
            "sample_id": sid, "call": call, "call_label": LABEL[call],
            "tier_a": tier_a,
            "panel_audit": panel_audit,
            "sample_metadata": metadata or {},
            "model": {"score_raw": raw, "probability_train_prevalence": p,
                      "probability_at_prevalence": p_adj, "queue_rank_percentile": rank_pct},
            "predictive_values": {"prevalence": prevalence, "ppv_if_R": ppv, "npv_if_S": npv,
                                  "catalogue_sens": self.cat_sens, "catalogue_spec": self.cat_spec,
                                  "catalogue_policy": self.catalogue_policy},
            "evidence": evidence, "warnings": warnings,
            "clinical_reflex": clinical_reflex,
            "versions": versions,
            "banner": BANNER,
        }

    def _warnings(self, mdf, a, call, p, veto_fired: bool = False) -> list[str]:
        w = []
        contrib = mdf[(mdf.GENE.isin(CORE)) & (~mdf.IS_SYN) & (~mdf.IS_NULL) & (mdf.FRSf >= self.art["frs_min"])]
        if len(contrib) and (contrib.FRSf < 0.9).all():
            w.append("MINOR_ALLELE_ONLY")
        if any(self.art["frs_min"] <= float(r.FRSf) < 0.75 for _, r in contrib.iterrows()):
            w.append("HETERORESISTANCE_SUBCLONAL")
        if any(not self.ev.has(mut) for mut in contrib.MUT):
            w.append("NOVEL_VARIANT")
        if any(self.ev.has(mut) and self.ev.df.loc[mut, "n_carriers"] < 10 for mut in contrib.MUT):
            w.append("LOW_EVIDENCE")
        if mdf.IS_NULL.any():
            w.append("NULL_CALL")
        has_rv = (contrib.GENE == "Rv0678").any()
        if float(a["mmpL5_LoF"].iloc[0]) > 0 and has_rv:
            w.append("PUMP_DAMAGE_MODIFIER")
        investigational = mdf.GENE.eq("mmpS5") & (mdf.is_indel | mdf.is_stop) & mdf.FRSf.ge(self.art["frs_min"])
        if investigational.any():
            w.append("INVESTIGATIONAL_MODIFIER")
        if veto_fired:
            w.append("EPISTATIC_PUMP_INACTIVATION")
        if call == "S" and len(contrib) == 0:
            w.append("NO_VARIANT_INVISIBLE_RESISTANCE_POSSIBLE")
        if (call == "S" and p >= self.th["hi"]) or (call == "R" and p <= self.th["lo"]):
            w.append("MODEL_DISAGREES")
        return w
