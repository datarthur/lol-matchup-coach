import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from chromadb import EmbeddingFunction

from src.data.champions import clean_text, parse_champion
from src.engine import cache
from src.engine.coach import BRIEFING_SCHEMA, build_prompt, generate_briefing
from src.rag.knowledge_base import create_knowledge_base, search_matchup

RAW = json.loads((Path(__file__).parent / "fixtures" / "champions.json").read_text(encoding="utf-8"))
GWEN, OLAF, YONE = (parse_champion(RAW[name]) for name in ("Gwen", "Olaf", "Yone"))


class FakeEmbedding(EmbeddingFunction):
    """Évite de télécharger le modèle d'embeddings pendant les tests."""

    def __init__(self):
        pass

    def __call__(self, texts):
        return [[b / 255 for b in hashlib.sha256(t.encode()).digest()] for t in texts]


@pytest.fixture
def collection(tmp_path):
    notes = [
        {"champion": "Gwen", "opponent": "Olaf", "text": "note du matchup"},
        {"champion": "Gwen", "opponent": "Darius", "text": "note d'un autre matchup"},
        {"champion": None, "opponent": "Olaf", "text": "note contre Olaf"},
    ]
    path = tmp_path / "notes.json"
    path.write_text(json.dumps(notes), encoding="utf-8")
    return create_knowledge_base(FakeEmbedding(), path)


def test_clean_text():
    assert clean_text("Une <b>ruée</b>.<br><br>Puis&nbsp;stop") == "Une ruée . Puis stop"


def test_kit_has_passive_and_four_spells():
    assert [a["key"] for a in GWEN["abilities"]] == ["Passif", "Q", "W", "E", "R"]


def test_prompt_contains_both_kits_and_passages():
    prompt = build_prompt(GWEN, OLAF, ["un passage"], "16.24.1")
    for champion in (GWEN, OLAF):
        for ability in champion["abilities"]:
            assert ability["description"] in prompt
    assert "un passage" in prompt


def test_search_only_returns_this_matchup(collection):
    found = search_matchup(collection, GWEN, OLAF, n_results=50)
    expected = {"note du matchup", "note contre Olaf", *GWEN["ally_tips"], *OLAF["enemy_tips"]}
    assert set(found) == expected
    assert len(found) == len(expected)


def test_search_twice_does_not_duplicate(collection):
    first = search_matchup(collection, GWEN, OLAF, n_results=50)
    assert search_matchup(collection, GWEN, OLAF, n_results=50) == first


def test_champion_without_official_tips(collection):
    assert YONE["enemy_tips"] == []
    assert set(search_matchup(collection, GWEN, YONE, n_results=50)) == set(GWEN["ally_tips"])


def test_cache_is_separate_per_patch(tmp_path, monkeypatch):
    monkeypatch.setattr(cache, "CACHE_DIR", tmp_path)
    cache.save_to_cache("Gwen", "Olaf", "16.24.1", {"resume": "été"})
    assert cache.get_cached_matchup("Gwen", "Olaf", "16.24.1") == {"resume": "été"}
    assert cache.get_cached_matchup("Gwen", "Olaf", "16.25.1") is None
    assert cache.get_cached_matchup("Olaf", "Gwen", "16.24.1") is None


def fake_client(text, stop_reason="end_turn"):
    calls = []

    def create(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(
            stop_reason=stop_reason, content=[SimpleNamespace(type="text", text=text)]
        )

    return SimpleNamespace(messages=SimpleNamespace(create=create)), calls


def test_generate_briefing_asks_for_the_schema():
    client, calls = fake_client('{"resume": "ok"}')
    assert generate_briefing("prompt", client) == {"resume": "ok"}
    assert calls[0]["output_config"]["format"]["schema"] is BRIEFING_SCHEMA


def test_truncated_answer_is_rejected():
    client, _ = fake_client('{"resume": "o', stop_reason="max_tokens")
    with pytest.raises(ValueError):
        generate_briefing("prompt", client)
