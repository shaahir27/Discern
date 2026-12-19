"""Write a SYNTHETIC multi-sample VCF (no real patient data) for demos and the 100-sample timing test.

Variants are built by editing the real H37Rv gene sequences, so the file is a valid test of Route B.
Usage: PYTHONPATH=src py -3.14 scripts/make_synthetic_vcf.py [n_samples] [out_path]
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

from discern.vcf import CODON, genes, revcomp

G = {g.name: g for g in genes()}
BASES = "ACGT"


def genomic_pos(g, oriented_index: int) -> int:
    return g.g_lo + oriented_index if g.strand == "+" else g.g_hi - oriented_index


def snv_record(g, oriented_index: int, alt_oriented: str) -> tuple[int, str, str]:
    pos = genomic_pos(g, oriented_index)
    alt = alt_oriented if g.strand == "+" else revcomp(alt_oriented)
    return pos, g.genomic[pos - g.g_lo], alt


def missense(gene: str, codon: int, target_aa: str) -> tuple[int, str, str]:
    g = G[gene]
    ref = g.cds[3 * codon - 3: 3 * codon]
    for i in range(3):
        for b in BASES:
            alt = ref[:i] + b + ref[i + 1:]
            if b != ref[i] and CODON[alt] == target_aa:
                return snv_record(g, g.up + 3 * codon - 3 + i, b)
    raise ValueError("no single-base route")


def promoter(gene: str, k: int, alt: str) -> tuple[int, str, str]:
    g = G[gene]
    return snv_record(g, g.up - k, alt.upper())


def insertion_after(gene: str, coding: int, bases: str) -> tuple[int, str, str]:
    """Insert `bases` after coding position `coding` (forward-strand genes only)."""
    g = G[gene]
    assert g.strand == "+"
    pos = genomic_pos(g, g.up + coding - 1)
    anchor = g.genomic[pos - g.g_lo]
    return pos, anchor, anchor + bases.upper()


VARIANTS = {  # name -> (record, weight)
    "Rv0678 141_ins_c": (insertion_after("Rv0678", 141, "c"), 0.10),
    "Rv0678 c-11a": (promoter("Rv0678", 11, "a"), 0.12),
    "pepQ G197R": (missense("pepQ", 197, "R"), 0.10),
    "atpE A63P": (missense("atpE", 63, "P"), 0.04),
    "mmpL5 I948V": (missense("mmpL5", 948, "V"), 0.15),
    "Rv0678 R50Q": (missense("Rv0678", 50, "Q"), 0.05),
}


def main() -> None:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("demo/synthetic_100_samples.vcf")
    rng = np.random.default_rng(2026)
    samples = [f"SYN-{i:03d}" for i in range(1, n + 1)]
    carriers = {name: rng.random(n) < w for name, (_, w) in VARIANTS.items()}
    records = [(rec, name) for name, (rec, _) in VARIANTS.items()]
    noise = sorted(int(x) for x in rng.integers(1000, 700_000, size=300))  # outside the five genes
    lines = ["##fileformat=VCFv4.2", "##source=discern-synthetic-demo (no real patient data)",
             "##contig=<ID=NC_000962.3,length=4411532>",
             '##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">',
             '##FORMAT=<ID=AF,Number=A,Type=Float,Description="Alt allele fraction">',
             "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\t" + "\t".join(samples)]
    rows = []
    for (pos, ref, alt), name in records:
        cells = []
        for i in range(n):
            cells.append(f"1:{rng.choice([1.0, 1.0, 0.92, 0.55]):.2f}" if carriers[name][i] else "0:0.00")
        rows.append((pos, f"NC_000962.3\t{pos}\t.\t{ref}\t{alt}\t60\tPASS\t.\tGT:AF\t" + "\t".join(cells)))
    for pos in noise:
        cells = ["0:0.00"] * n
        rows.append((pos, f"NC_000962.3\t{pos}\t.\tA\tG\t60\tPASS\t.\tGT:AF\t" + "\t".join(cells)))
    lines += [text for _, text in sorted(rows)]
    out.write_text("\n".join(lines) + "\n")
    print("wrote", out, out.stat().st_size, "bytes,", n, "samples,", len(rows), "records")


if __name__ == "__main__":
    main()
