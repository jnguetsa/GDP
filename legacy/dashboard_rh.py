"""
Dashboard RH - Présences Août 2025
Lancer : streamlit run dashboard_rh.py
"""
import xlrd
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ── Config page ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Dashboard RH — Présences",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS personnalisé ─────────────────────────────────────────────────────────
st.markdown("""
<style>
[data-testid="stMetricValue"] { font-size: 2rem; font-weight: 700; }
[data-testid="stMetricLabel"] { font-size: 0.85rem; color: #666; }
.block-container { padding-top: 1.5rem; }
.stAlert { border-radius: 8px; }
</style>
""", unsafe_allow_html=True)

# ── Chargement & parsing données ────────────────────────────────────────────
FICHIER = "fondation.XLS"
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

@st.cache_data
def load_data():
    wb = xlrd.open_workbook(FICHIER)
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
            "no": no,
            "nom": str(row[1]).strip(),
            "dept": str(row[2]).strip(),
            "jours_ouvres": 0, "jours_presents": 0, "jours_absents": 0,
            "arrivees_matin": [],
            "presence_par_semaine": [0]*5,
            "absences_par_semaine": [0]*5,
            "jours_detail": [],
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

                try:
                    day_num = int(dlabel.split(" ")[0])
                    semaine = min((day_num - 1) // 7, 4)
                except (ValueError, IndexError):
                    semaine = 0

                am_in  = str(sh.cell_value(r, cs + 1)).strip()
                pm_in  = str(sh.cell_value(r, cs + 6)).strip()
                pm_out = str(sh.cell_value(r, cs + 8)).strip()

                absent = (am_in.lower() == "absence" or pm_in.lower() == "absence")
                if absent:
                    emp["jours_absents"] += 1
                    emp["absences_par_semaine"][semaine] += 1
                    emp["jours_detail"].append({
                        "jour": dlabel, "statut": "Absent",
                        "heure_arrivee": None, "retard_min": 0,
                        "semaine": f"S{semaine+1}"
                    })
                    continue

                t_am = hm(am_in)
                t_pm = hm(pm_in)

                if t_am is not None:
                    emp["jours_presents"] += 1
                    emp["presence_par_semaine"][semaine] += 1
                    retard = max(0, t_am - debut_min)
                    emp["arrivees_matin"].append(t_am)
                    emp["jours_detail"].append({
                        "jour": dlabel, "statut": "Présent",
                        "heure_arrivee": am_in, "retard_min": retard,
                        "semaine": f"S{semaine+1}"
                    })
                elif t_pm is not None:
                    emp["jours_presents"] += 1
                    emp["presence_par_semaine"][semaine] += 1
                    emp["jours_detail"].append({
                        "jour": dlabel, "statut": "Présent (PM)",
                        "heure_arrivee": pm_in, "retard_min": 0,
                        "semaine": f"S{semaine+1}"
                    })
                else:
                    emp["jours_absents"] += 1
                    emp["absences_par_semaine"][semaine] += 1
                    emp["jours_detail"].append({
                        "jour": dlabel, "statut": "Absent",
                        "heure_arrivee": None, "retard_min": 0,
                        "semaine": f"S{semaine+1}"
                    })

    # Calcul taux
    for emp in employees.values():
        jo = emp["jours_ouvres"] or 1
        emp["taux_presence"]    = round(emp["jours_presents"] / jo * 100, 1)
        emp["taux_absenteisme"] = round(emp["jours_absents"]  / jo * 100, 1)
        retards = [a for a in emp["arrivees_matin"] if a > debut_min]
        emp["nb_retards"]       = len(retards)
        emp["total_retard_min"] = sum(a - debut_min for a in retards)

    return employees

employees = load_data()

# ── DataFrames ───────────────────────────────────────────────────────────────
df_emp = pd.DataFrame([{
    "N°": e["no"], "Nom": e["nom"],
    "Jours ouvrés": e["jours_ouvres"],
    "Jours présents": e["jours_presents"],
    "Jours absents": e["jours_absents"],
    "Taux présence (%)": e["taux_presence"],
    "Taux absentéisme (%)": e["taux_absenteisme"],
    "Nb retards": e["nb_retards"],
    "Retard total (min)": e["total_retard_min"],
} for e in employees.values()])

rows_detail = []
for e in employees.values():
    for d in e["jours_detail"]:
        rows_detail.append({
            "N°": e["no"], "Nom": e["nom"],
            "Jour": d["jour"], "Statut": d["statut"],
            "Heure arrivée": d["heure_arrivee"],
            "Retard (min)": d["retard_min"],
            "Semaine": d["semaine"],
        })
df_detail = pd.DataFrame(rows_detail)

rows_semaine = []
for e in employees.values():
    for i in range(5):
        rows_semaine.append({
            "Nom": e["nom"],
            "Semaine": f"S{i+1}",
            "Présences": e["presence_par_semaine"][i],
            "Absences": e["absences_par_semaine"][i],
        })
df_semaine = pd.DataFrame(rows_semaine)

# ── Sidebar filtres ──────────────────────────────────────────────────────────
st.sidebar.image("https://img.icons8.com/color/96/combo-chart.png", width=60)
st.sidebar.title("Filtres")

all_noms = sorted(df_emp["Nom"].tolist())
sel_noms = st.sidebar.multiselect(
    "Employés", all_noms, default=all_noms,
    help="Sélectionner un ou plusieurs employés"
)

seuil_presence = st.sidebar.slider(
    "Seuil taux de présence (%)", 0, 100, 0,
    help="Afficher uniquement les employés au-dessus de ce seuil"
)

semaines_dispo = ["S1","S2","S3","S4","S5"]
sel_semaines = st.sidebar.multiselect(
    "Semaines", semaines_dispo, default=semaines_dispo
)

st.sidebar.markdown("---")
st.sidebar.caption("Période : Août 2025 | Fondation FJFG")

# Appliquer filtres
df_f = df_emp[
    df_emp["Nom"].isin(sel_noms) &
    (df_emp["Taux présence (%)"] >= seuil_presence)
]
df_detail_f = df_detail[
    df_detail["Nom"].isin(df_f["Nom"]) &
    df_detail["Semaine"].isin(sel_semaines)
]
df_sem_f = df_semaine[
    df_semaine["Nom"].isin(df_f["Nom"]) &
    df_semaine["Semaine"].isin(sel_semaines)
]

# ── Titre ────────────────────────────────────────────────────────────────────
st.title("📊 Dashboard RH — Présences Août 2025")
st.caption("Fondation FJFG · Département Dept1 · 24 employés")
st.divider()

# ── KPI cards ────────────────────────────────────────────────────────────────
total_emp   = len(df_f)
moy_pres    = df_f["Taux présence (%)"].mean() if total_emp else 0
nb_absents  = int((df_f["Jours présents"] == 0).sum())
nb_assidus  = int((df_f["Taux présence (%)"] >= 70).sum())
nb_critiques = int((df_f["Taux présence (%)"] < 40).sum())
jours_ouvres = int(df_f["Jours ouvrés"].max()) if total_emp else 21

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("👥 Effectif sélectionné", total_emp)
k2.metric("📅 Jours ouvrés", jours_ouvres)
k3.metric("✅ Taux présence moyen",
          f"{moy_pres:.1f}%",
          delta=f"{moy_pres - 50:.1f}% vs 50%",
          delta_color="normal")
k4.metric("🔴 Absents tout le mois", nb_absents,
          delta=f"{nb_absents} sur {total_emp}",
          delta_color="inverse")
k5.metric("🟢 Assidus ≥70%", nb_assidus,
          delta=f"{nb_critiques} critiques <40%",
          delta_color="inverse")

st.divider()

# ── Ligne 1 : Présence par employé + Camembert ───────────────────────────────
col1, col2 = st.columns([3, 2])

with col1:
    st.subheader("Taux de présence par employé")
    df_sorted = df_f.sort_values("Taux présence (%)", ascending=True)

    def cat_color(t):
        if t >= 70: return "#375623"
        elif t >= 40: return "#FF8C00"
        else: return "#C00000"

    colors_bar = [cat_color(t) for t in df_sorted["Taux présence (%)"]]

    fig_bar = go.Figure(go.Bar(
        x=df_sorted["Taux présence (%)"],
        y=df_sorted["Nom"],
        orientation="h",
        marker_color=colors_bar,
        text=[f"{v:.0f}%" for v in df_sorted["Taux présence (%)"]],
        textposition="outside",
        hovertemplate="<b>%{y}</b><br>Présence : %{x:.1f}%<extra></extra>",
    ))
    fig_bar.add_vline(x=70, line_dash="dash", line_color="#375623",
                      annotation_text="70%", annotation_position="top")
    fig_bar.add_vline(x=40, line_dash="dash", line_color="#FF8C00",
                      annotation_text="40%", annotation_position="top")
    fig_bar.update_layout(
        xaxis=dict(range=[0, 115], title="Taux de présence (%)"),
        yaxis=dict(title=""),
        height=500, margin=dict(l=10, r=60, t=20, b=40),
        plot_bgcolor="#FAFBFC", paper_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
    )
    st.plotly_chart(fig_bar, use_container_width=True)

with col2:
    st.subheader("Répartition par niveau d'assiduité")
    cats = ["Assidus ≥70%", "À surveiller 40–69%",
            "Critiques <40%", "Absents tout le mois"]
    vals = [
        int((df_f["Taux présence (%)"] >= 70).sum()),
        int(((df_f["Taux présence (%)"] >= 40) & (df_f["Taux présence (%)"] < 70)).sum()),
        int(((df_f["Taux présence (%)"] > 0)  & (df_f["Taux présence (%)"] < 40)).sum()),
        int((df_f["Jours présents"] == 0).sum()),
    ]
    fig_pie = go.Figure(go.Pie(
        labels=cats, values=vals,
        hole=0.4,
        marker_colors=["#375623","#FF8C00","#C00000","#6B0000"],
        textinfo="label+percent+value",
        hovertemplate="<b>%{label}</b><br>%{value} employé(s)<extra></extra>",
    ))
    fig_pie.update_layout(
        height=500, margin=dict(l=10, r=10, t=20, b=20),
        paper_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
    )
    st.plotly_chart(fig_pie, use_container_width=True)

# ── Ligne 2 : Présences/absences empilées + Heatmap calendrier ──────────────
col3, col4 = st.columns([3, 2])

with col3:
    st.subheader("Présences & absences par employé (jours)")
    df_sorted2 = df_f.sort_values("Taux présence (%)", ascending=False)

    fig_stack = go.Figure()
    fig_stack.add_trace(go.Bar(
        name="Présents", x=df_sorted2["Nom"],
        y=df_sorted2["Jours présents"],
        marker_color="#2E75B6",
        hovertemplate="<b>%{x}</b><br>Présents : %{y}j<extra></extra>",
    ))
    fig_stack.add_trace(go.Bar(
        name="Absents", x=df_sorted2["Nom"],
        y=df_sorted2["Jours absents"],
        marker_color="#C00000",
        hovertemplate="<b>%{x}</b><br>Absents : %{y}j<extra></extra>",
    ))
    fig_stack.add_hline(y=jours_ouvres, line_dash="dot",
                        line_color="gray", annotation_text=f"{jours_ouvres}j ouvrés")
    fig_stack.update_layout(
        barmode="stack",
        xaxis=dict(tickangle=-45),
        yaxis=dict(title="Jours"),
        height=400, margin=dict(l=10, r=10, t=20, b=80),
        plot_bgcolor="#FAFBFC", paper_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
    )
    st.plotly_chart(fig_stack, use_container_width=True)

with col4:
    st.subheader("Évolution hebdomadaire (équipe)")
    df_agg = df_sem_f.groupby("Semaine")[["Présences","Absences"]].sum().reset_index()
    df_agg = df_agg.sort_values("Semaine")
    total_p_s = df_agg["Présences"].tolist()
    total_a_s = df_agg["Absences"].tolist()
    total_s   = [p + a for p, a in zip(total_p_s, total_a_s)]
    taux_s    = [p / t * 100 if t > 0 else 0 for p, t in zip(total_p_s, total_s)]

    fig_evo = make_subplots(specs=[[{"secondary_y": True}]])
    fig_evo.add_trace(go.Bar(
        name="Présences", x=df_agg["Semaine"], y=total_p_s,
        marker_color="#2E75B6", opacity=0.85,
    ), secondary_y=False)
    fig_evo.add_trace(go.Bar(
        name="Absences", x=df_agg["Semaine"], y=total_a_s,
        marker_color="#C00000", opacity=0.85,
    ), secondary_y=False)
    fig_evo.add_trace(go.Scatter(
        name="Taux présence %", x=df_agg["Semaine"], y=taux_s,
        mode="lines+markers+text",
        text=[f"{t:.0f}%" for t in taux_s],
        textposition="top center",
        line=dict(color="#1F3864", width=2.5),
        marker=dict(size=8),
    ), secondary_y=True)
    fig_evo.update_layout(
        barmode="stack",
        height=400, margin=dict(l=10, r=10, t=20, b=40),
        plot_bgcolor="#FAFBFC", paper_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
    )
    fig_evo.update_yaxes(title_text="Pointages (équipe)", secondary_y=False)
    fig_evo.update_yaxes(title_text="Taux (%)", secondary_y=True, range=[0, 60])
    st.plotly_chart(fig_evo, use_container_width=True)

# ── Ligne 3 : Heatmap présence (employé × semaine) ──────────────────────────
st.subheader("🗓️ Heatmap — Présences par employé et par semaine")

pivot = df_detail_f.groupby(["Nom","Semaine"]).agg(
    presences=("Statut", lambda x: (x.str.contains("Présent")).sum()),
    absences=("Statut", lambda x: (x == "Absent").sum()),
).reset_index()
pivot["taux"] = pivot.apply(
    lambda r: round(r["presences"] / (r["presences"] + r["absences"]) * 100)
    if (r["presences"] + r["absences"]) > 0 else 0, axis=1
)

hm_data = pivot.pivot(index="Nom", columns="Semaine", values="taux").fillna(0)
hm_data = hm_data.reindex(
    sorted(hm_data.index,
           key=lambda n: df_f.set_index("Nom")["Taux présence (%)"].get(n, 0),
           reverse=True)
)

fig_hm = go.Figure(go.Heatmap(
    z=hm_data.values,
    x=hm_data.columns.tolist(),
    y=hm_data.index.tolist(),
    colorscale=[[0, "#C00000"], [0.4, "#FF8C00"], [0.7, "#FFC000"], [1, "#375623"]],
    zmin=0, zmax=100,
    text=[[f"{v:.0f}%" for v in row] for row in hm_data.values],
    texttemplate="%{text}",
    hovertemplate="<b>%{y}</b> — %{x}<br>Taux : %{z:.0f}%<extra></extra>",
    colorbar=dict(title="Taux %", ticksuffix="%"),
))
fig_hm.update_layout(
    height=max(350, len(hm_data) * 22 + 80),
    margin=dict(l=10, r=10, t=10, b=40),
    paper_bgcolor="rgba(0,0,0,0)",
    xaxis=dict(side="top"),
)
st.plotly_chart(fig_hm, use_container_width=True)

# ── Ligne 4 : Heures d'arrivée (scatter) ─────────────────────────────────────
st.subheader("⏰ Distribution des heures d'arrivée")

arrivees_rows = []
for e in employees.values():
    if e["nom"] not in df_f["Nom"].values:
        continue
    for d in e["jours_detail"]:
        if d["heure_arrivee"] and "PM" not in str(d["statut"]):
            t = hm(d["heure_arrivee"])
            if t:
                h = t // 60
                m = t % 60
                arrivees_rows.append({
                    "Nom": e["nom"],
                    "Heure": d["heure_arrivee"],
                    "Minutes": t,
                    "Affichage": f"{h:02d}:{m:02d}",
                    "Jour": d["jour"],
                })
df_arr = pd.DataFrame(arrivees_rows)

if not df_arr.empty:
    col5, col6 = st.columns([2, 2])
    with col5:
        fig_hist = px.histogram(
            df_arr, x="Minutes", nbins=20,
            color_discrete_sequence=["#2E75B6"],
            labels={"Minutes": "Heure d'arrivée (min depuis minuit)",
                    "count": "Nb de pointages"},
            title="Distribution globale des arrivées",
        )
        fig_hist.add_vline(x=9*60+30, line_dash="dash", line_color="red",
                           annotation_text="09:30", annotation_position="top right")
        tick_vals = list(range(7*60, 10*60+1, 30))
        fig_hist.update_xaxes(
            tickvals=tick_vals,
            ticktext=[f"{v//60:02d}:{v%60:02d}" for v in tick_vals],
        )
        fig_hist.update_layout(
            height=350, plot_bgcolor="#FAFBFC",
            paper_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_hist, use_container_width=True)

    with col6:
        moy_arr = df_arr.groupby("Nom")["Minutes"].mean().reset_index()
        moy_arr.columns = ["Nom", "Moy arrivée (min)"]
        moy_arr["Heure moyenne"] = moy_arr["Moy arrivée (min)"].apply(
            lambda t: f"{int(t)//60:02d}:{int(t)%60:02d}")
        moy_arr = moy_arr.sort_values("Moy arrivée (min)", ascending=True)

        fig_arr = px.bar(
            moy_arr, x="Moy arrivée (min)", y="Nom",
            orientation="h",
            color="Moy arrivée (min)",
            color_continuous_scale=["#375623","#FFC000","#C00000"],
            text="Heure moyenne",
            title="Heure d'arrivée moyenne par employé",
            labels={"Moy arrivée (min)": "Heure (min)", "Nom": ""},
        )
        fig_arr.add_vline(x=9*60+30, line_dash="dash", line_color="red",
                          annotation_text="09:30")
        tick_vals2 = list(range(7*60, 10*60+1, 30))
        fig_arr.update_xaxes(
            tickvals=tick_vals2,
            ticktext=[f"{v//60:02d}:{v%60:02d}" for v in tick_vals2],
        )
        fig_arr.update_layout(
            height=350, coloraxis_showscale=False,
            plot_bgcolor="#FAFBFC", paper_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_arr, use_container_width=True)

# ── Alertes RH ──────────────────────────────────────────────────────────────
st.divider()
st.subheader("🚨 Alertes RH")

tab1, tab2, tab3, tab4 = st.tabs([
    "🔴 Absents tout le mois",
    "⚠️ Assiduité critique (<40%)",
    "🟡 À surveiller (40–69%)",
    "✅ Assidus (≥70%)"
])

with tab1:
    df_abs = df_f[df_f["Jours présents"] == 0][["N°","Nom","Jours absents"]]
    df_abs["Action"] = "Convocation + vérification statut"
    if df_abs.empty:
        st.success("Aucun employé absent tout le mois.")
    else:
        st.error(f"**{len(df_abs)} employé(s) sans aucune présence en août.**")
        st.dataframe(df_abs, use_container_width=True, hide_index=True)

with tab2:
    df_crit = df_f[(df_f["Taux présence (%)"] > 0) & (df_f["Taux présence (%)"] < 40)]\
        [["N°","Nom","Jours présents","Jours absents","Taux présence (%)"]]\
        .sort_values("Taux présence (%)")
    df_crit["Action"] = "Entretien de recadrage"
    if df_crit.empty:
        st.success("Aucun employé en assiduité critique.")
    else:
        st.warning(f"**{len(df_crit)} employé(s) avec taux de présence < 40%**")
        st.dataframe(df_crit, use_container_width=True, hide_index=True)

with tab3:
    df_surv = df_f[(df_f["Taux présence (%)"] >= 40) & (df_f["Taux présence (%)"] < 70)]\
        [["N°","Nom","Jours présents","Jours absents","Taux présence (%)"]]\
        .sort_values("Taux présence (%)", ascending=False)
    df_surv["Action"] = "Suivi renforcé"
    if df_surv.empty:
        st.info("Aucun employé dans cette catégorie.")
    else:
        st.dataframe(df_surv, use_container_width=True, hide_index=True)

with tab4:
    df_ok = df_f[df_f["Taux présence (%)"] >= 70]\
        [["N°","Nom","Jours présents","Jours absents","Taux présence (%)"]]\
        .sort_values("Taux présence (%)", ascending=False)
    if df_ok.empty:
        st.warning("Aucun employé avec assiduité satisfaisante.")
    else:
        st.success(f"**{len(df_ok)} employé(s) avec taux de présence ≥ 70%**")
        st.dataframe(df_ok, use_container_width=True, hide_index=True)

# ── Tableau détail complet ───────────────────────────────────────────────────
st.divider()
with st.expander("📋 Données détaillées — Tableau complet", expanded=False):
    st.dataframe(
        df_f.sort_values("Taux présence (%)", ascending=False)
            .style
            .background_gradient(subset=["Taux présence (%)"],  cmap="RdYlGn")
            .background_gradient(subset=["Taux absentéisme (%)"], cmap="RdYlGn_r")
            .format({"Taux présence (%)": "{:.1f}%", "Taux absentéisme (%)": "{:.1f}%"}),
        use_container_width=True, hide_index=True,
    )

with st.expander("📆 Journal journalier par employé", expanded=False):
    emp_sel = st.selectbox("Choisir un employé", df_f["Nom"].sort_values().tolist())
    df_journal = df_detail_f[df_detail_f["Nom"] == emp_sel]\
        [["Jour","Semaine","Statut","Heure arrivée","Retard (min)"]]

    def color_statut(row):
        if "Présent" in row["Statut"]:
            return ["background-color:#C6EFCE"]*len(row)
        return ["background-color:#FFC7CE"]*len(row)

    st.dataframe(
        df_journal.style.apply(color_statut, axis=1),
        use_container_width=True, hide_index=True,
    )

# ── Footer ───────────────────────────────────────────────────────────────────
st.divider()
st.caption("Dashboard généré automatiquement · Données : fondation.XLS · Période : Août 2025")
