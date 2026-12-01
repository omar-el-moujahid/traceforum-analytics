"""Graphique des scores IPS / ASTRE lus dans score.csv (produit par calcul_score.py).

Les méthodes sont affichées côte à côte (un subplot par méthode) pour les comparer.
Méthode 1 : une barre par étudiant (score IPS), colorée selon la prédiction.
Méthode 2 : diagramme bâton divergent, vers le haut les points des réponses qui
orientent vers IPS, vers le bas ceux qui orientent vers ASTRE.
"""
import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from calcul_score import PART_SCORE_IPS, bornes_indecis, calculer_score_max, score_reference

DOSSIER = Path(__file__).parent
FICHIER_SCORES = DOSSIER / "score.csv"

METHODES = (1, 2)

COULEUR_IPS = "#257de0"
COULEUR_ASTRE = "#ec4647"
COULEUR_INDECIS = "#9e9e9e"
COULEUR_TEXTE = "#333333"
COULEURS = {"IPS": COULEUR_IPS, "ASTRE": COULEUR_ASTRE, "Indécis.e": COULEUR_INDECIS}


def lire_scores(methode):
    """Lignes de score.csv de cette méthode, dans l'ordre du fichier (ordre de réponse)."""
    with open(FICHIER_SCORES, encoding="utf-8", newline="") as f:
        return [
            {
                "etudiant": l["etudiant"],
                "score": float(l["score"]),
                "ips": float(l.get("score_ips") or l["score"]),
                "astre": float(l.get("score_astre") or 0),
                "prediction": l["prédiction"],
            }
            for l in csv.DictReader(f)
            if l["méthode"] == str(methode)
        ]


def mettre_en_forme(ax, titre, ylabel):
    ax.set_ylabel(ylabel)
    ax.set_title(titre)
    ax.grid(axis="y", color="#e0e0e0", linewidth=0.8)
    ax.set_axisbelow(True)
    for cote in ("top", "right"):
        ax.spines[cote].set_visible(False)


def tracer_methode1(ax, lignes):
    etudiants = [l["etudiant"] for l in lignes]
    valeurs = [l["ips"] for l in lignes]
    couleurs = [COULEURS.get(l["prediction"], COULEUR_INDECIS) for l in lignes]

    score_max = calculer_score_max(1)
    ref = score_reference(score_max)
    basse, haute = bornes_indecis(score_max)

    # Zone d'indécision autour de score_ref / 2
    ax.axhspan(basse, haute, color="#f0f0f0", zorder=0)
    ax.bar(etudiants, valeurs, color=couleurs, width=0.6)
    ax.axhline(ref / 2, color="#999999", linewidth=1, linestyle="--")
    ax.axhline(ref, color=COULEUR_IPS, linewidth=1, linestyle=":")
    ax.text(len(etudiants) - 0.5, ref, f"IPS résolu ({PART_SCORE_IPS:.0%} du max = {ref:g})",
            ha="right", va="bottom", fontsize=8, color="#555555")
    ax.set_ylim(0, score_max)

    mettre_en_forme(ax, "Score de prédiction de filière par étudiant — méthode 1",
                    f"Score (max = {score_max:g})")
    ax.legend(
        handles=[
            Patch(color=COULEUR_IPS, label="IPS"),
            Patch(color=COULEUR_INDECIS, label=f"Indécis.e ({basse:g} – {haute:g})"),
            Patch(color=COULEUR_ASTRE, label="ASTRE"),
        ],
        frameon=False,
        loc="upper left",
        fontsize=8,
    )


def tracer_methode2(ax, lignes):
    etudiants = [l["etudiant"] for l in lignes]
    ips = [l["ips"] for l in lignes]
    astre = [-l["astre"] for l in lignes]
    nets = [l["score"] for l in lignes]

    ax.bar(etudiants, ips, color=COULEUR_IPS, width=0.6)
    ax.bar(etudiants, astre, color=COULEUR_ASTRE, width=0.6)
    ax.axhline(0, color="#555555", linewidth=1)
    # Score net (IPS - ASTRE) de chaque étudiant
    ax.scatter(etudiants, nets, marker="D", s=40, color="white", edgecolor=COULEUR_TEXTE,
               linewidth=1.5, zorder=3)

    # Prédiction écrite sous chaque barre ASTRE
    bas = min(astre)
    for x, l in enumerate(lignes):
        ax.text(x, -l["astre"] - 0.03 * (max(ips) - bas), l["prediction"],
                ha="center", va="top", fontsize=8, color=COULEUR_TEXTE)
    ax.set_ylim(bas * 1.2, max(ips) * 1.1)

    mettre_en_forme(ax, "Signaux IPS et ASTRE par étudiant — méthode 2",
                    "Points (↑ IPS / ↓ ASTRE)")
    ax.legend(
        handles=[
            Patch(color=COULEUR_IPS, label="Réponses orientées IPS"),
            Patch(color=COULEUR_ASTRE, label="Réponses orientées ASTRE"),
            Line2D([], [], marker="D", linestyle="", markerfacecolor="white",
                   markeredgecolor=COULEUR_TEXTE, label="Score net (IPS − ASTRE)"),
        ],
        frameon=False,
        loc="upper left",
        fontsize=8,
    )


TRACEURS = {1: tracer_methode1, 2: tracer_methode2}


def tracer(methodes=METHODES):
    """Un subplot par méthode, empilés et alignés sur les mêmes étudiants."""
    donnees = {m: lire_scores(m) for m in methodes}
    manquantes = [m for m, lignes in donnees.items() if not lignes]
    if manquantes:
        raise SystemExit(f"Aucun score pour la/les méthode(s) {manquantes} : lancer d'abord calcul_score.py")

    fig, axes = plt.subplots(len(methodes), 1, figsize=(11, 5 * len(methodes)), sharex=True,
                             squeeze=False)
    for ax, m in zip(axes[:, 0], methodes):
        TRACEURS[m](ax, donnees[m])

    ax_bas = axes[-1, 0]
    ax_bas.set_xlabel("Numéro étudiant (ordre de réponse)")
    ax_bas.tick_params(axis="x", rotation=45)
    fig.suptitle("Comparaison des méthodes de prédiction de filière", fontsize=13)
    fig.tight_layout()
    plt.show()


if __name__ == "__main__":
    tracer()
