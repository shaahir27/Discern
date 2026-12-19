"""Route B VCF reader: coordinates -> gene -> GARC name, checked against independent sequence logic."""
from __future__ import annotations

import gzip
import re
import time
from collections import Counter
from urllib.parse import urlencode

import pytest
from fastapi.testclient import TestClient

from discern.api.app import app
from discern.importers import detect_and_parse_upload
from discern.indel_canon import RV0678_CDS, apply_garc
from discern.research import UploadError
from discern.vcf import CODON, genes, name_change, parse_vcf, revcomp

G = {g.name: g for g in genes()}
HEADER = ("##fileformat=VCFv4.2\n##contig=<ID=NC_000962.3,length=4411532>\n"
          "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\t{}\n")


def pos_of(g, coding: int) -> int:
    """Genomic position of coding base number `coding` (1-based)."""
    return g.lo + coding - 1 if g.strand == "+" else g.hi - coding + 1


def test_reference_sequences_are_sound():
    assert G["Rv0678"].cds == RV0678_CDS          # NCBI copy equals the repo's independent copy
    for g in G.values():
        assert g.cds[:3] in ("ATG", "GTG", "TTG") and g.cds[-3:] in ("TAA", "TAG", "TGA")
        assert len(g.cds) % 3 == 0 and CODON[g.cds[-3:]] == "!"
    assert (G["Rv0678"].lo, G["Rv0678"].hi, G["Rv0678"].strand) == (778990, 779487, "+")


def test_known_garc_names():
    g = G["Rv0678"]
    assert name_change(g, g.lo - 11, "C", "A")[0] == ["c-11a"]
    anchor = RV0678_CDS[140]
    assert name_change(g, g.lo + 140, anchor, anchor + "C")[0] == ["141_ins_c"]
    two = RV0678_CDS[191:193]
    assert name_change(g, g.lo + 191, two, two[0])[0] == ["193_del_g"]  # GGGGGG run is left-aligned


@pytest.mark.parametrize("gene", ["Rv0678", "atpE", "pepQ", "mmpL5", "mmpS5"])
def test_indels_round_trip_on_both_strands(gene):
    """Insert / delete one base in genome order, then compare the DNA the returned name produces."""
    g = G[gene]
    step = max(1, len(g.cds) // 120)
    for c in range(5, len(g.cds) - 5, step):
        # genomic anchor = the base just before the change in genome order
        anchor_pos = pos_of(g, c + 1) if g.strand == "-" else pos_of(g, c)
        anchor = g.genomic[anchor_pos - g.g_lo]
        for x in "ACGT":
            names, _, why = name_change(g, anchor_pos, anchor, anchor + x)
            assert why is None, (gene, c, why)
            coding_x = x if g.strand == "+" else revcomp(x)
            assert apply_garc(g.cds, names[0]) == g.cds[:c] + coding_x + g.cds[c:], (gene, c, x, names)
        # delete the base after the anchor (coding base c+1 on +, coding base c on -)
        ref = g.genomic[anchor_pos - g.g_lo: anchor_pos + 2 - g.g_lo]
        names, _, why = name_change(g, anchor_pos, ref, ref[0])
        assert why is None
        gone = c if g.strand == "-" else c + 1               # 1-based coding base removed
        assert apply_garc(g.cds, names[0]) == g.cds[:gone - 1] + g.cds[gone:], (gene, c, names)


@pytest.mark.parametrize("gene", ["Rv0678", "atpE", "pepQ", "mmpL5", "mmpS5"])
def test_substitutions_translate_correctly_on_both_strands(gene):
    g = G[gene]
    for codon in range(2, min(60, len(g.cds) // 3 - 1)):
        ref_codon = g.cds[3 * codon - 3: 3 * codon]
        for i in range(3):
            for b in "ACGT":
                if b == ref_codon[i]:
                    continue
                pos = pos_of(g, 3 * codon - 3 + i + 1)
                ref_g = g.genomic[pos - g.g_lo]
                alt_g = b if g.strand == "+" else revcomp(b)
                names, syn, why = name_change(g, pos, ref_g, alt_g)
                assert why is None
                new = ref_codon[:i] + b + ref_codon[i + 1:]
                if CODON[new] == CODON[ref_codon]:
                    assert names == [] and syn == 1
                else:
                    assert names == [f"{CODON[ref_codon]}{codon}{CODON[new]}"]


def test_unsafe_changes_are_flagged_not_guessed():
    g = G["Rv0678"]
    assert "start codon" in name_change(g, g.lo, "G", "A")[2]
    assert "stop codon" in name_change(g, g.hi - 2, "T", "C")[2]
    wrong = "T" if RV0678_CDS[10] != "T" else "A"
    assert "does not match" in name_change(g, g.lo + 10, wrong, "G")[2]
    assert "complex" in name_change(g, g.lo + 30, RV0678_CDS[30:33], "T")[2]
    assert "plain A/C/G/T" in name_change(g, g.lo + 40, RV0678_CDS[40], "N")[2]


def vcf(records: list[str], samples=("S1",)) -> str:
    return HEADER.format("\t".join(samples)) + "\n".join(records) + "\n"


def test_multisample_genotype_and_frequency_rules():
    g = G["Rv0678"]
    anchor = RV0678_CDS[140]
    rec = f"NC_000962.3\t{g.lo + 140}\t.\t{anchor}\t{anchor}C\t60\tPASS\t.\tGT:AF"
    result = parse_vcf(vcf([rec + "\t1:0.95\t0:0.00\t.:.\t1:0.4"], ("A.bam", "B", "C", "D")))
    assert {r["sample_id"]: r["frs"] for r in result["rows"]} == {"A_bam": 0.95, "D": 0.4}
    assert result["sample_ids"] == ["A_bam", "B", "C", "D"]            # carriers-free samples are kept (called S)


def test_allele_depth_and_filters_and_foreign_contigs():
    g = G["Rv0678"]
    ref = RV0678_CDS[148]
    alt = "A" if ref != "A" else "C"
    rows = [
        f"NC_000962.3\t{g.lo + 148}\t.\t{ref}\t{alt}\t60\tPASS\t.\tGT:AD\t1:20,60",
        f"NC_000962.3\t{g.lo + 148}\t.\t{ref}\t{alt}\t60\tLowQual\t.\tGT:AD\t1:20,60",
        f"OTHER\t{g.lo + 148}\t.\t{ref}\t{alt}\t60\tPASS\t.\tGT\t1",
        "NC_000962.3\t5000\t.\tA\tG\t60\tPASS\t.\tGT\t1",
    ]
    out = parse_vcf(vcf(rows))
    rep = out["vcf_report"]
    assert (rep["filtered"], rep["other_reference"], rep["outside_target_genes"]) == (1, 1, 1)
    assert [r["frs"] for r in out["rows"]] == [0.75]


def test_chromosome_aliases_and_errors():
    g = G["Rv0678"]
    ref = RV0678_CDS[148]
    alt = "A" if ref != "A" else "C"
    chromosome = vcf([f"Chromosome\t{g.lo + 148}\t.\t{ref}\t{alt}\t60\tPASS\t.\tGT\t1"])
    assert len(parse_vcf(chromosome)["rows"]) == 1
    with pytest.raises(UploadError) as e:
        parse_vcf(vcf([f"chrX\t{g.lo + 148}\t.\t{ref}\t{alt}\t60\tPASS\t.\tGT\t1"]))
    assert "chromosome name" in str(e.value)
    bad = [f"NC_000962.3\t{g.lo + 148 + i}\t.\t{'A' if RV0678_CDS[148 + i] != 'A' else 'C'}\tG\t60\tPASS\t.\tGT\t1"
           for i in range(4)]
    with pytest.raises(UploadError):
        parse_vcf(vcf(bad))
    with pytest.raises(UploadError):
        parse_vcf("not a vcf\n")


def test_unnameable_variants_go_to_review_list():
    g = G["Rv0678"]
    ref3 = RV0678_CDS[30:33]
    out = parse_vcf(vcf([f"NC_000962.3\t{g.lo + 30}\t.\t{ref3}\tT\t60\tPASS\t.\tGT\t1",
                         f"NC_000962.3\t{g.lo + 40}\t.\t{RV0678_CDS[40]}\t<DEL>\t60\tPASS\t.\tGT\t1"]))
    assert out["rows"] == [] and len(out["needs_review"]) == 2
    assert {x["gene"] for x in out["needs_review"]} == {"Rv0678"}


def test_gzip_and_dispatch_from_importer():
    g = G["Rv0678"]
    anchor = RV0678_CDS[140]
    text = vcf([f"NC_000962.3\t{g.lo + 140}\t.\t{anchor}\t{anchor}C\t60\tPASS\t.\tGT:AF\t1:1.0"])
    for payload in (text.encode(), gzip.compress(text.encode())):
        parsed = detect_and_parse_upload(payload, "run1.vcf")
        assert parsed["format"] == "vcf"
        assert parsed["rows"] == [{"sample_id": "S1", "gene": "Rv0678", "mutation": "141_ins_c", "frs": 1.0}]


def test_pump_promoter_changes_are_not_reported():
    g = G["Rv0678"]
    out = parse_vcf(vcf([f"NC_000962.3\t{g.lo - 11}\t.\tC\tA\t60\tPASS\t.\tGT\t1"]))
    assert [(r["gene"], r["mutation"]) for r in out["rows"]] == [("Rv0678", "c-11a")]


def test_single_sample_unnameable_vcf_variant_reaches_result_page():
    from fastapi.testclient import TestClient

    g = G["Rv0678"]
    ref = g.cds[0]
    alt = next(base for base in "ACGT" if base != ref)
    payload = vcf([
        f"NC_000962.3\t{g.lo}\t.\t{ref}\t{alt}\t60\tPASS\t.\tGT\t1",
    ])
    with TestClient(app) as client:
        response = client.post("/review", data={"csv": payload, "filename": "review.vcf", "assay": "wgs"})

    assert response.status_code == 200
    assert "Send for lab test" in response.text
    assert "VCF variant needs manual review" in response.text
    assert "VCF variants requiring review" in response.text
    assert "start codon change" in response.text


def test_single_sample_vcf_opens_its_result_page():
    g = G["Rv0678"]
    ref = RV0678_CDS[140]
    payload = vcf([
        f"NC_000962.3\t{g.lo + 140}\t.\t{ref}\t{ref}C\t60\tPASS\t.\tGT:AF\t1:1.0",
    ], ("TEST7",))
    with TestClient(app) as client:
        response = client.post("/review", data={"csv": payload, "filename": "test7.vcf", "assay": "wgs"})

    assert response.status_code == 200
    assert response.history and response.history[0].status_code == 303
    assert response.url.path == "/result"
    assert response.url.params["sample_id"] == "TEST7"
    assert "Bedaquiline result" in response.text
    assert "TEST7" in response.text


def test_symbolic_deletion_is_flagged_on_final_result_not_scored():
    from fastapi.testclient import TestClient

    payload = vcf([
        "NC_000962.3\t779000\t.\tG\t<DEL>\t60\tPASS\t.\tGT:AF\t1:1.0",
    ])
    with TestClient(app) as client:
        response = client.post("/review", data={"csv": payload, "filename": "test6.vcf", "assay": "wgs"})

    assert response.status_code == 200
    assert "Send for lab test" in response.text
    assert "VCF variants requiring review" in response.text
    assert "symbolic or missing allele" in response.text
    assert "They were not scored" in response.text
    assert "Rv0678@779000" not in response.text


def test_multisample_vcf_review_state_is_scoped_to_affected_sample():
    from fastapi.testclient import TestClient

    g = G["Rv0678"]
    ref = g.cds[0]
    alt = next(base for base in "ACGT" if base != ref)
    payload = vcf([
        f"NC_000962.3\t{g.lo}\t.\t{ref}\t{alt}\t60\tPASS\t.\tGT\t1\t0",
    ], ("S_REVIEW", "S_CLEAR"))
    with TestClient(app) as client:
        queue = client.post("/queue", data={"csv": payload, "filename": "multi.vcf", "assay": "wgs"})
        review_link = re.search(r'href="(/result\?sample_id=S_REVIEW&amp;batch=[^"]+)"', queue.text)
        clear_link = re.search(r'href="(/result\?sample_id=S_CLEAR&amp;batch=[^"]+)"', queue.text)
        assert review_link and clear_link
        review = client.get(review_link[1].replace("&amp;", "&"))
        clear = client.get(clear_link[1].replace("&amp;", "&"))

    assert queue.status_code == 200
    assert review.status_code == 200
    assert clear.status_code == 200
    assert "VCF variants requiring review" in review.text
    assert "Send for lab test" in review.text
    assert "VCF variants requiring review" not in clear.text
    assert "Susceptible" in clear.text


def test_100_sample_vcf_end_to_end_under_a_minute():
    from pathlib import Path
    path = Path(__file__).resolve().parents[1] / "demo" / "synthetic_100_samples.vcf"
    if not path.exists():
        pytest.skip("run scripts/make_synthetic_vcf.py first")
    payload = path.read_bytes()
    with TestClient(app) as client:
        start = time.perf_counter()
        response = client.post("/queue", content=urlencode({"csv": payload.decode(), "assay": "wgs",
                                                            "filename": path.name}),
                               headers={"Content-Type": "application/x-www-form-urlencoded"})
        elapsed = time.perf_counter() - start
    assert response.status_code == 200 and "VCF reading summary" in response.text
    assert elapsed < 60
    counts = Counter(r["mutation"] for r in parse_vcf(payload)["rows"])
    assert counts["141_ins_c"] > 0 and counts["c-11a"] > 0


def test_pepq_and_rv0678_indels_align_between_vcf_and_catalogue():
    from discern.decision import Predictor

    pepq = G["pepQ"]
    # Coding base 150 insertion of 'c' sits in a C-homopolymer (archive stores pepQ@150_ins_c as R;
    # VCF left-aligns it to pepQ@149_ins_c). Verify VCF and CSV produce identical prediction and evidence.
    anchor_pos = pos_of(pepq, 151)
    anchor = pepq.genomic[anchor_pos - pepq.g_lo]
    rec = f"NC_000962.3\t{anchor_pos}\t.\t{anchor}\t{anchor}G\t60\tPASS\t.\tGT:AF\t1:1.0"
    parsed = parse_vcf(vcf([rec], samples=("PEPQ_VCF",)))
    assert parsed["rows"] == [{"sample_id": "PEPQ_VCF", "gene": "pepQ", "mutation": "149_ins_c", "frs": 1.0}]

    predictor = Predictor()
    from_vcf = predictor.predict([{"gene": "pepQ", "mutation": parsed["rows"][0]["mutation"], "frs": 1.0}])
    from_cat = predictor.predict([{"gene": "pepQ", "mutation": "150_ins_c", "frs": 1.0}])
    assert from_vcf["call"] == from_cat["call"] == "R"
    assert from_vcf["tier_a"]["variant_calls"][0]["variant"] == "pepQ@150_ins_c"
    assert from_vcf["evidence"] == from_cat["evidence"]
    assert from_vcf["model"] == from_cat["model"]

    # Equivalent archived Rv0678 aliases (1 carrier 137_ins_g vs 15 carriers 136_ins_g) also unify cleanly.
    rv_alias = predictor.predict([{"gene": "Rv0678", "mutation": "137_ins_g", "frs": 1.0}])
    rv_canon = predictor.predict([{"gene": "Rv0678", "mutation": "136_ins_g", "frs": 1.0}])
    assert rv_alias["tier_a"]["variant_calls"][0]["variant"] == "Rv0678@136_ins_g"
    assert rv_alias["evidence"] == rv_canon["evidence"]
    assert rv_alias["model"] == rv_canon["model"]


def test_ui_file_inputs_accept_compressed_vcf():
    with TestClient(app) as client:
        for route in ("/", "/queue"):
            html = client.get(route).text
            assert ".vcf.gz" in html
