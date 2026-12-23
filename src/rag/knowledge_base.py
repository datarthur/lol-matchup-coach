"""Base de connaissances vectorisée : conseils officiels de Riot + notes perso."""
import json
from pathlib import Path

import chromadb
from chromadb.utils import embedding_functions

NOTES_PATH = Path(__file__).parents[2] / "knowledge" / "notes.json"
ANY = "*"  # la note vaut quel que soit le champion


def create_knowledge_base(embedding_function=None, notes_path=NOTES_PATH):
    """Crée la collection et y ajoute les notes de knowledge/notes.json."""
    if embedding_function is None:
        embedding_function = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"
        )
    collection = chromadb.Client().get_or_create_collection(
        name="matchups", embedding_function=embedding_function
    )
    notes = json.loads(Path(notes_path).read_text(encoding="utf-8"))
    _add(collection, "note", [
        (note["text"], note["champion"] or ANY, note["opponent"] or ANY) for note in notes
    ])
    return collection


def index_champion(collection, detail):
    """Ajoute les conseils officiels d'un champion (appelable plusieurs fois)."""
    champ_id = detail["id"]
    # "ally" : pour celui qui joue le champion ; "enemy" : pour celui qui l'affronte
    _add(collection, f"{champ_id}-ally", [(t, champ_id, ANY) for t in detail["ally_tips"]])
    _add(collection, f"{champ_id}-enemy", [(t, ANY, champ_id) for t in detail["enemy_tips"]])


def search_matchup(collection, me, enemy, n_results=6):
    """Les passages les plus proches du matchup, limités à ceux qui le concernent."""
    index_champion(collection, me)
    index_champion(collection, enemy)
    results = collection.query(
        query_texts=[f"Comment jouer {me['name']} contre {enemy['name']}"],
        n_results=n_results,
        where={"$and": [
            {"champion": {"$in": [me["id"], ANY]}},
            {"opponent": {"$in": [enemy["id"], ANY]}},
        ]},
    )
    return results["documents"][0]


def _add(collection, prefix, rows):
    if not rows:
        return
    collection.upsert(
        ids=[f"{prefix}-{i}" for i in range(len(rows))],
        documents=[text for text, _, _ in rows],
        metadatas=[{"champion": champ, "opponent": opp} for _, champ, opp in rows],
    )
