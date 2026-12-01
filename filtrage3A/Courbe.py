"""Graphique des scores IPS / ASTRE lus dans score.csv (produit par calcul_score.py)."""
import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Patch

from calcul_score import PART_SCORE_IPS, bornes_indecis, calculer_score_max, score_reference

DOSSIER = Path(__file__).parent
FICHIER_SCORES = DOSSIER / "score.csv"

METHODE = 1

COULEUR_IPS = "#257de0"
COULEUR_ASTRE = "#ec4647"
COULEUR_INDECIS = "#9e9e9e"
COULEURS = {"IPS": COULEUR_IPS, "ASTRE": COULEUR_ASTRE, "Indécis.e": COULEUR_INDECIS}


def lire_scores(methode=METHODE):
    """Renvoie [(etudiant, score, prédiction)] dans l'ordre du fichier (ordre de réponse)."""
    with open(FICHIER_SCORES, encoding="utf-8", newline="") as f:
        return [
            (l["etudiant"], float(l["score"]), l["prédiction"])
            for l in csv.DictReader(f)
            if l["méthode"] == str(methode)
        ]


def tracer(lignes, methode=METHODE):
    etudiants = [e for e, _, _ in lignes]
    valeurs = [s for _, s, _ in lignes]
    couleurs = [COULEURS.get(p, COULEUR_INDECIS) for _, _, p in lignes]

    score_max = calculer_score_max(methode)
    ref = score_reference(score_max)
    basse, haute = bornes_indecis(score_max)

    fig, ax = plt.subplots(figsize=(10, 5))
    # Zone d'indécision autour de score_ref / 2
    ax.axhspan(basse, haute, color="#f0f0f0", zorder=0)
    ax.bar(etudiants, valeurs, color=couleurs, width=0.6)
    ax.axhline(ref / 2, color="#999999", linewidth=1, linestyle="--")
    ax.axhline(ref, color=COULEUR_IPS, linewidth=1, linestyle=":")
    ax.text(len(etudiants) - 0.5, ref, f"IPS résolu ({PART_SCORE_IPS:.0%} du max = {ref:g})",
            ha="right", va="bottom", fontsize=8, color="#555555")
    ax.set_ylim(0, score_max)

    ax.set_xlabel("Numéro étudiant (ordre de réponse)")
    ax.set_ylabel(f"Score (max = {score_max:g})")
    ax.set_title(f"Score de prédiction de filière par étudiant — méthode {methode}")
    ax.tick_params(axis="x", rotation=45)
    ax.grid(axis="y", color="#e0e0e0", linewidth=0.8)
    ax.set_axisbelow(True)
    for cote in ("top", "right"):
        ax.spines[cote].set_visible(False)

    ax.legend(
        handles=[
            Patch(color=COULEUR_IPS, label="IPS"),
            Patch(color=COULEUR_INDECIS, label=f"Indécis.e ({basse:g} – {haute:g})"),
            Patch(color=COULEUR_ASTRE, label="ASTRE"),
        ],
        frameon=False,
        loc="upper left",
    )
    fig.tight_layout()
    plt.show()


if __name__ == "__main__":
    lignes = lire_scores()
    if not lignes:
        raise SystemExit(f"Aucun score pour la méthode {METHODE} : lancer d'abord calcul_score.py")
    tracer(lignes)
