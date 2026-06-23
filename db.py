"""
Module base de données SQLite — Présences RH
"""
import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "presences_rh.db")
SCHEMA   = os.path.join(os.path.dirname(__file__), "schema.sql")

BACKUP_DIR = os.path.join(os.path.dirname(__file__), "backups")

def backup_db() -> str:
    """Copie la DB dans backups/ avant un import. Retourne le chemin du backup."""
    from datetime import datetime
    import shutil
    os.makedirs(BACKUP_DIR, exist_ok=True)
    ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = os.path.join(BACKUP_DIR, f"presences_rh_backup_{ts}.db")
    shutil.copy2(DB_PATH, dest)
    return dest

def get_conn():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with open(SCHEMA, encoding="utf-8") as f:
        sql = f.read()
    with get_conn() as conn:
        conn.executescript(sql)
        # Migration : ajouter type_absence si absent (bases existantes avant cette version)
        cols = [r[1] for r in conn.execute("PRAGMA table_info(presences)").fetchall()]
        if "type_absence" not in cols:
            conn.execute("ALTER TABLE presences ADD COLUMN type_absence TEXT DEFAULT NULL")

# ── Configuration ──────────────────────────────────────────────────────────────
def get_heure_debut() -> str:
    with get_conn() as conn:
        row = conn.execute("SELECT valeur FROM config WHERE cle='heure_debut'").fetchone()
    return row["valeur"] if row else "09:30"

def get_seuil_presence() -> int:
    with get_conn() as conn:
        row = conn.execute("SELECT valeur FROM config WHERE cle='seuil_presence_alerte'").fetchone()
    return int(row["valeur"]) if row else 70

def set_seuil_presence(seuil: int):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO config(cle, valeur) VALUES('seuil_presence_alerte', ?) "
            "ON CONFLICT(cle) DO UPDATE SET valeur=excluded.valeur",
            (str(seuil),)
        )

def get_seuil_retard() -> int:
    with get_conn() as conn:
        row = conn.execute("SELECT valeur FROM config WHERE cle='seuil_retard_alerte'").fetchone()
    return int(row["valeur"]) if row else 3

def set_seuil_retard(seuil: int):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO config(cle, valeur) VALUES('seuil_retard_alerte', ?) "
            "ON CONFLICT(cle) DO UPDATE SET valeur=excluded.valeur",
            (str(seuil),)
        )

def set_heure_debut(heure: str):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO config(cle, valeur) VALUES('heure_debut', ?) "
            "ON CONFLICT(cle) DO UPDATE SET valeur=excluded.valeur",
            (heure,)
        )

# ── Départements ───────────────────────────────────────────────────────────────
def upsert_departement(code: str, nom: str) -> int:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO departements(code, nom) VALUES(?,?) "
            "ON CONFLICT(code) DO UPDATE SET nom=excluded.nom",
            (code.upper(), nom)
        )
        row = conn.execute("SELECT id FROM departements WHERE code=?", (code.upper(),)).fetchone()
    return row["id"]

def list_departements():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM departements WHERE actif=1 ORDER BY code").fetchall()
    return [dict(r) for r in rows]

# ── Employés ───────────────────────────────────────────────────────────────────
def upsert_employe(matricule: str, nom: str, dept_id: int) -> int:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO employes(matricule, nom, departement_id) VALUES(?,?,?) "
            "ON CONFLICT(matricule) DO UPDATE SET nom=excluded.nom, departement_id=excluded.departement_id",
            (matricule, nom, dept_id)
        )
        row = conn.execute("SELECT id FROM employes WHERE matricule=?", (matricule,)).fetchone()
    return row["id"]

def list_employes(dept_id=None):
    with get_conn() as conn:
        if dept_id:
            rows = conn.execute(
                "SELECT e.*, d.nom as dept_nom FROM employes e "
                "JOIN departements d ON d.id=e.departement_id "
                "WHERE e.departement_id=? AND e.actif=1 ORDER BY e.nom", (dept_id,)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT e.*, d.nom as dept_nom FROM employes e "
                "JOIN departements d ON d.id=e.departement_id "
                "WHERE e.actif=1 ORDER BY d.code, e.nom"
            ).fetchall()
    return [dict(r) for r in rows]

# ── Périodes ───────────────────────────────────────────────────────────────────
def upsert_periode(annee, mois, dept_id, fichier, fmt) -> int:
    from datetime import datetime
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO periodes(annee, mois, departement_id, date_import, fichier_source, format_source) "
            "VALUES(?,?,?,?,?,?) "
            "ON CONFLICT(annee, mois, departement_id) DO UPDATE SET "
            "date_import=excluded.date_import, fichier_source=excluded.fichier_source, "
            "format_source=excluded.format_source",
            (annee, mois, dept_id, datetime.now().isoformat(), fichier, fmt)
        )
        row = conn.execute(
            "SELECT id FROM periodes WHERE annee=? AND mois=? AND departement_id=?",
            (annee, mois, dept_id)
        ).fetchone()
    return row["id"]

def list_periodes():
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT p.*, d.code as dept_code, d.nom as dept_nom "
            "FROM periodes p JOIN departements d ON d.id=p.departement_id "
            "ORDER BY p.annee DESC, p.mois DESC, d.code"
        ).fetchall()
    return [dict(r) for r in rows]

# ── Présences journalières ─────────────────────────────────────────────────────
def insert_presence(employe_id, periode_id, jour, jour_label,
                    statut, heure_arrivee, heure_depart, retard_min):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO presences(employe_id, periode_id, jour, jour_label, "
            "statut, heure_arrivee, heure_depart, retard_min) VALUES(?,?,?,?,?,?,?,?) "
            "ON CONFLICT(employe_id, periode_id, jour) DO UPDATE SET "
            "statut=excluded.statut, heure_arrivee=excluded.heure_arrivee, "
            "heure_depart=excluded.heure_depart, retard_min=excluded.retard_min",
            (employe_id, periode_id, jour, jour_label,
             statut, heure_arrivee, heure_depart, retard_min)
        )

def insert_presences_batch(rows: list):
    with get_conn() as conn:
        conn.executemany(
            "INSERT INTO presences(employe_id, periode_id, jour, jour_label, "
            "statut, heure_arrivee, heure_depart, retard_min) VALUES(?,?,?,?,?,?,?,?) "
            "ON CONFLICT(employe_id, periode_id, jour) DO UPDATE SET "
            "statut=excluded.statut, heure_arrivee=excluded.heure_arrivee, "
            "heure_depart=excluded.heure_depart, retard_min=excluded.retard_min",
            rows
        )

# ── Récapitulatifs mensuels ────────────────────────────────────────────────────
def upsert_recap(employe_id, periode_id, jours_ouvres, jours_presents,
                 jours_absents, taux_presence, taux_absenteisme,
                 nb_retards, total_retard_min, moy_retard_min, max_retard_min,
                 heures_requises=0, heures_reelles=0):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO recaps_mensuels(employe_id, periode_id, jours_ouvres, jours_presents, "
            "jours_absents, taux_presence, taux_absenteisme, nb_retards, total_retard_min, "
            "moy_retard_min, max_retard_min, heures_requises, heures_reelles) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(employe_id, periode_id) DO UPDATE SET "
            "jours_ouvres=excluded.jours_ouvres, jours_presents=excluded.jours_presents, "
            "jours_absents=excluded.jours_absents, taux_presence=excluded.taux_presence, "
            "taux_absenteisme=excluded.taux_absenteisme, nb_retards=excluded.nb_retards, "
            "total_retard_min=excluded.total_retard_min, moy_retard_min=excluded.moy_retard_min, "
            "max_retard_min=excluded.max_retard_min, "
            "heures_requises=excluded.heures_requises, heures_reelles=excluded.heures_reelles",
            (employe_id, periode_id, jours_ouvres, jours_presents, jours_absents,
             taux_presence, taux_absenteisme, nb_retards, total_retard_min,
             moy_retard_min, max_retard_min, heures_requises, heures_reelles)
        )

# ── Requêtes d'analyse ─────────────────────────────────────────────────────────
def get_retards_mois(annee, mois):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM v_retards_mensuels WHERE annee=? AND mois=? ORDER BY dept_code, employe_nom",
            (annee, mois)
        ).fetchall()
    return [dict(r) for r in rows]

def get_dashboard_mois(annee, mois):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM v_dashboard_mensuel WHERE annee=? AND mois=? ORDER BY dept_code",
            (annee, mois)
        ).fetchall()
    return [dict(r) for r in rows]

def get_recaps_mois(annee, mois, dept_code=None):
    sql = "SELECT * FROM v_retards_mensuels WHERE annee=? AND mois=?"
    params = [annee, mois]
    if dept_code:
        sql += " AND dept_code=?"
        params.append(dept_code)
    sql += " ORDER BY dept_code, employe_nom"
    with get_conn() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]

def get_historique_employe(matricule):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT p.annee, p.mois, r.* FROM recaps_mensuels r "
            "JOIN employes e ON e.id=r.employe_id "
            "JOIN periodes p ON p.id=r.periode_id "
            "WHERE e.matricule=? ORDER BY p.annee, p.mois",
            (matricule,)
        ).fetchall()
    return [dict(r) for r in rows]

def get_presences_employe_par_matricule(matricule: str, annee: int, mois: int) -> list:
    """Retourne les pointages journaliers d'un employé pour un mois donné."""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT pr.jour, pr.jour_label, pr.statut, pr.heure_arrivee, pr.heure_depart, pr.retard_min "
            "FROM presences pr "
            "JOIN employes e   ON e.id  = pr.employe_id "
            "JOIN periodes p   ON p.id  = pr.periode_id "
            "WHERE e.matricule=? AND p.annee=? AND p.mois=? "
            "ORDER BY pr.jour",
            (matricule, annee, mois)
        ).fetchall()
    return [dict(r) for r in rows]

def get_presences_employe_mois(employe_id, periode_id):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM presences WHERE employe_id=? AND periode_id=? ORDER BY jour",
            (employe_id, periode_id)
        ).fetchall()
    return [dict(r) for r in rows]

def get_mois_disponibles():
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT DISTINCT annee, mois FROM periodes ORDER BY annee DESC, mois DESC"
        ).fetchall()
    return [dict(r) for r in rows]

def get_depts_du_mois(annee, mois):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT DISTINCT d.code, d.nom FROM periodes p "
            "JOIN departements d ON d.id=p.departement_id "
            "WHERE p.annee=? AND p.mois=? ORDER BY d.code",
            (annee, mois)
        ).fetchall()
    return [dict(r) for r in rows]

def recalculer_retards(heure_debut_str: str) -> int:
    """
    Recalcule retard_min dans presences et met à jour recaps_mensuels
    selon une nouvelle heure de début (format 'HH:MM').
    Persiste aussi le nouveau paramètre en base.
    """
    h, m = heure_debut_str.split(":")
    debut_min = int(h) * 60 + int(m)

    with get_conn() as conn:
        # Persister le paramètre
        conn.execute(
            "INSERT INTO config(cle, valeur) VALUES('heure_debut', ?) "
            "ON CONFLICT(cle) DO UPDATE SET valeur=excluded.valeur",
            (heure_debut_str,)
        )

        # Recalculer retard_min sur chaque pointage présent avec heure AM
        rows = conn.execute(
            "SELECT id, heure_arrivee FROM presences "
            "WHERE statut='present' AND heure_arrivee IS NOT NULL"
        ).fetchall()

        for row in rows:
            ha = str(row["heure_arrivee"]).strip()
            if ":" not in ha:
                continue
            try:
                hh, mm = ha.split(":")
                t = int(hh) * 60 + int(mm)
                if t >= 12 * 60:  # ignorer heures PM (arrivée midi ou PM = pas une arrivée matin)
                    continue
                retard = max(0, t - debut_min)
                conn.execute("UPDATE presences SET retard_min=? WHERE id=?", (retard, row["id"]))
            except (ValueError, IndexError):
                continue

        # Recalculer les agrégats dans recaps_mensuels
        combos = conn.execute(
            "SELECT DISTINCT employe_id, periode_id FROM presences"
        ).fetchall()

        for combo in combos:
            eid, pid = combo["employe_id"], combo["periode_id"]
            agg = conn.execute("""
                SELECT
                    SUM(CASE WHEN retard_min > 0 THEN 1 ELSE 0 END) AS nb_retards,
                    SUM(retard_min)                                   AS total_retard_min,
                    MAX(retard_min)                                   AS max_retard_min
                FROM presences
                WHERE employe_id=? AND periode_id=? AND statut='present'
            """, (eid, pid)).fetchone()

            nb_r  = agg["nb_retards"]       or 0
            tot_r = agg["total_retard_min"] or 0
            max_r = agg["max_retard_min"]   or 0
            moy_r = round(tot_r / nb_r, 1) if nb_r > 0 else 0.0

            conn.execute("""
                UPDATE recaps_mensuels
                SET nb_retards=?, total_retard_min=?, moy_retard_min=?, max_retard_min=?
                WHERE employe_id=? AND periode_id=?
            """, (nb_r, tot_r, moy_r, max_r, eid, pid))

    return len(combos)

def delete_periode(annee: int, mois: int, dept_code: str):
    """Supprime une période et toutes ses présences/récaps associées."""
    with get_conn() as conn:
        row = conn.execute(
            "SELECT p.id FROM periodes p "
            "JOIN departements d ON d.id=p.departement_id "
            "WHERE p.annee=? AND p.mois=? AND d.code=?",
            (annee, mois, dept_code.upper())
        ).fetchone()
        if not row:
            raise ValueError(f"Période introuvable : {mois}/{annee} — {dept_code}")
        pid = row["id"]
        employe_ids = [r["employe_id"] for r in
                       conn.execute("SELECT DISTINCT employe_id FROM presences WHERE periode_id=?", (pid,)).fetchall()]
        conn.execute("DELETE FROM recaps_mensuels WHERE periode_id=?", (pid,))
        conn.execute("DELETE FROM presences      WHERE periode_id=?", (pid,))
        conn.execute("DELETE FROM periodes        WHERE id=?",         (pid,))
        # Désactiver les employés qui n'ont plus aucune autre période
        for eid in employe_ids:
            still_active = conn.execute(
                "SELECT COUNT(*) FROM recaps_mensuels WHERE employe_id=?", (eid,)
            ).fetchone()[0]
            if still_active == 0:
                conn.execute("UPDATE employes SET actif=0 WHERE id=?", (eid,))

def desactiver_employe(matricule: str):
    with get_conn() as conn:
        conn.execute("UPDATE employes SET actif=0 WHERE matricule=?", (matricule,))

def reactiver_employe(matricule: str):
    with get_conn() as conn:
        conn.execute("UPDATE employes SET actif=1 WHERE matricule=?", (matricule,))

TYPES_ABSENCE = {
    "CP":           "Congé payé",
    "maladie":      "Arrêt maladie",
    "injustifiee":  "Absence injustifiée",
    "RTT":          "RTT",
    "mission":      "Mission / déplacement",
    "autre":        "Autre",
}

def get_absences_mois(annee: int, mois: int, dept_code: str = None) -> list:
    """Retourne tous les jours d'absence du mois avec leur type (qualifié ou non)."""
    sql = """
        SELECT pr.id, pr.jour, pr.jour_label, pr.type_absence,
               e.nom AS employe_nom, e.matricule,
               d.code AS dept_code, d.nom AS dept_nom
        FROM presences pr
        JOIN employes     e   ON e.id  = pr.employe_id
        JOIN periodes     p   ON p.id  = pr.periode_id
        JOIN departements d   ON d.id  = e.departement_id
        WHERE pr.statut = 'absent' AND p.annee=? AND p.mois=?
    """
    params = [annee, mois]
    if dept_code:
        sql += " AND d.code=?"
        params.append(dept_code)
    sql += " ORDER BY d.code, e.nom, pr.jour"
    with get_conn() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]

def set_type_absence(presence_id: int, type_absence: str):
    """Qualifie le type d'une absence par son id de pointage."""
    with get_conn() as conn:
        conn.execute(
            "UPDATE presences SET type_absence=? WHERE id=?",
            (type_absence if type_absence else None, presence_id)
        )

def get_stats_types_absence(annee: int, mois: int, dept_code: str = None) -> list:
    """Agrège le nombre de jours par type d'absence pour un mois."""
    sql = """
        SELECT
            COALESCE(pr.type_absence, 'non_qualifiee') AS type_absence,
            COUNT(*) AS nb_jours
        FROM presences pr
        JOIN employes     e ON e.id = pr.employe_id
        JOIN periodes     p ON p.id = pr.periode_id
        JOIN departements d ON d.id = e.departement_id
        WHERE pr.statut='absent' AND p.annee=? AND p.mois=?
    """
    params = [annee, mois]
    if dept_code:
        sql += " AND d.code=?"
        params.append(dept_code)
    sql += " GROUP BY type_absence ORDER BY nb_jours DESC"
    with get_conn() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]

def get_recaps_plage(annee_debut: int, mois_debut: int, annee_fin: int, mois_fin: int) -> list:
    """Retourne tous les récaps employés entre deux mois (inclus), toutes périodes."""
    key_debut = annee_debut * 100 + mois_debut
    key_fin   = annee_fin   * 100 + mois_fin
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT p.annee, p.mois, d.code AS dept_code, d.nom AS dept_nom, "
            "e.matricule, e.nom AS employe_nom, r.* "
            "FROM recaps_mensuels r "
            "JOIN employes e     ON e.id = r.employe_id "
            "JOIN periodes p     ON p.id = r.periode_id "
            "JOIN departements d ON d.id = e.departement_id "
            "WHERE (p.annee * 100 + p.mois) BETWEEN ? AND ? "
            "ORDER BY p.annee, p.mois, d.code, e.nom",
            (key_debut, key_fin)
        ).fetchall()
    return [dict(r) for r in rows]

def get_db_stats() -> dict:
    """Retourne des métriques de la base pour la page Paramètres."""
    with get_conn() as conn:
        nb_emp      = conn.execute("SELECT COUNT(*) FROM employes WHERE actif=1").fetchone()[0]
        nb_depts    = conn.execute("SELECT COUNT(*) FROM departements WHERE actif=1").fetchone()[0]
        nb_periodes = conn.execute("SELECT COUNT(*) FROM periodes").fetchone()[0]
        nb_pts      = conn.execute("SELECT COUNT(*) FROM presences").fetchone()[0]
    taille_mo = os.path.getsize(DB_PATH) / (1024 * 1024)
    return {
        "nb_employes": nb_emp,
        "nb_depts": nb_depts,
        "nb_periodes": nb_periodes,
        "nb_pointages": nb_pts,
        "taille_mo": taille_mo,
    }

def get_pointages_retard(annee, mois, dept_code=None):
    """Détail de chaque pointage avec retard > 0 pour un mois donné."""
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
        JOIN employes     e ON e.id = p.employe_id
        JOIN periodes     per ON per.id = p.periode_id
        JOIN departements d   ON d.id = e.departement_id
        WHERE per.annee=? AND per.mois=? AND p.retard_min > 0
    """
    params = [annee, mois]
    if dept_code:
        sql += " AND d.code=?"
        params.append(dept_code)
    sql += " ORDER BY d.code, e.nom, p.jour"
    with get_conn() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]
