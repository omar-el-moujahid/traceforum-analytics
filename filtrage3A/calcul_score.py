"""Calcul du score IPS / ASTRE de chaque étudiant de 3A, écrit dans score.csv.

Méthode 1 : on ne garde que les hypothèses de Hypothèses.csv marquées méthode 1,
qui sont toutes en faveur d'IPS.
score = moyenne pondérée = somme(Poids x Importance x [hypothèse vérifiée]) / somme(Importance)
score max = somme(Poids x Importance) / somme(Importance) (toutes les hypothèses vérifiées).
Même un étudiant résolu à aller en IPS n'atteint pas le score max mais environ 80 % :
score IPS de référence = 0.8 x score max.
Proche de 0 -> ASTRE, proche du score IPS de référence -> IPS,
proche de score IPS de référence / 2 -> Indécis.e.

Méthode 2 : hypothèses IPS (poids > 0) et hypothèses ASTRE (poids < 0) marquées méthode 2.
Moyenne pondérée : les sommes sont divisées par somme(Importance) de toutes les
hypothèses de la méthode (IPS et ASTRE).
score IPS   = somme des Poids x Importance des hypothèses IPS vérifiées / somme(Importance)
score ASTRE = somme des |Poids| x Importance des hypothèses ASTRE vérifiées / somme(Importance)
score       = score IPS - score ASTRE
part IPS = score IPS / (score IPS + score ASTRE) :
> 0.5 + DEMI_LARGEUR_INDECIS -> IPS, < 0.5 - DEMI_LARGEUR_INDECIS -> ASTRE, sinon Indécis.e.

Méthode 3 : nuage de points + clustering. Chaque étudiant est un point
(score IPS, score ASTRE) calculé avec les hypothèses marquées méthode 3
(sommes brutes, sans division : la moyenne pondérée ne concerne que les méthodes 1 et 2).
Les étudiants sont regroupés par K-means (codé à la main ci-dessous) :
- K_CLUSTERS clusters « libres », nommés IPS ou ASTRE selon le côté de la diagonale
  (IPS = ASTRE) où se trouve leur centre ;
- si CLUSTER_INDECIS, un cluster Indécis.e en plus, dont le centre est contraint
  de rester sur la diagonale IPS = ASTRE : il capte les étudiants qui ont à peu près
  autant de signaux IPS que de signaux ASTRE.
"""
import csv
import random
import re
import unicodedata
from datetime import datetime
from pathlib import Path

DOSSIER = Path(__file__).parent
FICHIER_HYPOTHESES = DOSSIER / "Hypothèses.csv"
FICHIER_REPONSES = DOSSIER / "Questionnaire 3A (réponses) - Réponses au formulaire 1.csv"
FICHIER_SCORES = DOSSIER / "score.csv"

METHODES = (1, 2, 3)
# Méthodes dont le score est une moyenne pondérée (divisé par la somme des importances)
METHODES_MOYENNE = (1, 2)
# Part du score max atteinte par un étudiant résolu à aller en IPS
PART_SCORE_IPS = 0.8
# Méthode 1 : Indécis.e si |score - score_ref / 2| <= DEMI_LARGEUR_INDECIS x score_ref
# Méthode 2 : Indécis.e si |part IPS - 0.5| <= DEMI_LARGEUR_INDECIS
DEMI_LARGEUR_INDECIS = 0.1
# Méthode 3 : nombre de clusters libres de K-means (IPS / ASTRE)
K_CLUSTERS = 2
# Méthode 3 : ajoute un cluster Indécis.e dont le centre reste sur la diagonale IPS = ASTRE
CLUSTER_INDECIS = True
# Nombre de lancements de K-means (on garde le meilleur) et graine pour des résultats reproductibles
N_LANCEMENTS = 20
GRAINE = 42
ENTETE = ["etudiant", "score", "score_ips", "score_astre", "prédiction", "méthode"]

ENTREPRISES_EMBARQUE = ["stmicro", "thales", "airbus", "safran", "naval", "sii"]
ENTREPRISES_LOGICIEL = ["meta", "google", "apple", "covea", "sopra"]
LANGAGES_BAS_NIVEAU = ("c", "c++", "assembleur", "rust")
LANGAGES_INTERFACE = ("web", "java", "wordpress", "c#")


def normaliser(texte):
    """Minuscules, sans accents, pour comparer les réponses sans se soucier de l'orthographe."""
    texte = unicodedata.normalize("NFD", texte.lower())
    return "".join(c for c in texte if unicodedata.category(c) != "Mn")


def contient(texte, mots):
    return any(m in texte for m in mots)


def langages(texte):
    """Liste des langages cités ; on retire le contenu des parenthèses avant de découper."""
    texte = re.sub(r"\([^)]*\)", "", texte)
    return [l.strip(" ?") for l in texte.split(",") if l.strip(" ?")]


def heures(texte):
    """Heures de jeu : 'Pas du tout' -> 0, 'Ou plus' -> 9, sinon le nombre."""
    texte = normaliser(texte).strip()
    if texte in ("", "pas du tout"):
        return 0
    if texte == "ou plus":
        return 9
    return float(texte)


def charger_hypotheses(methode):
    """{ID: (poids, importance)} des hypothèses dont la colonne Méthode contient `methode`.

    La colonne Méthode peut lister plusieurs méthodes séparées par ';' (ex. 1;2).
    """
    with open(FICHIER_HYPOTHESES, encoding="utf-8") as f:
        lecteur = csv.reader(f, skipinitialspace=True)
        next(lecteur)
        return {
            ligne[0]: (float(ligne[2]), float(ligne[3]))
            for ligne in lecteur
            if len(ligne) > 4 and str(methode) in {m.strip() for m in ligne[4].split(";")}
        }


def evaluer(rep):
    """Renvoie {ID hypothèse: True/False} pour un étudiant."""
    filiere = normaliser(rep[2])
    matieres = normaliser(rep[3])
    heures_jeu = heures(rep[5])
    jeu = normaliser(rep[6])
    linux_perso = normaliser(rep[7]) == "oui"
    programme_perso = normaliser(rep[8]) == "oui"
    langs = langages(normaliser(rep[9]))
    notes = normaliser(rep[10])
    ia_position = normaliser(rep[11])
    attrait = normaliser(rep[13])
    taille = normaliser(rep[14])
    pays = normaliser(rep[15])
    interface = normaliser(rep[17])
    actu = normaliser(rep[18])
    os_ = normaliser(rep[19])
    entreprises = normaliser(rep[20])

    return {
        "H1": contient(matieres, ["informatique", "poo", "coo"]),
        "H2": not contient(matieres, ["electronique", "physique", "architecture materiel"]),
        "H3": any(l.startswith(LANGAGES_INTERFACE) for l in langs),
        "H4": bool(langs) and not any(l in LANGAGES_BAS_NIVEAU for l in langs),
        "H5": "informatique" in filiere or "prepa bl" in filiere,
        "H6": programme_perso,
        "H7": heures_jeu >= 2,
        "H8": contient(jeu, ["graphismes", "gameplay"]),
        "H9": not linux_perso,
        "H10": "macos" in os_,
        "H11": contient(entreprises, ENTREPRISES_LOGICIEL),
        "H12": not contient(entreprises, ENTREPRISES_EMBARQUE),
        "H13": contient(actu, ["jeux video", "realite virtuelle", "smartphones"]),
        "H14": not contient(actu, ["robots", "espace", "voitures electriques"]),
        "H15": "j'aime pas" in interface,
        "H16": contient(matieres, ["anglais", "ppp"]),
        "H17": ia_position == "pour",
        "H18": "renomm" in attrait,
        "H19": contient(taille, ["<10", "10-15"]),
        "H20": "ordinateur" in notes,
        # Hypothèses ASTRE (méthode 2)
        "H21": contient(matieres, ["electronique", "physique", "architecture materiel"]),
        "H22": any(l in LANGAGES_BAS_NIVEAU for l in langs),
        "H23": linux_perso,
        "H24": contient(os_, ["linux", "ubuntu", "debian", "fedora", "arch"]),
        "H25": contient(entreprises, ENTREPRISES_EMBARQUE),
        "H26": contient(entreprises, ["sncf", "vinci"]),
        "H27": contient(actu, ["robots", "espace", "voitures electriques"]),
        "H28": contient(filiere, ["prepa scientifique", "bts", "technologie"]),
        "H29": "maths" in matieres and "informatique" not in matieres,
        "H30": heures_jeu == 0,
        "H31": "difficulte" in jeu,
        "H32": "fait l'affaire" in interface,
        "H33": ia_position == "contre",
        "H34": "+1000" in taille,
        "H35": "allemagne" in pays,
        "H36": "cybersecurite" in actu and linux_perso,
    }


def calculer_scores(methode):
    """{etudiant: (score IPS, score ASTRE)}, dans l'ordre de réponse. Score ASTRE >= 0."""
    hypotheses = charger_hypotheses(methode)
    with open(FICHIER_REPONSES, encoding="utf-8") as f:
        lecteur = csv.reader(f)
        next(lecteur)
        reponses = [rep for rep in lecteur if rep]

    # Ordre chronologique de réponse (le fichier n'est pas forcément trié)
    reponses.sort(key=lambda rep: datetime.strptime(rep[0], "%d/%m/%Y %H:%M:%S"))

    diviseur = diviseur_methode(methode)
    scores = {}
    for rep in reponses:
        verifiees = evaluer(rep)
        points = [poids * imp for h, (poids, imp) in hypotheses.items() if verifiees.get(h)]
        scores[rep[1].strip()] = (sum(p for p in points if p > 0) / diviseur,
                                  -sum(p for p in points if p < 0) / diviseur)
    return scores


def diviseur_methode(methode):
    """Somme des importances pour une moyenne pondérée (méthodes 1 et 2), 1 sinon (somme brute)."""
    if methode in METHODES_MOYENNE:
        return sum(imp for _, imp in charger_hypotheses(methode).values())
    return 1


def calculer_score_max(methode=1):
    """Score IPS max : toutes les hypothèses IPS de la méthode vérifiées."""
    total = sum(poids * imp for poids, imp in charger_hypotheses(methode).values() if poids > 0)
    return total / diviseur_methode(methode)


def score_reference(score_max):
    """Score d'un étudiant résolu à aller en IPS (80 % du score max)."""
    return PART_SCORE_IPS * score_max


def bornes_indecis(score_max):
    """(borne basse, borne haute) de la zone Indécis.e, autour de score_ref / 2."""
    ref = score_reference(score_max)
    return (ref / 2 - DEMI_LARGEUR_INDECIS * ref,
            ref / 2 + DEMI_LARGEUR_INDECIS * ref)


def prediction(score, score_max):
    """Méthode 1 : position du score par rapport à la zone Indécis.e."""
    basse, haute = bornes_indecis(score_max)
    if score > haute:
        return "IPS"
    if score < basse:
        return "ASTRE"
    return "Indécis.e"


def part_ips(score_ips, score_astre):
    total = score_ips + score_astre
    return score_ips / total if total else 0.5


def prediction_m2(score_ips, score_astre):
    """Méthode 2 : part des signaux IPS parmi tous les signaux."""
    part = part_ips(score_ips, score_astre)
    if part > 0.5 + DEMI_LARGEUR_INDECIS:
        return "IPS"
    if part < 0.5 - DEMI_LARGEUR_INDECIS:
        return "ASTRE"
    return "Indécis.e"


def distance2(a, b):
    """Carré de la distance euclidienne entre deux points."""
    return sum((x - y) ** 2 for x, y in zip(a, b))


def centre(points):
    """Point moyen (barycentre) d'une liste de points."""
    return tuple(sum(coord) / len(points) for coord in zip(*points))


def projeter_diagonale(point):
    """Point de la diagonale IPS = ASTRE le plus proche de `point`."""
    m = (point[0] + point[1]) / 2
    return (m, m)


def kmeans(points, k, n_lancements=N_LANCEMENTS, graine=GRAINE, max_iter=100, contraintes=None):
    """K-means : renvoie (affectations, centres).

    1. On choisit k points au hasard comme centres de départ.
    2. Chaque point est affecté au centre le plus proche.
    3. Chaque centre est déplacé au barycentre de ses points.
    4. On répète 2 et 3 jusqu'à ce que les affectations ne changent plus.
    Le résultat dépend du départ, donc on lance l'algorithme plusieurs fois
    et on garde celui dont l'inertie (somme des distances² au centre) est la plus faible.

    `contraintes` : liste de k fonctions (ou None) appliquées au centre de chaque cluster
    après chaque déplacement, pour le forcer à rester dans une zone (ex. la diagonale).
    """
    contraintes = contraintes or [None] * k
    contraindre = lambda c, p: contraintes[c](p) if contraintes[c] else p
    hasard = random.Random(graine)
    meilleur = None
    for _ in range(n_lancements):
        centres = [contraindre(c, p) for c, p in enumerate(hasard.sample(points, k))]
        affectations = None
        for _ in range(max_iter):
            nouvelles = [min(range(k), key=lambda c: distance2(p, centres[c])) for p in points]
            if nouvelles == affectations:
                break
            affectations = nouvelles
            for c in range(k):
                membres = [p for p, a in zip(points, affectations) if a == c]
                if membres:  # un cluster vide garde son ancien centre
                    centres[c] = contraindre(c, centre(membres))
        inertie = sum(distance2(p, centres[a]) for p, a in zip(points, affectations))
        if meilleur is None or inertie < meilleur[0]:
            meilleur = (inertie, affectations, list(centres))
    return meilleur[1], meilleur[2]


def clustering(points, k=K_CLUSTERS, indecis=CLUSTER_INDECIS):
    """Méthode 3 : renvoie (affectations, centres, noms des clusters).

    Les k premiers clusters sont libres et nommés IPS ou ASTRE selon le côté de la
    diagonale où tombe leur centre (plusieurs clusters peuvent porter le même nom :
    sous-groupes d'une même filière). Si `indecis`, le dernier cluster a son centre
    contraint sur la diagonale IPS = ASTRE et s'appelle Indécis.e.
    """
    contraintes = [None] * k + ([projeter_diagonale] if indecis else [])
    affectations, centres = kmeans(points, len(contraintes), contraintes=contraintes)
    noms = {c: "IPS" if part_ips(*centres[c]) > 0.5 else "ASTRE" for c in range(k)}
    if indecis:
        noms[k] = "Indécis.e"
    return affectations, centres, noms


def predire_clusters(scores):
    """Méthode 3 : {etudiant: nom du cluster}."""
    etudiants = list(scores)
    affectations, _, noms = clustering([scores[e] for e in etudiants])
    return {e: noms[a] for e, a in zip(etudiants, affectations)}


def predictions(methode, scores):
    """{etudiant: prédiction} pour une méthode."""
    if methode == 3:
        return predire_clusters(scores)
    if methode == 1:
        score_max = calculer_score_max(1)
        return {e: prediction(ips, score_max) for e, (ips, _) in scores.items()}
    return {e: prediction_m2(ips, astre) for e, (ips, astre) in scores.items()}


def ecrire_scores(scores, methode, predits):
    """Remplace les lignes de cette méthode dans score.csv, en gardant celles des autres méthodes."""
    autres = []
    if FICHIER_SCORES.exists():
        with open(FICHIER_SCORES, encoding="utf-8", newline="") as f:
            autres = [l for l in csv.DictReader(f) if l.get("méthode") != str(methode)]

    with open(FICHIER_SCORES, "w", encoding="utf-8", newline="") as f:
        ecrivain = csv.DictWriter(f, fieldnames=ENTETE)
        ecrivain.writeheader()
        ecrivain.writerows(autres)
        for etudiant, (ips, astre) in scores.items():
            ecrivain.writerow({
                "etudiant": etudiant,
                "score": f"{ips - astre:.4f}",
                "score_ips": f"{ips:.4f}",
                "score_astre": f"{astre:.4f}",
                "prédiction": predits[etudiant],
                "méthode": methode,
            })


if __name__ == "__main__":
    for methode in METHODES:
        scores = calculer_scores(methode)
        predits = predictions(methode, scores)
        ecrire_scores(scores, methode, predits)
        print(f"--- Méthode {methode} ---")
        if methode == 3:
            _, centres, noms = clustering(list(scores.values()))
            print(f"K-means : {K_CLUSTERS} clusters libres"
                  + (" + 1 cluster Indécis.e sur la diagonale" if CLUSTER_INDECIS else "")
                  + " | centres (IPS, ASTRE) : "
                  + ", ".join(f"({i:.1f}, {a:.1f}) -> {noms[c]}" for c, (i, a) in enumerate(centres)))
        if methode == 1:
            score_max = calculer_score_max(1)
            basse, haute = bornes_indecis(score_max)
            print(f"Score max : {score_max:.3f} | score IPS de référence ({PART_SCORE_IPS:.0%}) : "
                  f"{score_reference(score_max):.3f} | Indécis.e entre {basse:.3f} et {haute:.3f}")
        for etudiant, (ips, astre) in scores.items():
            if methode == 1:
                detail = f"{ips:.3f}"
            else:
                detail = f"IPS {ips:.3f} / ASTRE {astre:.3f} (part IPS {part_ips(ips, astre):.0%})"
            print(f"{etudiant} : {detail} -> {predits[etudiant]}")
    print(f"Scores écrits dans {FICHIER_SCORES.name}")
