"""Trois vrais champions, enregistrés pour tester sans appeler Riot."""
import json
from pathlib import Path

from src.champions import parse_champion

RAW = json.loads((Path(__file__).parent / "fixtures" / "champions.json").read_text(encoding="utf-8"))
GWEN, OLAF, YONE = (parse_champion(RAW[name]) for name in ("Gwen", "Olaf", "Yone"))
