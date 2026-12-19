"""GARC-style mutation grammar (AGENTS.md section 5)."""
from __future__ import annotations

import re

_PROM = re.compile(r"^[acgt]-\d+")
_MIS = re.compile(r"^[A-Z]\d+[A-Z]$")
_POS = re.compile(r"(\d+)")
_SIGNED_POS = re.compile(r"^[A-Za-z]?(-?\d+)")
_INDEL = re.compile(r"_ins_|_del_|indel|del_")
_MUTATION = re.compile(
    r"(?:[A-Z][0-9]+[A-Z!=]|[acgtnxz]-?[0-9]+[acgtnxz=]"
    r"|-?[0-9]+_(?:(?:ins|del|indel|mixed)(?:_(?:[acgtnxz]+|[0-9]+))?|minorindel)"
    r"|del_(?:0(?:\.[0-9]+)?|1(?:\.0+)?))"
)


def valid_mutation(suffix: str) -> bool:
    return len(suffix) <= 512 and _MUTATION.fullmatch(suffix) is not None


_INDEL_BASES = re.compile(r"^-?\d+_(?:ins|del)_([acgt]+)$")
_INDEL_COUNT = re.compile(r"^-?\d+_(?:ins|del)_(\d+)$")
LOF_RULE_GENES = ("Rv0678", "pepQ")


def indel_length(suffix: str) -> int | None:
    """Number of bases inserted or deleted, read from the name; None when the name does not give it."""
    named = _INDEL_BASES.match(suffix)
    if named:
        return len(named[1])
    counted = _INDEL_COUNT.match(suffix)
    return int(counted[1]) if counted else None


def is_truncating(gene: str, suffix: str) -> bool:
    """A stop codon or a frameshift (indel length not a multiple of 3) in a gene covered by the expert rule.

    Names that do not state a length (generic "indel", large deletions, minor indels) are not counted. An indel
    must lie inside the coding sequence: a negative position is upstream of the start codon (promoter), so it
    cannot shift the reading frame (corrected under D032; the first version counted these).
    """
    if gene not in LOF_RULE_GENES or classify(suffix)["IS_SYN"] or classify(suffix)["IS_NULL"]:
        return False
    if suffix.endswith("!"):
        return True
    position = mutation_position(suffix)
    if position is None or position < 1:
        return False
    length = indel_length(suffix)
    return length is not None and length % 3 != 0


def suffix_of(mut: str) -> str:
    return mut.split("@")[-1]


def mutation_position(suffix: str) -> int | None:
    match = _SIGNED_POS.match(suffix)
    return int(match[1]) if match else None


def classify(suffix: str) -> dict:
    """Return parsing flags for a mutation suffix (the part after GENE@)."""
    is_indel = bool(_INDEL.search(suffix))
    is_syn = bool(suffix) and not is_indel and (suffix[0] == suffix[-1] or suffix.endswith("="))
    is_null = suffix.endswith("Z")
    ok = not is_syn and not is_null
    is_stop = ok and suffix.endswith("!")
    is_indel = ok and is_indel
    is_prom = ok and bool(_PROM.match(suffix))
    is_mis = ok and bool(_MIS.match(suffix))
    pos = float(_POS.search(suffix).group(1)) if is_mis else float("nan")
    return {
        "IS_SYN": is_syn,
        "IS_NULL": is_null,
        "is_stop": is_stop,
        "is_indel": is_indel,
        "is_prom": is_prom,
        "is_mis": is_mis,
        "pos": pos,
    }
