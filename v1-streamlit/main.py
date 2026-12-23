"""Test en ligne de commande : python main.py Darius Mordekaiser"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))  # pour utiliser le dossier src commun

from cache import get_cached_matchup, save_to_cache
from knowledge_base import create_knowledge_base, search_matchup

from src.champions import get_champion_detail, get_version
from src.coach import build_prompt, generate_briefing

champion, enemy = sys.argv[1:3] if len(sys.argv) > 2 else ("Darius", "Mordekaiser")
version = get_version()

briefing = get_cached_matchup(champion, enemy, version)
if briefing is None:
    me = get_champion_detail(champion, version)
    opponent = get_champion_detail(enemy, version)
    passages = search_matchup(create_knowledge_base(), me, opponent)
    briefing = generate_briefing(build_prompt(me, opponent, passages, version))
    save_to_cache(champion, enemy, version, briefing)

print(json.dumps(briefing, ensure_ascii=False, indent=2))
