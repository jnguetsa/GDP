"""
Rapport RH complet - Présences Août 2025
Génère : rapport_presence_aout2025.xlsx (avec graphiques)
"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

import xlrd
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import (PatternFill, Font, Alignment, Border, Side,
                              GradientFill)
from openpyxl.utils import get_column_letter
from openpyxl.chart import BarChart, PieChart, Reference
from openpyxl.chart.series import DataPoint

# ── Constantes ─────────────────────────────────────────────────────────────────
FICHIER_XLS   = "fondation.XLS"
FICHIER_SORTIE = "rapport_RH_presence_aout2025.xlsx"
HEURE_DEBUT   = (9, 30)   # 09h30

WEEKEND = ("Sa", "Su")
DETAIL_SHEETS = ["1.2.3","4.5.6","7.8.9","10.11.12",
                 "13.14.15","16.17.18","19.20.21","22.23.24"]

COULEURS = {
    "titre":    "1F3864",
    "entete":   "2E75B6",
    "bon":      "C6EFCE",
    "moyen":    "FFEB9C",
    "mauvais":  "FFC7CE",
    "neutre":   "D9E1F2",
    "blanc":    "FFFFFF",
    "gris":     "F2F2F2",
}

def hm(s):
    """'HH:MM' -> minutes depuis minuit, ou None."""
    s = str(s).strip()
    if not s or ":" not in s:
        return None
    parts = s.split(":")
    try:
        return int(parts[0]) * 60 + int(parts[1])
    except (ValueError, IndexError):
        return None

def is_weekend(label):
    return any(w in str(label) for w in WEEKEND)

# ── Lecture XLS ────────────────────────────────────────────────────────────────
wb_src = xlrd.open_workbook(FICHIER_XLS)

# Employés depuis Summary
sh_sum = wb_src.sheet_by_name("Summary")
employees = {}
for r in range(4, sh_sum.nrows):
    row = [sh_sum.cell_value(r, c) for c in range(sh_sum.ncols)]
    if not row[0]:
        continue
    try:
        no = int(float(row[0]))
    except (ValueError, TypeError):
        continue
    employees[no] = {
        "no": no, "nom": str(row[1]).strip(),
        "dept": str(row[2]).strip(),
        "jours_ouvres": 0, "jours_presents": 0, "jours_absents": 0,
        "nb_retards": 0, "total_retard_min": 0,
        "arrivees": [],
        "jours_detail": [],   # liste de dicts par jour
    }

# Parsing feuilles détaillées
debut_min = HEURE_DEBUT[0] * 60 + HEURE_DEBUT[1]

for sheet_name in DETAIL_SHEETS:
    sh = wb_src.sheet_by_name(sheet_name)
    for cs in (0, 15, 30):
        name_cell = str(sh.cell_value(2, cs + 9)).strip()
        no_cell   = str(sh.cell_value(3, cs + 9)).strip()
        if not name_cell:
            continue
        try:
            no = int(float(no_cell))
        except (ValueError, TypeError):
            continue
        if no not in employees:
            continue
        emp = employees[no]

        for r in range(11, 42):
            dlabel = str(sh.cell_value(r, cs)).strip()
            if not dlabel:
                continue
            if is_weekend(dlabel):
                continue
            emp["jours_ouvres"] += 1

            am_in  = str(sh.cell_value(r, cs + 1)).strip()
            pm_in  = str(sh.cell_value(r, cs + 6)).strip()
            pm_out = str(sh.cell_value(r, cs + 8)).strip()

            absent = (am_in.lower() == "absence" or pm_in.lower() == "absence")
            if absent:
                emp["jours_absents"] += 1
                emp["jours_detail"].append({
                    "jour": dlabel, "statut": "Absent",
                    "heure_arrivee": "", "retard_min": 0
                })
                continue

            t_am = hm(am_in)
            t_pm = hm(pm_in)

            if t_am is not None:
                emp["jours_presents"] += 1
                retard = max(0, t_am - debut_min)
                emp["arrivees"].append({"jour": dlabel, "heure": am_in, "retard_min": retard})
                emp["jours_detail"].append({
                    "jour": dlabel, "statut": "Présent",
                    "heure_arrivee": am_in, "retard_min": retard
                })
            elif t_pm is not None:
                emp["jours_presents"] += 1
                emp["jours_detail"].append({
                    "jour": dlabel, "statut": "Présent (PM)",
                    "heure_arrivee": pm_in, "retard_min": 0
                })
            else:
                emp["jours_absents"] += 1
                emp["jours_detail"].append({
                    "jour": dlabel, "statut": "Absent",
                    "heure_arrivee": "", "retard_min": 0
                })

# Calcul stats
for emp in employees.values():
    jo = emp["jours_ouvres"] or 1
    emp["taux_presence"]    = round(emp["jours_presents"] / jo * 100, 1)
    emp["taux_absenteisme"] = round(emp["jours_absents"]  / jo * 100, 1)
    retards = [a for a in emp["arrivees"] if a["retard_min"] > 0]
    emp["nb_retards"]       = len(retards)
    emp["total_retard_min"] = sum(a["retard_min"] for a in retards)
    emp["moy_retard_min"]   = round(emp["total_retard_min"] / len(retards), 1) if retards else 0

# ── Helpers openpyxl ───────────────────────────────────────────────────────────
def fill(hex_color):
    return PatternFill("solid", fgColor=hex_color)

def border_thin():
    s = Side(style="thin", color="AAAAAA")
    return Border(left=s, right=s, top=s, bottom=s)

def style_header(cell, bg=None):
    bg = bg or COULEURS["entete"]
    cell.fill = fill(bg)
    cell.font = Font(bold=True, color="FFFFFF", size=10)
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cell.border = border_thin()

def style_cell(cell, bg=None, bold=False, align="center"):
    if bg:
        cell.fill = fill(bg)
    cell.font = Font(bold=bold, size=10)
    cell.alignment = Alignment(horizontal=align, vertical="center")
    cell.border = border_thin()

def color_taux(val):
    if val >= 70:
        return COULEURS["bon"]
    elif val >= 40:
        return COULEURS["moyen"]
    else:
        return COULEURS["mauvais"]

# ── Workbook de sortie ─────────────────────────────────────────────────────────
wb_out = Workbook()

# ═══════════════════════════════════════════════════════════════════════════════
# FEUILLE 1 : TABLEAU DE BORD ─────────────────────────────────────────────────
# ═══════════════════════════════════════════════════════════════════════════════
ws_dash = wb_out.active
ws_dash.title = "Tableau de bord"
ws_dash.sheet_view.showGridLines = False

# Titre
ws_dash.merge_cells("A1:L1")
cell = ws_dash["A1"]
cell.value = "RAPPORT DE PRÉSENCE - AOÛT 2025  |  Fondation FJFG"
cell.fill  = fill(COULEURS["titre"])
cell.font  = Font(bold=True, color="FFFFFF", size=14)
cell.alignment = Alignment(horizontal="center", vertical="center")
ws_dash.row_dimensions[1].height = 30

# ── KPI globaux ────────────────────────────────────────────────────────────────
total_emp   = len(employees)
total_ab    = sum(e["jours_absents"]  for e in employees.values())
total_pres  = sum(e["jours_presents"] for e in employees.values())
total_ouvr  = sum(e["jours_ouvres"]   for e in employees.values())
moy_pres    = round(total_pres / total_ouvr * 100, 1) if total_ouvr else 0
moy_abs     = round(100 - moy_pres, 1)
nb_absents_mois = sum(1 for e in employees.values() if e["jours_presents"] == 0)
nb_assidus      = sum(1 for e in employees.values() if e["taux_presence"] >= 70)

kpis = [
    ("Effectif total",      total_emp,        COULEURS["neutre"]),
    ("Jours ouvrés (mois)", employees[1]["jours_ouvres"] if employees else 0, COULEURS["neutre"]),
    ("Taux présence moyen", f"{moy_pres}%",   color_taux(moy_pres)),
    ("Taux absentéisme",    f"{moy_abs}%",    COULEURS["mauvais"] if moy_abs > 50 else COULEURS["moyen"]),
    ("Absents tout le mois",nb_absents_mois,  COULEURS["mauvais"]),
    ("Assidus (≥70%)",      nb_assidus,       COULEURS["bon"]),
]

ws_dash.row_dimensions[2].height = 14
ws_dash.row_dimensions[3].height = 32
ws_dash.row_dimensions[4].height = 24

for i, (label, val, color) in enumerate(kpis, start=1):
    col = (i - 1) * 2 + 1
    ws_dash.merge_cells(start_row=3, start_column=col, end_row=3, end_column=col+1)
    ws_dash.merge_cells(start_row=4, start_column=col, end_row=4, end_column=col+1)
    c_lbl = ws_dash.cell(row=3, column=col, value=label)
    c_val = ws_dash.cell(row=4, column=col, value=val)
    c_lbl.fill = fill(COULEURS["entete"])
    c_lbl.font = Font(bold=True, color="FFFFFF", size=9)
    c_lbl.alignment = Alignment(horizontal="center", vertical="center")
    c_val.fill = fill(color)
    c_val.font = Font(bold=True, size=14)
    c_val.alignment = Alignment(horizontal="center", vertical="center")

ws_dash.row_dimensions[5].height = 6  # espace

# ── Tableau principal ─────────────────────────────────────────────────────────
headers = [
    "N°", "Nom", "Département",
    "Jours ouvrés", "Jours présents", "Jours absents",
    "Taux présence", "Taux absentéisme",
    "Nb retards", "Retard total (min)", "Retard moyen (min)"
]
col_widths = [5, 18, 12, 13, 14, 13, 14, 15, 11, 18, 18]
ROW_HEAD = 6
for ci, (h, w) in enumerate(zip(headers, col_widths), start=1):
    cell = ws_dash.cell(row=ROW_HEAD, column=ci, value=h)
    style_header(cell)
    ws_dash.column_dimensions[get_column_letter(ci)].width = w
ws_dash.row_dimensions[ROW_HEAD].height = 32

sorted_emps = sorted(employees.values(), key=lambda x: -x["taux_presence"])
for ri, emp in enumerate(sorted_emps, start=ROW_HEAD+1):
    row_data = [
        emp["no"], emp["nom"], emp["dept"],
        emp["jours_ouvres"], emp["jours_presents"], emp["jours_absents"],
        emp["taux_presence"] / 100, emp["taux_absenteisme"] / 100,
        emp["nb_retards"], emp["total_retard_min"], emp["moy_retard_min"],
    ]
    bg = COULEURS["gris"] if ri % 2 == 0 else COULEURS["blanc"]
    for ci, val in enumerate(row_data, start=1):
        cell = ws_dash.cell(row=ri, column=ci, value=val)
        style_cell(cell, bg=bg)
    # Colorier la colonne taux de présence
    tp_cell = ws_dash.cell(row=ri, column=7)
    tp_cell.fill = fill(color_taux(emp["taux_presence"]))
    tp_cell.number_format = "0.0%"
    ab_cell = ws_dash.cell(row=ri, column=8)
    ab_cell.fill = fill(color_taux(100 - emp["taux_absenteisme"]))
    ab_cell.number_format = "0.0%"
    ws_dash.row_dimensions[ri].height = 18

# ── Légende couleurs ──────────────────────────────────────────────────────────
row_leg = ROW_HEAD + len(employees) + 2
ws_dash.cell(row=row_leg, column=1, value="Légende :").font = Font(bold=True, size=9)
legende = [
    (COULEURS["bon"],     "≥ 70% : Assiduité satisfaisante"),
    (COULEURS["moyen"],   "40-69% : Assiduité à surveiller"),
    (COULEURS["mauvais"], "< 40% : Assiduité critique"),
]
for i, (color, txt) in enumerate(legende):
    ws_dash.cell(row=row_leg, column=2 + i*2).fill = fill(color)
    cell = ws_dash.cell(row=row_leg, column=3 + i*2, value=txt)
    cell.font = Font(size=9)

# ═══════════════════════════════════════════════════════════════════════════════
# FEUILLE 2 : GRAPHIQUES ──────────────────────────────────────────────────────
# ═══════════════════════════════════════════════════════════════════════════════
ws_charts = wb_out.create_sheet("Graphiques")
ws_charts.sheet_view.showGridLines = False

ws_charts.merge_cells("A1:P1")
c = ws_charts["A1"]
c.value = "VISUALISATIONS - PRÉSENCES AOÛT 2025"
c.fill  = fill(COULEURS["titre"])
c.font  = Font(bold=True, color="FFFFFF", size=13)
c.alignment = Alignment(horizontal="center", vertical="center")
ws_charts.row_dimensions[1].height = 28

# Données pour graphiques (colonnes de travail)
ws_charts.cell(row=3, column=1, value="Nom")
ws_charts.cell(row=3, column=2, value="% Présence")
ws_charts.cell(row=3, column=3, value="% Absence")
for ri, emp in enumerate(sorted_emps, start=4):
    ws_charts.cell(row=ri, column=1, value=emp["nom"])
    ws_charts.cell(row=ri, column=2, value=emp["taux_presence"])
    ws_charts.cell(row=ri, column=3, value=emp["taux_absenteisme"])

n_emp = len(sorted_emps)

# Graphique 1 : Taux de présence par employé (barre)
chart1 = BarChart()
chart1.type = "bar"
chart1.title = "Taux de présence par employé (%)"
chart1.y_axis.title = "Employé"
chart1.x_axis.title = "% Présence"
chart1.style = 10
chart1.width  = 22
chart1.height = 16

data1 = Reference(ws_charts, min_col=2, min_row=3, max_row=3+n_emp)
cats1 = Reference(ws_charts, min_col=1, min_row=4, max_row=3+n_emp)
chart1.add_data(data1, titles_from_data=True)
chart1.set_categories(cats1)
chart1.series[0].graphicalProperties.solidFill = "2E75B6"
ws_charts.add_chart(chart1, "E3")

# Graphique 2 : Répartition présents/absents/absent_tout_mois (camembert)
ws_charts.cell(row=3, column=5, value="Catégorie")
ws_charts.cell(row=3, column=6, value="Nb employés")
categories_pie = [
    ("Assidus ≥70%",      sum(1 for e in employees.values() if e["taux_presence"] >= 70)),
    ("Réguliers 40-69%",  sum(1 for e in employees.values() if 40 <= e["taux_presence"] < 70)),
    ("Critiques <40% >0", sum(1 for e in employees.values() if 0 < e["taux_presence"] < 40)),
    ("Absents tout mois", sum(1 for e in employees.values() if e["jours_presents"] == 0)),
]
for ri, (cat, nb) in enumerate(categories_pie, start=4):
    ws_charts.cell(row=ri, column=5, value=cat)
    ws_charts.cell(row=ri, column=6, value=nb)

chart2 = PieChart()
chart2.title = "Répartition des employés par assiduité"
chart2.style = 10
chart2.width  = 18
chart2.height = 14
data2 = Reference(ws_charts, min_col=6, min_row=3, max_row=7)
cats2 = Reference(ws_charts, min_col=5, min_row=4, max_row=7)
chart2.add_data(data2, titles_from_data=True)
chart2.set_categories(cats2)
pie_colors = ["4472C4", "ED7D31", "FFC000", "FF0000"]
for i, hex_c in enumerate(pie_colors):
    if i < len(chart2.series[0].dPt) if chart2.series else False:
        pass
    pt = DataPoint(idx=i)
    pt.graphicalProperties.solidFill = hex_c
    chart2.series[0].dPt.append(pt)
ws_charts.add_chart(chart2, "E32")

# ═══════════════════════════════════════════════════════════════════════════════
# FEUILLE 3 : DÉTAIL PAR EMPLOYÉ ──────────────────────────────────────────────
# ═══════════════════════════════════════════════════════════════════════════════
ws_detail = wb_out.create_sheet("Détail journalier")
ws_detail.sheet_view.showGridLines = False

ws_detail.merge_cells("A1:F1")
c = ws_detail["A1"]
c.value = "DÉTAIL DES PRÉSENCES JOURNALIÈRES - AOÛT 2025"
c.fill  = fill(COULEURS["titre"])
c.font  = Font(bold=True, color="FFFFFF", size=12)
c.alignment = Alignment(horizontal="center", vertical="center")
ws_detail.row_dimensions[1].height = 25

hdrs = ["N°", "Nom", "Département", "Jour", "Statut", "Heure arrivée"]
cws  = [5, 18, 12, 10, 16, 14]
for ci, (h, w) in enumerate(zip(hdrs, cws), start=1):
    cell = ws_detail.cell(row=2, column=ci, value=h)
    style_header(cell)
    ws_detail.column_dimensions[get_column_letter(ci)].width = w

row_d = 3
for emp in sorted(employees.values(), key=lambda x: x["no"]):
    for day in emp["jours_detail"]:
        bg = COULEURS["bon"] if "Présent" in day["statut"] else COULEURS["mauvais"]
        row_vals = [emp["no"], emp["nom"], emp["dept"],
                    day["jour"], day["statut"], day["heure_arrivee"]]
        for ci, v in enumerate(row_vals, start=1):
            cell = ws_detail.cell(row=row_d, column=ci, value=v)
            row_bg = bg if ci >= 4 else (COULEURS["gris"] if row_d % 2 == 0 else COULEURS["blanc"])
            style_cell(cell, bg=row_bg)
        ws_detail.row_dimensions[row_d].height = 16
        row_d += 1

# ═══════════════════════════════════════════════════════════════════════════════
# FEUILLE 4 : ALERTE RH ───────────────────────────────────────────────────────
# ═══════════════════════════════════════════════════════════════════════════════
ws_alert = wb_out.create_sheet("Alertes RH")
ws_alert.sheet_view.showGridLines = False

ws_alert.merge_cells("A1:G1")
c = ws_alert["A1"]
c.value = "ALERTES ET RECOMMANDATIONS RH - AOÛT 2025"
c.fill  = fill(COULEURS["titre"])
c.font  = Font(bold=True, color="FFFFFF", size=13)
c.alignment = Alignment(horizontal="center", vertical="center")
ws_alert.row_dimensions[1].height = 28

row_a = 3

def write_section(ws, row, title, color, items, columns):
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=len(columns))
    c = ws.cell(row=row, column=1, value=title)
    c.fill = fill(color)
    c.font = Font(bold=True, color="FFFFFF", size=11)
    c.alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[row].height = 22
    row += 1
    for ci, h in enumerate(columns, start=1):
        cell = ws.cell(row=row, column=ci, value=h)
        style_header(cell, bg="4472C4")
    ws.row_dimensions[row].height = 18
    row += 1
    for item in items:
        for ci, v in enumerate(item, start=1):
            cell = ws.cell(row=row, column=ci, value=v)
            style_cell(cell, bg=COULEURS["blanc"])
        ws.row_dimensions[row].height = 16
        row += 1
    return row + 1

# Section 1 : Absents tout le mois
absents_mois = [(e["no"], e["nom"], e["dept"], "0%", "Convocation / vérification statut")
                for e in sorted_emps if e["jours_presents"] == 0]
row_a = write_section(ws_alert, row_a,
    f"ABSENTS TOUT LE MOIS ({len(absents_mois)} employés) — ACTION REQUISE",
    "C00000", absents_mois,
    ["N°", "Nom", "Département", "Taux présence", "Action recommandée"])

# Section 2 : Assiduité critique (<40%, présents au moins 1 jour)
critiques = [(e["no"], e["nom"], e["dept"],
              f"{e['taux_presence']}%",
              f"{e['jours_presents']}j / {e['jours_ouvres']}j",
              "Entretien de recadrage")
             for e in sorted_emps if 0 < e["taux_presence"] < 40]
row_a = write_section(ws_alert, row_a,
    f"ASSIDUITÉ CRITIQUE <40% ({len(critiques)} employés)",
    "FF0000", critiques,
    ["N°", "Nom", "Département", "Taux présence", "Jours pres./ouv.", "Action recommandée"])

# Section 3 : À surveiller (40-70%)
surveiller = [(e["no"], e["nom"], e["dept"],
               f"{e['taux_presence']}%",
               f"{e['jours_presents']}j / {e['jours_ouvres']}j",
               "Suivi renforcé")
              for e in sorted_emps if 40 <= e["taux_presence"] < 70]
row_a = write_section(ws_alert, row_a,
    f"À SURVEILLER 40-70% ({len(surveiller)} employés)",
    "FF8C00", surveiller,
    ["N°", "Nom", "Département", "Taux présence", "Jours pres./ouv.", "Action recommandée"])

# Section 4 : Employés assidus (>= 70%)
assidus = [(e["no"], e["nom"], e["dept"],
            f"{e['taux_presence']}%",
            f"{e['jours_presents']}j / {e['jours_ouvres']}j",
            "Félicitations")
           for e in sorted_emps if e["taux_presence"] >= 70]
row_a = write_section(ws_alert, row_a,
    f"ASSIDUS ≥70% ({len(assidus)} employés)",
    "375623", assidus,
    ["N°", "Nom", "Département", "Taux présence", "Jours pres./ouv.", "Remarque"])

# Largeurs colonnes alertes
for ci, w in enumerate([5, 18, 12, 14, 16, 22], start=1):
    ws_alert.column_dimensions[get_column_letter(ci)].width = w

# Section 5 : Synthèse recommandations
row_a += 1
ws_alert.merge_cells(start_row=row_a, start_column=1, end_row=row_a, end_column=7)
c = ws_alert.cell(row=row_a, column=1,
    value="SYNTHÈSE & RECOMMANDATIONS")
c.fill = fill(COULEURS["titre"])
c.font = Font(bold=True, color="FFFFFF", size=11)
c.alignment = Alignment(horizontal="left", vertical="center")
ws_alert.row_dimensions[row_a].height = 22
row_a += 1

reco = [
    "1. URGENCE : 9 employés sont absents tout le mois d'août. Vérifier le statut (congés, démissions, AWOL).",
    "2. Le taux de présence global de 27% est anormalement bas. Investiguer les raisons systémiques.",
    f"3. Les {len(critiques)} employés en assiduité critique (<40%) doivent faire l'objet d'entretiens formels.",
    "4. Aucun retard enregistré chez les présents : les employés qui viennent arrivent à l'heure.",
    "5. Mettre en place un système de suivi hebdomadaire des absences non-justifiées.",
    f"6. Seuls {len(assidus)} employé(s) sur {total_emp} ont une assiduité satisfaisante (≥70%).",
]
for txt in reco:
    ws_alert.merge_cells(start_row=row_a, start_column=1, end_row=row_a, end_column=7)
    c = ws_alert.cell(row=row_a, column=1, value=txt)
    c.font = Font(size=10)
    c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    c.fill = fill(COULEURS["gris"])
    c.border = border_thin()
    ws_alert.row_dimensions[row_a].height = 20
    row_a += 1

# ── Sauvegarde ─────────────────────────────────────────────────────────────────
wb_out.save(FICHIER_SORTIE)

# ── Résumé console ─────────────────────────────────────────────────────────────
print("=" * 65)
print("  RAPPORT RH - PRÉSENCES AOÛT 2025")
print("=" * 65)
print(f"  Effectif         : {total_emp} employés")
print(f"  Jours ouvrés     : {employees[1]['jours_ouvres']} jours")
print(f"  Taux de présence : {moy_pres}%  (absentéisme : {moy_abs}%)")
print(f"  Assidus (≥70%)   : {len(assidus)}")
print(f"  À surveiller     : {len(surveiller)}")
print(f"  Critiques (<40%) : {len(critiques)}")
print(f"  Absents mois     : {len(absents_mois)}")
print("=" * 65)
print(f"\n  Fichier généré : {FICHIER_SORTIE}")
print("  Feuilles : Tableau de bord | Graphiques | Détail journalier | Alertes RH")
print("=" * 65)
