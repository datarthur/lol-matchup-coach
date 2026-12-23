"""Étape 1 : les sorts et conseils officiels des champions (Riot Data Dragon)."""
import html
import re

import requests

DDRAGON = "https://ddragon.leagueoflegends.com"
LANG = "fr_FR"
KEYS = ["Q", "W", "E", "R"]


def _get_json(path):
    response = requests.get(f"{DDRAGON}/{path}", timeout=10)
    response.raise_for_status()
    return response.json()


def clean_text(text):
    """Enlève les balises HTML des textes de Riot."""
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def get_version():
    """Dernier patch publié, par exemple 16.24.1."""
    return _get_json("api/versions.json")[0]


def get_champions(version):
    """Dictionnaire {id Riot: nom affiché}, trié par nom.

    L'id sert aux URL (MonkeyKing), le nom à l'affichage (Wukong).
    """
    data = _get_json(f"cdn/{version}/data/{LANG}/champion.json")["data"]
    names = {champ_id: champ["name"] for champ_id, champ in data.items()}
    return dict(sorted(names.items(), key=lambda item: item[1]))


def get_champion_detail(champ_id, version):
    """Kit complet d'un champion : passif, sorts et conseils officiels."""
    raw = _get_json(f"cdn/{version}/data/{LANG}/champion/{champ_id}.json")
    return parse_champion(raw["data"][champ_id])


def parse_champion(raw):
    abilities = [{
        "key": "Passif",
        "name": raw["passive"]["name"],
        "description": clean_text(raw["passive"]["description"]),
        "cooldown": None,
        "image": f"passive/{raw['passive']['image']['full']}",
    }]
    for key, spell in zip(KEYS, raw["spells"]):
        abilities.append({
            "key": key,
            "name": clean_text(spell["name"]),
            "description": clean_text(spell["description"]),
            # Data Dragon renvoie "0" quand le délai dépend d'un autre système
            "cooldown": spell["cooldownBurn"] if spell["cooldownBurn"] != "0" else None,
            "image": f"spell/{spell['image']['full']}",
        })
    return {
        "id": raw["id"],
        "name": raw["name"],
        "title": raw["title"],
        "abilities": abilities,
        # certains champions n'ont pas de conseils officiels : listes vides
        "ally_tips": [clean_text(tip) for tip in raw["allytips"]],
        "enemy_tips": [clean_text(tip) for tip in raw["enemytips"]],
    }


def icon_url(image, version):
    return f"{DDRAGON}/cdn/{version}/img/{image}"


def splash_url(champ_id):
    return f"{DDRAGON}/cdn/img/champion/splash/{champ_id}_0.jpg"
