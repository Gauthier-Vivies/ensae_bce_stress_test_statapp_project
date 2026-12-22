# =============================================================================================================
# CE QUE FAIT LE CODE
#   Il lit le scénario macroéconomique du stress test 2014 dans le PDF, où les tableaux sont des images.
#   Pas besoin de lancer ce fichier : il est appelé par Import_EBA_scenario.py et par lire_2014_marches.py.
#
# OUTPUT : la fonction stress_test_2014() renvoie un tableau, sans créer de fichier.
#   Une ligne = un pays (30 lignes, avec la zone euro et l'UE). Colonnes : annee, puis variable_scénario_année (ex : GDP_adverse_2014).
#
# COMMENT
#   1. On transforme l'image de la page en pixels noirs et blancs.
#   2. On découpe chaque case du tableau, dont la position a été relevée à la main (voir `TABLEAUX`).
#   3. On découpe la case en symboles, et on retrouve chaque chiffre grâce à son dessin (voir `DICTIONNAIRE`).
#   4. On contrôle le résultat : central + écart doit donner l'adverse, à l'arrondi près.
# =============================================================================================================

"""
Lecture du stress test EBA 2014.

Dans ce PDF, les tableaux sont des images : on ne peut pas copier le texte.
On reconnaît donc chaque chiffre à son dessin, car un même chiffre est toujours
dessiné avec exactement les mêmes pixels.

Utilisation, depuis le script d'import :
    from lire_2014 import stress_test_2014
    tableau = stress_test_2014()
"""

import numpy as np
import pandas as pd
import pypdfium2 as pdfium

FICHIER = "Data/EBA_import/Fichiers_EBA/2014_scenario_macro.pdf"


# =============================================================================
# 1. Dictionnaire : dessin -> chiffre
# =============================================================================
# Un dessin est écrit ligne par ligne : # = pixel noir, . = pixel blanc, / = ligne suivante.
# Parfois le signe moins touche le chiffre qui le suit : "-2" et "-4" ont donc leur dessin.

DICTIONNAIRE = {
    # Pages 13 à 17, écriture normale
    ".###./##.##/#...#/#...#/#...#/#...#/#...#/#...#/##.##/.###.": "0",
    "..#/.##/###/..#/..#/..#/..#/..#/..#/..#": "1",
    "..###./.#...#/.#...#/.....#/.....#/....#./...#../..#.../.#..../######": "2",
    ".###./#...#/....#/....#/..##./....#/....#/....#/#...#/.###.": "3",
    "....#./...##./...##./..#.#./..#.#./.#..#./#...#./######/....#./....#.": "4",
    ".####/.#.../##.../#..../####./#...#/....#/....#/#...#/.###.": "5",
    ".####/##..#/#..../#..../#.##./##..#/#...#/#...#/##..#/.###.": "6",
    "######/....#./...#../...#../..#.../..#.../..#.../.##.../.#..../.#....": "7",
    ".###./#...#/#...#/#...#/.###./##..#/#...#/#...#/##..#/.###.": "8",
    ".###./##..#/#...#/#...#/#...#/.####/....#/....#/#..##/.###.": "9",
    "##": ".",
    "###": "-",
    ".....###./....#...#/....#...#/........#/........#/.......#./###...#../.....#.../....#..../...######": "-2",
    ".......#./......##./......##./.....#.#./.....#.#./....#..#./####...#./...######/.......#./.......#.": "-4",

    # Pages 13 à 17, écriture en gras (zone euro et UE)
    ".###../##.##./##..#./#...#./#...##/#...##/#...#./##..#./##.##./.###..": "0",
    "..##/.###/####/#.##/..##/..##/..##/..##/..##/..##": "1",
    "####../#..##./....##/....#./...##./..##../..##../.##.../##..../######": "2",
    ".###../##.##./...##./...##./..##../...##./....##/....#./##.##./####..": "3",
    "....##./...###./...###./..####./..#.##./.##.##./.#..##./#######/....##./....##.": "4",
    ".####./.#..../##..../####../##.##./....##/....##/....##/##.##./.###..": "5",
    ".####/##.##/##.../#..../####./##.##/#...#/#...#/##.##/.###.": "6",
    "#####/...##/...#./..##./..##./.##../.##../.##../.##../.##..": "7",
    ".###./##.##/##..#/##.##/.###./##.##/#...#/#...#/##.##/.###.": "8",
    "..###../.##.##./.#...#./##...#./.##.###/..#####/.....#./.....#./.##.##./.####..": "9",
    "##/##": ".",
    ".......##./......###./......###./.....####./.....#.##./....##.##./....#..##./##########/.......##./.......##.": "-4",

    # Page 4 (taux longs), écriture normale
    ".####../.#..##./#....#./#....#./#....#./#....##/#....#./#....#./#....#./##..##./.####..": "0",
    "..#/.##/###/#.#/..#/..#/..#/..#/..#/..#/..#": "1",
    ".####./##..##/#....#/.....#/....##/....#./...#../.##.../.#..../#...../######": "2",
    ".####./##..##/#....#/.....#/....#./..###./.....#/.....#/#....#/#....#/.####.": "3",
    "....#./...##./...##./..#.#./.#..#./.#..#./#...#./######/....#./....#./....#.": "4",
    ".#####/.#..../.#..../##..../#####./##...#/.....#/.....#/#....#/#....#/.####.": "5",
    "..####./.##..##/.#....#/.#...../.#.###./###...#/##....#/.#....#/.#....#/.##...#/..####.": "6",
    "######/....##/....#./...##./...#../..##../..#.../..#.../..#.../.##.../.##...": "7",
    ".####./##..##/#....#/#....#/##..##/.####./##..##/#....#/#....#/##..##/.####.": "8",
    ".####./##..##/#....#/#....#/#....#/##..##/.###.#/.....#/#....#/##..#./.###..": "9",

    # Page 4 (taux longs), écriture en gras
    ".####./######/##..##/##..##/##..##/##..##/##..##/##..##/##..##/######/.####.": "0",
    "...##/..###/.####/#####/#..##/...##/...##/...##/...##/...##/...##": "1",
    ".####./######/##..##/##..##/....##/...###/..###./.###../.##.../######/######": "2",
    ".####./######/##..##/....##/...##./..####/....##/##..##/##..##/######/.####.": "3",
    "....###./....###./...####./...####./..#####./.##.###./.##.###./########/########/....###./....###.": "4",
    ".#####./.#####./.##..../#####../######./##..##./.....##/##...##/##..##./######./.####..": "5",
    ".####./######/##..##/##..##/.####./.#####/##..##/##..##/##..##/######/.####.": "8",
    ".####./######/##..##/##..##/##..##/######/.#####/....##/##..##/######/.####.": "9",
}


# =============================================================================
# 2 et 3. PDF -> image -> pixels
# =============================================================================

def page_en_pixels(numero):
    """Renvoie l'image de la page : True = pixel noir, False = pixel blanc."""
    pdf = pdfium.PdfDocument(FICHIER)
    images = list(pdf[numero - 1].get_objects(filter=[3]))     # 3 = les images
    image = images[0].get_bitmap().to_pil()
    gris = np.array(image.convert("L"))                        # 0 = noir, 255 = blanc
    return gris < 150


# =============================================================================
# 4. Pays, dans l'ordre des lignes de l'image
# =============================================================================

PAYS = ['BE', 'BG', 'CZ', 'DK', 'DE', 'EE', 'HR', 'IE', 'GR', 'ES',
        'FR', 'IT', 'CY', 'LV', 'LT', 'LU', 'HU', 'MT', 'NL', 'AT',
        'PL', 'PT', 'RO', 'SI', 'SK', 'FI', 'SE', 'UK', 'EA', 'EU']

PAYS_SANS_ESTONIE = [code for code in PAYS if code != 'EE']    # pour les taux longs


# =============================================================================
# 5. Position des cases, relevée à la main sur chaque page
# =============================================================================
# haut    : pixel où commence la première ligne (la Belgique)
# pas     : nombre de pixels entre deux pays
# hauteur : hauteur d'une ligne de chiffres
# central, ecart, adverse : pixel où commencent les colonnes 2014, 2015 et 2016

ANNEES = [2014, 2015, 2016]
LARGEUR = 36                        # largeur d'une case, en pixels

TABLEAUX = {
    'GDP': {
        'page': 13, 'pays': PAYS, 'haut': 40, 'pas': 17, 'hauteur': 10,
        'central': [126, 190, 254], 'ecart': [318, 382, 446], 'adverse': [510, 574, 638]},
    'HICP': {
        'page': 14, 'pays': PAYS, 'haut': 40, 'pas': 17, 'hauteur': 10,
        'central': [126, 190, 254], 'ecart': [318, 382, 446], 'adverse': [510, 574, 638]},
    'RRE prices': {
        'page': 16, 'pays': PAYS, 'haut': 40, 'pas': 17, 'hauteur': 10,
        'central': [126, 190, 254], 'ecart': [318, 382, 446], 'adverse': [510, 574, 638]},
    'Unemployment': {
        'page': 15, 'pays': PAYS, 'haut': 40, 'pas': 17, 'hauteur': 10,
        'central': [130, 206, 282], 'ecart': [358, 434, 510], 'adverse': [586, 662, 738]},
    'CRE prices': {
        'page': 17, 'pays': PAYS, 'haut': 40, 'pas': 17, 'hauteur': 10,
        'central': [148, 212, 276], 'ecart': [340, 404, 468], 'adverse': [532, 596, 660]},
    'Long-term rates': {
        'page': 4, 'pays': PAYS_SANS_ESTONIE, 'haut': 109, 'pas': 19, 'hauteur': 12,
        'ecart': [124, 188, 252], 'central': [380, 444, 508], 'adverse': [572, 636, 700]},
}


# =============================================================================
# 6. Lecture d'une case
# =============================================================================

def decouper(case):
    """Coupe une case en symboles : il y a une colonne vide entre deux symboles."""
    symboles = []
    debut = None
    for x in range(case.shape[1]):
        plein = case[:, x].any()
        if plein and debut is None:
            debut = x                               # un symbole commence
        if not plein and debut is not None:
            symboles.append(case[:, debut:x])       # il est fini, on le range
            debut = None
    return symboles


def en_texte(dessin):
    """Écrit un dessin sous la même forme que les clés du dictionnaire."""
    lignes = [''.join('#' if pixel else '.' for pixel in ligne) for ligne in dessin]
    return '/'.join(ligne for ligne in lignes if '#' in ligne)


def lire(case):
    """Transforme une case en nombre. Erreur si un dessin n'est pas dans le dictionnaire."""
    return float(''.join(DICTIONNAIRE[en_texte(s)] for s in decouper(case)))


def lire_tableau_image(position):
    """Lit un tableau : une ligne par pays, et les colonnes central, ecart, adverse."""
    noir = page_en_pixels(position['page'])
    resultat = {}
    for i, code in enumerate(position['pays']):
        haut = position['haut'] + position['pas'] * i
        bas = haut + position['hauteur']
        ligne = {}
        for bloc in ['central', 'ecart', 'adverse']:
            for annee, gauche in zip(ANNEES, position[bloc]):
                ligne[f'{bloc}_{annee}'] = lire(noir[haut:bas, gauche:gauche + LARGEUR])
        resultat[code] = ligne
    return pd.DataFrame.from_dict(resultat, orient='index')


# =============================================================================
# 7. Contrôle et tableau final
# =============================================================================

def controler(t, var):
    """central + écart doit donner l'adverse, à l'arrondi près."""
    unite = 100 if var == 'Long-term rates' else 1      # écarts en points de base (page 4)
    for annee in ANNEES:
        erreur = (t[f'central_{annee}'] + t[f'ecart_{annee}'] / unite - t[f'adverse_{annee}']).abs()
        assert erreur.max() < 0.16, f"{var} {annee} : erreur pour {erreur.idxmax()}"


def stress_test_2014():
    """Une ligne par pays, avec les colonnes GDP_central_2014, GDP_adverse_2014, etc."""
    blocs = []
    for var, position in TABLEAUX.items():
        t = lire_tableau_image(position)
        controler(t, var)
        colonnes = [f'central_{x}' for x in ANNEES] + [f'adverse_{x}' for x in ANNEES]
        blocs.append(t[colonnes].add_prefix(f'{var}_'))
    tableau = pd.concat(blocs, axis=1)
    tableau.insert(0, 'annee', 2014)
    return tableau


# Cette partie ne s'exécute que si on lance ce fichier directement (pas avec import)
if __name__ == "__main__":
    tableau = stress_test_2014()
    print(tableau)
    print(tableau.shape)
