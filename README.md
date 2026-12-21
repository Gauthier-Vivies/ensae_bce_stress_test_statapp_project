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
[ ] Scénarios de référence (EBA / ESRB) : récupérer et harmoniser les trajectoires publiques 2021, 2023 et 2025 (baseline et adverse, sur 3 ans) pour pouvoir tester nos métriques de sévérité et de plausibilité.


## 4. Objectif des modèles à tester sur cette base

Les corrélations entre chocs changent-elles en période de crise ? (comparaison VAR/BVAR linéaire vs MS-VAR, TVAR avec le CISS, copules à régimes).
Comment évaluer la plausibilité et la sévérité d'un scénario ? (comparaison avec le cadre du bulletin macroprudentiel de la BCE de novembre 2025 : écarts à la référence, valeurs extrêmes, métrique de divergence).
Comment générer et sélectionner des scénarios cohérents et diversifiés ? (prévisions conditionnelles, score de Vendi, approche LLM).
