# Projet de recherche BCE — Données macro-financières & Stress Testing

Le dépôt rassemble les bases de données brutes (fichiers Excel téléchargés depuis les portails officiels)

## 1. État actuel du dépôt

Les données présentes sur ce dépôt sont encore au format brut (4 à 5 fichiers Excel à importer et fusionner). Il faut encore que je fasse la fusion en une table unique (format long recommandé : pays, trimestre, variable, valeur) mais ca devrait être très rapide à faire sous R (ou Python).

Données déjà collectées : 
<img width="905" height="356" alt="image" src="https://github.com/user-attachments/assets/119c3817-df0e-4fd1-a9bd-3b17b7b61a7e" />



Remarque importante sur les fichiers bruts OCDE : certains exports Excel sont en format « large » (dates en colonnes, pays en lignes) avec des cellules fusionnées, une colonne vide d'espacement et des virgules décimales françaises (ex. 4,21). Il faut encore que je nettoie ces en-têtes lors de l'import R (decimal_mark = "," / pivot_longer).

## 2. Choix méthodologiques ?


Pourquoi ces 6 pays et pas d'agrégat « Monde » ?

Les séries harmonisées trimestrielles complètes depuis 1960 pour le « reste du monde » ou les pays émergents n'existent pas dans un cadre homogène.
Le panel des 6 grandes économies avancées (FR, IT, DE, US, JP, UK) capture déjà l'essentiel de la dynamique économique et financière globale avec une bonne profondeur.
Pourquoi ne pas tout forcer dès 1960 (et ne pas interpoler de l’annuel pour avoir du trimestrielle) ?
Données incomplètes / dates de début différentes : il est quasiment impossible d'obtenir en trimestriel harmonisé depuis 1960 l'ensemble des variables de stress (PIB + inflation + chômage + taux d'intérêt + prix de l'immobilier RRE/CRE) pour les 6 pays.

Compromis possible ? : Conserver un socle trimestriel réel et propre (PIB + inflation, 1960+) et isoler le CISS (1980+) à coter pour les modèles à seuil.
Le facteur limitant n'est pas la puissance de calcul brute, mais l'explosion quadratique du nombre de paramètres dans un VAR non contraint ($K + pK^2$ coefficients + $K(K+1)/2$ paramètres dans $\Sigma$).
Avec 6 pays et plusieurs variables, il faudra soit réduire le nombre de variables par pays dans un modèle cœur, soit régulariser (ex. VAR bayésien / a priori type Minnesota ou VAR en panel), soit travailler par blocs séparés.
Multiplier les lignes en passant sur du post-2000 « haute fréquence » ne résout pas le problème de fond : cela ne crée pas de nouveaux épisodes de crise indépendants.

## 3. Ce qu'il reste à faire / Informations à chercher


A. Nettoyage, fusion, harmonisation des données déjà trouvées (R / Python)
[ ] Importer les fichiers Excel bruts, supprimer les lignes d'en-têtes/colonnes vides et gérer les virgules décimales.
[ ] Passer les tables du format large au format long (pays, trimestre, gdp_real, cpi_yoy, ciss).
[ ] Vérifier l'alignement des transformations (ne pas mélanger sans précaution des variations trimestrielles QoQ et des glissements annuels YoY dans la même matrice de covariance des chocs).
[ ] Vérifier les ruptures éventuelles de séries (ex. réunification allemande, passage IPC national $\rightarrow$ HICP côté européen).

B. Données complémentaires à trouver (en gros trimestrielle depuis 1960 sur le reste n’existe pas vrmt)
[ ] Chômage trimestriel harmonisé : trouver sur quelle fenêtre commune (probablement années 1970–1990) on peut l'ajouter sans sacrifier le socle 1960 (option : créer un panel V1 long PIB + inflation et un panel V2 plus court PIB + inflation + chômage).
[ ] Taux d'intérêt / rendements souverains : choisir une convention unique (taux courts/longs ou rendements obligataires) — utile pour compléter le bloc financier/marché.
[ ] Prix de l'immobilier (RRE/CRE) : généralement disponibles sur un historique plus court, à envisager dans un bloc annexe si nécessaire.
[x] (fait, voir la section 5) Scénarios de référence (EBA / ESRB) : récupérer et harmoniser les trajectoires publiques 2021, 2023 et 2025 (baseline et adverse, sur 3 ans) pour pouvoir tester nos métriques de sévérité et de plausibilité.


## 4. Objectif des modèles à tester sur cette base

Les corrélations entre chocs changent-elles en période de crise ? (comparaison VAR/BVAR linéaire vs MS-VAR, TVAR avec le CISS, copules à régimes).
Comment évaluer la plausibilité et la sévérité d'un scénario ? (comparaison avec le cadre du bulletin macroprudentiel de la BCE de novembre 2025 : écarts à la référence, valeurs extrêmes, métrique de divergence).
Comment générer et sélectionner des scénarios cohérents et diversifiés ? (prévisions conditionnelles, score de Vendi, approche LLM).

## 5. Données EBA : ce qui a été importé

Les scénarios et les résultats des stress tests de l'EBA sont importés et formatés en Python, directement depuis les fichiers sources de l'EBA (Excel, PDF et CSV). Tout se trouve dans `Data/EBA_import/`.

### Les tables obtenues

| Fichier | Une ligne = | Contenu | Stress tests |
|---|---|---|---|
| `EBA_scenario_pays.csv` (387 lignes) | un pays et une année de test | PIB, inflation, chômage, taux longs, immobilier résidentiel et commercial, en central et en adverse | 2009, 2010, 2011, 2014, 2016, 2018, 2020, 2021, 2023, 2025 |
| `EBA_banques.csv` (406 lignes) | une banque et une année de test | Ratio CET1, REA, résultat net et pertes sur crédits : départ, central et adverse | 2014, 2016, 2018, 2021, 2023, 2025 |
| `EBA_marches_niveaux.csv` (1655 lignes) | un test et une devise ou un indice (et une maturité pour les swaps) | Taux swap, iTraxx, taux de change, en central et en adverse | 2011, 2014, 2016, 2018, 2020, 2021, 2023, 2025 |
| `EBA_marches_deviations.csv` (223 lignes) | un test et un pays, une matière première, une devise ou un indice | Actions, matières premières, demande étrangère, et iTraxx et taux de change des anciens tests, en écart | 2011, 2014, 2016, 2018, 2020, 2021, 2023, 2025 |

`EBA_scenario_pays.csv` donne le choc et `EBA_banques.csv` donne l'effet sur les banques. Les deux tables se relient avec les colonnes `code` (pays) et `annee`.

### Relancer les imports

Depuis la racine du projet :

```
pip install -r Data/Requirements.txt
python Data/EBA_import/Import_EBA_scenario.py
python Data/EBA_import/Import_banques.py
python Data/EBA_import/Import_EBA_marches.py
```

| Script ou dossier | Rôle |
|---|---|
| `Import_EBA_scenario.py` | Crée `EBA_scenario_pays.csv` |
| `Import_banques.py` | Crée `EBA_banques.csv` |
| `Import_EBA_marches.py` | Crée `EBA_marches_niveaux.csv` et `EBA_marches_deviations.csv` |
| `Fichiers_EBA/` | Scénarios sources (Excel et PDF), et les deux scripts qui lisent les tableaux en image du PDF 2014 |
| `Banques_import/` | Résultats par banque publiés par l'EBA |

Chaque script commence par un bloc qui explique ce qu'il fait, ce qu'il produit et comment.

### À savoir pour lire les tables

- `annee` est toujours l'année du stress test, pas celle de la projection.
- Dans `EBA_scenario_pays.csv`, les colonnes portent l'année projetée (ex : `GDP_adverse_2026`). Chaque test ne couvre que 2 ou 3 années, donc beaucoup de cases sont vides : c'est normal.
- Dans les autres tables, `_1`, `_2`, `_3` désignent la 1re, la 2e et la 3e année du scénario.
- Une case vide veut dire « non publié » ou « non couvert » : ne pas la remplacer par 0.
- Banques : le ratio CET1 est en % (règles transitoires), les autres variables en millions d'euros. Pour suivre une banque dans le temps, utiliser le `LEI`, car le nom peut changer.
- Écarts : ils sont par rapport au central avant 2020, et par rapport au point de départ à partir de 2020 (colonne `ecart_par_rapport_a`).
- Gaz de 2023 : c'est un prix en EUR/MWh, pas un écart.
- Taux de change de 2014 : le PDF donne un seul chiffre par devise. Nous avons supposé que le choc dure les 3 années.
- Taux de change de 2011 : ils sont contre le dollar et arrondis à 0,1.

### Ce qui n'est pas encore importé

[ ] Résultats des banques pour 2010 et 2011 (format différent, et ratio de capital différent du CET1).
