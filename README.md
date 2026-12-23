# LoL Matchup Coach

Choisis ton champion et celui d'en face : l'app lit leurs sorts dans les données officielles du patch en cours, puis Claude rédige un briefing de lane.

**[Tester l'app en ligne](https://lol-matchup-coach.streamlit.app)**

![Écran de l'app : Gwen contre Darius, avec les sorts des deux champions](docs/apercu.jpg)

## Ce que contient un briefing

- le matchup en une ou deux phrases ;
- les moments forts de la partie, avec le champion avantagé à chaque étape ;
- les fenêtres pour engager ;
- les sorts adverses à surveiller, avec leur délai de récupération ;
- trois conseils concrets.

Un second onglet affiche les sorts des deux champions, sans appel à l'IA.

## Comment ça marche

```mermaid
flowchart LR
    A[Choix du matchup] --> B{Déjà en cache<br/>pour ce patch ?}
    B -- oui --> G[Briefing affiché]
    B -- non --> C[Sorts des 2 champions<br/>Riot Data Dragon]
    B -- non --> D[Conseils et notes<br/>ChromaDB]
    C --> E[Prompt]
    D --> E
    E --> F[Claude<br/>réponse en JSON]
    F --> G
```

1. **Les sorts sont envoyés tels quels.** On sait toujours quels sorts comptent dans un matchup : pas besoin de les chercher, ils vont directement dans le prompt.
2. **La recherche sémantique sert aux conseils.** ChromaDB contient les conseils officiels de Riot et les notes de [`knowledge/notes.json`](knowledge/notes.json). Un filtre garde ceux du matchup, puis les plus proches sont retenus.
3. **La réponse suit un schéma JSON.** L'interface affiche donc toujours les mêmes sections, avec les bonnes icônes.
4. **Le cache est rangé par patch.** Un nouveau patch ne réutilise pas un briefing écrit pour l'ancien.

## Stack

Python 3.13, Streamlit, ChromaDB, sentence-transformers (`all-MiniLM-L6-v2`), API Claude (Sonnet), Riot Data Dragon, pytest.

## Lancer le projet

Il faut Python 3.13 et une [clé API Anthropic](https://console.anthropic.com).

```bash
git clone https://github.com/datarthur/lol-matchup-coach.git
cd lol-matchup-coach
python3 -m venv venv
source venv/bin/activate        # Windows : venv\Scripts\activate
pip install -r requirements.txt
echo "ANTHROPIC_API_KEY=ta_clé_ici" > .env
streamlit run app.py
```

En ligne de commande : `python main.py Darius Mordekaiser`

Pour changer de modèle, ajoute `CLAUDE_MODEL` dans `.env`.

Les tests n'appellent ni Riot ni Claude :

```bash
pip install pytest
python -m pytest
```

## Version web (Vercel)

Une nouvelle version sans Streamlit, plus rapide à ouvrir, se trouve dans `public/` (la page) et `api/briefing.py` (l'appel à Claude).

- La page lit les champions directement chez Riot. Seule la rédaction du briefing passe par le serveur, qui garde la clé API.
- Un matchup n'a qu'une dizaine de conseils possibles : ils sont tous envoyés à Claude, sans base vectorielle.
- Vercel garde une copie des briefings déjà rédigés, séparée pour chaque patch.

En local, avec `ANTHROPIC_API_KEY` dans `.env` :

```bash
pip install -r api/requirements.txt
python dev.py        # http://localhost:8000
```

Pour la mettre en ligne : importer le dépôt sur [Vercel](https://vercel.com/new) et ajouter la variable `ANTHROPIC_API_KEY`. Aucun autre réglage n'est nécessaire.

## Ajouter une note

Ajoute une entrée dans `knowledge/notes.json`. `champion` est celui que tu joues, `opponent` celui que tu affrontes, et `null` veut dire « n'importe lequel ». Les noms sont ceux de Riot (`MonkeyKing` pour Wukong).

```json
{"champion": null, "opponent": "Darius", "text": "Darius est vulnérable quand il n'a plus son E."}
```

## Limites

- Le briefing est rédigé par une IA : il peut contenir des erreurs de jugement.
- Riot ne publie pas de conseils pour une vingtaine de champions, surtout les plus récents. Leurs briefings reposent sur les sorts et les notes.
- L'app n'utilise pas de statistiques de victoire et ne recommande ni objets ni runes.
- Chaque nouveau briefing consomme des crédits API.

## Pistes

- Enrichir les notes de matchup
- Choix du rôle
- Statistiques de matchup

---

Projet personnel. League of Legends est une marque de Riot Games, Inc. Ce projet n'est pas affilié à Riot Games.
