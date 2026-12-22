# =============================================================================================================
# CE QUE FAIT LE CODE
#   Il importe les variables de marché et de commerce mondial des scénarios EBA : taux swap, iTraxx, taux de change,
#   actions, matières premières et demande étrangère. Stress tests 2011, 2014, 2016, 2018, 2020, 2021, 2023 et 2025.
#
# OUTPUT : deux fichiers, avec une ligne par stress test et par nom (une devise, un indice, une matière première...)
#   - Data/EBA_import/EBA_marches_niveaux.csv    : les variables données en central et en adverse (1655 lignes)
#   - Data/EBA_import/EBA_marches_deviations.csv : les variables données seulement en écart (223 lignes).
#     Les colonnes `unite` et `ecart_par_rapport_a` disent comment lire l'écart (au point de départ ou au central).
#   Pour les taux swap, il y a une ligne par devise et par maturité.
#   Les chiffres 1, 2, 3 à la fin des colonnes = 1re, 2e et 3e année du scénario (pour 2025 : 2025, 2026, 2027).
#
# COMMENT
#   1. 2020 à 2025 : on lit les feuilles des Excel de l'EBA.
#   2. 2011, 2016 et 2018 : on lit le texte des tableaux dans les PDF.
#   3. 2014 : les tableaux sont des images, ils sont lus par Fichiers_EBA/lire_2014_marches.py.
#   4. Les chiffres écrits dans le texte des PDF, sans tableau, sont recopiés à la main (voir `texte_pdf`).
#   5. On donne le même nom à chaque ligne d'une année à l'autre (ex : EUR/USD -> EURUSD) et on enregistre.
#
# A SAVOIR
#   - Gaz de 2023 : c'est un prix (EUR/MWh), pas un écart.
#   - Taux de change de 2014 : le PDF donne un seul chiffre par devise. On suppose que le choc dure les 3 années.
#   - Taux de change de 2011 : ils sont contre le dollar et arrondis à 0,1.
#
# POUR LE LANCER, depuis la racine du projet : python Data/EBA_import/Import_EBA_marches.py
# =============================================================================================================

import pandas as pd
import pdfplumber
from Fichiers_EBA.lire_2014_marches import actions_2014, swap_2014

# ------------------ Années où un excel est disponible -----------------------------------------------------------

dossier = "Data/EBA_import/Fichiers_EBA/"

fichiers = {
    2020: "2020 EU-wide stress test - Macroeconomic scenario.xlsx",
    2021: "2021 EU-wide stress test - Macroeconomic scenario.xlsx",
    2023: "2023-03-20 - ESRB - 2023 EBA macrofinancial scenario (updated 20 March 2023).xlsx",
    2025: "2025 EU-wide stress test - Macro financial scenario (updated 26 February 2025)-incl disclaimer for EBA (5).xlsx",
}

colonnes_niveaux = ['depart', 'central_1', 'central_2', 'central_3', 'adverse_1', 'adverse_2', 'adverse_3']
colonnes_deviations = ['adverse_1', 'adverse_2', 'adverse_3']

niveaux = []                        # un tableau par feuille et par stress test
deviations = []

for exercice, fichier in fichiers.items():
    excel = pd.read_excel(dossier + fichier, sheet_name=None, header=None)

    # ------------------ Tableau 1 : baseline et adverse ---------------------------------------------------------

    # ---- Taux swap : une ligne par devise et par maturité
    t = excel['SWAP rates']
    t[1] = t[1].ffill()                             # la devise n'est écrite que sur la 1re ligne : on la recopie en dessous
    debut = 4 if exercice in [2020, 2021] else 5    # à partir de 2023 il y a une colonne de départ en plus
    bloc = t[t[2].notna()][[1, 2, 3] + list(range(debut, debut + 6))]
    bloc.columns = ['nom', 'maturite'] + colonnes_niveaux
    bloc.insert(0, 'variable', 'Swap rates')
    bloc.insert(0, 'annee', exercice)
    niveaux.append(bloc)

    # ---- iTraxx et taux de change : une ligne par indice ou par devise
    for var in ['Itraxx', 'Exchange rates']:
        t = excel[var]
        bloc = t[t[1].notna() & t[2].notna()][[1, 2, 3, 4, 5, 6, 7, 8]]
        bloc.columns = ['nom'] + colonnes_niveaux
        bloc.insert(0, 'variable', var)
        bloc.insert(0, 'annee', exercice)
        niveaux.append(bloc)

    # ------------------ Tableau 2 : écart au point de départ ----------------------------------------------------

    # ---- Actions, matières premières et demande étrangère
    feuille_demande = 'Foreign Demand' if exercice == 2021 else 'ForeignDemandall'
    for var, feuille in [('Stock prices', 'Stock prices'), ('Foreign demand', feuille_demande)]:
        t = excel[feuille]
        bloc = t[t[1].notna() & t[2].notna()][[1, 2, 3, 4]]
        bloc.columns = ['nom'] + colonnes_deviations
        bloc.insert(0, 'variable', var)
        bloc.insert(0, 'annee', exercice)
        deviations.append(bloc)

# ------------------ Années où seul le pdf est disponible --------------------------------------------------------

def lire_tableau(fichier, page, n, droite=None):
    """Lit une page : une ligne par nom, avec n chiffres par ligne.
    droite : si on le donne, on ignore tout ce qui est à droite de cette position"""
    with pdfplumber.open(dossier + fichier) as pdf:
        p = pdf.pages[page - 1]
        if droite is not None:
            p = p.crop((0, 0, droite, p.height))
        texte = p.extract_text()
    texte = texte.replace('\u2010', '-')                             # le PDF 2016 a un signe moins spécial
    lignes = []
    for ligne in texte.split('\n'):
        mots = ['nan' if m == '-' else m for m in ligne.split()]     # un tiret seul = pas de valeur
        try:
            chiffres = [float(m) for m in mots[-n:]]
        except ValueError:
            continue
        if len(mots) > n:
            lignes.append([' '.join(mots[:-n])] + chiffres)
    return pd.DataFrame(lignes).set_index(0)

def ajouter(liste, bloc, exercice, variable, colonnes):
    """Donne leur nom aux colonnes, ajoute l'année et la variable, et range le bloc dans la liste"""
    bloc.columns = colonnes
    bloc = bloc.rename_axis('nom').reset_index()
    bloc.insert(0, 'variable', variable)
    bloc.insert(0, 'annee', exercice)
    liste.append(bloc)

def ajouter_swap(t, exercice, devises):
    """Pour les swaps : la maturité est au début de la ligne, et la devise est donnée par l'ordre des lignes"""
    t.columns = colonnes_niveaux
    t.insert(0, 'maturite', t.index.str.split().str[-1])             # "EUR 3Y" -> "3Y"
    t.index = [devise for devise in devises for _ in range(len(t) // len(devises))]
    t = t.dropna(subset=['central_1'])
    ajouter(niveaux, t, exercice, 'Swap rates', ['maturite'] + colonnes_niveaux)

# ---- 2018
fichier = '2018_scenario_macro.pdf'

# Swaps, pages 18 à 22 : départ, 3 central, 3 écarts, 3 adverse. On ne garde pas les écarts.
t = pd.concat([lire_tableau(fichier, page, 10) for page in [18, 19, 20, 21, 22]])
ajouter_swap(t.iloc[:, [0, 1, 2, 3, 7, 8, 9]], 2018,
             ['EUR', 'CZK', 'DKK', 'HRK', 'HUF', 'PLN', 'RON', 'SEK', 'GBP', 'NOK', 'USD',
              'CHF', 'TRY', 'RUB', 'BRL', 'MXN', 'CLP', 'AUD', 'CAD', 'HKD', 'ZAR'])

ajouter(deviations, lire_tableau(fichier, 15, 3), 2018, 'Stock prices', colonnes_deviations)
t = lire_tableau(fichier, 17, 3)                                     # 7 taux de change, puis la demande
ajouter(deviations, t[:7], 2018, 'Exchange rates', colonnes_deviations)
ajouter(deviations, t[7:], 2018, 'Foreign demand', colonnes_deviations)
t = lire_tableau(fichier, 22, 3)                                     # la page contient aussi des swaps
ajouter(deviations, t[t.index.str.startswith('iTraxx')], 2018, 'Itraxx', colonnes_deviations)

# ---- 2016
fichier = '2016_scenario_macro.pdf'

t = lire_tableau(fichier, 15, 10)
ajouter_swap(t.iloc[:, [0, 1, 2, 3, 7, 8, 9]], 2016,
             ['EUR', 'USD', 'GBP', 'CZK', 'DKK', 'HRK', 'HUF', 'PLN', 'SEK'])

ajouter(deviations, lire_tableau(fichier, 5, 3), 2016, 'Stock prices', colonnes_deviations)
t = lire_tableau(fichier, 4, 3, droite=280)                          # il y a du texte à droite du tableau
ajouter(deviations, t, 2016, 'Exchange rates', colonnes_deviations)
t = lire_tableau(fichier, 7, 3)[-2:]                                 # les 2 dernières lignes de la page
t.index = ['Euro area foreign demand', 'EU foreign demand']
ajouter(deviations, t, 2016, 'Foreign demand', colonnes_deviations)

# ---- 2014 : les tableaux sont des images, on les lit dans lire_2014_marches.py
excel_2025 = pd.read_excel(dossier + fichiers[2025], sheet_name='GDP', header=None)
noms = excel_2025[excel_2025[2].str.len() == 2].set_index(2)[1].str.strip()     # code -> nom du pays

t = actions_2014()
t.index = t.index.map(noms)
ajouter(deviations, t, 2014, 'Stock prices', colonnes_deviations)
ajouter_swap(swap_2014(), 2014, ['EUR'])

# ---- 2011 : le choc sur les actions est le même les deux années
t = lire_tableau('2011_scenario_adverse.pdf', 8, 2)                  # taux longs, puis actions
ajouter(deviations, t[[2, 2]], 2011, 'Stock prices', ['adverse_1', 'adverse_2'])

# Taux de change de 2011 : tableau par pays (2 chiffres par pays), et contre le dollar
devises_2011 = {
    1: ['', '', 'BGN', '', 'CZK', 'DKK', '', '', 'EUR', '', '', 'HUF', '', '', 'LVL', 'LTL', ''],
    2: ['', '', 'PLN', '', 'RON', '', '', '', 'SEK', 'GBP', 'NOK'],
}
for page, devises in devises_2011.items():
    with pdfplumber.open(dossier + '2011_tableau_par_pays.pdf') as pdf:
        texte = pdf.pages[page - 1].extract_text().replace('(1) ', '')
    lignes = [l.split()[-2 * len(devises):] for l in texte.split('\n') if l.startswith('Nominal USD')]
    central, adverse = lignes[0], lignes[2]                          # 0 = central, 1 = écart, 2 = adverse
    t = pd.DataFrame({'central_1': central[0::2], 'central_2': central[1::2],
                      'adverse_1': adverse[0::2], 'adverse_2': adverse[1::2]}, index=devises).astype(float)
    t = t[t.index != '']                                             # une seule ligne par devise
    t.index = 'USD' + t.index
    ajouter(niveaux, t, 2011, 'Exchange rates', t.columns)

# ---- Chiffres écrits dans le texte des PDF, et pas dans un tableau : recopiés à la main
texte_pdf = pd.DataFrame([
    [2016, 'Foreign demand', 'Oil prices', -48, -44, -44],                      # page 4 : "about 48%", "about 44%"
    [2014, 'Foreign demand', 'EU foreign demand', -5.5, -11.3, -11.7],          # page 12
    [2014, 'Foreign demand', 'Oil prices', 0, 0, 0],                            # page 10 : identique au central
    [2014, 'Foreign demand', 'Non-oil commodity prices', 0, 0, 0],              # page 10
    [2011, 'Foreign demand', 'Oil prices', 0, 0, None],                         # page 3 : pas de choc
    [2011, 'Foreign demand', 'Non-oil commodity prices', 0, 0, None],           # page 3
    # 2014, page 8 : un seul chiffre par devise, sans année. On suppose que le choc dure les 3 années.
    [2014, 'Exchange rates', 'EURCZK', 15, 15, 15],
    [2014, 'Exchange rates', 'EURHRK', 15, 15, 15],
    [2014, 'Exchange rates', 'EURHUF', 25, 25, 25],
    [2014, 'Exchange rates', 'EURPLN', 25, 25, 25],
    [2014, 'Exchange rates', 'EURRON', 15, 15, 15],
], columns=['annee', 'variable', 'nom'] + colonnes_deviations)
deviations.append(texte_pdf)

# ------------------ On rassemble tout ---------------------------------------------------------------------------

EBA_niveaux = pd.concat(niveaux)
EBA_deviations = pd.concat(deviations)

# ------------------ Même nom d'une année à l'autre --------------------------------------------------------------

meme_nom = {
    'iTraxx Overall 5Y': 'iTraxx Overall 5y',
    'iTraxx Crossover 5Y': 'iTraxx Crossover 5y',
    'iTraxx Sen. financials 5Y': 'iTraxx Sen-financials 5y',
    'iTraxx Sub. financials 5Y': 'iTraxx Sub-financials 5y',
    'EUR-rest of world': 'EUR-rest of the world',
    'Rest of the World': 'Rest of the world',
    'Australia and New Zealand': 'Australia & New Zealand',
    'Turkey': 'Türkiye',
    'Luxemburg': 'Luxembourg',
    'Euro Area': 'Euro area',
    'Global metal prices': 'Metal prices',
}
EBA_niveaux['nom'] = EBA_niveaux['nom'].str.strip().str.replace('/', '').replace(meme_nom)     # EUR/USD -> EURUSD
EBA_deviations['nom'] = EBA_deviations['nom'].str.strip().replace(meme_nom)

# ------------------ Unité et référence des écarts ---------------------------------------------------------------

EBA_deviations['unite'] = '%'
EBA_deviations.loc[EBA_deviations['variable'] == 'Itraxx', 'unite'] = 'points de base'
EBA_deviations['ecart_par_rapport_a'] = 'depart'
EBA_deviations.loc[EBA_deviations['annee'] < 2020, 'ecart_par_rapport_a'] = 'central'

# Le gaz de 2023 est un prix, pas un écart
gaz_2023 = EBA_deviations['nom'] == 'Gas prices (level in EUR/MWh)'
EBA_deviations.loc[gaz_2023, 'unite'] = 'EUR/MWh'
EBA_deviations.loc[gaz_2023, 'ecart_par_rapport_a'] = None

# ------------------ On enregistre -------------------------------------------------------------------------------

EBA_niveaux = EBA_niveaux[['annee', 'variable', 'nom', 'maturite'] + colonnes_niveaux].sort_values('annee', kind='stable')
EBA_deviations = EBA_deviations.sort_values('annee', kind='stable')
EBA_niveaux.to_csv("Data/EBA_import/EBA_marches_niveaux.csv", index=False)
EBA_deviations.to_csv("Data/EBA_import/EBA_marches_deviations.csv", index=False)

print(EBA_niveaux.groupby(['variable', 'annee']).size().unstack())
print(EBA_deviations.groupby(['variable', 'annee']).size().unstack())
