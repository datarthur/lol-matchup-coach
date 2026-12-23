import http.client
import threading
from http.server import ThreadingHTTPServer

import pytest
import requests

from api import briefing as api
from src.rag.passages import get_passages
from tests.test_coach import GWEN, OLAF, YONE

URL = "/api/briefing?me=Gwen&enemy=Olaf&patch=16.24.1"


@pytest.fixture
def calls(monkeypatch):
    """Remplace Riot et Claude, et garde la liste des prompts envoyés."""
    prompts = []
    champions = {"Gwen": GWEN, "Olaf": OLAF, "Yone": YONE}
    monkeypatch.setattr(api, "get_version", lambda: "16.24.1")
    monkeypatch.setattr(api, "champions_of", lambda patch: champions)
    monkeypatch.setattr(api, "get_champion_detail", lambda champ_id, patch: champions[champ_id])
    monkeypatch.setattr(api, "generate_briefing", lambda prompt: prompts.append(prompt) or {"resume": "été"})
    return prompts


@pytest.fixture
def get(calls):
    server = ThreadingHTTPServer(("localhost", 0), api.handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def request(path):
        connection = http.client.HTTPConnection("localhost", server.server_port, timeout=5)
        connection.request("GET", path)
        response = connection.getresponse()
        return response.status, response.getheader("Cache-Control"), response.read().decode()

    yield request
    server.shutdown()


def test_briefing_is_returned_and_cached(get, calls):
    status, cache, body = get(URL)
    assert (status, body) == (200, '{"resume": "été"}')
    assert "s-maxage" in cache
    assert OLAF["enemy_tips"][0] in calls[0]


@pytest.mark.parametrize("path", [
    "/api/briefing",
    URL.replace("Olaf", "Inconnu"),
    URL.replace("Olaf", "Gwen"),
    URL.replace("16.24.1", "1.0.0"),
    URL + "&x=1",
    "/api/briefing?enemy=Olaf&me=Gwen&patch=16.24.1",
])
def test_bad_requests_never_reach_claude(get, calls, path):
    status, cache, _ = get(path)
    assert (status, cache, calls) == (400, "no-store", [])


@pytest.mark.parametrize("error", [requests.ConnectionError(), ValueError("tronqué"), TypeError("clé absente")])
def test_failures_are_not_cached(get, monkeypatch, error):
    def fail(prompt):
        raise error

    monkeypatch.setattr(api, "generate_briefing", fail)
    status, cache, _ = get(URL)
    assert (status, cache) == (502, "no-store")


def test_passages_only_concern_this_matchup():
    assert get_passages(GWEN, OLAF) == GWEN["ally_tips"] + OLAF["enemy_tips"]
    darius = {"id": "Darius", "enemy_tips": []}
    wukong = {"id": "MonkeyKing", "ally_tips": []}
    assert len(get_passages(wukong, darius)) == 2
