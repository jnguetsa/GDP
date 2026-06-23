"""
Module base de données PostgreSQL — Présences RH
Remplace db.py (SQLite) sans aucun changement dans app.py ni parser.py.
"""
import os
import psycopg2
import psycopg2.extras

# Chargement .env
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

DATABASE_URL = os.environ.get("DATABASE_URL")
if not DATABASE_URL:
    raise EnvironmentError(
        "DATABASE_URL manquant. Créez un fichier .env à partir de .env.example."
    )

SCHEMA = os.path.join(os.path.dirname(__file__), "schema_postgresql.sql")

# ── Connexion ──────────────────────────────────────────────────────────────────

def get_conn():
    conn = psycopg2.connect(DATABASE_URL)
    conn.cursor_factory = psycopg2.extras.RealDictCursor
    return conn

# ── Init DB ────────────────────────────────────────────────────────────────────

def init_db():
    with open(SCHEMA, encoding="utf-8") as f:
        sql = f.read()
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
        conn.commit()

# ── Backup (PostgreSQL : dump via pg_dump) ─────────────────────────────────────

def backup_db() -> str:
    """
    Crée un backup pg_dump dans backups/.
    Nécessite que pg_dump soit installé et accessible dans le PATH.
    Retourne le chemin du fichier créé.
    """
    from datetime import datetime
    import subprocess

    backup_dir = os.path.join(os.path.dirname(__file__), "backups")
    os.makedirs(backup_dir, exist_ok=True)
    ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = os.path.join(backup_dir, f"rh_presences_backup_{ts}.sql")

    try:
        subprocess.run(
            ["pg_dump", DATABASE_URL, "-f", dest],
            check=True, capture_output=True
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        # pg_dump indisponible : on crée un fichier marqueur pour ne pas planter l'appli
        with open(dest, "w") as f:
            f.write(f"-- Backup automatique non disponible ({ts})\n")

    return dest

# ── Configuration ──────────────────────────────────────────────────────────────

def _get_config(cle: str, defaut: str) -> str:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT valeur FROM config WHERE cle=%s", (cle,))
            row = cur.fetchone()
    return row["valeur"] if row else defaut

def _set_config(cle: str, valeur: str):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO config(cle, valeur) VALUES(%s, %s) "
                "ON CONFLICT(cle) DO UPDATE SET valeur=EXCLUDED.valeur",
                (cle, valeur)
            )
        conn.commit()

def get_heure_debut() -> str:
    return _get_config("heure_debut", "09:30")

def set_heure_debut(heure: str):
    _set_config("heure_debut", heure)

def get_seuil_presence() -> int:
    return int(_get_config("seuil_presence_alerte", "70"))

def set_seuil_presence(seuil: int):
    _set_config("seuil_presence_alerte", str(seuil))

def get_seuil_retard() -> int:
    return int(_get_config("seuil_retard_alerte", "3"))

def set_seuil_retard(seuil: int):
    _set_config("seuil_retard_alerte", str(seuil))

# ── Départements ───────────────────────────────────────────────────────────────

def upsert_departement(code: str, nom: str) -> int:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO departements(code, nom) VALUES(%s, %s) "
                "ON CONFLICT(code) DO UPDATE SET nom=EXCLUDED.nom "
                "RETURNING id",
                (code.upper(), nom)
            )
            row = cur.fetchone()
        conn.commit()
    return row["id"]

def list_departements():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM departements WHERE actif=1 ORDER BY code")
            rows = cur.fetchall()
    return [dict(r) for r in rows]

# ── Employés ───────────────────────────────────────────────────────────────────

def upsert_employe(matricule: str, nom: str, dept_id: int) -> int:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO employes(matricule, nom, departement_id) VALUES(%s, %s, %s) "
                "ON CONFLICT(matricule) DO UPDATE SET "
                "nom=EXCLUDED.nom, departement_id=EXCLUDED.departement_id "
                "RETURNING id",
                (matricule, nom, dept_id)
            )
            row = cur.fetchone()
        conn.commit()
    return row["id"]

def list_employes(dept_id=None):
    with get_conn() as conn:
        with conn.cursor() as cur:
            if dept_id:
                cur.execute(
                    "SELECT e.*, d.nom as dept_nom FROM employes e "
                    "JOIN departements d ON d.id=e.departement_id "
                    "WHERE e.departement_id=%s AND e.actif=1 ORDER BY e.nom",
                    (dept_id,)
                )
            else:
                cur.execute(
                    "SELECT e.*, d.nom as dept_nom FROM employes e "
                    "JOIN departements d ON d.id=e.departement_id "
                    "WHERE e.actif=1 ORDER BY d.code, e.nom"
                )
            rows = cur.fetchall()
    return [dict(r) for r in rows]

def desactiver_employe(matricule: str):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE employes SET actif=0 WHERE matricule=%s", (matricule,))
        conn.commit()

def reactiver_employe(matricule: str):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE employes SET actif=1 WHERE matricule=%s", (matricule,))
        conn.commit()

# ── Périodes ───────────────────────────────────────────────────────────────────

def upsert_periode(annee, mois, dept_id, fichier, fmt) -> int:
    from datetime import datetime
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO periodes(annee, mois, departement_id, date_import, "
                "fichier_source, format_source) VALUES(%s,%s,%s,%s,%s,%s) "
                "ON CONFLICT(annee, mois, departement_id) DO UPDATE SET "
                "date_import=EXCLUDED.date_import, "
                "fichier_source=EXCLUDED.fichier_source, "
                "format_source=EXCLUDED.format_source "
                "RETURNING id",
                (annee, mois, dept_id, datetime.now().isoformat(), fichier, fmt)
            )
            row = cur.fetchone()
        conn.commit()
    return row["id"]

def list_periodes():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT p.*, d.code as dept_code, d.nom as dept_nom "
                "FROM periodes p JOIN departements d ON d.id=p.departement_id "
                "ORDER BY p.annee DESC, p.mois DESC, d.code"
            )
            rows = cur.fetchall()
    return [dict(r) for r in rows]

# ── Présences journalières ─────────────────────────────────────────────────────

def insert_presence(employe_id, periode_id, jour, jour_label,
                    statut, heure_arrivee, heure_depart, retard_min):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO presences(employe_id, periode_id, jour, jour_label, "
                "statut, heure_arrivee, heure_depart, retard_min) "
                "VALUES(%s,%s,%s,%s,%s,%s,%s,%s) "
                "ON CONFLICT(employe_id, periode_id, jour) DO UPDATE SET "
                "statut=EXCLUDED.statut, heure_arrivee=EXCLUDED.heure_arrivee, "
                "heure_depart=EXCLUDED.heure_depart, retard_min=EXCLUDED.retard_min",
                (employe_id, periode_id, jour, jour_label,
                 statut, heure_arrivee, heure_depart, retard_min)
            )
        conn.commit()

def insert_presences_batch(rows: list):
    with get_conn() as conn:
        with conn.cursor() as cur:
            psycopg2.extras.execute_values(
                cur,
                "INSERT INTO presences(employe_id, periode_id, jour, jour_label, "
                "statut, heure_arrivee, heure_depart, retard_min) VALUES %s "
                "ON CONFLICT(employe_id, periode_id, jour) DO UPDATE SET "
                "statut=EXCLUDED.statut, heure_arrivee=EXCLUDED.heure_arrivee, "
                "heure_depart=EXCLUDED.heure_depart, retard_min=EXCLUDED.retard_min",
                rows,
                page_size=500
            )
        conn.commit()

# ── Récapitulatifs mensuels ────────────────────────────────────────────────────

def upsert_recap(employe_id, periode_id, jours_ouvres, jours_presents,
                 jours_absents, taux_presence, taux_absenteisme,
                 nb_retards, total_retard_min, moy_retard_min, max_retard_min,
                 heures_requises=0, heures_reelles=0):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO recaps_mensuels(employe_id, periode_id, jours_ouvres, "
                "jours_presents, jours_absents, taux_presence, taux_absenteisme, "
                "nb_retards, total_retard_min, moy_retard_min, max_retard_min, "
                "heures_requises, heures_reelles) "
                "VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) "
                "ON CONFLICT(employe_id, periode_id) DO UPDATE SET "
                "jours_ouvres=EXCLUDED.jours_ouvres, "
                "jours_presents=EXCLUDED.jours_presents, "
                "jours_absents=EXCLUDED.jours_absents, "
                "taux_presence=EXCLUDED.taux_presence, "
                "taux_absenteisme=EXCLUDED.taux_absenteisme, "
                "nb_retards=EXCLUDED.nb_retards, "
                "total_retard_min=EXCLUDED.total_retard_min, "
                "moy_retard_min=EXCLUDED.moy_retard_min, "
                "max_retard_min=EXCLUDED.max_retard_min, "
                "heures_requises=EXCLUDED.heures_requises, "
                "heures_reelles=EXCLUDED.heures_reelles",
                (employe_id, periode_id, jours_ouvres, jours_presents,
                 jours_absents, taux_presence, taux_absenteisme, nb_retards,
                 total_retard_min, moy_retard_min, max_retard_min,
                 heures_requises, heures_reelles)
            )
        conn.commit()

# ── Requêtes d'analyse ─────────────────────────────────────────────────────────

def get_retards_mois(annee, mois):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM v_retards_mensuels WHERE annee=%s AND mois=%s "
                "ORDER BY dept_code, employe_nom",
                (annee, mois)
            )
            rows = cur.fetchall()
    return [dict(r) for r in rows]

def get_dashboard_mois(annee, mois):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM v_dashboard_mensuel WHERE annee=%s AND mois=%s "
                "ORDER BY dept_code",
                (annee, mois)
            )
            rows = cur.fetchall()
    return [dict(r) for r in rows]

def get_recaps_mois(annee, mois, dept_code=None):
    sql    = "SELECT * FROM v_retards_mensuels WHERE annee=%s AND mois=%s"
    params = [annee, mois]
    if dept_code:
        sql += " AND dept_code=%s"
        params.append(dept_code)
    sql += " ORDER BY dept_code, employe_nom"
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
    return [dict(r) for r in rows]

def get_historique_employe(matricule):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT p.annee, p.mois, r.* FROM recaps_mensuels r "
                "JOIN employes e ON e.id=r.employe_id "
                "JOIN periodes p ON p.id=r.periode_id "
                "WHERE e.matricule=%s ORDER BY p.annee, p.mois",
                (matricule,)
            )
            rows = cur.fetchall()
    return [dict(r) for r in rows]

def get_presences_employe_par_matricule(matricule: str, annee: int, mois: int) -> list:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT pr.jour, pr.jour_label, pr.statut, pr.heure_arrivee, "
                "pr.heure_depart, pr.retard_min "
                "FROM presences pr "
                "JOIN employes e ON e.id=pr.employe_id "
                "JOIN periodes p ON p.id=pr.periode_id "
                "WHERE e.matricule=%s AND p.annee=%s AND p.mois=%s "
                "ORDER BY pr.jour",
                (matricule, annee, mois)
            )
            rows = cur.fetchall()
    return [dict(r) for r in rows]

def get_presences_employe_mois(employe_id, periode_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM presences WHERE employe_id=%s AND periode_id=%s "
                "ORDER BY jour",
                (employe_id, periode_id)
            )
            rows = cur.fetchall()
    return [dict(r) for r in rows]

def get_mois_disponibles():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT DISTINCT annee, mois FROM periodes "
                "ORDER BY annee DESC, mois DESC"
            )
            rows = cur.fetchall()
    return [dict(r) for r in rows]

def get_depts_du_mois(annee, mois):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT DISTINCT d.code, d.nom FROM periodes p "
                "JOIN departements d ON d.id=p.departement_id "
                "WHERE p.annee=%s AND p.mois=%s ORDER BY d.code",
                (annee, mois)
            )
            rows = cur.fetchall()
    return [dict(r) for r in rows]

# ── Recalcul retards ───────────────────────────────────────────────────────────

def recalculer_retards(heure_debut_str: str) -> int:
    h, m = heure_debut_str.split(":")
    debut_min = int(h) * 60 + int(m)

    with get_conn() as conn:
        with conn.cursor() as cur:
            # Persister le paramètre
            cur.execute(
                "INSERT INTO config(cle, valeur) VALUES('heure_debut', %s) "
                "ON CONFLICT(cle) DO UPDATE SET valeur=EXCLUDED.valeur",
                (heure_debut_str,)
            )

            # Recalculer chaque pointage présent avec heure AM
            cur.execute(
                "SELECT id, heure_arrivee FROM presences "
                "WHERE statut='present' AND heure_arrivee IS NOT NULL"
            )
            rows = cur.fetchall()

            updates = []
            for row in rows:
                ha = str(row["heure_arrivee"]).strip()
                if ":" not in ha:
                    continue
                try:
                    hh, mm = ha.split(":")
                    t = int(hh) * 60 + int(mm)
                    if t >= 12 * 60:
                        continue
                    retard = max(0, t - debut_min)
                    updates.append((retard, row["id"]))
                except (ValueError, IndexError):
                    continue

            if updates:
                psycopg2.extras.execute_values(
                    cur,
                    "UPDATE presences SET retard_min=v.retard FROM "
                    "(VALUES %s) AS v(retard, id) WHERE presences.id=v.id",
                    updates
                )

            # Recalculer les agrégats
            cur.execute(
                "SELECT DISTINCT employe_id, periode_id FROM presences"
            )
            combos = cur.fetchall()

            for combo in combos:
                eid, pid = combo["employe_id"], combo["periode_id"]
                cur.execute("""
                    SELECT
                        SUM(CASE WHEN retard_min > 0 THEN 1 ELSE 0 END) AS nb_retards,
                        SUM(retard_min)                                   AS total_retard_min,
                        MAX(retard_min)                                   AS max_retard_min
                    FROM presences
                    WHERE employe_id=%s AND periode_id=%s AND statut='present'
                """, (eid, pid))
                agg = cur.fetchone()

                nb_r  = agg["nb_retards"]       or 0
                tot_r = agg["total_retard_min"] or 0
                max_r = agg["max_retard_min"]   or 0
                moy_r = round(tot_r / nb_r, 1) if nb_r > 0 else 0.0

                cur.execute("""
                    UPDATE recaps_mensuels
                    SET nb_retards=%s, total_retard_min=%s,
                        moy_retard_min=%s, max_retard_min=%s
                    WHERE employe_id=%s AND periode_id=%s
                """, (nb_r, tot_r, moy_r, max_r, eid, pid))

        conn.commit()

    return len(combos)

# ── Suppression période ────────────────────────────────────────────────────────

def delete_periode(annee: int, mois: int, dept_code: str):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT p.id FROM periodes p "
                "JOIN departements d ON d.id=p.departement_id "
                "WHERE p.annee=%s AND p.mois=%s AND d.code=%s",
                (annee, mois, dept_code.upper())
            )
            row = cur.fetchone()
            if not row:
                raise ValueError(f"Période introuvable : {mois}/{annee} — {dept_code}")
            pid = row["id"]

            cur.execute(
                "SELECT DISTINCT employe_id FROM presences WHERE periode_id=%s", (pid,)
            )
            employe_ids = [r["employe_id"] for r in cur.fetchall()]

            cur.execute("DELETE FROM recaps_mensuels WHERE periode_id=%s", (pid,))
            cur.execute("DELETE FROM presences      WHERE periode_id=%s", (pid,))
            cur.execute("DELETE FROM periodes        WHERE id=%s",         (pid,))

            for eid in employe_ids:
                cur.execute(
                    "SELECT COUNT(*) AS cnt FROM recaps_mensuels WHERE employe_id=%s",
                    (eid,)
                )
                if cur.fetchone()["cnt"] == 0:
                    cur.execute("UPDATE employes SET actif=0 WHERE id=%s", (eid,))

        conn.commit()

# ── Absences ───────────────────────────────────────────────────────────────────

TYPES_ABSENCE = {
    "CP":          "Congé payé",
    "maladie":     "Arrêt maladie",
    "injustifiee": "Absence injustifiée",
    "RTT":         "RTT",
    "mission":     "Mission / déplacement",
    "autre":       "Autre",
}

def get_absences_mois(annee: int, mois: int, dept_code: str = None) -> list:
    sql = """
        SELECT pr.id, pr.jour, pr.jour_label, pr.type_absence,
               e.nom AS employe_nom, e.matricule,
               d.code AS dept_code, d.nom AS dept_nom
        FROM presences pr
        JOIN employes     e ON e.id  = pr.employe_id
        JOIN periodes     p ON p.id  = pr.periode_id
        JOIN departements d ON d.id  = e.departement_id
        WHERE pr.statut = 'absent' AND p.annee=%s AND p.mois=%s
    """
    params = [annee, mois]
    if dept_code:
        sql += " AND d.code=%s"
        params.append(dept_code)
    sql += " ORDER BY d.code, e.nom, pr.jour"
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
    return [dict(r) for r in rows]

def set_type_absence(presence_id: int, type_absence: str):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE presences SET type_absence=%s WHERE id=%s",
                (type_absence if type_absence else None, presence_id)
            )
        conn.commit()

def get_stats_types_absence(annee: int, mois: int, dept_code: str = None) -> list:
    sql = """
        SELECT
            COALESCE(pr.type_absence, 'non_qualifiee') AS type_absence,
            COUNT(*) AS nb_jours
        FROM presences pr
        JOIN employes     e ON e.id = pr.employe_id
        JOIN periodes     p ON p.id = pr.periode_id
        JOIN departements d ON d.id = e.departement_id
        WHERE pr.statut='absent' AND p.annee=%s AND p.mois=%s
    """
    params = [annee, mois]
    if dept_code:
        sql += " AND d.code=%s"
        params.append(dept_code)
    sql += " GROUP BY type_absence ORDER BY nb_jours DESC"
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
    return [dict(r) for r in rows]

# ── Plage multi-mois ───────────────────────────────────────────────────────────

def get_recaps_plage(annee_debut: int, mois_debut: int,
                     annee_fin: int, mois_fin: int) -> list:
    key_debut = annee_debut * 100 + mois_debut
    key_fin   = annee_fin   * 100 + mois_fin
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT p.annee, p.mois, d.code AS dept_code, d.nom AS dept_nom, "
                "e.matricule, e.nom AS employe_nom, r.* "
                "FROM recaps_mensuels r "
                "JOIN employes e     ON e.id = r.employe_id "
                "JOIN periodes p     ON p.id = r.periode_id "
                "JOIN departements d ON d.id = e.departement_id "
                "WHERE (p.annee * 100 + p.mois) BETWEEN %s AND %s "
                "ORDER BY p.annee, p.mois, d.code, e.nom",
                (key_debut, key_fin)
            )
            rows = cur.fetchall()
    return [dict(r) for r in rows]

# ── Stats DB ───────────────────────────────────────────────────────────────────

def get_db_stats() -> dict:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS n FROM employes WHERE actif=1")
            nb_emp = cur.fetchone()["n"]
            cur.execute("SELECT COUNT(*) AS n FROM departements WHERE actif=1")
            nb_depts = cur.fetchone()["n"]
            cur.execute("SELECT COUNT(*) AS n FROM periodes")
            nb_periodes = cur.fetchone()["n"]
            cur.execute("SELECT COUNT(*) AS n FROM presences")
            nb_pts = cur.fetchone()["n"]
            # Taille approximative PostgreSQL
            cur.execute(
                "SELECT pg_database_size(current_database()) AS taille"
            )
            taille_bytes = cur.fetchone()["taille"]
    return {
        "nb_employes":  nb_emp,
        "nb_depts":     nb_depts,
        "nb_periodes":  nb_periodes,
        "nb_pointages": nb_pts,
        "taille_mo":    taille_bytes / (1024 * 1024),
    }

# ── Pointages retard ───────────────────────────────────────────────────────────

def get_pointages_retard(annee, mois, dept_code=None):
    sql = """
        SELECT
            d.code  AS dept_code,
            e.nom   AS employe_nom,
            e.matricule,
            p.jour_label,
            p.heure_arrivee,
            p.heure_depart,
            p.retard_min
        FROM presences p
        JOIN employes     e   ON e.id   = p.employe_id
        JOIN periodes     per ON per.id = p.periode_id
        JOIN departements d   ON d.id   = e.departement_id
        WHERE per.annee=%s AND per.mois=%s AND p.retard_min > 0
    """
    params = [annee, mois]
    if dept_code:
        sql += " AND d.code=%s"
        params.append(dept_code)
    sql += " ORDER BY d.code, e.nom, p.jour"
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
    return [dict(r) for r in rows]
