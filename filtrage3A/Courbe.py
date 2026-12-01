"""Graphique des scores IPS / ASTRE lus dans score.csv (produit par calcul_score.py).

Les méthodes sont affichées côte à côte (un subplot par méthode) pour les comparer.
Méthode 1 : une barre par étudiant (score IPS), colorée selon la prédiction.
Méthode 2 : diagramme bâton divergent, vers le haut les points des réponses qui
orientent vers IPS, vers le bas ceux qui orientent vers ASTRE.
Méthode 3 : nuage de points, un point par étudiant (score IPS, score ASTRE),
coloré selon son cluster K-means ; chaque cluster est entouré d'un cercle
et son centre est marqué d'une croix.
"""
import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.colors import to_rgba
from matplotlib.lines import Line2D
from matplotlib.transforms import blended_transform_factory
from matplotlib.patches import Circle, Patch

from calcul_score import (CLUSTER_INDECIS, K_CLUSTERS, PART_SCORE_IPS, bornes_indecis,
                          calculer_score_max, clustering, distance2, score_reference)

# Marge (en points de score) entre le point le plus éloigné d'un cluster et son cercle
MARGE_CERCLE = 1.2

DOSSIER = Path(__file__).parent
FICHIER_SCORES = DOSSIER / "score.csv"

METHODES = (1, 2, 3)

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

    # Prédiction dans une étiquette colorée, alignée sur une même ligne en bas du graphique
    # (x en coordonnées données, y en fraction de la hauteur des axes)
    bas = min(astre)
    ax.set_ylim(bas * 1.35, max(ips) * 1.1)
    position = blended_transform_factory(ax.transData, ax.transAxes)
    for x, l in enumerate(lignes):
        couleur = COULEURS.get(l["prediction"], COULEUR_INDECIS)
        ax.text(x, 0.03, l["prediction"], transform=position, ha="center", va="bottom",
                fontsize=9, fontweight="bold", color=COULEUR_TEXTE, zorder=4,
                bbox=dict(boxstyle="round,pad=0.35", facecolor=to_rgba(couleur, 0.18),
                          edgecolor=couleur, linewidth=1.5))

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


def tracer_methode3(ax, lignes):
    ips = [l["ips"] for l in lignes]
    astre = [l["astre"] for l in lignes]
    limite = max(ips + astre) * 1.15

    # Diagonale : autant de signaux IPS que de signaux ASTRE
    ax.plot([0, limite], [0, limite], color="#999999", linewidth=1, linestyle="--")
    ax.text(limite * 0.97, limite * 0.97, "IPS = ASTRE", ha="right", va="bottom",
            fontsize=8, color="#555555", rotation=45, rotation_mode="anchor")
    ax.text(limite * 0.97, limite * 0.03, "→ profil IPS", ha="right", va="bottom",
            fontsize=9, color=COULEUR_TEXTE)
    ax.text(limite * 0.03, limite * 0.97, "↑ profil ASTRE", ha="left", va="top",
            fontsize=9, color=COULEUR_TEXTE)

    # Points colorés selon le cluster (prédiction écrite par calcul_score.py)
    couleurs = [COULEURS.get(l["prediction"], COULEUR_INDECIS) for l in lignes]
    ax.scatter(ips, astre, s=70, c=couleurs, edgecolor="white", linewidth=1.5, zorder=3)

    # Clusters recalculés avec le même K-means : un cercle par cluster non vide,
    # centré sur le centre du cluster et passant juste au-delà du point le plus éloigné
    points = list(zip(ips, astre))
    affectations, centres, noms = clustering(points)
    for c, ctr in enumerate(centres):
        membres = [p for p, a in zip(points, affectations) if a == c]
        if not membres:
            continue
        rayon = max(distance2(p, ctr) for p in membres) ** 0.5 + MARGE_CERCLE
        couleur = COULEURS[noms[c]]
        ax.add_patch(Circle(ctr, rayon, facecolor=couleur, alpha=0.08, zorder=1))
        ax.add_patch(Circle(ctr, rayon, fill=False, edgecolor=couleur, linewidth=1.5,
                            linestyle="--", zorder=2))
        ax.scatter(*ctr, marker="X", s=160, color=COULEUR_TEXTE, edgecolor="white",
                   linewidth=1.5, zorder=4)
    for l in lignes:
        ax.annotate(l["etudiant"], (l["ips"], l["astre"]), xytext=(6, 4),
                    textcoords="offset points", fontsize=8, color=COULEUR_TEXTE)

    ax.set_xlim(0, limite)
    ax.set_ylim(0, limite)
    ax.set_aspect("equal")
    ax.set_xlabel("Score IPS")
    ax.set_ylabel("Score ASTRE")
    titre_k = f"{K_CLUSTERS} + Indécis.e" if CLUSTER_INDECIS else f"K = {K_CLUSTERS}"
    ax.set_title(f"Nuage de points et clusters K-means ({titre_k}) — méthode 3")
    presentes = [p for p in COULEURS if any(l["prediction"] == p for l in lignes)]
    ax.legend(
        handles=[Line2D([], [], marker="o", linestyle="", markersize=8, markerfacecolor=COULEURS[p],
                        markeredgecolor="white", label=f"Cluster {p}") for p in presentes]
        + [Line2D([], [], marker="X", linestyle="", markersize=10, markerfacecolor=COULEUR_TEXTE,
                  markeredgecolor="white", label="Centre de cluster")],
        frameon=False,
        loc="lower left",
        fontsize=8,
    )
    ax.grid(color="#e0e0e0", linewidth=0.8)
    ax.set_axisbelow(True)
    for cote in ("top", "right"):
        ax.spines[cote].set_visible(False)


def tracer():
    """Méthodes 1 et 2 empilées à gauche (mêmes étudiants en abscisse),
    nuage de points de la méthode 3 à droite."""
    donnees = {m: lire_scores(m) for m in METHODES}
    manquantes = [m for m, lignes in donnees.items() if not lignes]
    if manquantes:
        raise SystemExit(f"Aucun score pour la/les méthode(s) {manquantes} : lancer d'abord calcul_score.py")

    fig, axes = plt.subplot_mosaic([["m1", "m3"], ["m2", "m3"]], figsize=(18, 10),
                                   width_ratios=[1.4, 1])
    axes["m2"].sharex(axes["m1"])
    tracer_methode1(axes["m1"], donnees[1])
    tracer_methode2(axes["m2"], donnees[2])
    tracer_methode3(axes["m3"], donnees[3])

    axes["m1"].tick_params(axis="x", labelbottom=False)
    axes["m2"].set_xlabel("Numéro étudiant (ordre de réponse)")
    axes["m2"].tick_params(axis="x", rotation=45)
    fig.suptitle("Comparaison des méthodes de prédiction de filière", fontsize=13)
    fig.tight_layout()
    plt.show()


if __name__ == "__main__":
    tracer()
