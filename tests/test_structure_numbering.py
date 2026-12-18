"""Rv0678_WT.pdb residue numbers run two above the gene's amino-acid numbers (D026, D027)."""
from pathlib import Path

import pytest

from discern.indel_canon import RV0678_CDS
from discern.mechanism import translate
from discern.structure import PDB_TO_GENE_OFFSET, chain_a_sequence, parse_pdb

PDB = Path("data/raw/tb-bdq-cat-main/data/Rv0678_WT.pdb")


def _atom(serial: int, name: str, residue: str, chain: str, number: int, x: float, y: float, z: float) -> str:
    return (f"ATOM  {serial:5d} {name:<4s} {residue:>3s} {chain}{number:4d}    "
            f"{x:8.3f}{y:8.3f}{z:8.3f}  1.00  0.00           C")


def _write_structure(path: Path) -> None:
    lines = [
        _atom(1, "CA", "SER", "A", 17, 0.0, 0.0, 0.0),
        _atom(2, "CA", "ILE", "A", 18, 4.0, 0.0, 0.0),
        _atom(3, "CA", "SER", "B", 17, 0.0, 6.0, 0.0),
        _atom(4, "P", "DA", "C", 5, 0.0, 0.0, 3.0),
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_the_offset_is_two():
    assert PDB_TO_GENE_OFFSET == 2


def test_parse_pdb_keys_residues_by_gene_number(tmp_path):
    path = tmp_path / "toy.pdb"
    _write_structure(path)
    assert set(parse_pdb(path)) == {15, 16}
    assert set(parse_pdb(path, offset=0)) == {17, 18}
    assert parse_pdb(path)[15]["min_dna_dist"] == pytest.approx(3.0)
    assert chain_a_sequence(path) == {15: "S", 16: "I"}


@pytest.mark.skipif(not PDB.is_file(), reason="Rv0678_WT.pdb not downloaded")
def test_real_structure_matches_the_translated_gene():
    protein = translate(RV0678_CDS)
    residues = chain_a_sequence(PDB)
    assert len(residues) == 149
    assert (min(residues), max(residues)) == (13, 161)
    assert [n for n, aa in residues.items() if protein[n - 1] != aa] == []


@pytest.mark.skipif(not PDB.is_file(), reason="Rv0678_WT.pdb not downloaded")
@pytest.mark.parametrize("offset", [-2, -1, 0, 1, 3, 4])
def test_no_other_offset_matches_the_gene(offset):
    protein = translate(RV0678_CDS)
    residues = chain_a_sequence(PDB, offset=offset)
    mismatches = [n for n, aa in residues.items() if not 1 <= n <= len(protein) or protein[n - 1] != aa]
    assert len(mismatches) > 100


@pytest.mark.skipif(not PDB.is_file(), reason="Rv0678_WT.pdb not downloaded")
def test_parse_pdb_covers_exactly_the_modelled_gene_positions():
    assert set(parse_pdb(PDB)) == set(chain_a_sequence(PDB))
