"""
Graphiques de présence - Août 2025
Utilise matplotlib pour afficher 4 graphiques RH
"""
import matplotlib
matplotlib.use("TkAgg")   # backend interactif Windows
import xlrd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.ticker as mticker
import numpy as np

# ── Constantes ─────────────────────────────────────────────────────────────────
FICHIER_XLS = "fondation.XLS"
WEEKEND = ("Sa", "Su")
DETAIL_SHEETS = ["1.2.3","4.5.6","7.8.9","10.11.12",
                 "13.14.15","16.17.18","19.20.21","22.23.24"]

def hm(s):
    s = str(s).strip()
    if not s or ":" not in s:
        return None
    try:
        h, m = s.split(":")
        return int(h) * 60 + int(m)
    except (ValueError, IndexError):
        return None

def is_weekend(label):
    return any(w in str(label) for w in WEEKEND)

# ── Lecture données ────────────────────────────────────────────────────────────
wb = xlrd.open_workbook(FICHIER_XLS)
sh_sum = wb.sheet_by_name("Summary")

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
        "no": no, "nom": str(row[1]).strip(), "dept": str(row[2]).strip(),
        "jours_ouvres": 0, "jours_presents": 0, "jours_absents": 0,
        "arrivees_matin": [],  # heures AM en minutes
        "presence_par_semaine": [0, 0, 0, 0, 0],  # 5 semaines
        "absences_par_semaine": [0, 0, 0, 0, 0],
    }

debut_min = 9 * 60 + 30

for sheet_name in DETAIL_SHEETS:
    sh = wb.sheet_by_name(sheet_name)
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
            if not dlabel or is_weekend(dlabel):
                continue
            emp["jours_ouvres"] += 1

            # Déterminer la semaine (jours 1-7 → S1, 8-14 → S2, etc.)
            try:
                day_num = int(dlabel.split(" ")[0])
                semaine = min((day_num - 1) // 7, 4)
            except (ValueError, IndexError):
                semaine = 0

            am_in  = str(sh.cell_value(r, cs + 1)).strip()
            pm_in  = str(sh.cell_value(r, cs + 6)).strip()

            absent = (am_in.lower() == "absence" or pm_in.lower() == "absence")
            if absent:
                emp["jours_absents"] += 1
                emp["absences_par_semaine"][semaine] += 1
                continue

            t_am = hm(am_in)
            if t_am is not None:
                emp["jours_presents"] += 1
                emp["presence_par_semaine"][semaine] += 1
                emp["arrivees_matin"].append(t_am)
            elif hm(pm_in) is not None:
                emp["jours_presents"] += 1
                emp["presence_par_semaine"][semaine] += 1
            else:
                emp["jours_absents"] += 1
                emp["absences_par_semaine"][semaine] += 1

# Calcul taux
for emp in employees.values():
    jo = emp["jours_ouvres"] or 1
    emp["taux_presence"]    = emp["jours_presents"] / jo * 100
    emp["taux_absenteisme"] = emp["jours_absents"]  / jo * 100

sorted_emps = sorted(employees.values(), key=lambda x: -x["taux_presence"])
noms   = [e["nom"] for e in sorted_emps]
tauxP  = [e["taux_presence"]    for e in sorted_emps]
tauxA  = [e["taux_absenteisme"] for e in sorted_emps]
jP     = [e["jours_presents"]   for e in sorted_emps]
jA     = [e["jours_absents"]    for e in sorted_emps]

# ── Palette & style ────────────────────────────────────────────────────────────
COULEUR_BLEU    = "#2E75B6"
COULEUR_ROUGE   = "#C00000"
COULEUR_ORANGE  = "#FF8C00"
COULEUR_VERT    = "#375623"
COULEUR_JAUNE   = "#FFC000"
COULEUR_GRIS    = "#D9E1F2"

def couleur_barre(taux):
    if taux >= 70:
        return "#375623"
    elif taux >= 40:
        return "#FF8C00"
    else:
        return "#C00000"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "figure.facecolor": "#F5F7FA",
})

fig = plt.figure(figsize=(20, 16))
fig.suptitle("Rapport de Présence — Août 2025  |  Fondation FJFG",
             fontsize=16, fontweight="bold", color="#1F3864", y=0.98)

gs = fig.add_gridspec(2, 2, hspace=0.45, wspace=0.35,
                      left=0.06, right=0.97, top=0.93, bottom=0.05)

# ══════════════════════════════════════════════════════════════════════════════
# GRAPHIQUE 1 : Taux de présence par employé (barres horizontales)
# ══════════════════════════════════════════════════════════════════════════════
ax1 = fig.add_subplot(gs[0, 0])

y_pos  = np.arange(len(noms))
colors = [couleur_barre(t) for t in tauxP]
bars   = ax1.barh(y_pos, tauxP, color=colors, edgecolor="white", height=0.65)

# Étiquettes valeurs
for bar, val in zip(bars, tauxP):
    ax1.text(bar.get_width() + 1, bar.get_y() + bar.get_height() / 2,
             f"{val:.0f}%", va="center", ha="left", fontsize=8, fontweight="bold")

ax1.set_yticks(y_pos)
ax1.set_yticklabels(noms, fontsize=8)
ax1.set_xlim(0, 110)
ax1.set_xlabel("Taux de présence (%)")
ax1.set_title("Taux de présence par employé")
ax1.axvline(x=70, color="#375623", linestyle="--", linewidth=1.2, alpha=0.7)
ax1.axvline(x=40, color="#FF8C00", linestyle="--", linewidth=1.2, alpha=0.7)
ax1.text(70.5, -0.8, "70%", color="#375623", fontsize=7)
ax1.text(40.5, -0.8, "40%", color="#FF8C00", fontsize=7)
ax1.set_facecolor("#FAFBFC")
ax1.spines[["top", "right"]].set_visible(False)

leg_patches = [
    mpatches.Patch(color="#375623", label="≥ 70% : Assiduité satisfaisante"),
    mpatches.Patch(color="#FF8C00", label="40-69% : À surveiller"),
    mpatches.Patch(color="#C00000", label="< 40% : Critique"),
]
ax1.legend(handles=leg_patches, loc="lower right", fontsize=7.5, framealpha=0.85)

# ══════════════════════════════════════════════════════════════════════════════
# GRAPHIQUE 2 : Répartition par catégorie d'assiduité (camembert)
# ══════════════════════════════════════════════════════════════════════════════
ax2 = fig.add_subplot(gs[0, 1])

cat_labels = ["Assidus\n≥70%", "À surveiller\n40-69%",
              "Critiques\n<40%\n(présents)", "Absents\ntout le mois"]
cat_vals   = [
    sum(1 for e in employees.values() if e["taux_presence"] >= 70),
    sum(1 for e in employees.values() if 40 <= e["taux_presence"] < 70),
    sum(1 for e in employees.values() if 0 < e["taux_presence"] < 40),
    sum(1 for e in employees.values() if e["jours_presents"] == 0),
]
cat_colors = [COULEUR_VERT, COULEUR_ORANGE, COULEUR_ROUGE, "#6B0000"]
explode    = [0.05, 0.05, 0.05, 0.10]

wedges, texts, autotexts = ax2.pie(
    cat_vals, labels=cat_labels, colors=cat_colors,
    autopct=lambda p: f"{p:.0f}%\n({int(round(p/100*sum(cat_vals)))})",
    startangle=90, explode=explode,
    textprops={"fontsize": 8.5},
    wedgeprops={"edgecolor": "white", "linewidth": 1.5}
)
for at in autotexts:
    at.set_fontsize(8)
    at.set_fontweight("bold")
    at.set_color("white")

ax2.set_title("Répartition des 24 employés\npar niveau d'assiduité")

# ══════════════════════════════════════════════════════════════════════════════
# GRAPHIQUE 3 : Présences vs Absences empilées (barres)
# ══════════════════════════════════════════════════════════════════════════════
ax3 = fig.add_subplot(gs[1, 0])

x_pos = np.arange(len(noms))
b1 = ax3.bar(x_pos, jP, color=COULEUR_BLEU,  label="Jours présents",  width=0.6)
b2 = ax3.bar(x_pos, jA, bottom=jP,           color=COULEUR_ROUGE,
             label="Jours absents", width=0.6, alpha=0.85)

ax3.set_xticks(x_pos)
ax3.set_xticklabels(noms, rotation=55, ha="right", fontsize=7.5)
ax3.set_ylabel("Nombre de jours")
ax3.set_title("Présences et absences par employé (sur 21 jours ouvrés)")
ax3.axhline(y=employees[1]["jours_ouvres"], color="black",
            linestyle=":", linewidth=1, alpha=0.5)
ax3.text(len(noms) - 0.5, employees[1]["jours_ouvres"] + 0.2,
         f"21j ouvrés", fontsize=7.5, ha="right", color="gray")
ax3.legend(fontsize=8.5, loc="upper right")
ax3.set_facecolor("#FAFBFC")
ax3.spines[["top", "right"]].set_visible(False)

# ══════════════════════════════════════════════════════════════════════════════
# GRAPHIQUE 4 : Évolution des présences par semaine (ligne multi-employés)
# ══════════════════════════════════════════════════════════════════════════════
ax4 = fig.add_subplot(gs[1, 1])

semaines = ["S1\n(1-7 août)", "S2\n(8-14)", "S3\n(15-21)", "S4\n(22-28)", "S5\n(29-31)"]
x_s = np.arange(len(semaines))

# Présences totales de l'équipe par semaine
tot_pres_semaine = [
    sum(e["presence_par_semaine"][s] for e in employees.values())
    for s in range(5)
]
tot_abs_semaine = [
    sum(e["absences_par_semaine"][s] for e in employees.values())
    for s in range(5)
]
total_possible = [
    sum(e["presence_par_semaine"][s] + e["absences_par_semaine"][s]
        for e in employees.values())
    for s in range(5)
]
taux_semaine = [
    p / t * 100 if t > 0 else 0
    for p, t in zip(tot_pres_semaine, total_possible)
]

ax4b = ax4.twinx()
ax4.bar(x_s - 0.2, tot_pres_semaine, width=0.35, color=COULEUR_BLEU,
        label="Présences (nb total)", alpha=0.8)
ax4.bar(x_s + 0.2, tot_abs_semaine, width=0.35, color=COULEUR_ROUGE,
        label="Absences (nb total)", alpha=0.8)
ax4b.plot(x_s, taux_semaine, color="#1F3864", marker="o", linewidth=2,
          markersize=6, label="Taux présence %", zorder=5)
ax4b.fill_between(x_s, taux_semaine, alpha=0.1, color="#1F3864")

for xi, tp in zip(x_s, taux_semaine):
    ax4b.text(xi, tp + 1.5, f"{tp:.0f}%", ha="center", fontsize=8.5,
              fontweight="bold", color="#1F3864")

ax4.set_xticks(x_s)
ax4.set_xticklabels(semaines, fontsize=8.5)
ax4.set_ylabel("Nombre de pointages (équipe)")
ax4b.set_ylabel("Taux de présence (%)")
ax4b.set_ylim(0, 60)
ax4.set_title("Évolution hebdomadaire des présences")
ax4.set_facecolor("#FAFBFC")
ax4.spines[["top", "right"]].set_visible(False)

lines1, labels1 = ax4.get_legend_handles_labels()
lines2, labels2 = ax4b.get_legend_handles_labels()
ax4.legend(lines1 + lines2, labels1 + labels2, fontsize=8, loc="upper right")

# ── Sauvegarde + affichage ─────────────────────────────────────────────────────
plt.savefig("rapport_presence_aout2025.png", dpi=150, bbox_inches="tight",
            facecolor=fig.get_facecolor())
print("[OK] Image sauvegardée : rapport_presence_aout2025.png")
plt.show()
