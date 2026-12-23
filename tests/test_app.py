from types import SimpleNamespace

import pytest

from src.champions import clean_text
from src.coach import BRIEFING_SCHEMA, build_prompt, generate_briefing
from src.passages import get_passages
from tests.champions import GWEN, OLAF


def test_clean_text():
    assert clean_text("Une <b>ruée</b>.<br><br>Puis&nbsp;stop") == "Une ruée . Puis stop"


def test_kit_has_passive_and_four_spells():
    assert [a["key"] for a in GWEN["abilities"]] == ["Passif", "Q", "W", "E", "R"]


def test_passages_only_concern_this_matchup():
    assert get_passages(GWEN, OLAF) == GWEN["ally_tips"] + OLAF["enemy_tips"]
    darius = {"id": "Darius", "enemy_tips": []}
    wukong = {"id": "MonkeyKing", "ally_tips": []}
    assert len(get_passages(wukong, darius)) == 2


def test_prompt_contains_both_kits_and_passages():
    prompt = build_prompt(GWEN, OLAF, ["un passage"], "16.24.1")
    for champion in (GWEN, OLAF):
        for ability in champion["abilities"]:
            assert ability["description"] in prompt
    assert "un passage" in prompt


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
