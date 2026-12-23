"""Cache des briefings, un dossier par patch et par version du prompt."""
import json
from pathlib import Path

CACHE_DIR = Path(__file__).parent / "cache"

# À augmenter quand le prompt ou le schéma change : les anciens briefings sont ignorés
PROMPT_VERSION = 2


def _path(champion, enemy, version):
    patch = ".".join(version.split(".")[:2])  # 16.24.1 -> 16.24
    return CACHE_DIR / f"{patch}-v{PROMPT_VERSION}" / f"{champion}_vs_{enemy}.json"


def get_cached_matchup(champion, enemy, version):
    path = _path(champion, enemy, version)
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return None


def save_to_cache(champion, enemy, version, briefing):
    path = _path(champion, enemy, version)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(briefing, ensure_ascii=False, indent=2), encoding="utf-8")
