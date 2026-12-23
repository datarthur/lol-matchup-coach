# LoL Matchup Coach

Choisis ton champion et celui d'en face : l'app lit leurs sorts dans les données officielles du patch en cours, puis Claude rédige un briefing de lane.

**[Tester l'app en ligne](https://lol-matchup-coach-dun.vercel.app)**

![La page d'accueil : Gwen contre Darius, avec le bouton pour générer le briefing et les sorts face à face](docs/apercu.jpg)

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
    A[Choix du matchup] --> B{Déjà rédigé<br/>pour ce patch ?}
    B -- oui --> G[Briefing affiché]
    B -- non --> C[Sorts des 2 champions<br/>Riot Data Dragon]
    B -- non --> D[Conseils de Riot<br/>et notes du matchup]
    C --> E[Prompt]
    D --> E
    E --> F[Claude<br/>réponse en JSON]
    F --> G
```

1. **La page est statique.** Elle lit les champions directement chez Riot, donc elle s'ouvre sans attendre de serveur.
2. **Seule la rédaction passe par le serveur** (`api/briefing.py`), qui garde la clé API.
3. **Les sorts et les conseils du matchup sont envoyés à Claude.** Il n'y a qu'une dizaine de conseils possibles par matchup : ils tiennent tous dans le prompt.
4. **La réponse suit un schéma JSON.** La page affiche donc toujours les mêmes sections, avec les bonnes icônes.
5. **Vercel garde une copie des briefings**, séparée pour chaque patch.

## Stack

HTML, CSS et JavaScript sans framework, Python 3.13, API Claude (Sonnet), Riot Data Dragon, Vercel, pytest.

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

Pour le mettre en ligne : importer le dépôt sur [Vercel](https://vercel.com/new), choisir « Other » dans « Application Preset » et ajouter la variable `ANTHROPIC_API_KEY`.

## Première version : Streamlit et ChromaDB

La première version (`app.py`) cherche les conseils dans une base vectorielle, avec ChromaDB et sentence-transformers. Elle est plus lente à ouvrir, mais son code reste dans le dépôt. `requirements.txt` contient ses dépendances et celles des tests.

```bash
pip install -r requirements.txt
streamlit run app.py
```

Les tests n'appellent ni Riot ni Claude :

```bash
pip install pytest
python -m pytest
```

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
