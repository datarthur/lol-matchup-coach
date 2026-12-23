"""Choix des passages utiles à un matchup, sans base vectorielle.

Un matchup n'a qu'une dizaine de passages possibles : on les envoie tous à Claude,
un classement par similarité n'apporterait rien.
"""
import json
from pathlib import Path

NOTES_PATH = Path(__file__).parents[2] / "knowledge" / "notes.json"


def get_passages(me, enemy, notes_path=NOTES_PATH):
    """Notes du matchup, puis conseils officiels de Riot pour et contre."""
    notes = json.loads(Path(notes_path).read_text(encoding="utf-8"))
    matching = [
        note["text"] for note in notes
        if note["champion"] in (None, me["id"]) and note["opponent"] in (None, enemy["id"])
    ]
    return matching + me["ally_tips"] + enemy["enemy_tips"]
