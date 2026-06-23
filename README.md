# GDP — Gestion des Présences RH

Application web de suivi et d'analyse des présences, absences et retards du personnel, construite avec **Streamlit** et **Python**.

---

## Table des matières

1. [Présentation](#1-présentation)
2. [Architecture](#2-architecture)
3. [Prérequis](#3-prérequis)
4. [Installation](#4-installation)
5. [Configuration de la base de données](#5-configuration-de-la-base-de-données)
   - [Option A — SQLite (local / développement)](#option-a--sqlite-local--développement)
   - [Option B — PostgreSQL (production recommandée)](#option-b--postgresql-production-recommandée)
   - [Migration SQLite → PostgreSQL](#migration-sqlite--postgresql)
6. [Lancer l'application](#6-lancer-lapplication)
7. [Fonctionnalités](#7-fonctionnalités)
8. [Structure des fichiers](#8-structure-des-fichiers)
9. [Modèle de données](#9-modèle-de-données)
10. [Formats de fichiers acceptés](#10-formats-de-fichiers-acceptés)
11. [Variables d'environnement](#11-variables-denvironnement)
12. [Roadmap](#12-roadmap)

---

## 1. Présentation

GDP est un dashboard RH interne permettant de :

- **Importer** les fichiers de pointage (XLS pointeuse / CSV) de chaque département
- **Calculer** automatiquement les taux de présence, d'absentéisme et les retards
- **Qualifier** chaque absence (congé payé, maladie, injustifiée, RTT, mission…)
- **Visualiser** les données via des graphiques interactifs (Plotly)
- **Exporter** des rapports en CSV, Excel et PDF
- **Suivre** les tendances sur plusieurs mois et comparer les départements

> **Périmètre :** Ce module couvre uniquement l'analyse des présences. La paie et la gestion des congés sont traitées dans des modules séparés.

---

## 2. Architecture

```
┌─────────────────────────────────────────────────────────┐
│                     Navigateur web                       │
└────────────────────────┬────────────────────────────────┘
                         │ HTTP
┌────────────────────────▼────────────────────────────────┐
│               Streamlit (app.py)                        │
│  7 pages : Import · Dashboard · Retards · Absences      │
│            Fiche employé · Évolution · Paramètres       │
└───────┬─────────────────────────┬───────────────────────┘
        │                         │
┌───────▼──────────┐   ┌──────────▼────────────┐
│    db.py         │   │     parser.py          │
│  Couche données  │   │  Parseur XLS / CSV     │
│  (SQLite ou PG)  │   │  → sauvegarde en DB    │
└───────┬──────────┘   └──────────┬─────────────┘
        │                         │
┌───────▼─────────────────────────▼─────────────┐
│           Base de données                       │
│     SQLite (dev)  ou  PostgreSQL (prod)         │
└────────────────────────────────────────────────┘
        │
┌───────▼──────────┐
│  rapport_pdf.py  │
│  Export PDF      │
│  (ReportLab)     │
└──────────────────┘
```

**Stack technique**

| Composant | Technologie | Version |
|---|---|---|
| Interface web | Streamlit | 1.58 |
| Graphiques | Plotly | 6.8 |
| Traitement données | Pandas | latest |
| Base de données (dev) | SQLite | intégré Python |
| Base de données (prod) | PostgreSQL | 14+ |
| Lecture XLS | xlrd | 1.2 |
| Lecture XLSX | openpyxl | latest |
| Export PDF | ReportLab | latest |
| Pilote PostgreSQL | psycopg2-binary | latest |
| Variables env | python-dotenv | latest |

---

## 3. Prérequis

- **Python** 3.10 ou supérieur
- **pip** (gestionnaire de paquets Python)
- Pour la production : un serveur **PostgreSQL 14+** accessible

Vérifier la version de Python :
```bash
python --version
```

---

## 4. Installation

```bash
# 1. Cloner le dépôt
git clone <url-du-repo>
cd GDP

# 2. Créer un environnement virtuel (recommandé)
python -m venv .venv

# Activer l'environnement virtuel
# Windows :
.venv\Scripts\activate
# Linux / Mac :
source .venv/bin/activate

# 3. Installer les dépendances
pip install -r requirements.txt
```

---

## 5. Configuration de la base de données

### Option A — SQLite (local / développement)

**Aucune configuration requise.** La base de données `presences_rh.db` est créée automatiquement dans le répertoire du projet au premier lancement.

```bash
# Lancer directement
streamlit run app.py
```

La base est initialisée via `schema.sql` lors du premier appel à `db.init_db()`.

---

### Option B — PostgreSQL (production recommandée)

#### Étape 1 — Créer la base de données

Connectez-vous à votre serveur PostgreSQL (via `psql` ou pgAdmin) et exécutez :

```sql
-- Créer la base
CREATE DATABASE rh_presences;

-- Créer un utilisateur dédié
CREATE USER rh_user WITH PASSWORD 'votre_mot_de_passe_fort';

-- Accorder les droits
GRANT ALL PRIVILEGES ON DATABASE rh_presences TO rh_user;

-- PostgreSQL 15+ : droits sur le schéma public
\c rh_presences
GRANT ALL ON SCHEMA public TO rh_user;
```

#### Étape 2 — Configurer les variables d'environnement

Copiez le fichier exemple et remplissez vos valeurs :

```bash
# Windows
copy .env.example .env

# Linux / Mac
cp .env.example .env
```

Ouvrez `.env` et renseignez l'URL de connexion :

```ini
DATABASE_URL=postgresql://rh_user:votre_mot_de_passe_fort@localhost:5432/rh_presences
```

Format de l'URL :
```
postgresql://UTILISATEUR:MOT_DE_PASSE@HÔTE:PORT/NOM_BASE
```

| Paramètre | Exemple | Description |
|---|---|---|
| `UTILISATEUR` | `rh_user` | Utilisateur PostgreSQL créé ci-dessus |
| `MOT_DE_PASSE` | `rh_password` | Mot de passe de cet utilisateur |
| `HÔTE` | `localhost` | Adresse du serveur PostgreSQL |
| `PORT` | `5432` | Port PostgreSQL (5432 par défaut) |
| `NOM_BASE` | `rh_presences` | Nom de la base créée ci-dessus |

> **Sécurité :** Le fichier `.env` est listé dans `.gitignore` et ne doit **jamais** être commité dans le dépôt.

#### Étape 3 — Basculer vers le driver PostgreSQL

```bash
# Sauvegarder le db.py SQLite
copy db.py db_sqlite_backup.py    # Windows
cp   db.py db_sqlite_backup.py    # Linux/Mac

# Activer le db.py PostgreSQL
copy db_postgresql.py db.py       # Windows
cp   db_postgresql.py db.py       # Linux/Mac
```

#### Étape 4 — Initialiser le schéma

```bash
python -c "import db; db.init_db(); print('Schéma PostgreSQL créé.')"
```

---

### Migration SQLite → PostgreSQL

Si vous avez déjà des données dans SQLite et souhaitez les transférer vers PostgreSQL, utilisez le script de migration automatique fourni.

**Prérequis :** Avoir complété les étapes 1 et 2 de l'Option B ci-dessus (base créée, `.env` configuré).

```bash
python migrate_to_postgresql.py
```

Le script effectue les opérations suivantes dans l'ordre :

```
Étape 1 — Création du schéma PostgreSQL
Étape 2 — Migration : config            (paramètres application)
Étape 3 — Migration : departements
Étape 4 — Migration : employes
Étape 5 — Migration : periodes
Étape 6 — Migration : presences         (par batch de 1000 lignes)
Étape 7 — Migration : recaps_mensuels
Étape 8 — Vérification de l'intégrité  (compte chaque table)
```

**Sortie attendue en cas de succès :**

```
────────────────────────────────────────────────────────────
  Étape 8 — Vérification de l'intégrité
────────────────────────────────────────────────────────────
  ✅  config                    SQLite=3        PostgreSQL=3        OK
  ✅  departements               SQLite=4        PostgreSQL=4        OK
  ✅  employes                   SQLite=96       PostgreSQL=96       OK
  ✅  periodes                   SQLite=8        PostgreSQL=8        OK
  ✅  presences                  SQLite=18432    PostgreSQL=18432    OK
  ✅  recaps_mensuels            SQLite=192      PostgreSQL=192      OK

════════════════════════════════════════════════════════════
  ✅ MIGRATION TERMINÉE AVEC SUCCÈS

  Prochaine étape :
  copy db_postgresql.py db.py
════════════════════════════════════════════════════════════
```

En cas d'erreur ❌ sur une table, les données concernées n'ont pas été transférées. Relancez le script après avoir corrigé le problème (le script est idempotent : il peut être relancé sans créer de doublons).

---

## 6. Lancer l'application

```bash
streamlit run app.py
```

L'application est accessible dans le navigateur à l'adresse :

```
http://localhost:8501
```

Pour la rendre accessible sur le réseau local (accès multi-postes) :

```bash
streamlit run app.py --server.address 0.0.0.0 --server.port 8501
```

---

## 7. Fonctionnalités

### 📥 Import fichiers

- Upload de fichiers XLS (pointeuse) ou CSV via glisser-déposer
- Import multiple : plusieurs fichiers en une seule opération
- Détection automatique du département et du mois depuis les fichiers XLS
- Saisie manuelle du département et de la période pour les CSV
- Backup automatique de la base avant chaque import
- Réimport idempotent : les données existantes sont mises à jour sans doublon
- Historique de tous les imports réalisés

### 🏠 Tableau de bord

- 5 indicateurs clés : effectif, taux de présence, taux d'absentéisme, absents du mois, total retards
- Graphique en barres horizontales : taux de présence par employé avec code couleur (vert ≥ 70%, orange ≥ 40%, rouge < 40%)
- Camembert de répartition de l'assiduité
- Répartition des types d'absence (si absences qualifiées)
- Comparaison inter-départements (si plusieurs départements)
- Tendance mensuelle : évolution mois par mois avec deltas vs mois précédent
- Tableau complet avec code couleur et tri par colonne
- Export du rapport mensuel complet en **PDF**

### ⏰ Récap retards

- 4 KPIs retards : employés analysés, avec retards, total minutes, moyenne
- Top 20 retardataires en barres horizontales colorées par département
- Tableau récapitulatif tous employés avec code couleur (rouge ≥ 5 retards, jaune ≥ 2)
- Détail journalier de chaque pointage en retard avec dégradé coloré
- Export CSV et Excel

### 📋 Saisie absences

- Liste de toutes les absences groupées par employé
- Qualification par type : Congé payé, Arrêt maladie, Absence injustifiée, RTT, Mission, Autre
- Filtre par nom d'employé
- Enregistrement groupé de toutes les modifications en un clic
- Répartition visuelle par type d'absence (camembert)

### 👤 Fiche employé

- Sélection par nom ou matricule
- KPIs individuels sur toute la période disponible
- Graphiques adaptés : anneau (1 mois) ou courbes d'évolution (plusieurs mois)
- Calendrier visuel mensuel avec heure d'arrivée et retards jour par jour
- Export de la fiche individuelle en CSV et Excel

### 📈 Évolution mensuelle

- Indicateurs comparatifs dernier mois vs avant-dernier avec flèches de tendance
- Graphique 100% horizontal Présents/Absents par mois
- Jours d'absence et minutes de retard par mois avec code couleur automatique
- Comparaison inter-départements en courbes et barres groupées
- Export multi-mois sur plage personnalisée

### ⚙️ Paramètres

- Configuration de l'heure de début officielle avec recalcul global des retards
- Seuils d'alerte RH configurables (objectif présence, seuil retards répétés)
- Informations sur la base de données (taille, volumes)
- Liste des départements enregistrés
- Suppression d'une période importée (avec backup automatique)
- Gestion des employés : désactivation et réactivation

---

## 8. Structure des fichiers

```
GDP/
│
├── app.py                    # Application Streamlit — 7 pages
├── db.py                     # Couche base de données (SQLite ou PostgreSQL)
├── db_postgresql.py          # Version PostgreSQL de db.py (à copier sur db.py)
├── db_sqlite_backup.py       # Sauvegarde de db.py SQLite (généré à la migration)
├── parser.py                 # Parseur universel XLS / CSV
├── rapport_pdf.py            # Génération de rapports PDF (ReportLab)
│
├── schema.sql                # Schéma SQLite
├── schema_postgresql.sql     # Schéma PostgreSQL
├── migrate_to_postgresql.py  # Script de migration automatique SQLite → PostgreSQL
│
├── presences_rh.db           # Base de données SQLite (ignorée par git)
├── requirements.txt          # Dépendances Python
├── .env                      # Variables d'environnement (ignoré par git)
├── .env.example              # Template du fichier .env
├── .gitignore
│
├── backups/                  # Backups automatiques (ignoré par git)
│
├── docs/
│   ├── MANUEL_UTILISATEUR.md
│   ├── GUIDE_FORMATION_RH.md
│   └── AUDIT.md
│
├── legacy/                   # Anciens scripts (non utilisés)
│   ├── rapport_rh.py
│   ├── graphiques_presence.py
│   ├── dashboard_rh.py
│   └── analyse_presence.py
│
└── exports/                  # Dossier de sortie des exports
```

---

## 9. Modèle de données

```
config
  cle (PK) · valeur
  → heure_debut, seuil_presence_alerte, seuil_retard_alerte

departements
  id · code (UNIQUE) · nom · actif

employes
  id · matricule (UNIQUE) · nom · departement_id (FK) · actif

periodes
  id · annee · mois · departement_id (FK)
  fichier_source · format_source · date_import
  UNIQUE (annee, mois, departement_id)

presences
  id · employe_id (FK) · periode_id (FK)
  jour · jour_label · statut · heure_arrivee · heure_depart
  retard_min · type_absence
  UNIQUE (employe_id, periode_id, jour)

recaps_mensuels
  id · employe_id (FK) · periode_id (FK)
  jours_ouvres · jours_presents · jours_absents
  taux_presence · taux_absenteisme
  nb_retards · total_retard_min · moy_retard_min · max_retard_min
  heures_requises · heures_reelles
  UNIQUE (employe_id, periode_id)
```

**Vues SQL précalculées**

| Vue | Usage |
|---|---|
| `v_retards_mensuels` | Jointure complète employé + période + récap — utilisée par `get_recaps_mois()` |
| `v_dashboard_mensuel` | Agrégats par département et par mois |

---

## 10. Formats de fichiers acceptés

### XLS / XLSX — Fichier pointeuse

Format attendu : export standard des pointeuses Anviz / ZKTeco.

```
Feuille "Summary" :
  Ligne 1, col B : "Date: 2025/08/01 ~ 08/31 ( DEPT_NAME ... )"
  Ligne 4+       : N° · Nom · ... · Heures requises · Heures réelles

Feuilles détail : "1.2.3", "4.5.6", "7.8.9", ...
  Colonnes AM arrivée, AM départ, PM arrivée, PM départ
```

Le département et le mois sont **détectés automatiquement**.

### CSV

Format minimal attendu (une ligne par jour par employé) :

```csv
Matricule;Nom;Département;Jour;Statut;Heure arrivée;Retard (min)
COMPTA-001;Jean Dupont;Comptabilité;03 Tu;present;08:47;17
COMPTA-001;Jean Dupont;Comptabilité;04 We;absent;;;
```

Ou format récap (une ligne par employé) :

```csv
Matricule;Nom;Département;Jours ouvrés;Jours présents;Jours absents;Nb retards;Retard total (min)
COMPTA-001;Jean Dupont;Comptabilité;22;20;2;3;45
```

Le département et la période doivent être **saisis manuellement** dans l'interface lors de l'import CSV.

---

## 11. Variables d'environnement

| Variable | Obligatoire | Exemple | Description |
|---|---|---|---|
| `DATABASE_URL` | Oui (PostgreSQL) | `postgresql://user:pass@localhost:5432/rh_presences` | URL complète de connexion PostgreSQL |

En mode SQLite, aucune variable d'environnement n'est requise.

---

## 12. Roadmap

| Priorité | Évolution | Statut |
|---|---|---|
| Haute | Migration SQLite → PostgreSQL | Disponible |
| Haute | Exposition API REST (FastAPI) | Planifié |
| Moyenne | Frontend Angular (remplacement Streamlit) | Planifié |
| Basse | Authentification SSO (Keycloak) | Futur |
| Basse | Notifications automatiques (alertes RH par mail) | Futur |

---

## Documentation complémentaire

| Document | Audience | Contenu |
|---|---|---|
| `docs/GUIDE_FORMATION_RH.md` | Utilisateurs RH | Formation complète à l'utilisation |
| `docs/MANUEL_UTILISATEUR.md` | Utilisateurs RH | Référence rapide page par page |
| `docs/AUDIT.md` | Développeurs | Audit technique et corrections appliquées |

---

*Projet GDP — FJFG · Version 1.0 · Juin 2026*
