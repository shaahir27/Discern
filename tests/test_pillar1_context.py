"""Pillar 1 context is opt-in, descriptive and cannot move a call, score, warning or queue position."""
import copy
import json
import re
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from discern.api.app import app
from discern.decision import Predictor
from discern.pillar1_context import Pillar1Context
from discern.research import BANNER

PROFILES = {
    "c11a": [{"gene": "Rv0678", "mutation": "c-11a", "frs": 1.0}],
    "pepq_missense": [{"gene": "pepQ", "mutation": "G197R", "frs": 1.0}],
    "driver": [{"gene": "Rv0678", "mutation": "141_ins_c", "frs": 1.0}],
    "driver_plus_c11a": [{"gene": "Rv0678", "mutation": "141_ins_c", "frs": 1.0},
                         {"gene": "Rv0678", "mutation": "c-11a", "frs": 1.0}],
    "atpe_missense": [{"gene": "atpE", "mutation": "A63P", "frs": 1.0}],
    "empty": [],
}


@pytest.fixture(scope="module")
def pair(tmp_path_factory):
    base = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
    on = copy.deepcopy(base)
    on.setdefault("enhanced", {})["pillar1_context"] = True
    path = tmp_path_factory.mktemp("cfg") / "config_on.yaml"
    path.write_text(yaml.safe_dump(on), encoding="utf-8")
    return Predictor(), Predictor(config_path=path)


def _strip(result):
    out = copy.deepcopy(result)
    for card in out["evidence"]:
        card.pop("pillar1_context", None)
    return json.dumps(out, sort_keys=True, default=str)


def test_the_default_predictor_carries_no_context():
    assert Predictor().pillar1 is None
    for variants in PROFILES.values():
        assert all("pillar1_context" not in card for card in Predictor().predict(variants)["evidence"])


@pytest.mark.parametrize("name", sorted(PROFILES))
def test_turning_context_on_changes_nothing_but_the_cards(pair, name):
    off, on = pair
    assert _strip(on.predict(PROFILES[name], sample_id="S1")) == _strip(off.predict(PROFILES[name], sample_id="S1"))


def test_c11a_is_described_as_a_modifier_candidate(pair):
    _, on = pair
    card = next(c for c in on.predict(PROFILES["c11a"])["evidence"] if c["variant"] == "Rv0678@c-11a")
    context = card["pillar1_context"]
    assert context["acts_on_call"] is False
    assert [n["kind"] for n in context["notes"]] == ["modifier_candidate"]
    assert "dilutions lower" in context["notes"][0]["text"]


def test_pepq_missense_is_described_without_supporting_a_susceptible_call(pair):
    _, on = pair
    result = on.predict(PROFILES["pepq_missense"])
    card = next(c for c in result["evidence"] if c["variant"] == "pepQ@G197R")
    kinds = [n["kind"] for n in card["pillar1_context"]["notes"]]
    assert "held_out_low_resistance_class" in kinds
    assert "does not support a susceptible call" in " ".join(n["text"] for n in card["pillar1_context"]["notes"])
    assert result["call"] != "S" or result["call"] == Predictor().predict(PROFILES["pepq_missense"])["call"]


def test_a_strong_driver_gets_no_context(pair):
    _, on = pair
    card = next(c for c in on.predict(PROFILES["driver"])["evidence"] if c["variant"] == "Rv0678@141_ins_c")
    assert "pillar1_context" not in card


def test_missing_parameters_file_means_no_context(tmp_path):
    assert Pillar1Context.load(tmp_path / "absent.json") is None


def test_the_parameters_file_names_its_sources_and_stays_descriptive():
    params = json.loads(Path("models/transport/parameters.json").read_text(encoding="utf-8"))
    assert "never changes a call" in params["use"]
    assert set(params["source_reports"]) >= {"p1_c11a", "p1_demotion", "p1_lineage", "p1_coverage"}
    assert all(len(h) == 64 for h in params["source_reports"].values())


def _result_page(client, predictor_in_use, csv_text):
    client.app.state.predictor = predictor_in_use
    queue = client.post("/queue", data={"csv": csv_text})
    assert queue.status_code == 200
    link = re.search(r'href="(/result\?sample_id=C11A[^"]*)"', queue.text)
    assert link
    page = client.get(link[1].replace("&amp;", "&"))
    assert page.status_code == 200
    return page.text


def test_result_page_shows_the_note_only_when_the_flag_is_on(pair):
    off, on = pair
    csv_text = "sample_id,gene,mutation,frs\nC11A,Rv0678,c-11a,1.0\n"
    with TestClient(app) as client:
        shown = _result_page(client, on, csv_text)
        hidden = _result_page(client, off, csv_text)
    assert "It does not change the call or the queue order." in shown
    assert "It does not change the call or the queue order." not in hidden
    assert BANNER in shown
    assert "dilutions lower" in shown


def test_context_text_avoids_forbidden_claims(pair):
    _, on = pair
    banned = ("validated in hospitals", "works on indian", "diagnos", "recommend", "saves money",
              "predicts new variants", "more accurate than", "susceptible call is supported")
    texts = [
        note["text"].lower()
        for variants in PROFILES.values()
        for card in on.predict(variants)["evidence"]
        for note in card.get("pillar1_context", {}).get("notes", [])
    ]
    assert texts
    for phrase in banned:
        assert not any(phrase in text for text in texts)
