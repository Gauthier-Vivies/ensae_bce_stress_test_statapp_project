# =============================================================================================================
# CE QUE FAIT LE CODE
#   Il importe et formate les scénarios macroéconomiques des stress tests EBA, de 2009 à 2025 :
#   2009, 2010, 2011, 2014, 2016, 2018, 2020, 2021, 2023 et 2025.
#
# OUTPUT : Data/EBA_import/EBA_scenario_pays.csv
#   Une ligne = un pays et une année de stress test (387 lignes).
#   Colonnes : code et pays, annee (celle du stress test), puis une colonne par variable, scénario et année.
#       ex : GDP_adverse_2026 = croissance du PIB en 2026 dans le scénario adverse
#   Variables (en %) :
#       GDP = croissance du PIB              Unemployment    = taux de chômage
#       HICP = inflation                     Long-term rates = taux d'intérêt à 10 ans
#       RRE prices = immobilier résidentiel  CRE prices      = immobilier commercial (variation des prix)
#   Une case vide = chiffre non publié par l'EBA, ou année que ce stress test ne couvre pas. Ce n'est pas un 0.
#
# COMMENT
#   1. 2020 à 2025 : on lit les Excel de l'EBA (une feuille par variable, une ligne par pays).
#   2. 2009 à 2011, 2016 et 2018 : on lit le texte des tableaux dans les PDF. On garde les lignes qui finissent
#      par le bon nombre de chiffres, puis on choisit les colonnes utiles.
#   3. 2014 : les tableaux du PDF sont des images, ils sont lus par Fichiers_EBA/lire_2014.py.
#   4. On met tous les stress tests les uns sous les autres et on enregistre.
#
# POUR LE LANCER, depuis la racine du projet : python Data/EBA_import/Import_EBA_scenario.py
# =============================================================================================================

import pandas as pd
import pdfplumber

# ------------------ Années où un excel est disponible ----------------------------------------------------------

# Pour 2020 à 2025 un fichier excel avec les scénarios par pays est disponible il suffit donc de l'importer
dossier = "Data/EBA_import/Fichiers_EBA/"

EBA_2020 = pd.read_excel(dossier + "2020 EU-wide stress test - Macroeconomic scenario.xlsx", sheet_name=None, header=None)
EBA_2021 = pd.read_excel(dossier + "2021 EU-wide stress test - Macroeconomic scenario.xlsx", sheet_name=None, header=None)
EBA_2023 = pd.read_excel(dossier + "2023-03-20 - ESRB - 2023 EBA macrofinancial scenario (updated 20 March 2023).xlsx", sheet_name=None, header=None)
EBA_2025 = pd.read_excel(dossier + "2025 EU-wide stress test - Macro financial scenario (updated 26 February 2025)-incl disclaimer for EBA (5).xlsx", sheet_name=None, header=None)

# On formate ensuite les données en format long
fichiers = {2020: EBA_2020, 2021: EBA_2021, 2023: EBA_2023, 2025: EBA_2025}
variables = ['GDP', 'HICP', 'RRE prices', 'Unemployment', 'CRE prices', 'Long-term rates']

nom_pays = EBA_2025['GDP'][2].str.len() == 2
noms = EBA_2025['GDP'][nom_pays].set_index(2)[1].str.strip()

exercices = []                       # un tableau par stress test

for exercice, fichier in fichiers.items():
    blocs = []                       # un bloc par variable

    for var in variables:
        t = fichier[var]

        # On récupère le numéro des colonnes utiles
        annees = pd.to_numeric(t.iloc[4], errors='coerce').dropna()[-6:]

        # On récupère les lignes qui correspondent à un pays
        bloc = t[t[2].str.len() == 2].set_index(2)[annees.index]

        # Renommer les colonnes
        a = annees.astype(int).tolist()
        bloc.columns = [f'{var}_central_{x}' for x in a[:3]] + [f'{var}_adverse_{x}' for x in a[3:]]
        blocs.append(bloc)

    # Coller les 6 variables côte à côte
    tableau = pd.concat(blocs, axis=1, join='inner')
    tableau.insert(0, 'annee', exercice)
    tableau.insert(0, 'pays', noms)
    exercices.append(tableau)

# ------------------ Années où seul le pdf est disponible --------------------------------------------------------

# Pour ces années seul un pdf est disponible avec le scénario dans un tableau en annexe. On va donc directement 
# lire le scénario depuis le pdf.

# Comment le code fonctionne : 
# Pour chaque année il récupère les pages du PDF où se trouvent les tableaux, découpe chaque ligne et chaque mot. 
# Puis formate les chiffres ainsi récupérer en df.

# Nom du pays -> code, pour coller avec les tableaux Excel
codes = {nom: code for code, nom in noms.items()}
codes.update({'Turkey': 'TR', 'Rest of the World': 'WR', 'Euro Area': 'EA',
              'Czech R.': 'CZ', 'Australia and New Zealand': 'AU'})

def lire_tableau(fichier, page, n):
    """Lit une page : une ligne par pays, avec n chiffres par ligne"""
    with pdfplumber.open("Data/EBA_import/Fichiers_EBA/" + fichier) as pdf:
        texte = pdf.pages[page - 1].extract_text()
    texte = texte.replace('\u2010', '-')      # le PDF 2016 a un signe moins spécial
    lignes = []
    for ligne in texte.split('\n'):
        mots = ligne.split()
        try:
            chiffres = [float(m) for m in mots[-n:]]
        except ValueError:
            continue
        if len(mots) > n:
            lignes.append([' '.join(mots[:-n])] + chiffres)
    return pd.DataFrame(lignes).set_index(0).rename(index=codes)

def lire_couche(fichier, page, debut, pays):
    """Lit les lignes qui commencent par `debut` : 2 chiffres (2 années) par pays.
    Renvoie une liste de tableaux, un par ligne trouvée."""
    with pdfplumber.open("Data/EBA_import/Fichiers_EBA/" + fichier) as pdf:
        texte = pdf.pages[page - 1].extract_text()
    texte = texte.replace('(1) ', '').replace('%', '').replace('n.a.', 'nan')
    tableaux = []
    for ligne in texte.split('\n'):
        if ligne.startswith(debut):
            try:
                chiffres = [float(m) for m in ligne.split()[-2 * len(pays):]]
            except ValueError:
                continue
            tableaux.append(pd.DataFrame({0: chiffres[0::2], 1: chiffres[1::2]}, index=pays))
    return tableaux

# variable : (page, nombre de chiffres, début du central, début de l'adverse)
pdfs = {
    2018: ('2018_scenario_macro.pdf', {
        'GDP': (9, 11, 0, 6),            'HICP': (12, 11, 0, 6),
        'RRE prices': (13, 11, 0, 6),    'Unemployment': (11, 10, 0, 6),
        'CRE prices': (14, 11, 0, 6),    'Long-term rates': (16, 10, 1, 7)}),
    2016: ('2016_scenario_macro.pdf', {
        'GDP': (8, 10, 0, 6),            'HICP': (11, 10, 0, 6),
        'RRE prices': (13, 10, 0, 6),    'Unemployment': (12, 9, 0, 6),
        'CRE prices': (14, 10, 0, 6),    'Long-term rates': (3, 10, 4, 7)}),
}

for exercice, (fichier, tableaux) in pdfs.items():
    annees = [exercice, exercice + 1, exercice + 2]
    blocs = []
    for var, (page, n, c, a) in tableaux.items():
        t = lire_tableau(fichier, page, n)
        if exercice == 2016 and var in ['GDP', 'HICP']:
            hors_ue = lire_tableau(fichier, 7, 10)      # page 7 : 18 lignes de PIB, puis 18 d'inflation
            t = pd.concat([t, hors_ue[:18] if var == 'GDP' else hors_ue[18:]])
        bloc = t.iloc[:, [c, c + 1, c + 2, a, a + 1, a + 2]]
        bloc.columns = [f'{var}_central_{x}' for x in annees] + [f'{var}_adverse_{x}' for x in annees]
        blocs.append(bloc)
    tableau = pd.concat(blocs, axis=1)
    tableau.insert(0, 'annee', exercice) 
    tableau.insert(0, 'pays', noms)
    exercices.append(tableau)

t = lire_tableau('2010_rapport_prix_immobilier.pdf', 54, 11)
pib = t[0::2]                                      # lignes 0, 2, 4...
chomage = t[1::2]                                  # lignes 1, 3, 5...
pays_2009 = pib.index.str.replace(' GDP', '')      # "FR GDP" -> "FR"

blocs = []
for var, bloc in [('GDP', pib), ('Unemployment', chomage)]:
    bloc = bloc.iloc[:, [3, 5, 4, 7]]
    bloc.columns = [f'{var}_central_2009', f'{var}_central_2010',
                    f'{var}_adverse_2009', f'{var}_adverse_2010']
    bloc.index = pays_2009
    blocs.append(bloc.rename(index=codes))
tableau = pd.concat(blocs, axis=1)
tableau.insert(0, 'annee', 2009)
tableau.insert(0, 'pays', noms)
exercices.append(tableau)


fichier = '2010_scenario_macro.pdf'
variables_2010 = ['GDP', 'Unemployment', 'Long-term rates', 'HICP']
blocs = []
for scenario, page in [('central', 4), ('adverse', 5)]:
    # Pays avec 6 chiffres : PIB, chômage, taux court, taux long, change, inflation
    t6 = lire_tableau(fichier, page, 6).iloc[:, [0, 1, 3, 5]]
    # Pays avec 5 chiffres : il n'y a pas de taux court
    t5 = lire_tableau(fichier, page, 5).iloc[:, [0, 1, 2, 4]]
    t5 = t5[t5.index.isin(noms.index)]
    t6.columns = t5.columns = variables_2010

    # Chaque pays apparaît 2 fois : d'abord 2010, puis 2011
    debut = pd.concat([t6[:len(t6) // 2], t5[:len(t5) // 2]])
    fin   = pd.concat([t6[len(t6) // 2:], t5[len(t5) // 2:]])
    blocs.append(debut.add_suffix(f'_{scenario}_2010'))
    blocs.append(fin.add_suffix(f'_{scenario}_2011'))

# Prix immobiliers : tableau couché, page 53 du rapport, en deux groupes de pays
groupe1 = ['UK', 'DE', 'FR', 'NL', 'ES', 'IT', 'BE', 'SE', 'AT', 'DK']
groupe2 = ['GR', 'IE', 'CY', 'LU', 'MT', 'PT', 'SI', 'FI', 'HU', 'PL']
haut = lire_couche('2010_rapport_prix_immobilier.pdf', 53, 'year (y-o-y)', groupe1)[:4]
bas  = lire_couche('2010_rapport_prix_immobilier.pdf', 53, 'year (y-o-y)', groupe2)[4:]
ordre = ['CRE prices_central', 'RRE prices_central', 'CRE prices_adverse', 'RRE prices_adverse']
for nom, h, b in zip(ordre, haut, bas):
    bloc = pd.concat([h, b])
    bloc.columns = [f'{nom}_2010', f'{nom}_2011']
    blocs.append(bloc)

tableau = pd.concat(blocs, axis=1)
tableau.insert(0, 'annee', 2010)
tableau.insert(0, 'pays', noms)
exercices.append(tableau)

pays_2011 = {
    1: ['AT', 'BE', 'BG', 'CY', 'CZ', 'DK', 'EE', 'FI', 'FR', 'DE', 'GR', 'HU', 'IE', 'IT',
        'LV', 'LT', 'LU'],
    2: ['MT', 'NL', 'PL', 'PT', 'RO', 'SK', 'SI', 'ES', 'SE', 'UK', 'NO'],
}
lignes_2011 = {
    'GDP': 'GDP at constant prices',              'HICP': 'Inflation',
    'RRE prices': 'Residential Property Prices',  'Unemployment': 'Unemployment rate',
    'CRE prices': 'Commercial Property Prices',   'Long-term rates': 'Long-term interest rates',
}
blocs = []
for var, debut in lignes_2011.items():
    page1 = lire_couche('2011_tableau_par_pays.pdf', 1, debut, pays_2011[1])
    page2 = lire_couche('2011_tableau_par_pays.pdf', 2, debut, pays_2011[2])
    # Chaque variable apparaît 3 fois : 0 = central, 1 = écart, 2 = adverse
    for scenario, i in [('central', 0), ('adverse', 2)]:
        bloc = pd.concat([page1[i], page2[i]])
        bloc.columns = [f'{var}_{scenario}_2011', f'{var}_{scenario}_2012']
        blocs.append(bloc)
tableau = pd.concat(blocs, axis=1)
tableau.insert(0, 'annee', 2011)
tableau.insert(0, 'pays', noms)
exercices.append(tableau)

from Fichiers_EBA.lire_2014 import stress_test_2014

tableau = stress_test_2014()
tableau.insert(0, 'pays', noms)
exercices.append(tableau)

EBA_scenario = pd.concat(exercices)
EBA_scenario.to_csv("Data/EBA_import/EBA_scenario_pays.csv", index_label='code')