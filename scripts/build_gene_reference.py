"""Build src/discern/data/bdq_genes.json (H37Rv NC_000962.3 coordinates + sequences for the 5 BDQ genes).

Build-time only (needs internet once). The app itself never touches the network.
Coordinates are read from the NCBI feature table, not typed by hand.
Usage: py -3.14 scripts/build_gene_reference.py
"""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

ACC = "NC_000962.3"
LOCUS = {"Rv0676c": "mmpL5", "Rv0677c": "mmpS5", "Rv0678": "Rv0678", "Rv1305": "atpE", "Rv2535c": "pepQ"}
UPSTREAM = 200  # bases kept before the start codon so promoter calls (c-N) can be named
BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
COMP = str.maketrans("ACGT", "TGCA")


def get(**params) -> str:
    url = BASE + "?" + "&".join(f"{k}={v}" for k, v in params.items())
    with urllib.request.urlopen(url, timeout=120) as r:
        return r.read().decode()


def cds_coordinates() -> dict[str, tuple[int, int]]:
    out: dict[str, tuple[int, int]] = {}
    last_cds = None
    for line in get(db="nuccore", id=ACC, rettype="ft", retmode="text").splitlines():
        parts = line.split("\t")
        if len(parts) >= 3 and parts[0].isdigit() and parts[1].isdigit():
            last_cds = (int(parts[0]), int(parts[1])) if parts[2] == "gene" else last_cds  # gene span == CDS span (checked by hand for these 5)
        elif line.startswith("\t\t\tlocus_tag\t") and last_cds is not None:
            tag = parts[-1]
            if tag in LOCUS:
                out[tag] = last_cds
    return out


def fasta(lo: int, hi: int) -> str:
    text = get(db="nuccore", id=ACC, rettype="fasta", retmode="text", seq_start=lo, seq_stop=hi)
    seq = "".join(text.splitlines()[1:]).upper()
    assert len(seq) == hi - lo + 1, (lo, hi, len(seq))
    return seq


def main() -> None:
    coords = cds_coordinates()
    assert set(coords) == set(LOCUS), coords
    genes = {}
    for tag, (start, end) in coords.items():
        strand = "+" if start < end else "-"
        lo, hi = min(start, end), max(start, end)
        if strand == "+":
            seq = fasta(lo - UPSTREAM, hi)
            upstream, cds = seq[:UPSTREAM], seq[UPSTREAM:]
        else:
            seq = fasta(lo, hi + UPSTREAM)[::-1].translate(COMP)  # reverse-complement
            upstream, cds = seq[:UPSTREAM], seq[UPSTREAM:]
        assert cds[:3] in ("ATG", "GTG", "TTG") and cds[-3:] in ("TAA", "TAG", "TGA"), (tag, cds[:3], cds[-3:])
        assert len(cds) % 3 == 0
        genes[LOCUS[tag]] = {"locus_tag": tag, "strand": strand, "start": lo, "end": hi,
                             "upstream": upstream, "cds": cds}
    out = Path(__file__).resolve().parents[1] / "src" / "discern" / "data" / "bdq_genes.json"
    out.write_text(json.dumps({"accession": ACC, "upstream_bases": UPSTREAM, "genes": genes}, indent=1) + "\n")
    print("wrote", out, {g: (v["strand"], v["start"], v["end"], len(v["cds"])) for g, v in genes.items()})


if __name__ == "__main__":
    main()
