"""Coordinate-based VCF reader (Route B): genome position -> gene -> GARC variant name.

Works on a plain VCF aligned to H37Rv (NC_000962.3); no annotation field is needed.
Gene coordinates and sequences come from data/bdq_genes.json (built by scripts/build_gene_reference.py).

Anything that cannot be named safely is NOT guessed: it is returned in ``needs_review`` with a reason.
"""
from __future__ import annotations

import gzip
import io
import json
import re
from functools import lru_cache
from pathlib import Path

from .grammar import valid_mutation
from .research import UploadError

REFERENCE_FILE = Path(__file__).with_name("data") / "bdq_genes.json"
CHROM_ALIASES = {"nc_000962.3", "nc_000962", "al123456.3", "al123456", "chromosome", "chr", "mtb_h37rv"}
H37RV_LENGTH = 4_411_532
_COMP = str.maketrans("ACGTacgt", "TGCAtgca")
_BASES = "TCAG"
_AMINO = "FFLLSSSSYY!!CC!WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG"
CODON = {a + b + c: _AMINO[16 * i + 4 * j + k]
         for i, a in enumerate(_BASES) for j, b in enumerate(_BASES) for k, c in enumerate(_BASES)}
MAX_GZIP_BYTES = 64 * 1024 * 1024
PUMP_GENES = {"mmpL5", "mmpS5"}  # only their coding changes matter downstream, so their upstream regions are not read


def revcomp(seq: str) -> str:
    return seq.translate(_COMP)[::-1]


class Gene:
    def __init__(self, name: str, raw: dict):
        self.name, self.strand = name, raw["strand"]
        self.lo, self.hi = raw["start"], raw["end"]
        self.cds, self.up = raw["cds"], len(raw["upstream"])
        self.window = raw["upstream"] + raw["cds"]            # oriented: transcript direction
        self.genomic = self.window if self.strand == "+" else revcomp(self.window)
        self.g_lo = self.lo - self.up if self.strand == "+" else self.lo
        self.g_hi = self.hi if self.strand == "+" else self.hi + self.up

    def contains(self, pos: int, end: int) -> bool:
        return pos >= self.g_lo and end <= self.g_hi

    def overlaps(self, pos: int, end: int) -> bool:
        return pos <= self.g_hi and end >= self.g_lo


@lru_cache(maxsize=1)
def genes() -> tuple[Gene, ...]:
    raw = json.loads(REFERENCE_FILE.read_text())["genes"]
    return tuple(Gene(name, value) for name, value in raw.items())


def _left_align(win: str, p: int, kind: str, seq: str) -> tuple[int, str]:
    """Left-most placement (GARC convention). ins: seq inserted after index p-1; del: seq at win[p:p+n]."""
    if kind == "ins":
        while p > 0 and win[p - 1] == seq[-1]:
            seq, p = seq[-1] + seq[:-1], p - 1
        return p, seq
    n = len(seq)
    while p > 0 and win[p - 1] == win[p - 1 + n]:
        p -= 1
    return p, win[p:p + n]


def name_change(gene: Gene, pos: int, ref: str, alt: str) -> tuple[list[str], int, str | None]:
    """Name one ALT allele inside one gene window.

    Returns (names, synonymous_count, review_reason). Exactly one of names / reason is meaningful.
    """
    end = pos + len(ref) - 1
    if not gene.contains(pos, end):
        return [], 0, "variant crosses the edge of the gene region"
    ref, alt = ref.upper(), alt.upper()
    if not re.fullmatch(r"[ACGT]+", ref) or not re.fullmatch(r"[ACGT]+", alt):
        return [], 0, "allele is not plain A/C/G/T"
    if gene.genomic[pos - gene.g_lo: end - gene.g_lo + 1] != ref:
        return [], 0, "reference base does not match H37Rv"
    # trim shared flanks (prefix first, then suffix)
    while ref and alt and ref[-1] == alt[-1]:
        ref, alt = ref[:-1], alt[:-1]
    while ref and alt and ref[0] == alt[0]:
        ref, alt, pos = ref[1:], alt[1:], pos + 1
    if len(ref) == len(alt):
        return _substitutions(gene, pos, ref, alt)
    if ref and alt:
        return [], 0, "complex change (deletion and insertion together)"
    return _indel(gene, pos, ref, alt)


def _oriented(gene: Gene, pos: int, ref: str, alt: str) -> list[tuple[int, str, str]]:
    out = []
    for i, (r, a) in enumerate(zip(ref, alt)):
        if r == a:
            continue
        g = pos + i
        if gene.strand == "+":
            out.append((g - gene.g_lo, r, a))
        else:
            out.append((gene.g_hi - g, r.translate(_COMP), a.translate(_COMP)))
    return sorted(out)


def _substitutions(gene: Gene, pos: int, ref: str, alt: str) -> tuple[list[str], int, str | None]:
    names: list[str] = []
    syn = 0
    codons: dict[int, dict[int, str]] = {}
    for j, r, a in _oriented(gene, pos, ref, alt):
        if j < gene.up:
            names.append(f"{r.lower()}-{gene.up - j}{a.lower()}")
        else:
            c = j - gene.up                                   # 0-based coding index
            codons.setdefault(c // 3, {})[c % 3] = a
    for k, subs in sorted(codons.items()):
        ref_codon = gene.cds[3 * k: 3 * k + 3]
        alt_codon = "".join(subs.get(i, ref_codon[i]) for i in range(3))
        ra, aa = CODON[ref_codon], CODON[alt_codon]
        if k == 0:
            return [], 0, "start codon change (name not verified)"
        if ra == "!":
            return [], 0, "stop codon change (name not verified)"
        if ra == aa:
            syn += 1
        else:
            names.append(f"{ra}{k + 1}{aa}")
    for n in names:
        if not valid_mutation(n):
            return [], 0, "name outside the supported mutation grammar"
    return names, syn, None


def _indel(gene: Gene, pos: int, ref: str, alt: str) -> tuple[list[str], int, str | None]:
    kind, seq = ("del", ref) if ref else ("ins", alt)
    g0 = pos - gene.g_lo                                      # genomic window index of first affected base
    if gene.strand == "+":
        p = g0
    else:
        n = len(seq)
        # map to oriented window: index of the first (oriented) base
        p = (gene.g_hi - (pos + n - 1)) if kind == "del" else (gene.g_hi - pos + 1)
        seq = revcomp(seq)
    p, seq = _left_align(gene.window, p, kind, seq)
    end = gene.up + len(gene.cds)
    if kind == "ins":
        coding = p - gene.up
        if coding < 1 or p >= end:
            return [], 0, "insertion outside the coding sequence"
        name = f"{coding}_ins_{seq.lower()}"
    else:
        if p < gene.up or p + len(seq) > end:
            return [], 0, "deletion outside the coding sequence"
        name = f"{p - gene.up + 1}_del_{seq.lower()}"
    return ([name], 0, None) if valid_mutation(name) else ([], 0, "name outside the supported mutation grammar")


# ---------------------------------------------------------------- file parsing

def looks_like_vcf(text: str) -> bool:
    head = text.lstrip()[:20]
    return head.startswith(("##fileformat=VCF", "#CHROM"))


def _safe_id(raw: str, taken: set[str]) -> str:
    sid = re.sub(r"[^A-Za-z0-9_-]", "_", raw.strip())[:40] or "sample"
    if sid in taken:
        raise UploadError("duplicate_sample", "Each sample column needs a different name.", column="sample_id")
    taken.add(sid)
    return sid


def _fraction(text: str, line: int) -> float:
    try:
        value = float(text.rstrip("%")) / (100 if text.endswith("%") else 1)
    except ValueError:
        value = float("nan")
    if not 0 <= value <= 1:
        raise UploadError("invalid_fraction", "Allele frequency must be between 0 and 1.", line=line, column="frs")
    return value


def _sample_frequency(fmt: list[str], cell: str, k: int, info_af: list[str], line: int) -> float | None:
    """Allele fraction of ALT number k (1-based) for one sample cell, or None if the sample does not carry it."""
    parts = cell.split(":")
    field = {key: parts[i] for i, key in enumerate(fmt) if i < len(parts)}
    gt = field.get("GT")
    if gt is not None:
        alleles = re.split(r"[/|]", gt)
        if all(a in (".", "") for a in alleles):
            return None
        if str(k) not in alleles:
            return None
    for key in ("AF", "FREQ"):
        value = field.get(key, "")
        if value not in ("", "."):
            items = value.split(",")
            return _fraction(items[min(k - 1, len(items) - 1)], line)
    ad = field.get("AD", "")
    if ad not in ("", "."):
        try:
            counts = [int(x) for x in ad.split(",")]
            total = sum(counts)
            if total > 0 and k < len(counts):
                return counts[k] / total
        except ValueError:
            pass
    if gt is None and "AF" not in field and info_af:
        return _fraction(info_af[min(k - 1, len(info_af) - 1)], line)
    return 1.0 if gt is not None or not fmt else None


def parse_vcf(payload: bytes | str, *, default_sample: str = "sample", require_pass: bool = True) -> dict:
    """Read a (multi-sample) VCF; return rows in the Discern profile format plus an accounting report."""
    if isinstance(payload, bytes):
        if payload[:2] == b"\x1f\x8b":
            try:
                with gzip.GzipFile(fileobj=io.BytesIO(payload)) as fh:
                    payload = fh.read(MAX_GZIP_BYTES + 1)
            except (OSError, EOFError):
                raise UploadError("invalid_vcf", "The compressed VCF could not be read.") from None
            if len(payload) > MAX_GZIP_BYTES:
                raise UploadError("file_too_large", "The VCF is too large.", status=413)
        try:
            payload = payload.decode("utf-8-sig")
        except UnicodeError:
            raise UploadError("invalid_encoding", "Save the VCF as UTF-8 text and try again.") from None

    sample_ids: list[str] = []
    contig_lengths: dict[str, int] = {}
    seen_header = False
    rows: list[dict] = []
    review: list[dict] = []
    seen_rows: set[tuple] = set()
    report = {"records": 0, "in_target_genes": 0, "outside_target_genes": 0, "filtered": 0,
              "other_reference": 0, "reference_mismatch": 0, "synonymous": 0, "named_variants": 0}
    alias = set(CHROM_ALIASES)
    taken: set[str] = set()
    targets = genes()

    for line_no, line in enumerate(payload.splitlines(), 1):
        if not line:
            continue
        if line.startswith("##"):
            m = re.match(r"##contig=<.*ID=([^,>]+).*length=(\d+)", line)
            if m:
                contig_lengths[m[1]] = int(m[2])
                if int(m[2]) == H37RV_LENGTH:
                    alias.add(m[1].lower())
            continue
        if line.startswith("#"):
            cols = line.lstrip("#").split("\t")
            if cols[:8] != ["CHROM", "POS", "ID", "REF", "ALT", "QUAL", "FILTER", "INFO"]:
                raise UploadError("invalid_vcf", "The #CHROM header line is missing standard columns.", line=line_no)
            sample_ids = [_safe_id(c, taken) for c in cols[9:]] or [_safe_id(default_sample, taken)]
            seen_header = True
            continue
        if not seen_header:
            raise UploadError("invalid_vcf", "A VCF needs a #CHROM header line before its records.", line=line_no)
        f = line.split("\t")
        if len(f) < 8:
            raise UploadError("invalid_vcf", "A VCF record needs at least 8 tab-separated columns.", line=line_no)
        report["records"] += 1
        if f[0].lower() not in alias:
            report["other_reference"] += 1
            continue
        try:
            pos = int(f[1])
        except ValueError:
            raise UploadError("invalid_vcf", "POS must be a whole number.", line=line_no, column="POS") from None
        ref, alts = f[3], f[4].split(",")
        end = pos + len(ref) - 1
        hits = [g for g in targets if g.overlaps(pos, end) and (g.name not in PUMP_GENES or (pos <= g.hi and end >= g.lo))]
        if not hits:
            report["outside_target_genes"] += 1
            continue
        report["in_target_genes"] += 1
        if require_pass and f[6] not in ("PASS", "."):
            report["filtered"] += 1
            continue
        info_af: list[str] = []
        for item in f[7].split(";"):
            if item.startswith("AF="):
                info_af = item[3:].split(",")
        fmt = f[8].split(":") if len(f) > 8 else []
        cells = f[9:] if len(f) > 9 else [""]
        if len(cells) != len(sample_ids):
            raise UploadError("invalid_vcf", "Record has a different number of samples than the header.", line=line_no)
        for k, alt in enumerate(alts, 1):
            for gene in hits:
                if alt.startswith("<") or "*" in alt or alt == ".":
                    names, syn, reason = [], 0, "symbolic or missing allele"
                else:
                    names, syn, reason = name_change(gene, pos, ref, alt)
                for sid, cell in zip(sample_ids, cells):
                    frs = _sample_frequency(fmt, cell, k, info_af, line_no)
                    if frs is None:
                        continue
                    if reason:
                        if reason.startswith("reference base"):
                            report["reference_mismatch"] += 1
                        review.append({"sample_id": sid, "gene": gene.name, "position": pos,
                                       "ref": ref, "alt": alt, "frs": round(frs, 4), "reason": reason})
                        continue
                    report["synonymous"] += syn
                    for name in names:
                        key = (sid, gene.name, name)
                        if key in seen_rows:
                            continue
                        seen_rows.add(key)
                        rows.append({"sample_id": sid, "gene": gene.name, "mutation": name, "frs": round(frs, 4)})
                        report["named_variants"] += 1

    if not seen_header:
        raise UploadError("invalid_vcf", "No #CHROM header line found. Is this a VCF file?")
    if report["records"] and report["other_reference"] == report["records"]:
        raise UploadError("unknown_reference",
                          "No record uses an H37Rv chromosome name (for example NC_000962.3 or Chromosome).")
    if report["reference_mismatch"] >= 3 and not rows:
        raise UploadError("reference_mismatch",
                          "Reference bases disagree with H37Rv NC_000962.3 in the target genes. "
                          "Check that the VCF was made against that assembly.")
    report["samples"] = len(sample_ids)
    report["needs_review_count"] = len(review)
    return {"format": "vcf", "inferred_assay": "wgs", "rows": rows, "sample_ids": sample_ids,
            "needs_review": review, "vcf_report": report,
            "row_accounting": {"input": report["in_target_genes"], "retained": len(rows),
                               "outside_target_genes": report["outside_target_genes"]}}
