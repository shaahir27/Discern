"""Descriptive Pillar 1 context for evidence cards (D020 to D024).

The context states what held-out experiments showed about a variant or its mechanism class. It is read only
when `enhanced.pillar1_context` is true, and it never changes a call, a score, a warning or a queue order.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from .pillar1_data import variant_class


class Pillar1Context:
    def __init__(self, params: dict):
        self.params = params

    @classmethod
    def load(cls, path: Path) -> Pillar1Context | None:
        path = Path(path)
        return cls(json.loads(path.read_text(encoding="utf-8"))) if path.is_file() else None

    def for_row(self, row) -> dict | None:
        """Notes for one variant row (GENE, MUT, is_mis, is_indel, is_stop, is_prom, pos), or None."""
        pos = row.pos if not (row.pos is None or (isinstance(row.pos, float) and math.isnan(row.pos))) else math.nan
        cls = variant_class(row.GENE, bool(row.is_mis), bool(row.is_indel), bool(row.is_stop), bool(row.is_prom), pos)
        notes = []
        modifier = self.params["modifiers"].get(row.MUT)
        if modifier:
            low, high = modifier["ci95"]
            notes.append({"kind": "modifier_candidate", "text": (
                f"Isolates whose only core variant is this one had an MIC {abs(modifier['shift_log2']):.1f} dilutions lower "
                f"than lineage-matched wild-type (95% interval {low:.1f} to {high:.1f}, {modifier['n_solo']} isolates). "
                f"Its likelihood ratio is {modifier['lr_stratified']:.2f} within sources and {modifier['lr_pooled']:.2f} "
                "when sources are pooled.")})
        held = self.params["held_out_low_resistance_classes"].get(cls)
        if held:
            notes.append({"kind": "held_out_low_resistance_class", "text": (
                f"{held['resistant_patients']} of {held['patients']} held-out patients whose only finding was this class "
                f"were resistant (upper 95% bound {held['upper95']:.1%}). This describes priority and does not "
                "support a susceptible call.")})
        passenger = self.params["passenger_variants"].get(row.MUT)
        if passenger and not modifier:
            low, high = passenger["ci95"]
            notes.append({"kind": "passenger_candidate", "text": (
                f"Likelihood ratio {passenger['lr_stratified']:.2f} within sources (95% interval {low:.2f} to {high:.2f}, "
                f"{passenger['n_carriers']} carriers).")})
        if not notes:
            return None
        return {"notes": notes, "acts_on_call": False, "mechanism_class": cls}
