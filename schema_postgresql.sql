-- ============================================================
-- Schéma PostgreSQL — Système d'analyse des présences RH
-- Equivalent du schema.sql SQLite, adapté pour PostgreSQL
-- ============================================================

-- Configuration application
CREATE TABLE IF NOT EXISTS config (
    cle    TEXT PRIMARY KEY,
    valeur TEXT NOT NULL
);
INSERT INTO config(cle, valeur) VALUES ('heure_debut',           '09:30')
    ON CONFLICT (cle) DO NOTHING;
INSERT INTO config(cle, valeur) VALUES ('seuil_presence_alerte', '70')
    ON CONFLICT (cle) DO NOTHING;
INSERT INTO config(cle, valeur) VALUES ('seuil_retard_alerte',   '3')
    ON CONFLICT (cle) DO NOTHING;

-- Départements
CREATE TABLE IF NOT EXISTS departements (
    id    SERIAL PRIMARY KEY,
    code  TEXT   NOT NULL UNIQUE,
    nom   TEXT   NOT NULL,
    actif INTEGER NOT NULL DEFAULT 1
);

-- Employés
CREATE TABLE IF NOT EXISTS employes (
    id             SERIAL PRIMARY KEY,
    matricule      TEXT    NOT NULL UNIQUE,
    nom            TEXT    NOT NULL,
    departement_id INTEGER NOT NULL REFERENCES departements(id),
    actif          INTEGER NOT NULL DEFAULT 1
);

-- Périodes d'import
CREATE TABLE IF NOT EXISTS periodes (
    id               SERIAL PRIMARY KEY,
    annee            INTEGER NOT NULL,
    mois             INTEGER NOT NULL,
    departement_id   INTEGER NOT NULL REFERENCES departements(id),
    date_import      TEXT    NOT NULL,
    fichier_source   TEXT,
    format_source    TEXT,
    UNIQUE (annee, mois, departement_id)
);

-- Pointages journaliers bruts
CREATE TABLE IF NOT EXISTS presences (
    id             SERIAL PRIMARY KEY,
    employe_id     INTEGER NOT NULL REFERENCES employes(id),
    periode_id     INTEGER NOT NULL REFERENCES periodes(id),
    jour           INTEGER NOT NULL,
    jour_label     TEXT,
    statut         TEXT    NOT NULL,
    heure_arrivee  TEXT,
    heure_depart   TEXT,
    retard_min     INTEGER DEFAULT 0,
    type_absence   TEXT    DEFAULT NULL,
    UNIQUE (employe_id, periode_id, jour)
);

-- Récapitulatifs mensuels par employé
CREATE TABLE IF NOT EXISTS recaps_mensuels (
    id                SERIAL PRIMARY KEY,
    employe_id        INTEGER NOT NULL REFERENCES employes(id),
    periode_id        INTEGER NOT NULL REFERENCES periodes(id),
    jours_ouvres      INTEGER NOT NULL DEFAULT 0,
    jours_presents    INTEGER NOT NULL DEFAULT 0,
    jours_absents     INTEGER NOT NULL DEFAULT 0,
    taux_presence     REAL    NOT NULL DEFAULT 0.0,
    taux_absenteisme  REAL    NOT NULL DEFAULT 0.0,
    nb_retards        INTEGER NOT NULL DEFAULT 0,
    total_retard_min  INTEGER NOT NULL DEFAULT 0,
    moy_retard_min    REAL    NOT NULL DEFAULT 0.0,
    max_retard_min    INTEGER NOT NULL DEFAULT 0,
    heures_requises   REAL    DEFAULT 0.0,
    heures_reelles    REAL    DEFAULT 0.0,
    UNIQUE (employe_id, periode_id)
);

-- Index de performance
CREATE INDEX IF NOT EXISTS idx_presences_periode       ON presences(periode_id);
CREATE INDEX IF NOT EXISTS idx_presences_employe_per   ON presences(employe_id, periode_id);
CREATE INDEX IF NOT EXISTS idx_recaps_periode          ON recaps_mensuels(periode_id);
CREATE INDEX IF NOT EXISTS idx_periodes_annee_mois     ON periodes(annee, mois);

-- Vue : récap retards consolidé tous départements
CREATE OR REPLACE VIEW v_retards_mensuels AS
SELECT
    p.annee,
    p.mois,
    d.code        AS dept_code,
    d.nom         AS dept_nom,
    e.matricule,
    e.nom         AS employe_nom,
    r.nb_retards,
    r.total_retard_min,
    r.moy_retard_min,
    r.max_retard_min,
    r.jours_ouvres,
    r.jours_presents,
    r.jours_absents,
    r.taux_presence,
    r.taux_absenteisme,
    r.heures_requises,
    r.heures_reelles
FROM recaps_mensuels r
JOIN employes     e ON e.id = r.employe_id
JOIN periodes     p ON p.id = r.periode_id
JOIN departements d ON d.id = e.departement_id;

-- Vue : tableau de bord mensuel tous départements
CREATE OR REPLACE VIEW v_dashboard_mensuel AS
SELECT
    p.annee,
    p.mois,
    d.code        AS dept_code,
    d.nom         AS dept_nom,
    COUNT(DISTINCT e.id)                    AS nb_employes,
    ROUND(AVG(r.taux_presence)::NUMERIC, 1) AS taux_presence_moy,
    ROUND(AVG(r.taux_absenteisme)::NUMERIC, 1) AS taux_absenteisme_moy,
    SUM(r.jours_absents)                    AS total_jours_absents,
    SUM(r.nb_retards)                       AS total_retards,
    SUM(r.total_retard_min)                 AS total_retard_min,
    SUM(CASE WHEN r.jours_presents = 0 THEN 1 ELSE 0 END) AS nb_absents_mois
FROM recaps_mensuels r
JOIN employes     e ON e.id = r.employe_id
JOIN periodes     p ON p.id = r.periode_id
JOIN departements d ON d.id = e.departement_id
GROUP BY p.annee, p.mois, d.id, d.code, d.nom;
