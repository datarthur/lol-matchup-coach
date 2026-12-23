"""GET /api/briefing?me=Gwen&enemy=Darius&patch=16.24.1

La clé Anthropic reste ici, côté serveur : la page web ne la voit jamais.
"""
import json
import sys
from functools import lru_cache
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

import requests
from anthropic import AnthropicError

sys.path.insert(0, str(Path(__file__).parents[1]))

from src.data.champions import get_champion_detail, get_champions, get_version
from src.engine.coach import build_prompt, generate_briefing
from src.rag.passages import get_passages

# Vercel garde une copie de chaque briefing jusqu'à 30 jours, pour ne pas repayer Claude
# à chaque visite. Le patch est dans l'adresse : un nouveau patch donne un nouveau briefing.
CACHE_OK = "public, max-age=0, s-maxage=2592000"

champions_of = lru_cache(maxsize=2)(get_champions)


class BadRequest(Exception):
    pass


def read_matchup(url):
    """Lit et vérifie les paramètres. Une seule écriture possible par matchup,
    sinon on pourrait contourner le cache et faire payer des appels inutiles."""
    query = urlsplit(url).query
    params = parse_qs(query)
    try:
        me, enemy, patch = (params[key][0] for key in ("me", "enemy", "patch"))
    except KeyError:
        raise BadRequest("Il manque un champion ou le patch.") from None
    if query != urlencode({"me": me, "enemy": enemy, "patch": patch}):
        raise BadRequest("Adresse invalide.")
    if patch != get_version():
        raise BadRequest("Un nouveau patch vient de sortir. Recharge la page.")
    champions = champions_of(patch)
    if me not in champions or enemy not in champions or me == enemy:
        raise BadRequest("Ce matchup n'existe pas.")
    return me, enemy, patch


def create_briefing(url):
    my_id, enemy_id, patch = read_matchup(url)
    me, enemy = get_champion_detail(my_id, patch), get_champion_detail(enemy_id, patch)
    return generate_briefing(build_prompt(me, enemy, get_passages(me, enemy), patch))


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            self.reply(200, create_briefing(self.path), CACHE_OK)
        except BadRequest as error:
            self.reply(400, {"error": str(error)})
        except requests.RequestException as error:
            print(f"Riot : {type(error).__name__}")
            self.reply(502, {"error": "Les serveurs de Riot ne répondent pas. Réessaie dans quelques minutes."})
        except (AnthropicError, ValueError, TypeError) as error:
            # TypeError : le SDK Anthropic la lève quand la clé API est absente
            print(f"Claude : {type(error).__name__} : {error}")
            self.reply(502, {"error": "Le briefing n'a pas pu être rédigé. Réessaie dans un instant."})

    def reply(self, status, body, cache="no-store"):
        data = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", cache)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
