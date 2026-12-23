# LoL Matchup Coach

Choisis ton champion et celui d'en face : l'app lit leurs sorts dans les données officielles du patch en cours, puis Claude rédige un briefing de lane.

**[Tester l'app en ligne](https://lol-matchup-coach-dun.vercel.app)**

![LoL Matchup Coach sur ordinateur et sur téléphone](docs/apercu.jpg)

## Ce que contient un briefing

- le matchup en une ou deux phrases ;
- les moments forts de la partie, avec le champion avantagé à chaque étape ;
- les fenêtres pour engager ;
- les sorts adverses à surveiller, avec leur délai de récupération ;
- trois conseils concrets.

Les sorts des deux champions sont comparés sous le briefing, sans appel à l'IA.

## Comment ça marche

```mermaid
flowchart LR
    A[Choix du matchup] --> B[1. Sorts officiels<br/>champions.py]
    B --> C[2. Conseils du matchup<br/>passages.py]
    C --> D[3. Rédaction par Claude<br/>coach.py]
    D --> E[Briefing affiché]
```

1. **Les sorts.** L'app récupère les sorts des deux champions dans les données officielles de Riot, pour le patch en cours.
2. **Les conseils.** Elle ajoute les conseils de Riot et mes notes qui concernent ce matchup.
3. **La rédaction.** Claude reçoit le tout et répond dans un format fixe (JSON), que la page met en forme.

La clé API reste côté serveur. Vercel garde une copie des briefings déjà rédigés, séparée pour chaque patch.

## Organisation du projet

| Dossier | Contenu |
|---|---|
| `public/` | La page web : HTML, CSS et JavaScript |
| `api/` | Le serveur, qui reçoit la demande de briefing |
| `src/` | Les trois étapes : sorts, conseils, rédaction |
| `knowledge/` | Mes notes de matchup |
| `tests/` | Les tests |
| `v1-streamlit/` | La première version du projet |

## Deux versions

| | Première version | Version actuelle |
|---|---|---|
| **Interface** | Streamlit | Page web, hébergée sur Vercel |
| **Conseils** | Recherche dans une base vectorielle (ChromaDB) | Tous les conseils du matchup envoyés à Claude |
| **Pourquoi** | Apprendre le RAG et tester l'idée | S'ouvrir vite, avec moins de code à maintenir |

Un matchup n'a qu'une dizaine de conseils possibles : la base vectorielle était trop lourde pour si peu de texte. Les détails sont dans [`v1-streamlit/`](v1-streamlit/).

## Lancer le projet

Il faut Python 3.13 et une [clé API Anthropic](https://console.anthropic.com).

```bash
git clone https://github.com/datarthur/lol-matchup-coach.git
cd lol-matchup-coach
python3 -m venv venv
source venv/bin/activate        # Windows : venv\Scripts\activate
pip install -r api/requirements.txt
echo "ANTHROPIC_API_KEY=ta_clé_ici" > .env
python dev.py                   # http://localhost:8000
```

Pour changer de modèle, ajoute `CLAUDE_MODEL` dans `.env`.

Les tests n'appellent ni Riot ni Claude :

```bash
pip install pytest
python -m pytest tests
```

Pour le mettre en ligne : importer le dépôt sur [Vercel](https://vercel.com/new), choisir « Other » dans « Application Preset » et ajouter la variable `ANTHROPIC_API_KEY`.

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
