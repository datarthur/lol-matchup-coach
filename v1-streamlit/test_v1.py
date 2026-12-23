import hashlib
import json
import sys
from pathlib import Path

import pytest
from chromadb import EmbeddingFunction

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[1])]

import cache
from knowledge_base import create_knowledge_base, search_matchup

from tests.champions import GWEN, OLAF, YONE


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
