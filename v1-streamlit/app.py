import sys
from html import escape
from pathlib import Path

import requests
import streamlit as st
from anthropic import AnthropicError

sys.path.insert(0, str(Path(__file__).parents[1]))  # pour utiliser le dossier src commun

from cache import get_cached_matchup, save_to_cache
from knowledge_base import create_knowledge_base, search_matchup

from src.champions import (
    get_champion_detail,
    get_champions,
    get_version,
    icon_url,
    splash_url,
)
from src.coach import build_prompt, generate_briefing

st.set_page_config(page_title="LoL Matchup Coach", page_icon="⚔️", layout="wide")

# bleu = mon champion, rouge = l'adversaire, comme les deux équipes en jeu
st.html("""<style>
.block-container {max-width: 1060px; padding-top: 3.5rem;}
.versus {display: grid; grid-template-columns: 1fr 1fr; gap: 4px; margin: .5rem 0 1rem;}
.side {position: relative; height: 270px; background-size: cover; background-position: 50% 18%;}
.side.me {border-bottom: 4px solid #4aa3df;}
.side.enemy {border-bottom: 4px solid #e2574c;}
.side .who {position: absolute; inset: auto 0 0 0; padding: 3rem 1rem .7rem;
  background: linear-gradient(transparent, rgba(10,13,18,.92));}
.side.enemy .who {text-align: right;}
.side b {display: block; font: 700 2.2rem/1 "Barlow Condensed", "Source Sans", sans-serif; color: #fff;}
.side span {color: #c9d1da; font-size: .95rem;}
.spell {display: grid; grid-template-columns: 48px 1fr; gap: .8rem; padding: .7rem 0;
  border-bottom: 1px solid #2a333f;}
.spell img {width: 48px; height: 48px; border-radius: 4px;}
.spell p {margin: .15rem 0 0; font-size: .92rem; line-height: 1.45; color: #c9d1da;}
.spell small {color: #9aa6b3;}
.spike {display: grid; grid-template-columns: 8.5rem 1fr; gap: 1rem; padding: .6rem .9rem;
  margin-bottom: 4px; background: #1b222c; border-left: 4px solid #7d8895;}
.spike.moi {border-color: #4aa3df;}
.spike.ennemi {border-color: #e2574c;}
.spike small {display: block; color: #9aa6b3;}
@media (max-width: 640px) {
  .side {height: 190px;} .side b {font-size: 1.5rem;}
  .spike {grid-template-columns: 1fr; gap: .2rem;}
}
</style>""")


@st.cache_data(ttl=3600, show_spinner=False)
def load_champions():
    version = get_version()
    return version, get_champions(version)


@st.cache_data(show_spinner=False)
def load_detail(champ_id, version):
    return get_champion_detail(champ_id, version)


@st.cache_resource(show_spinner=False)
def load_knowledge_base():
    return create_knowledge_base()


def show_spell(ability, text):
    cooldown = f" <small>· {escape(ability['cooldown'])} s</small>" if ability["cooldown"] else ""
    st.html(
        f'<div class="spell"><img src="{icon_url(ability["image"], version)}" alt="">'
        f'<div><b>{ability["key"]} · {escape(ability["name"])}</b>{cooldown}'
        f"<p>{escape(text)}</p></div></div>"
    )


def show_briefing(briefing, me, enemy):
    st.subheader("En bref")
    st.write(briefing["resume"])

    st.subheader("Qui est fort, et quand")
    labels = {"moi": f"Avantage {me['name']}", "ennemi": f"Avantage {enemy['name']}", "égal": "Égalité"}
    st.html("".join(
        f'<div class="spike {spike["avantage"]}"><div><b>{escape(spike["moment"])}</b>'
        f'<small>{escape(labels[spike["avantage"]])}</small></div>'
        f'<div>{escape(spike["explication"])}</div></div>'
        for spike in briefing["power_spikes"]
    ))

    left, right = st.columns(2, gap="large")
    with left:
        st.subheader("Quand engager")
        for window in briefing["quand_engager"]:
            st.markdown(f"- {window}")
        st.subheader("À retenir")
        for i, tip in enumerate(briefing["tips"], 1):
            st.markdown(f"{i}. {tip}")
    with right:
        st.subheader(f"Sorts de {enemy['name']} à surveiller")
        by_key = {ability["key"]: ability for ability in enemy["abilities"]}
        for spell in briefing["sorts_a_surveiller"]:
            show_spell(by_key[spell["touche"]], spell["conseil"])


st.title("LoL Matchup Coach")
st.write("Choisis ton matchup : l'app lit les sorts du patch en cours et prépare ton briefing de lane.")

try:
    version, champions = load_champions()
except requests.RequestException:
    st.error("Les serveurs de Riot ne répondent pas. Réessaie dans quelques minutes.")
    st.stop()

ids = list(champions)
col1, col2 = st.columns(2)
my_id = col1.selectbox("Ton champion", ids, index=ids.index("Gwen"), format_func=champions.get)
enemy_id = col2.selectbox("Champion ennemi", ids, index=ids.index("Darius"), format_func=champions.get)

if my_id == enemy_id:
    st.warning("Choisis deux champions différents.")
    st.stop()

try:
    me, enemy = load_detail(my_id, version), load_detail(enemy_id, version)
except requests.RequestException:
    st.error("Impossible de charger ces champions chez Riot. Réessaie dans quelques minutes.")
    st.stop()

st.html('<div class="versus">' + "".join(
    f'<div class="side {side}" style="background-image:url({splash_url(champ["id"])})">'
    f'<div class="who"><b>{escape(champ["name"])}</b><span>{escape(champ["title"])}</span></div></div>'
    for side, champ in (("me", me), ("enemy", enemy))
) + "</div>")

briefing_tab, spells_tab = st.tabs(["Briefing", "Sorts des deux champions"])

with briefing_tab:
    briefing = get_cached_matchup(my_id, enemy_id, version)
    if briefing is None and st.button("Générer le briefing", type="primary"):
        try:
            with st.spinner("Lecture des sorts et rédaction du briefing..."):
                passages = search_matchup(load_knowledge_base(), me, enemy)
                briefing = generate_briefing(build_prompt(me, enemy, passages, version))
                save_to_cache(my_id, enemy_id, version, briefing)
        except (AnthropicError, ValueError, TypeError):
            # TypeError : le SDK Anthropic la lève quand la clé API est absente
            st.error("Le briefing n'a pas pu être généré. Réessaie dans un instant.")
    if briefing:
        show_briefing(briefing, me, enemy)
        st.caption("Rédigé par une IA à partir des sorts officiels : elle peut se tromper.")

with spells_tab:
    for column, champ in zip(st.columns(2, gap="large"), (me, enemy)):
        with column:
            st.subheader(champ["name"])
            for ability in champ["abilities"]:
                show_spell(ability, ability["description"])

st.caption(
    f"Données : Riot Data Dragon, patch {version}. "
    "Projet personnel, non affilié à Riot Games."
)
