# Filtrage 3A : prédire le choix de filière IPS / ASTRE

En 3A, les étudiants choisissent entre deux filières :

- **ASTRE** (Automatisation et Système Temps Réel Embarqué), plutôt orientée *hardware* ;
- **IPS** (Interaction Personne Système), plutôt orientée *software*.

L'objectif est d'**anticiper ce choix** à partir des réponses à un questionnaire qui ne parle
pas directement de la filière (matières préférées, langages, jeux vidéo, OS, entreprises visées…).
Chaque étudiant est classé **IPS**, **ASTRE** ou **Indécis.e**.

Trois méthodes sont implémentées et comparées sur une même figure.

## Fichiers

| Fichier | Rôle |
|---|---|
| `Questionnaire 3A (réponses) - Réponses au formulaire 1.csv` | Export des réponses au formulaire (données d'entrée). |
| `Hypothèses.csv` | Les hypothèses : ce qu'une réponse laisse penser de la filière, avec son poids et son importance. |
| `calcul_score.py` | Teste chaque hypothèse sur chaque étudiant, calcule les scores des 3 méthodes et écrit `score.csv`. |
| `score.csv` | Résultat : un score et une prédiction par étudiant et par méthode. |
| `Courbe.py` | Lit `score.csv` et affiche la figure de comparaison des 3 méthodes. |

## Utilisation

```bash
pip install matplotlib
python calcul_score.py   # calcule les scores et remplit score.csv
python Courbe.py         # affiche la figure
```

Relancez `calcul_score.py` après chaque modification de `Hypothèses.csv` ou des réponses.

Dans la fenêtre du graphique, **survolez une barre** des méthodes 1 ou 2 pour afficher le numéro
étudiant et le détail de ses scores. Au-delà de 30 étudiants (`MAX_ETIQUETTES` dans `Courbe.py`),
les numéros sous les barres et les étiquettes de prédiction sont masqués, car ils deviennent
illisibles. Le survol reste alors le moyen de lire le détail.

## Les hypothèses (`Hypothèses.csv`)

Une hypothèse est une **condition vraie ou fausse** sur les réponses d'un étudiant, par exemple
« il cite un langage bas niveau (C, C++, Assembleur, Rust) ». Elle peut combiner plusieurs questions,
par exemple « s'intéresse à la Cybersécurité **et** a déjà utilisé Linux ».

| Colonne | Signification |
|---|---|
| `ID` | Identifiant (H1, H2…), utilisé dans la fonction `evaluer` de `calcul_score.py`. |
| `Hypothèse` | Description en clair. |
| `Poids` | Sens et force du signal : **positif = IPS**, **négatif = ASTRE** (entre −1 et +1). |
| `Degré d'Importance` | Fiabilité de l'hypothèse pour distinguer les filières, de **0 à 5**. |
| `Méthode` | Méthode(s) qui utilisent l'hypothèse, séparées par `;` (ex. `1;2;3`). |

Chaque hypothèse vérifiée rapporte **Poids × Importance** à l'étudiant. Pour les méthodes 1 et 2,
le total est ensuite divisé par la somme des importances (**moyenne pondérée**). La méthode 3
garde les sommes brutes.

### Sélection des hypothèses les plus discriminantes

Nous avions d'abord formulé 36 hypothèses. Nous n'en gardons que **8** : **une hypothèse IPS
et une hypothèse ASTRE pour chacune des quatre questions** qui séparent le mieux le *hardware*
du *software*. H1 à H4 et H5 à H8 suivent le même ordre de thèmes.

| Thème | IPS | ASTRE |
|---|---|---|
| Matières préférées | H1 (ni Électronique, ni Physique, ni Archi.) | H5 (Électronique, Physique ou Archi.) |
| Langage préféré | H2 (Web, Java, C#, WordPress) | H6 (C, C++, Assembleur, Rust) |
| Entreprises visées | H3 (au moins une du logiciel) | H7 (embarqué **et aucune** du logiciel) |
| Sujets d'actualité | H4 (Jeux vidéo, VR, Smartphones) | H8 (Robots, Espace, Voitures élec.) |

Les hypothèses ont été retirées selon quatre critères :

- **importance faible (≤ 2)** : le lien avec la filière est trop indirect (jeux vidéo, IA,
  prise de notes, taille d'entreprise, pays, interface du questionnaire…) ;
- **aucun pouvoir de séparation dans les réponses** : hypothèse vérifiée par personne
  (MacOS, Allemagne, Cybersécurité + Linux) ou par autant de profils IPS que ASTRE
  (Informatique parmi les matières préférées, usage de Linux, programmation personnelle) ;
- **hypothèses trop semblables, fusionnées** : sur une même question, nous avions une hypothèse
  « cite X » et une hypothèse « ne cite aucun Y » (ex. « cite Web/Java » et « ne cite aucun
  langage bas niveau »). Elles mesuraient presque la même chose : nous gardons seulement la
  première ;
- **thème trop rare** : la formation d'origine (informatique / prépa scientifique) n'était
  vérifiée que par 1 étudiant côté IPS et avait une importance de 2 côté ASTRE. La retirer ne
  change aucune prédiction.

**Cas des entreprises (H7)** : presque tous les étudiants citent Thalès, Airbus ou
STMicroelectronics, quelle que soit leur filière. « Vise une entreprise de l'embarqué » était
vérifiée par 9 étudiants sur 10 et tirait tous les scores vers ASTRE. Seul un choix
**exclusivement** embarqué (aucune entreprise du logiciel) est donc compté comme signal ASTRE.

**Équilibre** : H8 (Robots, Espace…) a une importance de 1, car des étudiants au profil IPS
cochent aussi ces sujets. Le score maximal IPS (13) est ainsi égal au score maximal ASTRE (13)
dans les méthodes 2 et 3.

> Pour ajouter une hypothèse : ajoutez une ligne dans `Hypothèses.csv`, puis la condition
> correspondante dans la fonction `evaluer` de `calcul_score.py`.

## Méthode 1 : score IPS seul

**Principe** : on n'utilise que des hypothèses en faveur d'IPS (4 hypothèses : H1 à H4).
Un étudiant qui en vérifie beaucoup est IPS. Un étudiant qui en vérifie peu est ASTRE.

```
score = Σ (Poids × Importance × [hypothèse vérifiée]) / Σ Importance
```

C'est une moyenne pondérée : la somme est divisée par la somme des importances des hypothèses
de la méthode 1.

H1 porte sur l'**absence** d'un signal ASTRE (« ne cite ni Électronique, ni Physique… ») : un
profil IPS qui ne cite aucune matière informatique peut ainsi quand même marquer des points.

**Classement** :

- le **score max** est obtenu quand toutes les hypothèses sont vérifiées (1) ;
- **Indécis.e** : autour de **50 % du score max** (0.5), à ± 10 % du score max, soit
  entre 0.4 et 0.6 ;
- au-dessous de 0.4 : **ASTRE** ; au-dessus de 0.6 : **IPS**.

Ces valeurs sont recalculées automatiquement à partir de `Hypothèses.csv`.

**Affichage** : une barre par étudiant, colorée selon la prédiction. La zone Indécis.e est grisée.

## Méthode 2 : signaux IPS contre signaux ASTRE

**Principe** : on ajoute des hypothèses en faveur d'ASTRE (poids négatif, H5 à H8), puis on
compare les deux familles de signaux.

```
score IPS   = Σ (Poids × Importance des hypothèses IPS vérifiées) / Σ Importance
score ASTRE = Σ (|Poids| × Importance des hypothèses ASTRE vérifiées) / Σ Importance
part IPS    = score IPS / (score IPS + score ASTRE)
```

Σ Importance est la somme des importances de **toutes** les hypothèses de la méthode 2, IPS
comme ASTRE. Les deux scores sont donc des moyennes pondérées sur la même base, ce qui les
rend comparables.

L'hypothèse « par absence » de la méthode 1 (H1) n'est **pas** utilisée ici. Elle est remplacée
par son équivalent ASTRE (H5, « cite Électronique, Physique ou Archi. »).
Sinon, une même réponse compterait deux fois.

**Classement** (sur la part IPS) :

| Part IPS | Prédiction |
|---|---|
| plus de 60 % | IPS |
| de 40 % à 60 % | Indécis.e |
| moins de 40 % | ASTRE |

**Affichage** : diagramme en bâtons divergent. Vers le haut, les points des réponses qui
orientent vers IPS. Vers le bas, ceux qui orientent vers ASTRE. Un losange marque le score
net (IPS − ASTRE), et une étiquette colorée donne la prédiction.

## Méthode 3 : nuage de points et clustering (K-means)

**Principe** : dans les méthodes 1 et 2, nous fixons nous-mêmes les seuils. Dans la méthode 3,
nous laissons un algorithme trouver les groupes d'étudiants qui se ressemblent : c'est de
l'**apprentissage non supervisé**.

1. **Nuage de points** : chaque étudiant devient un point. Son abscisse est son score IPS, son
   ordonnée son score ASTRE. Les hypothèses sont les mêmes que pour la méthode 2, mais ici on
   garde les sommes brutes, sans diviser par la somme des importances. La diagonale IPS = ASTRE
   sépare les profils plutôt IPS (dessous) des profils plutôt ASTRE (dessus).
2. **K-means** (codé à la main dans `calcul_score.py`) :
   1. on choisit K points au hasard comme centres de départ ;
   2. chaque étudiant est rattaché au centre le plus proche ;
   3. chaque centre est déplacé au milieu (barycentre) de ses étudiants ;
   4. on répète les étapes 2 et 3 jusqu'à ce que plus rien ne change.

   Le résultat dépend du point de départ. On lance donc l'algorithme 20 fois et on garde le
   meilleur résultat, celui où les étudiants sont le plus proches de leur centre (inertie la
   plus faible). La graine aléatoire est fixée, pour obtenir le même résultat à chaque exécution.

**Le cluster Indécis.e** : avec un K-means classique à 3 clusters, l'algorithme n'isole pas les
indécis. Il isole plutôt l'étudiant le plus extrême et coupe un groupe en deux. Nous utilisons
donc une **variante contrainte** :

- **2 clusters libres** : chacun est nommé IPS ou ASTRE selon le côté de la diagonale où tombe
  son centre ;
- **1 cluster Indécis.e** : à chaque itération, son centre est ramené sur la diagonale
  IPS = ASTRE. Il ne capte donc que les étudiants qui ont à peu près autant de signaux IPS que
  de signaux ASTRE.

**Affichage** : les points sont colorés selon leur cluster. Chaque cluster est entouré d'un
cercle et son centre est marqué d'une croix.

## Paramètres réglables

| Paramètre | Fichier | Valeur | Effet |
|---|---|---|---|
| `DEMI_LARGEUR_INDECIS` | `calcul_score.py` | 0.1 | Méthodes 1 et 2 : largeur de la zone Indécis.e. |
| `K_CLUSTERS` | `calcul_score.py` | 2 | Méthode 3 : nombre de clusters libres. |
| `CLUSTER_INDECIS` | `calcul_score.py` | True | Méthode 3 : ajoute (ou non) le cluster Indécis.e sur la diagonale. |
| `N_LANCEMENTS`, `GRAINE` | `calcul_score.py` | 20, 42 | Méthode 3 : nombre de lancements de K-means et graine aléatoire. |
| `MARGE_CERCLE` | `Courbe.py` | 1.2 | Méthode 3 : marge entre le point le plus éloigné d'un cluster et son cercle. |

## Limites

- **Poids et importances choisis à la main** : ils reflètent nos hypothèses, pas une mesure
  sur des données. Ils devront être ajustés quand les vrais choix de filière seront connus.
- **Peu de réponses** : les clusters et les seuils sont encore fragiles. Avec plus de données :
  - vérifier que le cluster Indécis.e ne devient ni vide ni trop gros (on pourrait limiter sa
    distance à la diagonale) ;
  - essayer `K_CLUSTERS` = 3 ou 4 pour faire apparaître des sous-profils ;
  - choisir K avec la « méthode du coude » (inertie en fonction de K).
- **Questions non utilisées** : certaines n'ont pas de lien établi avec la filière (sport,
  ordinateur portable, abonnement IA…). Elles ne servent dans aucune hypothèse.
