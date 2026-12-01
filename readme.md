# traceforum-analytics

Analyse des traces d'une plateforme de forums pédagogiques (base MySQL `traceforum`, février à mai 2009).

**Question d'analyse :** dans quels forums l'enseignant doit-il intervenir en priorité, et qui participe dans ces forums ?

Le projet convertit les traces MySQL vers un format CSV unifié, calcule un **indice de priorité d'intervention** par forum, puis présente les résultats dans un tableau de bord Streamlit.

```
Fichiers .sql  →  Mapping (pandas)  →  CSV unifié  →  Indicateurs (pandas)  →  Tableau de bord (Streamlit)
```

## Structure

```
traceforum-analytics/
├── data/
│   ├── activite.sql, categorie.sql, transition.sql, userfiles.sql   # sources (non publiées)
│   ├── unified/
│   │   ├── events.csv        # une ligne par événement (26 246 lignes)
│   │   └── files.csv         # une ligne par fichier déposé (95 lignes)
│   └── results/
│       └── indicateurs_forums.csv   # indicateurs des 19 forums analysés
├── traceforum_etl.ipynb      # mapping des .sql vers le CSV unifié
├── indicateurs.ipynb         # calcul et graphiques des indicateurs
├── app.py                    # tableau de bord Streamlit
├── requirements.txt
└── rapport/                  # rapport LaTeX
```

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate          # macOS / Linux : source .venv/bin/activate
pip install pandas matplotlib seaborn altair streamlit jupyter
```

## Utilisation

1. Exécuter `traceforum_etl.ipynb` : crée `data/unified/events.csv` et `files.csv`.
2. Exécuter `indicateurs.ipynb` : calcule les indicateurs, affiche les graphiques et crée `data/results/indicateurs_forums.csv`.
3. Lancer le tableau de bord :

```bash
streamlit run app.py
```

L'application s'ouvre sur `http://localhost:8501`.

## Indicateur

Seuls les forums d'au moins 20 messages sont analysés (19 sur 31). Pour chaque forum :

| Sous-indicateur | Calcul | Poids |
|---|---|---|
| Messages sans réponse | Messages sans réponse d'un autre utilisateur ÷ messages × 100 | 40 % |
| Délai de réponse | Délai médian de première réponse ÷ 24 h × 100, limité à 100 | 25 % |
| Irrégularité | 100 − semaines actives ÷ semaines de vie du forum × 100 | 20 % |
| Dépendance | Messages de l'auteur le plus actif ÷ messages × 100 | 15 % |

Niveaux : **Urgent** (50 et plus), **À surveiller** (30 à 49), **Faible** (moins de 30).

Pour le forum choisi, le tableau de bord affiche aussi le taux de participation (auteurs ÷ utilisateurs présents) et la part des messages de chaque utilisateur.

**Résultat :** le forum 359 est la priorité (indice 63,0), suivi des forums 335 (38,7) et 7 (36,0).

## Données personnelles

Les utilisateurs sont pseudonymisés (`U01` à `U23`) dans les CSV. Les fichiers `.sql` contiennent les identifiants réels : ils ne doivent pas être publiés. Le `.gitignore` contient :

```
data/*.sql
```

## Limites

- La base ne distingue pas enseignants et étudiants.
- Les poids, les seuils et la limite de 24 h sont des choix argumentés, à ajuster selon le contexte.
- Les forums avec peu de messages ont un indice plus sensible aux variations.