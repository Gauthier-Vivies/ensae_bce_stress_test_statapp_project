# =============================================================================================================
# CE QUE FAIT LE CODE
#   Il lit deux autres tableaux en image du PDF 2014 : les actions (page 6) et les taux swap en euro (page 8).
#   Pas besoin de lancer ce fichier : il est appelé par Import_EBA_marches.py.
#
# OUTPUT : deux fonctions qui renvoient un tableau, sans créer de fichier.
#   - actions_2014() : une ligne par pays, 3 colonnes (2014, 2015, 2016), écart au central en %
#   - swap_2014()    : une ligne par maturité, 7 colonnes (départ, 3 années en central, 3 années en adverse), en %
#
# COMMENT
#   1. On réutilise les fonctions et le dictionnaire de dessins de lire_2014.py.
#   2. On ajoute les dessins de la page 6, où l'écriture est plus petite.
#   3. On lit chaque tableau case par case. Pour les swaps, on contrôle que central + écart = adverse.
# =============================================================================================================

"""
Stress test 2014 : lecture des actions (page 6) et des taux swap en euro (page 8).

Ces deux tableaux sont des images, comme les autres tableaux de 2014. On réutilise donc
les fonctions de lire_2014.py. On a seulement besoin :
    - des dessins de la page 6, où l'écriture est plus petite que sur les autres pages
    - de la position des cases, relevée à la main
"""

import numpy as np
import pandas as pd
import pypdfium2 as pdfium

from Fichiers_EBA.lire_2014 import DICTIONNAIRE, FICHIER, PAYS, lire

# =============================================================================
# 1. Dessins de la page 6
# =============================================================================
# Quand deux chiffres se touchent, ils ont un seul dessin : "14", "15", "18", "19" et "24".

DICTIONNAIRE.update({
    # Écriture normale
    "..##../####../..##../..##../..##../..##../..##../..##../######": "1",
    ".###../#...#./....#./....#./...##./..##../.##.../##..../######": "2",
    ".###./#..##/....#/...##/.###./....#/....#/#...#/####.": "3",
    "...###./...###./..#.##./..#.##./.#..##./#...##./#######/....##./....##.": "4",
    ".#####/.#..../.#..../.####./.....#/.....#/.....#/#...##/.####.": "5",
    "..###./.#..../#...../#####./#...#./#...##/#...##/##..#./.###..": "6",
    "######/....##/....#./...##./...#../...#../..#.../..#.../.##...": "7",
    ".####./#...#./#...#./##.##./.###../#...#./#...##/#...#./#####.": "8",
    ".###./#...#/#...#/#...#/#####/....#/....#/...##/####.": "9",
    ".###../##..#./#...#./#...##/#...##/#...##/#...#./#...#./.###..": "0",
    "..##.....###./####.....###./..##....#.##./..##....#.##./..##...#..##./..##..#...##./..##..#######/..##......##./######....##.": "14",
    "..##...#####/####...#..../..##...#..../..##...####./..##.......#/..##.......#/..##.......#/..##..#...##/######.####.": "15",
    ".###.....###./#...#....###./....#...#.##./....#...#.##./...##..#..##./..##..#...##./.##...#######/##........##./######....##.": "24",

    # Écriture en gras (zone euro et UE)
    "..##../####../#.##../..##../..##../..##../..##../..##../######": "1",
    ".####./#..##./....##/...##./...##./..##../.##.../##..../######": "2",
    ".###../#..##./...##./...##./.###../...##./...###/#..##./.###..": "3",
    "#####./##..../##..../##..../#####./...##./...###/#..##./.###..": "5",
    ".####./##..../##..../#####./##..##/##..##/##..##/##..#./.###..": "6",
    "..###../.##.##./.#...##/##...##/.##..##/.######/.....#./....##./.####..": "9",
    "..##....####./####...##.##./#.##...##..#./..##...#####./..##....###../..##...##.##./..##..##...##/..##...#...##/######.#####.": "18",
    "..##....###../####...##.##./#.##...#...##/..##..##...##/..##...##..##/..##...######/..##.......#./..##......##./######.####..": "19",
})


# =============================================================================
# 2. Lecture des deux tableaux
# =============================================================================

def image_en_pixels(page, numero):
    """Comme page_en_pixels, mais on choisit l'image : la page 8 en a deux (numero = 0 ou 1)"""
    pdf = pdfium.PdfDocument(FICHIER)
    images = list(pdf[page - 1].get_objects(filter=[3]))
    gris = np.array(images[numero].get_bitmap().to_pil().convert("L"))
    return gris < 150


def lire_grille(noir, lignes, haut, pas, hauteur, colonnes, largeur):
    """Lit un tableau case par case. colonnes = pixel où commence chaque colonne"""
    resultat = {}
    for i, nom in enumerate(lignes):
        y = haut + pas * i
        resultat[nom] = [lire(noir[y:y + hauteur, x:x + largeur]) for x in colonnes]
    return pd.DataFrame.from_dict(resultat, orient='index')


def actions_2014():
    """Une ligne par pays (code), 3 colonnes : 2014, 2015, 2016"""
    return lire_grille(image_en_pixels(6, 0), PAYS, haut=29, pas=20, hauteur=9,
                       colonnes=[112, 176, 240], largeur=58)


def swap_2014():
    """Une ligne par maturité, 7 colonnes : départ, 3 années en central, 3 années en adverse"""
    t = lire_grille(image_en_pixels(8, 1), ['1Y', '2Y', '3Y', '5Y', '7Y', '10Y'], haut=47, pas=20, hauteur=11,
                    colonnes=[178, 247, 316, 385, 454, 523, 592, 661, 730, 799], largeur=62)

    # Contrôle : central + écart (en points de base) doit donner l'adverse, à l'arrondi près
    for i in [1, 2, 3]:
        assert (t[i] + t[i + 6] / 100 - t[i + 3]).abs().max() < 0.11, "erreur de lecture des swaps 2014"
    return t[[0, 1, 2, 3, 4, 5, 6]]
