# Première version : Streamlit et ChromaDB

Cette version n'est plus en ligne. Je la garde pour montrer l'évolution du projet.

## Ce qu'elle fait

Même principe que la version actuelle, avec deux différences :

- **L'interface** est faite avec Streamlit.
- **Les conseils** sont rangés dans une base vectorielle, ChromaDB. `sentence-transformers` transforme chaque conseil en vecteur, et la base renvoie les plus proches du matchup demandé.

## Pourquoi je l'ai remplacée

- **Elle était lente à ouvrir.** L'app gratuite s'endort sans visiteur, et le modèle de vecteurs est lourd à charger.
- **La base vectorielle n'apportait rien.** Un matchup n'a qu'une dizaine de conseils possibles. Ils tiennent tous dans le prompt, donc il n'y a rien à trier.

Une base vectorielle redeviendrait utile avec des centaines de textes par matchup, par exemple des guides complets.

## La lancer

```bash
cd v1-streamlit
pip install -r requirements.txt
streamlit run app.py
```
