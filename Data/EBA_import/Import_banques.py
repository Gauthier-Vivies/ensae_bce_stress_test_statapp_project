import pandas as pd

dossier = "Data/EBA_import/Banques_import/"

# Pour chaque variable, son code dans chaque fichier (il change à chaque test)
codes = {
    'CET1':          {2014: 993441, 2016: 1690847, 2018: 183759, 2021: 213761, 2023: 2337061, 2025: 2537061},
    'REA':           {2014: 993434, 2016: 1690845, 2018: 183107, 2021: 213508, 2023: 2335008, 2025: 2535008},
    'Resultat_net':  {2014: 993014, 2016: 1690715, 2018: 183615, 2021: 213615, 2023: 2336015, 2025: 2536015},
    'Pertes_credit': {2014: 993007, 2016: 1690710, 2018: 183610, 2021: 213610, 2023: 2336010, 2025: 2536010},
}

banques = []                        # un tableau par stress test

for annee in [2014, 2016, 2018, 2021, 2023, 2025]:

    # ---- Lecture du fichier
    encodage = 'cp1252' if annee in [2016, 2018, 2021] else 'utf-8'
    t = pd.read_csv(dossier + f"TRA_OTH_{annee}.csv", encoding=encodage, low_memory=False)
    t = t.rename(columns={'Bank_code': 'LEI_Code', 'LEI_code': 'LEI_Code', 'AMOUNT': 'Amount'})

    date = (annee - 1) * 100 + 12                   # décembre de l'année d'avant, ex : 202412

    blocs = []
    for variable in codes:

        # ---- On ne garde que les lignes de cette variable
        lignes_variable = t[t['Item'] == codes[variable][annee]]

        # ---- Point de départ : recalculé par l'EBA (scénario 11) en 2018 et 2025, pour CET1 et REA seulement
        depart = 11 if annee in [2018, 2025] and variable in ['CET1', 'REA'] else 1

        # ---- Une colonne par scénario et par année
        colonnes = {
            f'{variable}_depart':    (depart, date),
            f'{variable}_central_1': (2, date + 100),          # ex : 202512
            f'{variable}_central_2': (2, date + 200),
            f'{variable}_central_3': (2, date + 300),
            f'{variable}_adverse_1': (3, date + 100),
            f'{variable}_adverse_2': (3, date + 200),
            f'{variable}_adverse_3': (3, date + 300),
        }
        for nom, (scenario, periode) in colonnes.items():
            lignes = lignes_variable[(lignes_variable['Scenario'] == scenario) & (lignes_variable['Period'] == periode)]
            bloc = lignes.set_index('LEI_Code')['Amount'].astype(float)
            if variable == 'CET1':
                bloc = bloc * 100                   # 0.128 -> 12.8 %
            blocs.append(bloc.rename(nom))

    tableau = pd.concat(blocs, axis=1)

    # ---- Nom et pays de chaque banque (en 2014, ils sont dans un autre fichier)
    if annee == 2014:
        infos = pd.read_excel(dossier + "Metadata.xlsx",
                              sheet_name='List of Financial Institutions', header=None)
        infos = infos.iloc[4:, 1:4]
        infos.columns = ['Country_code', 'Bank_name', 'LEI_Code']
    else:
        infos = t.drop_duplicates('LEI_Code')
    infos = infos.set_index('LEI_Code')

    tableau.insert(0, 'annee', annee)
    tableau.insert(0, 'code', infos['Country_code'].replace('GB', 'UK'))       # comme dans EBA_scenario
    tableau.insert(0, 'banque', infos['Bank_name'])
    banques.append(tableau)

EBA_banques = pd.concat(banques)
EBA_banques.to_csv("Data/EBA_import/EBA_banques.csv", index_label='LEI')
print(EBA_banques.shape)
print(EBA_banques.groupby('annee').size())

