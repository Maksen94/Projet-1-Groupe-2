# Post-mortem : Projet 1 — Mix Électrique Régional (RTE / éCO2mix & INSEE)

> Conformément à l'Annexe C du cahier des charges (`CDC-DIA2-UE01-2026`), ce document rétrospectif porte sur les processus, décisions et enseignements collectifs. Les sections liées au bilan de soutenance sont pré-remplies avec des balises `[À finaliser après soutenance]`.

---

## 1. Rappel de l'objectif
* **Promis au commanditaire (AREC) :** Transformer le jeu public brut éCO2mix régional (RTE, pas demi-heure depuis janvier 2021) enrichi par la population légale INSEE en une analyse descriptive reproductible (zéro modèle prédictif), restituée par un dépôt Git public documenté (`L1`), un notebook d'exploration avec synthèse statistique (`L2`) et un tableau de bord Streamlit lisible en moins d'une minute (`L3`).
* **Livré :**
  * Pipeline automatisé de téléchargement (`src/download.py`), nettoyage/typage/export Parquet 35 Mo (`src/cleaning.py`), indicateurs factorisés (`src/indicators.py`) et jointure démographique INSEE contrôlée (`src/population.py`).
  * Notebook exploratoire reproductible (`notebooks/01_exploration.ipynb`) couvrant `EF-01` à `EF-08` et synthèse L2 alignée.
  * Tableau de bord interactif Streamlit (`app/dashboard.py`, chargement < 3 s) avec 5 KPIs, 3 vues analytiques accessibles (`viridis`), tableau détaillé, export CSV et encart limites.
  * `[À finaliser après soutenance : retour du jury sur la présentation orale L4 et acceptation finale en recette]`

---

## 2. Chronologie
* **S41 — Jalon J1 (Lancement) :** Constitution du Groupe 2, choix du Sujet 7 (Mix électrique régional), création du dépôt GitHub, structuration initiale (`README.md`, `requirements.txt`, CI Ruff) et formulation des 4 questions analytiques (`docs/questions.md`).
* **S43 — Point de contrôle PC1 :** Mise en place de `src/download.py` (téléchargement brut 464 Mo) et du `.gitignore` bloquant toute donnée brute ou nettoyée (`GIT-04`).
* **S44 — Jalon J2 (Exploration, tag `v0.2`) :** Pipeline de nettoyage (`src/cleaning.py`), filtre temporel 2021+ (`DEC-01`), export Parquet (`DEC-03`), journal des anomalies (`ANO-01` à `ANO-07`) et premier notebook d'exploration.
* **S45 — Point de contrôle PC2 :** Normalisation des libellés officiels éCO2mix et résolution dynamique des chemins dans le notebook (`ET-04`).
* **S47 — Jalon J3 (Construction) :** Factorisation des indicateurs (`src/indicators.py`), première version du dashboard Streamlit (`app/dashboard.py`), intégration démographique INSEE (`src/population.py`) et mise en conformité Annexe B du `README.md`.
* **S49 — Point de contrôle PC3 (pré-`v1.0`) :** Audit complet pré-recette et remise à niveau en 4 PR indépendantes (dashboard complet avec graphiques/limites/export CSV, alignement synthèse notebook + `assert` INSEE, documentation `ANO-08`/`ANO-09` sans chemins absolus, gel `jupyter`/`ruff` et CI sur tout le dépôt).
* **S50 — Jalon J4 (Restitution, tag `v1.0`) :** `[À finaliser après soutenance : date exacte de revue de code, soutenance orale et bilan final]`

---

## 3. Points de friction
1. **Écrasement silencieux de 99,8 % des lignes dans le premier nettoyage (`src/cleaning.py`) :**
   * *Symptôme observé :* Après déduplication fonctionnelle, le jeu nettoyé perdait la quasi-totalité des lignes.
   * *Cause identifiée :* `NON_NUMERIC_COLS` ne listait que les noms techniques de l'API (`date_heure`, `libelle_region`) et non les libellés français du CSV brut (`"Date - Heure"`, `"Région"`), transformés en `NaN` par `pd.to_numeric(..., errors="coerce")`. *Pourquoi ?* Absence de test unitaire ou d'assertion de volumétrie en sortie du nettoyage dès le premier prototype.
   * *Ajustement effectué :* Ajout de toutes les variantes de libellés dans `NON_NUMERIC_COLS`, standardisation systématique (`COLUMN_RENAME_MAP`), puis ajout ultérieur d'un `assert` d'intégrité sur la jointure INSEE.
2. **Désynchronisation entre les chiffres de la synthèse L2 et le filtre temporel 2021+ :**
   * *Symptôme observé :* La synthèse du notebook et le `README.md` citaient des moyennes issues de la période 2013–2026 (ex. Occitanie supposée exportatrice nette), contredites par les tableaux calculés sur 2021–2026 (`+799,48 MW` en Occitanie).
   * *Cause identifiée :* La décision `DEC-01` (filtre 2021+) a été appliquée dans `src/cleaning.py` après une première rédaction textuelle, sans recalcul systématique de tous les paragraphes rédigés ni revue croisée chiffrée avant fusion.
   * *Ajustement effectué :* Relecture systématique des sorties d'exécution du notebook, correction factuelle de H2 (partiellement infirmée) et alignement des chiffres entre notebook, dashboard et `README.md`.
3. **Graphique Vega-Lite vide dans Streamlit pour les colonnes contenant un point (`Ech. physiques (MW)`) :**
   * *Symptôme observé :* Lors du test visuel dans Chrome, la courbe horaire des échanges physiques s'affichait vide avec un axe Y réduit à `0`.
   * *Cause identifiée :* Vega-Lite interprète le caractère `.` dans un nom de champ comme un accès à un objet JSON imbriqué. *Pourquoi ?* Les tests unitaires headless (`AppTest`) vérifient l'absence d'exception Python mais pas le rendu SVG côté navigateur.
   * *Ajustement effectué :* Renommage explicite du champ agrégé en `"Solde moyen (MW)"` et validation visuelle systématique dans Chrome avant ouverture de la PR.
4. **Hétérogénéité d'environnement Windows/macOS (`requirements.txt` UTF-16 et liens locaux absolus) :**
   * *Symptôme observé :* Encodage UTF-16 initial cassant `pip install` sur Linux/CI, et présence de liens locaux macOS dans la documentation.
   * *Cause identifiée :* Redirection PowerShell sous Windows et liens générés par IDE lors de la rédaction Markdown.
   * *Ajustement effectué :* Conversion UTF-8 sans BOM, scan automatisé d'absence de chemins absolus (`ET-04`) et extension de la CI Ruff à l'ensemble du dépôt (`ruff check .`).
5. **Revue finale et charge de fin de sprint (`[À finaliser après soutenance]`) :**
   * *Symptôme observé :* `[À finaliser après soutenance]`
   * *Cause identifiée :* `[À finaliser après soutenance]`
   * *Ajustement effectué :* `[À finaliser après soutenance]`

---

## 4. Ce qui a fonctionné
* **Choix du format Apache Parquet (`DEC-03`) et filtrage en amont (`DEC-01`) :** Réduction de `464 Mo` (CSV brut) à `35 Mo` (Parquet), garantissant un chargement du notebook en ~2,5 s et du dashboard Streamlit en ~1,5–2,2 s sur un poste à 8 Go de RAM (`ET-05`, `TB-06`).
* **Workflow Git par branches `feature/*` et Pull Requests relues :** Aucune donnée brute versionnée (`GIT-04`), contributions des 5 membres clairement tracées sur `main` (`GIT-05`) et intégration continue automatisée avec Ruff (`QC-01`).
* **Factorisation métier dans `src/` (`QC-03`) :** Séparation nette entre ingestion (`download.py`), nettoyage (`cleaning.py`), indicateurs (`indicators.py`), démographie (`population.py`) et restitution (`dashboard.py` / `01_exploration.ipynb`).
* **Double vérification (automatisée + visuelle navigateur) :** La combinaison `AppTest` + contrôle visuel réel dans Chrome a permis de détecter des défauts de rendu invisibles en CLI.

---

## 5. Anomalies de données et de code corrigées
* **Anomalies de données documentées :** Voir le registre complet `ANO-01` à `ANO-09` dans [`docs/anomalies.md`](anomalies.md) (colonne fantôme `Column 30`, faux nuls textuels, sentinelles `-1`, doublons `Données définitives` vs `Données consolidées`, filières absentes vs production nulle, bascules heure d'été/hiver, conversion `MW × 0,5 h = MWh`, créneau consolidé aberrant IDF du `23/08/2026 18:00`, et périmètre démographique INSEE).
* **Corrections majeures de code et livrables (PR associées) :**
  * Fiabilisation de `NON_NUMERIC_COLS`, filtre 2021+, typage `category` et export atomique Parquet/CSV (`#10`, `#11`, `#18`).
  * Factorisation des calculs dans `src/indicators.py` et nettoyage des sorties lourdes (`#21`).
  * Intégration démographique INSEE dans `src/population.py` (`#19`) et ajout du contrôle d'intégrité `assert` + refonte de la synthèse L2 (PR `fix/notebook-synthese-insee`).
  * Refonte complète du dashboard Streamlit (`#20` puis PR `feat/dashboard-complet`), conformité documentaire (PR `docs/conformite-recette-v1`) et gel CI/dépendances (PR `chore/requirements-ci`).

---

## 6. Enseignements pour le Projet 2
1. **Poser des assertions automatiques sur la volumétrie et les jointures dès le premier script :** Chaque pipeline de nettoyage ou de fusion doit vérifier systématiquement le nombre de lignes conservées et les bornes métier attendues.
2. **Générer ou contrôler les chiffres des synthèses directement depuis le code :** Toute modification d'un filtre temporel ou d'une règle de nettoyage doit déclencher une re-vérification systématique des chiffres cités dans le `README.md` et les synthèses rédigées.
3. **Étendre la CI et les garde-fous dès J1 :** Configurer dès l'initialisation du dépôt le linter sur tout le répertoire (`ruff check .`), la vérification d'encodage UTF-8 sans BOM et un contrôle automatique d'absence de chemins absolus et de sorties lourdes dans les notebooks.
4. **Ne jamais valider une interface graphique sans test visuel réel :** Compléter les tests headless (`AppTest`) par un contrôle systématique dans un navigateur réel pour repérer les troncatures de titres, légendes masquées ou incompatibilités de noms de champs.
5. **Marquer les jalons Git (`v0.1`, `v0.2`, `v0.3`, `v1.0`) en temps réel :** Associer systématiquement la création du tag à la revue de fin de jalon pour éviter les rattrapages tardifs.
