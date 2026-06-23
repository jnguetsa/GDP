"""
Analyse des données de présence - fondation.XLS
Periode : Aout 2025 (2025/08/01 ~ 08/31)
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

import xlrd
import csv
import os
from collections import defaultdict

# ── Configuration ──────────────────────────────────────────────────────────────
FICHIER_XLS = "fondation.XLS"
HEURE_DEBUT = "09:30"   # heure de début officielle
SEUIL_RETARD = "09:31"  # arrivée après = retard

# ── Utilitaires ────────────────────────────────────────────────────────────────
def heure_en_minutes(s):
    """Convertit 'HH:MM' en entier minutes depuis minuit."""
    s = s.strip()
    if not s or ":" not in s:
        return None
    try:
        h, m = s.split(":")
        return int(h) * 60 + int(m)
    except ValueError:
        return None

def est_week_end(label):
    """Retourne True si le libellé de date est un samedi ou dimanche."""
    label = str(label).strip()
    if not label:
        return False
    for suffix in ("Sa", "Su"):
        if suffix in label:
            return True
    return False

# ── Lecture du fichier ─────────────────────────────────────────────────────────
wb = xlrd.open_workbook(FICHIER_XLS)

# ── Feuille Summary : données agrégées ────────────────────────────────────────
sh_sum = wb.sheet_by_name("Summary")

employees = {}  # {no: {name, dept, req_hours, ...}}
for r in range(4, sh_sum.nrows):
    row = [sh_sum.cell_value(r, c) for c in range(sh_sum.ncols)]
    no_raw = row[0]
    if not no_raw:
        continue
    try:
        no = int(float(no_raw))
    except (ValueError, TypeError):
        continue

    employees[no] = {
        "no": no,
        "nom": str(row[1]).strip(),
        "departement": str(row[2]).strip(),
        "heures_requises": row[3],
        "heures_reelles": row[4],
        "retards_nb": int(row[5]) if row[5] else 0,
        "retards_min": int(row[6]) if row[6] else 0,
        "departs_tôt_nb": int(row[7]) if row[7] else 0,
        "departs_tôt_min": int(row[8]) if row[8] else 0,
        "overtime_req": row[9],
        "overtime_sp": row[10],
        "presences_req_act": str(row[11]).strip(),
        "bt": row[12],
        "absences_summary": int(float(row[13])) if row[13] else 0,
        "conges": int(row[14]) if row[14] else 0,
        # à compléter par parsing des feuilles détaillées
        "jours_presents": 0,
        "jours_absents": 0,
        "jours_ouvres": 0,
        "arrivees": [],      # liste de (jour, heure_str, retard_min)
    }

# ── Parsing des feuilles détaillées ───────────────────────────────────────────
# Feuilles contenant 3 employés côte à côte, chacun sur 15 colonnes
# Lignes 11-41 = jours 1 à 31 du mois
DETAIL_SHEETS = ["1.2.3", "4.5.6", "7.8.9", "10.11.12", "13.14.15", "16.17.18", "19.20.21", "22.23.24"]

# Récupère l'ordre des employés depuis les feuilles
emp_order = []
for sheet_name in DETAIL_SHEETS:
    sh = wb.sheet_by_name(sheet_name)
    for emp_col_start in (0, 15, 30):
        # Ligne 2 = headers avec "Name" à col +8 et le nom à col +9
        name_cell = str(sh.cell_value(2, emp_col_start + 9)).strip()
        no_cell   = str(sh.cell_value(3, emp_col_start + 9)).strip()
        dept_cell = str(sh.cell_value(2, emp_col_start + 1)).strip()
        if name_cell:
            try:
                no = int(float(no_cell))
                emp_order.append((no, name_cell, dept_cell, sheet_name, emp_col_start))
            except (ValueError, TypeError):
                pass

seuil_min = heure_en_minutes(SEUIL_RETARD)
debut_min  = heure_en_minutes(HEURE_DEBUT)

for (no, nom, dept, sheet_name, col_start) in emp_order:
    if no not in employees:
        continue
    emp = employees[no]
    sh  = wb.sheet_by_name(sheet_name)

    jours_ouvres  = 0
    jours_presents = 0
    jours_absents  = 0

    for row in range(11, 42):   # lignes jours 01–31
        date_label = str(sh.cell_value(row, col_start)).strip()
        if not date_label:
            continue

        # Sauter week-ends
        if est_week_end(date_label):
            continue

        jours_ouvres += 1

        am_in_raw  = str(sh.cell_value(row, col_start + 1)).strip()
        pm_in_raw  = str(sh.cell_value(row, col_start + 6)).strip()
        am_out_raw = str(sh.cell_value(row, col_start + 3)).strip()
        pm_out_raw = str(sh.cell_value(row, col_start + 8)).strip()

        absent = (am_in_raw.lower() == "absence" or pm_in_raw.lower() == "absence")

        if absent:
            jours_absents += 1
            continue

        # Présent si heure d'arrivée AM enregistrée (AM In = col+1)
        # On n'utilise PAS l'heure PM comme heure d'arrivée pour éviter faux retards
        if am_in_raw and heure_en_minutes(am_in_raw) is not None:
            jours_presents += 1
            t = heure_en_minutes(am_in_raw)
            retard_min = max(0, t - debut_min)
            emp["arrivees"].append({
                "jour": date_label,
                "heure": am_in_raw,
                "retard_min": retard_min,
                "pm_out": pm_out_raw,
            })
        elif pm_in_raw and heure_en_minutes(pm_in_raw) is not None:
            # Arrivée seulement l'après-midi = demi-journée présente
            jours_presents += 1
            emp["arrivees"].append({
                "jour": date_label,
                "heure": pm_in_raw + " (PM)",
                "retard_min": 0,   # arrivée PM: pas comptée comme retard matin
                "pm_out": pm_out_raw,
            })
        else:
            jours_absents += 1

    emp["jours_ouvres"]   = jours_ouvres
    emp["jours_presents"] = jours_presents
    emp["jours_absents"]  = jours_absents

# ── Calcul des statistiques enrichies ─────────────────────────────────────────
for emp in employees.values():
    jo = emp["jours_ouvres"] or 1
    emp["taux_presence_pct"]   = round(emp["jours_presents"] / jo * 100, 1)
    emp["taux_absenteisme_pct"] = round(emp["jours_absents"] / jo * 100, 1)

    retards = [a for a in emp["arrivees"] if a["retard_min"] > 0]
    emp["nb_retards"]         = len(retards)
    emp["total_retard_min"]   = sum(ar["retard_min"] for ar in retards)
    emp["moy_retard_min"]     = round(emp["total_retard_min"] / len(retards), 1) if retards else 0
    emp["retard_max_min"]     = max((ar["retard_min"] for ar in retards), default=0)
    emp["jour_retard_max"]    = next((ar["jour"] for ar in retards if ar["retard_min"] == emp["retard_max_min"]), "")

# ── Affichage console ──────────────────────────────────────────────────────────
SEP = "─" * 120

print(SEP)
print("RAPPORT DE PRÉSENCE - AOÛT 2025")
print(SEP)
print(f"{'N°':>3}  {'Nom':<16} {'Dept':<8} {'Ouvr':>5} {'Prés':>5} {'Abs':>5} {'%Prés':>7} {'%Abs':>6} {'Retards':>7} {'TotRet(min)':>11} {'MoyRet':>7} {'MaxRet':>7}")
print(SEP)

sorted_emps = sorted(employees.values(), key=lambda e: -e["taux_presence_pct"])
for e in sorted_emps:
    print(f"{e['no']:>3}  {e['nom']:<16} {e['departement']:<8} "
          f"{e['jours_ouvres']:>5} {e['jours_presents']:>5} {e['jours_absents']:>5} "
          f"{e['taux_presence_pct']:>6.1f}% {e['taux_absenteisme_pct']:>5.1f}% "
          f"{e['nb_retards']:>7} {e['total_retard_min']:>11} "
          f"{e['moy_retard_min']:>6.1f}' {e['retard_max_min']:>6}'")

print(SEP)

# ── Statistiques globales ──────────────────────────────────────────────────────
total_emp   = len(employees)
total_ab    = sum(e["jours_absents"]  for e in employees.values())
total_pres  = sum(e["jours_presents"] for e in employees.values())
total_ouvr  = sum(e["jours_ouvres"]   for e in employees.values())
moy_pres    = total_pres / total_ouvr * 100 if total_ouvr else 0

zero_abs    = [e["nom"] for e in employees.values() if e["jours_absents"] == 0 and e["jours_presents"] > 0]
all_abs     = [e["nom"] for e in employees.values() if e["jours_presents"] == 0]
retardataires = sorted([e for e in employees.values() if e["nb_retards"] > 0],
                       key=lambda e: -e["total_retard_min"])

print("\n=== INDICATEURS GLOBAUX ===")
print(f"  Effectif total          : {total_emp} employés")
print(f"  Jours ouvrés (août)     : {employees[1]['jours_ouvres']} jours")
print(f"  Taux de présence moyen  : {moy_pres:.1f}%")
print(f"  Taux d'absentéisme moy  : {100 - moy_pres:.1f}%")
print(f"  Journées d'absence tot. : {total_ab}")

print(f"\n=== EMPLOYÉS SANS AUCUNE ABSENCE ({len(zero_abs)}) ===")
for n in zero_abs:
    print(f"    + {n}")

print(f"\n=== EMPLOYÉS ABSENTS TOUT LE MOIS ({len(all_abs)}) ===")
for n in all_abs:
    print(f"    - {n}")

print(f"\n=== TOP RETARDATAIRES (cumul minutes) ===")
for e in retardataires[:10]:
    print(f"    {e['nom']:<16} : {e['nb_retards']} retard(s), "
          f"{e['total_retard_min']} min cumulées, "
          f"max {e['retard_max_min']} min le {e['jour_retard_max']}")

# ── Export CSV ─────────────────────────────────────────────────────────────────
CSV_FILE = "rapport_presence_aout2025.csv"
with open(CSV_FILE, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.writer(f, delimiter=";")
    writer.writerow([
        "No", "Nom", "Département",
        "Jours ouvrés", "Jours présents", "Jours absents",
        "Taux présence (%)", "Taux absentéisme (%)",
        "Nb retards", "Total retard (min)", "Moy retard (min)", "Max retard (min)",
        "Jour retard max"
    ])
    for e in sorted(employees.values(), key=lambda x: x["no"]):
        writer.writerow([
            e["no"], e["nom"], e["departement"],
            e["jours_ouvres"], e["jours_presents"], e["jours_absents"],
            e["taux_presence_pct"], e["taux_absenteisme_pct"],
            e["nb_retards"], e["total_retard_min"], e["moy_retard_min"], e["retard_max_min"],
            e["jour_retard_max"]
        ])

print(f"\n[OK] Données exportées dans : {CSV_FILE}")

# ── Export détail des arrivées ─────────────────────────────────────────────────
CSV_DETAIL = "detail_arrivees_aout2025.csv"
with open(CSV_DETAIL, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.writer(f, delimiter=";")
    writer.writerow(["No", "Nom", "Département", "Jour", "Heure arrivée", "Retard (min)"])
    for e in sorted(employees.values(), key=lambda x: x["no"]):
        for a in e["arrivees"]:
            writer.writerow([e["no"], e["nom"], e["departement"],
                             a["jour"], a["heure"], a["retard_min"]])

print(f"[OK] Détail arrivées exporté dans : {CSV_DETAIL}")
print(SEP)
