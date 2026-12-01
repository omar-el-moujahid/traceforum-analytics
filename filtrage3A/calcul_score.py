"""Calcul du score IPS / ASTRE de chaque étudiant de 3A, écrit dans score.csv.

Méthode 1 : on ne garde que les hypothèses de Hypothèses.csv marquées méthode 1,
qui sont toutes en faveur d'IPS.
score = somme(Poids x Importance x [hypothèse vérifiée])
score max = somme(Poids x Importance) (toutes les hypothèses vérifiées).
Même un étudiant résolu à aller en IPS n'atteint pas le score max mais environ 80 % :
score IPS de référence = 0.8 x score max.
Proche de 0 -> ASTRE, proche du score IPS de référence -> IPS,
proche de score IPS de référence / 2 -> Indécis.e.

Méthode 2 : hypothèses IPS (poids > 0) et hypothèses ASTRE (poids < 0) marquées méthode 2.
score IPS   = somme des Poids x Importance des hypothèses IPS vérifiées
score ASTRE = somme des |Poids| x Importance des hypothèses ASTRE vérifiées
score       = score IPS - score ASTRE
part IPS = score IPS / (score IPS + score ASTRE) :
> 0.5 + DEMI_LARGEUR_INDECIS -> IPS, < 0.5 - DEMI_LARGEUR_INDECIS -> ASTRE, sinon Indécis.e.
"""
import csv
import re
import unicodedata
from datetime import datetime
from pathlib import Path

DOSSIER = Path(__file__).parent
FICHIER_HYPOTHESES = DOSSIER / "Hypothèses.csv"
FICHIER_REPONSES = DOSSIER / "Questionnaire 3A (réponses) - Réponses au formulaire 1.csv"
FICHIER_SCORES = DOSSIER / "score.csv"

METHODES = (1, 2)
# Part du score max atteinte par un étudiant résolu à aller en IPS
PART_SCORE_IPS = 0.8
# Méthode 1 : Indécis.e si |score - score_ref / 2| <= DEMI_LARGEUR_INDECIS x score_ref
# Méthode 2 : Indécis.e si |part IPS - 0.5| <= DEMI_LARGEUR_INDECIS
DEMI_LARGEUR_INDECIS = 0.1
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

    scores = {}
    for rep in reponses:
        verifiees = evaluer(rep)
        points = [poids * imp for h, (poids, imp) in hypotheses.items() if verifiees.get(h)]
        scores[rep[1].strip()] = (sum(p for p in points if p > 0), -sum(p for p in points if p < 0))
    return scores


def calculer_score_max(methode=1):
    """Score IPS max : toutes les hypothèses IPS de la méthode vérifiées."""
    return sum(poids * imp for poids, imp in charger_hypotheses(methode).values() if poids > 0)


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


def predire(methode, score_ips, score_astre):
    if methode == 1:
        return prediction(score_ips, calculer_score_max(1))
    return prediction_m2(score_ips, score_astre)


def ecrire_scores(scores, methode):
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
                "score": f"{ips - astre:g}",
                "score_ips": f"{ips:g}",
                "score_astre": f"{astre:g}",
                "prédiction": predire(methode, ips, astre),
                "méthode": methode,
            })


if __name__ == "__main__":
    for methode in METHODES:
        scores = calculer_scores(methode)
        ecrire_scores(scores, methode)
        print(f"--- Méthode {methode} ---")
        if methode == 1:
            score_max = calculer_score_max(1)
            basse, haute = bornes_indecis(score_max)
            print(f"Score max : {score_max:g} | score IPS de référence ({PART_SCORE_IPS:.0%}) : "
                  f"{score_reference(score_max):g} | Indécis.e entre {basse:g} et {haute:g}")
        for etudiant, (ips, astre) in scores.items():
            if methode == 1:
                detail = f"{ips:g}"
            else:
                detail = f"IPS {ips:g} / ASTRE {astre:g} (part IPS {part_ips(ips, astre):.0%})"
            print(f"{etudiant} : {detail} -> {predire(methode, ips, astre)}")
    print(f"Scores écrits dans {FICHIER_SCORES.name}")
