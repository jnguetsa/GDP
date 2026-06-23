"""
Migration automatique SQLite → PostgreSQL
Usage : python migrate_to_postgresql.py

Ce script :
1. Lit toutes les données de presences_rh.db (SQLite)
2. Crée le schéma PostgreSQL (schema_postgresql.sql)
3. Transfère toutes les tables dans l'ordre correct
4. Vérifie l'intégrité après migration
"""

import os
import sys
import sqlite3

# Chargement des variables d'environnement depuis .env
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv optionnel si DATABASE_URL est déjà dans l'environnement

try:
    import psycopg2
    import psycopg2.extras
except ImportError:
    print("ERREUR : psycopg2 non installé. Lancez : pip install psycopg2-binary")
    sys.exit(1)

# ── Configuration ──────────────────────────────────────────────────────────────

SQLITE_PATH  = os.path.join(os.path.dirname(__file__), "presences_rh.db")
SCHEMA_FILE  = os.path.join(os.path.dirname(__file__), "schema_postgresql.sql")
DATABASE_URL = os.environ.get("DATABASE_URL")

if not DATABASE_URL:
    print("ERREUR : La variable DATABASE_URL est manquante.")
    print("  Créez un fichier .env à partir de .env.example et remplissez DATABASE_URL.")
    sys.exit(1)

if not os.path.exists(SQLITE_PATH):
    print(f"ERREUR : Base SQLite introuvable : {SQLITE_PATH}")
    sys.exit(1)


# ── Helpers ────────────────────────────────────────────────────────────────────

def log(message: str):
    print(f"  {message}")

def section(title: str):
    print(f"\n{'─' * 60}")
    print(f"  {title}")
    print(f"{'─' * 60}")

def get_sqlite_conn():
    conn = sqlite3.connect(SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def get_pg_conn():
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = False
    return conn


# ── Étape 1 : Créer le schéma PostgreSQL ──────────────────────────────────────

def create_schema(pg_conn):
    section("Étape 1 — Création du schéma PostgreSQL")
    with open(SCHEMA_FILE, encoding="utf-8") as f:
        sql = f.read()
    with pg_conn.cursor() as cur:
        cur.execute(sql)
    pg_conn.commit()
    log("Schéma créé avec succès.")


# ── Étape 2 : Migrer config ────────────────────────────────────────────────────

def migrate_config(sqlite_conn, pg_conn):
    section("Étape 2 — Migration : config")
    rows = sqlite_conn.execute("SELECT cle, valeur FROM config").fetchall()
    with pg_conn.cursor() as cur:
        for row in rows:
            cur.execute(
                "INSERT INTO config(cle, valeur) VALUES (%s, %s) "
                "ON CONFLICT (cle) DO UPDATE SET valeur = EXCLUDED.valeur",
                (row["cle"], row["valeur"])
            )
    pg_conn.commit()
    log(f"{len(rows)} entrées config migrées.")


# ── Étape 3 : Migrer départements ─────────────────────────────────────────────

def migrate_departements(sqlite_conn, pg_conn):
    section("Étape 3 — Migration : departements")
    rows = sqlite_conn.execute(
        "SELECT id, code, nom, actif FROM departements ORDER BY id"
    ).fetchall()

    with pg_conn.cursor() as cur:
        for row in rows:
            cur.execute(
                "INSERT INTO departements(id, code, nom, actif) VALUES (%s, %s, %s, %s) "
                "ON CONFLICT (code) DO UPDATE SET nom = EXCLUDED.nom, actif = EXCLUDED.actif",
                (row["id"], row["code"], row["nom"], row["actif"])
            )
        # Resynchroniser la séquence SERIAL après insertion avec IDs forcés
        cur.execute(
            "SELECT setval('departements_id_seq', (SELECT MAX(id) FROM departements))"
        )
    pg_conn.commit()
    log(f"{len(rows)} département(s) migrés.")


# ── Étape 4 : Migrer employés ─────────────────────────────────────────────────

def migrate_employes(sqlite_conn, pg_conn):
    section("Étape 4 — Migration : employes")
    rows = sqlite_conn.execute(
        "SELECT id, matricule, nom, departement_id, actif FROM employes ORDER BY id"
    ).fetchall()

    with pg_conn.cursor() as cur:
        for row in rows:
            cur.execute(
                "INSERT INTO employes(id, matricule, nom, departement_id, actif) "
                "VALUES (%s, %s, %s, %s, %s) "
                "ON CONFLICT (matricule) DO UPDATE SET "
                "nom = EXCLUDED.nom, departement_id = EXCLUDED.departement_id, "
                "actif = EXCLUDED.actif",
                (row["id"], row["matricule"], row["nom"],
                 row["departement_id"], row["actif"])
            )
        cur.execute(
            "SELECT setval('employes_id_seq', (SELECT MAX(id) FROM employes))"
        )
    pg_conn.commit()
    log(f"{len(rows)} employé(s) migrés.")


# ── Étape 5 : Migrer périodes ─────────────────────────────────────────────────

def migrate_periodes(sqlite_conn, pg_conn):
    section("Étape 5 — Migration : periodes")
    rows = sqlite_conn.execute(
        "SELECT id, annee, mois, departement_id, date_import, fichier_source, format_source "
        "FROM periodes ORDER BY id"
    ).fetchall()

    with pg_conn.cursor() as cur:
        for row in rows:
            cur.execute(
                "INSERT INTO periodes(id, annee, mois, departement_id, date_import, "
                "fichier_source, format_source) VALUES (%s, %s, %s, %s, %s, %s, %s) "
                "ON CONFLICT (annee, mois, departement_id) DO UPDATE SET "
                "date_import = EXCLUDED.date_import, "
                "fichier_source = EXCLUDED.fichier_source, "
                "format_source = EXCLUDED.format_source",
                (row["id"], row["annee"], row["mois"], row["departement_id"],
                 row["date_import"], row["fichier_source"], row["format_source"])
            )
        cur.execute(
            "SELECT setval('periodes_id_seq', (SELECT MAX(id) FROM periodes))"
        )
    pg_conn.commit()
    log(f"{len(rows)} période(s) migrées.")


# ── Étape 6 : Migrer présences (par batch) ────────────────────────────────────

def migrate_presences(sqlite_conn, pg_conn):
    section("Étape 6 — Migration : presences")
    total = sqlite_conn.execute("SELECT COUNT(*) FROM presences").fetchone()[0]
    log(f"{total} pointages à migrer...")

    BATCH = 1000
    offset = 0
    migres = 0

    while True:
        rows = sqlite_conn.execute(
            "SELECT id, employe_id, periode_id, jour, jour_label, statut, "
            "heure_arrivee, heure_depart, retard_min, type_absence "
            "FROM presences ORDER BY id LIMIT ? OFFSET ?",
            (BATCH, offset)
        ).fetchall()

        if not rows:
            break

        with pg_conn.cursor() as cur:
            psycopg2.extras.execute_values(
                cur,
                "INSERT INTO presences(id, employe_id, periode_id, jour, jour_label, "
                "statut, heure_arrivee, heure_depart, retard_min, type_absence) "
                "VALUES %s "
                "ON CONFLICT (employe_id, periode_id, jour) DO UPDATE SET "
                "statut = EXCLUDED.statut, "
                "heure_arrivee = EXCLUDED.heure_arrivee, "
                "heure_depart = EXCLUDED.heure_depart, "
                "retard_min = EXCLUDED.retard_min, "
                "type_absence = EXCLUDED.type_absence",
                [
                    (r["id"], r["employe_id"], r["periode_id"], r["jour"],
                     r["jour_label"], r["statut"], r["heure_arrivee"],
                     r["heure_depart"], r["retard_min"], r["type_absence"])
                    for r in rows
                ],
                page_size=BATCH
            )
        pg_conn.commit()

        migres += len(rows)
        offset += BATCH
        log(f"  {migres}/{total} pointages migrés...")

    with pg_conn.cursor() as cur:
        cur.execute(
            "SELECT setval('presences_id_seq', (SELECT MAX(id) FROM presences))"
        )
    pg_conn.commit()
    log(f"Terminé — {migres} pointages migrés.")


# ── Étape 7 : Migrer récapitulatifs ───────────────────────────────────────────

def migrate_recaps(sqlite_conn, pg_conn):
    section("Étape 7 — Migration : recaps_mensuels")
    rows = sqlite_conn.execute(
        "SELECT id, employe_id, periode_id, jours_ouvres, jours_presents, "
        "jours_absents, taux_presence, taux_absenteisme, nb_retards, "
        "total_retard_min, moy_retard_min, max_retard_min, "
        "heures_requises, heures_reelles FROM recaps_mensuels ORDER BY id"
    ).fetchall()

    with pg_conn.cursor() as cur:
        psycopg2.extras.execute_values(
            cur,
            "INSERT INTO recaps_mensuels(id, employe_id, periode_id, jours_ouvres, "
            "jours_presents, jours_absents, taux_presence, taux_absenteisme, "
            "nb_retards, total_retard_min, moy_retard_min, max_retard_min, "
            "heures_requises, heures_reelles) VALUES %s "
            "ON CONFLICT (employe_id, periode_id) DO UPDATE SET "
            "jours_ouvres = EXCLUDED.jours_ouvres, "
            "jours_presents = EXCLUDED.jours_presents, "
            "jours_absents = EXCLUDED.jours_absents, "
            "taux_presence = EXCLUDED.taux_presence, "
            "taux_absenteisme = EXCLUDED.taux_absenteisme, "
            "nb_retards = EXCLUDED.nb_retards, "
            "total_retard_min = EXCLUDED.total_retard_min, "
            "moy_retard_min = EXCLUDED.moy_retard_min, "
            "max_retard_min = EXCLUDED.max_retard_min, "
            "heures_requises = EXCLUDED.heures_requises, "
            "heures_reelles = EXCLUDED.heures_reelles",
            [
                (r["id"], r["employe_id"], r["periode_id"], r["jours_ouvres"],
                 r["jours_presents"], r["jours_absents"], r["taux_presence"],
                 r["taux_absenteisme"], r["nb_retards"], r["total_retard_min"],
                 r["moy_retard_min"], r["max_retard_min"],
                 r["heures_requises"] or 0, r["heures_reelles"] or 0)
                for r in rows
            ],
            page_size=500
        )
        cur.execute(
            "SELECT setval('recaps_mensuels_id_seq', (SELECT MAX(id) FROM recaps_mensuels))"
        )
    pg_conn.commit()
    log(f"{len(rows)} récapitulatifs migrés.")


# ── Étape 8 : Vérification de l'intégrité ─────────────────────────────────────

def verify(sqlite_conn, pg_conn):
    section("Étape 8 — Vérification de l'intégrité")

    tables = [
        "config", "departements", "employes",
        "periodes", "presences", "recaps_mensuels"
    ]

    ok = True
    for table in tables:
        n_sqlite = sqlite_conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        with pg_conn.cursor() as cur:
            cur.execute(f"SELECT COUNT(*) FROM {table}")
            n_pg = cur.fetchone()[0]

        status = "OK" if n_sqlite == n_pg else "DIFFÉRENT"
        symbole = "✅" if status == "OK" else "❌"
        log(f"{symbole}  {table:<25} SQLite={n_sqlite:<8} PostgreSQL={n_pg:<8} {status}")

        if status != "OK":
            ok = False

    return ok


# ── Point d'entrée ─────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("  MIGRATION SQLite → PostgreSQL — RH Présences")
    print("=" * 60)
    print(f"\n  Source : {SQLITE_PATH}")
    print(f"  Cible  : {DATABASE_URL.split('@')[-1]}")  # cache le mot de passe

    # Connexions
    try:
        sqlite_conn = get_sqlite_conn()
    except Exception as e:
        print(f"\nERREUR connexion SQLite : {e}")
        sys.exit(1)

    try:
        pg_conn = get_pg_conn()
    except Exception as e:
        print(f"\nERREUR connexion PostgreSQL : {e}")
        print("Vérifiez que PostgreSQL est démarré et que DATABASE_URL est correct.")
        sys.exit(1)

    try:
        create_schema(pg_conn)
        migrate_config(sqlite_conn, pg_conn)
        migrate_departements(sqlite_conn, pg_conn)
        migrate_employes(sqlite_conn, pg_conn)
        migrate_periodes(sqlite_conn, pg_conn)
        migrate_presences(sqlite_conn, pg_conn)
        migrate_recaps(sqlite_conn, pg_conn)
        success = verify(sqlite_conn, pg_conn)

    except Exception as e:
        pg_conn.rollback()
        print(f"\n❌ ERREUR pendant la migration : {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

    finally:
        sqlite_conn.close()
        pg_conn.close()

    print("\n" + "=" * 60)
    if success:
        print("  ✅ MIGRATION TERMINÉE AVEC SUCCÈS")
        print("\n  Prochaine étape :")
        print("  Remplacez db.py par db_postgresql.py :")
        print("    copy db_postgresql.py db.py   (Windows)")
        print("    cp   db_postgresql.py db.py   (Linux/Mac)")
    else:
        print("  ⚠️  MIGRATION TERMINÉE AVEC DES DIFFÉRENCES")
        print("  Vérifiez les lignes ❌ ci-dessus avant de continuer.")
    print("=" * 60)


if __name__ == "__main__":
    main()
