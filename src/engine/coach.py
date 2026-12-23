"""Construction du prompt et appel à Claude."""
import json
import os

from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()

DEFAULT_MODEL = "claude-sonnet-4-6"

# À augmenter quand le prompt ou le schéma change : les anciens briefings sont ignorés
PROMPT_VERSION = 2


def _object(**properties):
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


TEXT = {"type": "string"}
TEXT_LIST = {"type": "array", "items": TEXT}

BRIEFING_SCHEMA = _object(
    resume=TEXT,
    power_spikes={"type": "array", "items": _object(
        moment=TEXT,
        avantage={"type": "string", "enum": ["moi", "ennemi", "égal"]},
        explication=TEXT,
    )},
    quand_engager=TEXT_LIST,
    sorts_a_surveiller={"type": "array", "items": _object(
        touche={"type": "string", "enum": ["Passif", "Q", "W", "E", "R"]},
        conseil=TEXT,
    )},
    tips=TEXT_LIST,
)


def format_kit(champion):
    lines = [f"### {champion['name']}"]
    for ability in champion["abilities"]:
        cooldown = f" (délai : {ability['cooldown']} s)" if ability["cooldown"] else ""
        lines.append(f"- {ability['key']} « {ability['name']} »{cooldown} : {ability['description']}")
    return "\n".join(lines)


def build_prompt(me, enemy, passages, version):
    notes = "\n".join(f"- {p}" for p in passages) or "- (aucun passage pour ce matchup)"
    return f"""Tu es un coach League of Legends. Prépare un briefing de phase de lane pour un \
joueur de {me['name']} qui affronte {enemy['name']}.

## Sorts officiels (patch {version})
{format_kit(me)}

{format_kit(enemy)}

## Passages de la base de connaissances
{notes}

## Consignes
- Les sorts et passages ci-dessus font foi : si tes souvenirs les contredisent, suis-les.
- N'invente ni dégâts, ni pourcentages, ni taux de victoire.
- Les conseils ne doivent pas se contredire entre eux.
- resume : 1 à 2 phrases.
- power_spikes : 3 ou 4 moments clés ; "moi" désigne {me['name']}, "ennemi" désigne {enemy['name']}.
- quand_engager : 3 fenêtres précises.
- sorts_a_surveiller : 2 à 4 sorts de {enemy['name']}, sans répéter leur nom.
- tips : 3 conseils concrets.
- Écris en français, tutoie le joueur, phrases courtes, sans Markdown."""


def generate_briefing(prompt, client=None):
    """Appelle Claude et renvoie un dictionnaire conforme à BRIEFING_SCHEMA."""
    client = client or Anthropic()
    message = client.messages.create(
        model=os.getenv("CLAUDE_MODEL", DEFAULT_MODEL),
        max_tokens=2500,
        messages=[{"role": "user", "content": prompt}],
        output_config={"format": {"type": "json_schema", "schema": BRIEFING_SCHEMA}},
    )
    if message.stop_reason != "end_turn":
        raise ValueError(f"Réponse incomplète de Claude ({message.stop_reason})")
    return json.loads(next(block.text for block in message.content if block.type == "text"))
