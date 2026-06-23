"""
Parseur universel XLS / CSV — extraction données de présence
Retourne un dict standardisé quel que soit le format d'entrée.
"""
import io
import re
import xlrd
import pandas as pd

import db as _db

WEEKEND = ("Sa", "Su")
DETAIL_SHEETS = ["1.2.3","4.5.6","7.8.9","10.11.12",
                 "13.14.15","16.17.18","19.20.21","22.23.24"]

def _get_debut_min() -> int:
    """Lit l'heure de début depuis la DB (fallback 09:30)."""
    try:
        h, m = _db.get_heure_debut().split(":")
        return int(h) * 60 + int(m)
    except Exception:
        return 9 * 60 + 30

def hm(s):
    s = str(s).strip()
    if not s or ":" not in s:
        return None
    try:
        parts = s.split(":")
        return int(parts[0]) * 60 + int(parts[1])
    except (ValueError, IndexError):
        return None

def is_weekend(label):
    return any(w in str(label) for w in WEEKEND)

def _extract_period_from_xls(wb):
    """Extrait annee, mois, nom_dept depuis la feuille Summary."""
    sh = wb.sheet_by_name("Summary")
    # Ligne 1 : "Date: 2025/08/01 ~ 08/31 ( FJFG ..."
    date_cell = str(sh.cell_value(1, 1))
    annee, mois = None, None
    m = re.search(r"(\d{4})/(\d{2})/\d{2}", date_cell)
    if m:
        annee = int(m.group(1))
        mois  = int(m.group(2))
    # Département depuis la 1ère ligne de données
    dept = str(sh.cell_value(4, 2)).strip() if sh.nrows > 4 else "DEPT"
    return annee, mois, dept

def _extract_period_from_csv(df):
    """Tente d'extraire annee/mois depuis colonnes du CSV."""
    annee, mois = None, None
    for col in df.columns:
        m = re.search(r"(\d{4})[/_-](\d{2})", str(col))
        if m:
            annee, mois = int(m.group(1)), int(m.group(2))
            break
    if not annee:
        # cherche dans les premières cellules
        for val in df.iloc[:3].values.flatten():
            m = re.search(r"(\d{4})[/_-](\d{2})", str(val))
            if m:
                annee, mois = int(m.group(1)), int(m.group(2))
                break
    return annee, mois

def parse_xls(file_bytes: bytes, filename: str) -> dict:
    """Parse un fichier XLS format pointeuse et retourne les données structurées."""
    wb = xlrd.open_workbook(file_contents=file_bytes)
    annee, mois, dept_raw = _extract_period_from_xls(wb)
    dept_code = re.sub(r"[^A-Za-z0-9]", "", dept_raw).upper() or "DEPT"
    dept_nom  = dept_raw

    debut_min = _get_debut_min()
    employes  = {}  # matricule -> dict

    # ── Summary : liste employés ──────────────────────────────────────────
    sh_sum = wb.sheet_by_name("Summary")
    for r in range(4, sh_sum.nrows):
        row = [sh_sum.cell_value(r, c) for c in range(sh_sum.ncols)]
        if not row[0]:
            continue
        try:
            no = int(float(row[0]))
        except (ValueError, TypeError):
            continue
        matricule = f"{dept_code}-{no:03d}"
        employes[no] = {
            "matricule": matricule,
            "nom": str(row[1]).strip(),
            "dept_code": dept_code,
            "dept_nom": dept_nom,
            "heures_requises": float(row[3]) if row[3] else 0,
            "heures_reelles":  float(row[4]) if row[4] else 0,
            "jours_ouvres": 0, "jours_presents": 0, "jours_absents": 0,
            "nb_retards": 0, "total_retard_min": 0,
            "presences": [],  # liste de dicts jour
        }

    # ── Feuilles détaillées ───────────────────────────────────────────────
    sheets_present = [s for s in DETAIL_SHEETS if s in wb.sheet_names()]
    for sheet_name in sheets_present:
        sh = wb.sheet_by_name(sheet_name)
        for cs in (0, 15, 30):
            try:
                no_val = sh.cell_value(3, cs + 9)
                no = int(float(no_val))
            except (ValueError, TypeError):
                continue
            if no not in employes:
                continue
            emp = employes[no]

            for r in range(11, 42):
                dlabel = str(sh.cell_value(r, cs)).strip()
                if not dlabel or is_weekend(dlabel):
                    continue
                emp["jours_ouvres"] += 1

                try:
                    jour_num = int(dlabel.split(" ")[0])
                except (ValueError, IndexError):
                    jour_num = r - 10

                am_in  = str(sh.cell_value(r, cs + 1)).strip()
                pm_in  = str(sh.cell_value(r, cs + 6)).strip()
                pm_out = str(sh.cell_value(r, cs + 8)).strip()
                am_out = str(sh.cell_value(r, cs + 3)).strip()

                absent = (am_in.lower() == "absence" or pm_in.lower() == "absence")
                if absent:
                    emp["jours_absents"] += 1
                    emp["presences"].append({
                        "jour": jour_num, "jour_label": dlabel,
                        "statut": "absent",
                        "heure_arrivee": None, "heure_depart": None,
                        "retard_min": 0,
                    })
                    continue

                t_am     = hm(am_in)
                t_pm_in  = hm(pm_in)
                t_pm_out = hm(pm_out) or hm(am_out)

                # pm_in peut contenir l'heure d'arrivée AM (si pointeuse stocke là)
                # ou une heure PM (>= 12h00) = heure de départ / retour après-midi
                # On n'utilise pm_in comme arrivée que si c'est une heure du matin (<= 12h00)
                pm_in_est_matin = t_pm_in is not None and t_pm_in < 12 * 60

                heure_arrivee_matin = t_am if t_am is not None else (
                    t_pm_in if pm_in_est_matin else None
                )
                heure_arrivee_str = am_in if t_am is not None else (
                    pm_in if pm_in_est_matin else None
                )

                # Heure de départ = pm_out si c'est une heure PM, sinon am_out
                heure_depart_str = pm_out if (t_pm_out and t_pm_out >= 12 * 60) else (
                    am_out or pm_out or None
                )

                if heure_arrivee_matin is not None:
                    emp["jours_presents"] += 1
                    retard = max(0, heure_arrivee_matin - debut_min)
                    if retard > 0:
                        emp["nb_retards"] += 1
                        emp["total_retard_min"] += retard
                    emp["presences"].append({
                        "jour": jour_num, "jour_label": dlabel,
                        "statut": "present",
                        "heure_arrivee": heure_arrivee_str,
                        "heure_depart": heure_depart_str,
                        "retard_min": retard,
                    })
                else:
                    emp["jours_absents"] += 1
                    emp["presences"].append({
                        "jour": jour_num, "jour_label": dlabel,
                        "statut": "absent",
                        "heure_arrivee": None, "heure_depart": None,
                        "retard_min": 0,
                    })

    # Calcul taux
    for emp in employes.values():
        jo = emp["jours_ouvres"] or 1
        emp["taux_presence"]    = round(emp["jours_presents"] / jo * 100, 1)
        emp["taux_absenteisme"] = round(emp["jours_absents"]  / jo * 100, 1)
        emp["moy_retard_min"]   = round(
            emp["total_retard_min"] / emp["nb_retards"], 1
        ) if emp["nb_retards"] > 0 else 0
        retards_vals = [p["retard_min"] for p in emp["presences"] if p["retard_min"] > 0]
        emp["max_retard_min"] = max(retards_vals, default=0)

    return {
        "annee": annee, "mois": mois,
        "dept_code": dept_code, "dept_nom": dept_nom,
        "format": "xls", "fichier": filename,
        "employes": list(employes.values()),
    }

def parse_csv(file_bytes: bytes, filename: str, dept_code: str = None, dept_nom: str = None) -> dict:
    """
    Parse un CSV exporté depuis le dashboard ou d'un autre outil.
    Format attendu (colonnes minimales) :
      Matricule, Nom, Département, Jour, Statut, Heure arrivée, Retard (min)
    Ou le format export recap :
      N°, Nom, Département, Jours ouvrés, Jours présents, ...
    """
    df = pd.read_csv(io.BytesIO(file_bytes), sep=None, engine="python", dtype=str)
    df.columns = [c.strip() for c in df.columns]

    annee, mois = _extract_period_from_csv(df)

    # Tentative de détection du format
    has_jour = "Jour" in df.columns or "jour" in df.columns
    col_map  = {c.lower().strip(): c for c in df.columns}

    dept_code = dept_code or df[col_map.get("département", col_map.get("departement", "Département"))].iloc[0] \
        if col_map.get("département") or col_map.get("departement") else (dept_code or "DEPT")
    dept_nom  = dept_nom or str(dept_code)

    employes = {}

    if has_jour:
        # Format détail journalier
        for _, row in df.iterrows():
            mat  = str(row.get(col_map.get("matricule","Matricule"), "")).strip()
            nom  = str(row.get(col_map.get("nom","Nom"), "")).strip()
            jour_label = str(row.get(col_map.get("jour","Jour"), "")).strip()
            statut     = str(row.get(col_map.get("statut","Statut"), "absent")).strip().lower()
            h_arr      = row.get(col_map.get("heure arrivée","Heure arrivée"), None)
            h_arr      = str(h_arr).strip() if h_arr and str(h_arr) not in ("nan","None","") else None
            try:
                retard = int(float(row.get(col_map.get("retard (min)","Retard (min)"), 0) or 0))
            except (ValueError, TypeError):
                retard = 0
            try:
                jour_num = int(jour_label.split(" ")[0]) if jour_label else 0
            except (ValueError, IndexError):
                jour_num = 0

            if mat not in employes:
                employes[mat] = {
                    "matricule": mat, "nom": nom,
                    "dept_code": str(dept_code).strip(),
                    "dept_nom": str(dept_nom).strip(),
                    "heures_requises": 0, "heures_reelles": 0,
                    "jours_ouvres": 0, "jours_presents": 0, "jours_absents": 0,
                    "nb_retards": 0, "total_retard_min": 0, "max_retard_min": 0,
                    "presences": [],
                }
            emp = employes[mat]
            if statut not in ("weekend", ""):
                emp["jours_ouvres"] += 1
            if "présent" in statut or statut == "present":
                emp["jours_presents"] += 1
                if retard > 0:
                    emp["nb_retards"] += 1
                    emp["total_retard_min"] += retard
                    emp["max_retard_min"] = max(emp["max_retard_min"], retard)
            elif statut == "absent":
                emp["jours_absents"] += 1
            emp["presences"].append({
                "jour": jour_num, "jour_label": jour_label,
                "statut": statut, "heure_arrivee": h_arr,
                "heure_depart": None, "retard_min": retard,
            })
    else:
        # Format récap mensuel (une ligne par employé)
        for _, row in df.iterrows():
            nom = str(row.get(col_map.get("nom","Nom"), "")).strip()
            if not nom or nom == "nan":
                continue
            mat = str(row.get(col_map.get("matricule","Matricule"),
                               row.get(col_map.get("n°","N°"), f"{dept_code}-{len(employes)+1:03d}"))).strip()
            employes[mat] = {
                "matricule": mat, "nom": nom,
                "dept_code": str(dept_code).strip(),
                "dept_nom": str(dept_nom).strip(),
                "heures_requises": float(row.get("Heures requises", 0) or 0),
                "heures_reelles":  float(row.get("Heures réelles", 0) or 0),
                "jours_ouvres":    int(float(row.get(col_map.get("jours ouvrés","Jours ouvrés"), 0) or 0)),
                "jours_presents":  int(float(row.get(col_map.get("jours présents","Jours présents"), 0) or 0)),
                "jours_absents":   int(float(row.get(col_map.get("jours absents","Jours absents"), 0) or 0)),
                "nb_retards":      int(float(row.get(col_map.get("nb retards","Nb retards"), 0) or 0)),
                "total_retard_min":int(float(row.get(col_map.get("retard total (min)","Retard total (min)"), 0) or 0)),
                "max_retard_min":  int(float(row.get(col_map.get("max retard (min)","Max retard (min)"), 0) or 0)),
                "presences": [],
            }
            jo = employes[mat]["jours_ouvres"] or 1
            employes[mat]["taux_presence"]    = round(employes[mat]["jours_presents"] / jo * 100, 1)
            employes[mat]["taux_absenteisme"] = round(employes[mat]["jours_absents"]  / jo * 100, 1)
            employes[mat]["moy_retard_min"]   = round(
                employes[mat]["total_retard_min"] / employes[mat]["nb_retards"], 1
            ) if employes[mat]["nb_retards"] > 0 else 0

    for emp in employes.values():
        jo = emp["jours_ouvres"] or 1
        emp.setdefault("taux_presence",    round(emp["jours_presents"] / jo * 100, 1))
        emp.setdefault("taux_absenteisme", round(emp["jours_absents"]  / jo * 100, 1))
        emp.setdefault("moy_retard_min",   round(
            emp["total_retard_min"] / emp["nb_retards"], 1
        ) if emp["nb_retards"] > 0 else 0)

    return {
        "annee": annee, "mois": mois,
        "dept_code": str(dept_code).strip(),
        "dept_nom":  str(dept_nom).strip(),
        "format": "csv", "fichier": filename,
        "employes": list(employes.values()),
    }

def save_parsed_data(parsed: dict):
    """
    Enregistre les données parsées dans SQLite en une seule transaction.
    Si quoi que ce soit échoue, tout l'import est annulé (rollback automatique).
    """
    import db
    from datetime import datetime

    annee, mois = parsed["annee"], parsed["mois"]
    if not annee or not mois:
        raise ValueError("Impossible de détecter l'année/mois dans le fichier.")

    with db.get_conn() as conn:
        # Département
        conn.execute(
            "INSERT INTO departements(code, nom) VALUES(?,?) "
            "ON CONFLICT(code) DO UPDATE SET nom=excluded.nom",
            (parsed["dept_code"].upper(), parsed["dept_nom"])
        )
        dept_id = conn.execute(
            "SELECT id FROM departements WHERE code=?", (parsed["dept_code"].upper(),)
        ).fetchone()["id"]

        # Période
        conn.execute(
            "INSERT INTO periodes(annee, mois, departement_id, date_import, fichier_source, format_source) "
            "VALUES(?,?,?,?,?,?) "
            "ON CONFLICT(annee, mois, departement_id) DO UPDATE SET "
            "date_import=excluded.date_import, fichier_source=excluded.fichier_source, "
            "format_source=excluded.format_source",
            (annee, mois, dept_id, datetime.now().isoformat(), parsed["fichier"], parsed["format"])
        )
        periode_id = conn.execute(
            "SELECT id FROM periodes WHERE annee=? AND mois=? AND departement_id=?",
            (annee, mois, dept_id)
        ).fetchone()["id"]

        for emp in parsed["employes"]:
            # Employé
            conn.execute(
                "INSERT INTO employes(matricule, nom, departement_id) VALUES(?,?,?) "
                "ON CONFLICT(matricule) DO UPDATE SET nom=excluded.nom, departement_id=excluded.departement_id",
                (emp["matricule"], emp["nom"], dept_id)
            )
            emp_id = conn.execute(
                "SELECT id FROM employes WHERE matricule=?", (emp["matricule"],)
            ).fetchone()["id"]

            # Pointages journaliers (batch)
            rows = [
                (emp_id, periode_id,
                 p["jour"], p["jour_label"],
                 p["statut"], p.get("heure_arrivee"), p.get("heure_depart"),
                 p.get("retard_min", 0))
                for p in emp.get("presences", [])
            ]
            if rows:
                conn.executemany(
                    "INSERT INTO presences(employe_id, periode_id, jour, jour_label, "
                    "statut, heure_arrivee, heure_depart, retard_min) VALUES(?,?,?,?,?,?,?,?) "
                    "ON CONFLICT(employe_id, periode_id, jour) DO UPDATE SET "
                    "statut=excluded.statut, heure_arrivee=excluded.heure_arrivee, "
                    "heure_depart=excluded.heure_depart, retard_min=excluded.retard_min",
                    rows
                )

            # Récap mensuel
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
                (emp_id, periode_id,
                 emp["jours_ouvres"], emp["jours_presents"], emp["jours_absents"],
                 emp.get("taux_presence", 0), emp.get("taux_absenteisme", 0),
                 emp.get("nb_retards", 0), emp.get("total_retard_min", 0),
                 emp.get("moy_retard_min", 0), emp.get("max_retard_min", 0),
                 emp.get("heures_requises", 0), emp.get("heures_reelles", 0))
            )

    return len(parsed["employes"])
