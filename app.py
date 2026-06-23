"""
Dashboard RH — Présences multi-départements
Lancer : streamlit run app.py
"""
import io
import calendar
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter

import db
import parser as ps
import rapport_pdf as rpdf

# ── Init DB ──────────────────────────────────────────────────────────────────
db.init_db()
SEUIL_PRESENCE = db.get_seuil_presence()   # ex: 70
SEUIL_RETARD   = db.get_seuil_retard()     # ex: 3

# ── Config page ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="RH — Présences",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)
st.markdown("""
<style>
[data-testid="stMetricValue"]{font-size:2rem;font-weight:700}
.block-container{padding-top:1.2rem}
</style>
""", unsafe_allow_html=True)

MOIS_FR = ["","Janvier","Février","Mars","Avril","Mai","Juin",
           "Juillet","Août","Septembre","Octobre","Novembre","Décembre"]

# ── Helpers export ───────────────────────────────────────────────────────────
def df_to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False, sep=";", encoding="utf-8-sig").encode("utf-8-sig")

def df_to_excel_bytes(df: pd.DataFrame, sheet_name="Données") -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        df.to_excel(w, index=False, sheet_name=sheet_name)
        ws = w.sheets[sheet_name]
        header_fill = PatternFill("solid", fgColor="2E75B6")
        header_font = Font(bold=True, color="FFFFFF")
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")
        for col in ws.columns:
            ws.column_dimensions[get_column_letter(col[0].column)].width = \
                max(len(str(col[0].value or "")), 12) + 2
    return buf.getvalue()

def download_buttons(df: pd.DataFrame, base_name: str, label="Télécharger"):
    c1, c2 = st.columns(2)
    c1.download_button(
        f"⬇️ {label} — CSV",
        data=df_to_csv_bytes(df),
        file_name=f"{base_name}.csv",
        mime="text/csv",
    )
    c2.download_button(
        f"⬇️ {label} — Excel",
        data=df_to_excel_bytes(df),
        file_name=f"{base_name}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

def color_taux(val):
    if val >= SEUIL_PRESENCE: return "#375623"
    elif val >= 40: return "#FF8C00"
    return "#C00000"

# ── Sidebar navigation ───────────────────────────────────────────────────────
st.sidebar.title("📊 RH Présences")
page = st.sidebar.radio("Navigation", [
    "📥 Import fichiers",
    "🏠 Tableau de bord",
    "⏰ Récap retards",
    "📋 Saisie absences",
    "👤 Fiche employé",
    "📈 Évolution mensuelle",
    "⚙️ Paramètres",
])
st.sidebar.divider()

# Sélecteurs globaux mois/année
mois_dispo = db.get_mois_disponibles()
if mois_dispo:
    options_mois = [f"{MOIS_FR[r['mois']]} {r['annee']}" for r in mois_dispo]
    choix_mois   = st.sidebar.selectbox("Période", options_mois)
    idx          = options_mois.index(choix_mois)
    sel_annee    = mois_dispo[idx]["annee"]
    sel_mois     = mois_dispo[idx]["mois"]

    depts_mois = db.get_depts_du_mois(sel_annee, sel_mois)
    opts_dept  = ["Tous"] + [f"{d['code']} — {d['nom']}" for d in depts_mois]
    choix_dept = st.sidebar.selectbox("Département", opts_dept)
    sel_dept   = None if choix_dept == "Tous" else choix_dept.split(" — ")[0]
else:
    sel_annee = sel_mois = None
    sel_dept  = None

st.sidebar.divider()
st.sidebar.caption("v1.0 · SQLite · Multi-départements")

# ════════════════════════════════════════════════════════════════════════════
# PAGE : IMPORT
# ════════════════════════════════════════════════════════════════════════════
if page == "📥 Import fichiers":
    st.title("📥 Import des données de présence")
    st.info("Glissez un ou plusieurs fichiers XLS ou CSV. Le département et le mois sont détectés automatiquement depuis le fichier XLS. Pour les CSV, précisez le département ci-dessous.")

    uploaded = st.file_uploader(
        "Fichiers XLS / CSV",
        type=["xls", "xlsx", "csv"],
        accept_multiple_files=True,
    )

    col_dept, col_ann, col_mois = st.columns(3)
    csv_dept_code = col_dept.text_input("Code département (CSV uniquement)", placeholder="ex: COMPTA")
    csv_dept_nom  = col_dept.text_input("Nom département (CSV uniquement)", placeholder="ex: Comptabilité")
    csv_annee     = col_ann.number_input("Année (CSV)", min_value=2020, max_value=2100, value=2025)
    csv_mois      = col_mois.selectbox("Mois (CSV)", range(1,13),
                                        format_func=lambda x: MOIS_FR[x])

    if uploaded and st.button("🚀 Importer", type="primary"):
        backup_path = db.backup_db()
        st.caption(f"💾 Backup créé : `{backup_path}`")
        results = []
        for f in uploaded:
            try:
                raw   = f.read()
                fname = f.name
                ext   = fname.rsplit(".", 1)[-1].lower()

                if ext in ("xls", "xlsx"):
                    parsed = ps.parse_xls(raw, fname)
                else:
                    parsed = ps.parse_csv(raw, fname,
                                          dept_code=csv_dept_code or "DEPT",
                                          dept_nom=csv_dept_nom or csv_dept_code or "DEPT")
                    if not parsed["annee"]:
                        parsed["annee"] = int(csv_annee)
                        parsed["mois"]  = int(csv_mois)

                n = ps.save_parsed_data(parsed)
                results.append(("✅", fname,
                    f"{MOIS_FR[parsed['mois']]} {parsed['annee']} — "
                    f"{parsed['dept_code']} — {n} employés importés"))
            except Exception as e:
                results.append(("❌", f.name, str(e)))

        for icon, fname, msg in results:
            if icon == "✅":
                st.success(f"{icon} **{fname}** : {msg}")
            else:
                st.error(f"{icon} **{fname}** : {msg}")
        st.rerun()

    # Historique imports
    st.divider()
    st.subheader("Historique des imports")
    periodes = db.list_periodes()
    if periodes:
        df_hist = pd.DataFrame(periodes)[
            ["annee","mois","dept_code","dept_nom","fichier_source","format_source","date_import"]
        ]
        df_hist["Période"] = df_hist.apply(lambda r: f"{MOIS_FR[int(r['mois'])]} {int(r['annee'])}", axis=1)
        df_hist = df_hist.rename(columns={
            "dept_code":"Code","dept_nom":"Département",
            "fichier_source":"Fichier","format_source":"Format","date_import":"Importé le"
        })
        st.dataframe(df_hist[["Période","Code","Département","Fichier","Format","Importé le"]],
                     use_container_width=True, hide_index=True)
    else:
        st.info("Aucune donnée importée pour l'instant.")

# ════════════════════════════════════════════════════════════════════════════
# PAGE : TABLEAU DE BORD
# ════════════════════════════════════════════════════════════════════════════
elif page == "🏠 Tableau de bord":
    if not sel_annee:
        st.warning("Importez d'abord des données.")
        st.stop()

    st.title(f"🏠 Tableau de bord — {MOIS_FR[sel_mois]} {sel_annee}")

    recaps = db.get_recaps_mois(sel_annee, sel_mois, sel_dept)
    if not recaps:
        st.warning("Aucune donnée pour cette période / ce département.")
        st.stop()

    df = pd.DataFrame(recaps)

    # KPIs
    k1,k2,k3,k4,k5 = st.columns(5)
    k1.metric("👥 Employés",        len(df))
    k2.metric("✅ Taux présence",    f"{df['taux_presence'].mean():.1f}%")
    k3.metric("❌ Taux absentéisme", f"{df['taux_absenteisme'].mean():.1f}%",
              delta_color="inverse")
    k4.metric("🔴 Absents tout le mois",
              int((df["jours_presents"]==0).sum()), delta_color="inverse")
    k5.metric("⏱️ Total retards (min)",
              int(df["total_retard_min"].sum()))
    st.divider()

    # Graphiques
    c1, c2 = st.columns([3,2])
    with c1:
        st.subheader("Taux de présence par employé")
        df_s = df.sort_values("taux_presence", ascending=True)
        fig  = go.Figure(go.Bar(
            x=df_s["taux_presence"], y=df_s["employe_nom"],
            orientation="h",
            marker_color=[color_taux(t) for t in df_s["taux_presence"]],
            text=[f"{v:.0f}%" for v in df_s["taux_presence"]],
            textposition="outside",
            customdata=df_s[["dept_code"]],
            hovertemplate="<b>%{y}</b> [%{customdata[0]}]<br>Présence : %{x:.1f}%<extra></extra>",
        ))
        fig.add_vline(x=SEUIL_PRESENCE, line_dash="dash", line_color="#375623", annotation_text=f"{SEUIL_PRESENCE}%")
        fig.add_vline(x=40, line_dash="dash", line_color="#FF8C00", annotation_text="40%")
        fig.update_layout(height=max(400, len(df)*20),
                          xaxis=dict(range=[0,115]),
                          plot_bgcolor="#FAFBFC", paper_bgcolor="rgba(0,0,0,0)",
                          margin=dict(l=10,r=60,t=10,b=30), showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        st.subheader("Répartition assiduité")
        cats = ["Assidus ≥70%","40–69%","Critiques <40%","Absents mois"]
        vals = [
            int((df["taux_presence"]>=SEUIL_PRESENCE).sum()),
            int(((df["taux_presence"]>=40)&(df["taux_presence"]<SEUIL_PRESENCE)).sum()),
            int(((df["taux_presence"]>0)&(df["taux_presence"]<40)).sum()),
            int((df["jours_presents"]==0).sum()),
        ]
        fig2 = go.Figure(go.Pie(
            labels=cats, values=vals, hole=0.42,
            marker_colors=["#375623","#FF8C00","#C00000","#6B0000"],
            textinfo="label+percent+value",
        ))
        fig2.update_layout(height=400, paper_bgcolor="rgba(0,0,0,0)",
                           showlegend=False, margin=dict(l=0,r=0,t=10,b=10))
        st.plotly_chart(fig2, use_container_width=True)

    # Répartition des types d'absence
    _stats_abs = db.get_stats_types_absence(sel_annee, sel_mois, sel_dept)
    if _stats_abs:
        _COULEURS_T = {
            "CP":           "#2E75B6", "maladie":     "#FF8C00",
            "injustifiee":  "#C00000", "RTT":         "#375623",
            "mission":      "#7030A0", "autre":       "#808080",
            "non_qualifiee":"#CCCCCC",
        }
        _LABELS_T = {
            "CP":"Congé payé", "maladie":"Maladie", "injustifiee":"Injustifiée",
            "RTT":"RTT", "mission":"Mission", "autre":"Autre", "non_qualifiee":"Non qualifiée",
        }
        _df_abs_t = pd.DataFrame(_stats_abs)
        _df_abs_t["label"]   = _df_abs_t["type_absence"].map(_LABELS_T).fillna(_df_abs_t["type_absence"])
        _df_abs_t["couleur"] = _df_abs_t["type_absence"].map(_COULEURS_T).fillna("#AAAAAA")

        st.subheader("Répartition des types d'absence")
        _col_at1, _col_at2 = st.columns([2, 1])
        with _col_at1:
            _fig_at = go.Figure(go.Pie(
                labels=_df_abs_t["label"], values=_df_abs_t["nb_jours"], hole=0.42,
                marker_colors=_df_abs_t["couleur"].tolist(),
                textinfo="label+value+percent",
                hovertemplate="%{label} : %{value} j (%{percent})<extra></extra>",
            ))
            _fig_at.update_layout(height=300, paper_bgcolor="rgba(0,0,0,0)",
                                  margin=dict(l=0,r=0,t=10,b=10), showlegend=False)
            st.plotly_chart(_fig_at, use_container_width=True)
        with _col_at2:
            _pct_injust = _df_abs_t.loc[_df_abs_t["type_absence"]=="injustifiee","nb_jours"].sum()
            _pct_nonq   = _df_abs_t.loc[_df_abs_t["type_absence"]=="non_qualifiee","nb_jours"].sum()
            _tot_abs    = _df_abs_t["nb_jours"].sum()
            st.metric("⛔ Injustifiées",    int(_pct_injust),
                      help="Jours d'absence sans justificatif")
            st.metric("🔘 Non qualifiées", int(_pct_nonq),
                      help="Absences pas encore qualifiées → aller dans 📋 Saisie absences")
            if _pct_nonq > 0:
                st.warning(f"{int(_pct_nonq)} absence(s) non qualifiée(s) — à saisir dans **📋 Saisie absences**")
        st.divider()

    # Comparaison inter-départements
    if sel_dept is None and len(df["dept_code"].unique()) > 1:
        st.subheader("Comparaison par département")
        df_dept = df.groupby("dept_code").agg(
            taux_presence=("taux_presence","mean"),
            taux_absenteisme=("taux_absenteisme","mean"),
            nb_employes=("employe_nom","count"),
            total_retard_min=("total_retard_min","sum"),
        ).reset_index()
        # Grouped bar: présence vs absentéisme par département
        fig3 = go.Figure()
        fig3.add_trace(go.Bar(
            name="% Présence", x=df_dept["dept_code"],
            y=df_dept["taux_presence"],
            marker_color="#2E75B6",
            text=df_dept["taux_presence"].apply(lambda v: f"{v:.1f}%"),
            textposition="outside",
        ))
        fig3.add_trace(go.Bar(
            name="% Absentéisme", x=df_dept["dept_code"],
            y=df_dept["taux_absenteisme"],
            marker_color="#C00000",
            text=df_dept["taux_absenteisme"].apply(lambda v: f"{v:.1f}%"),
            textposition="outside",
        ))
        fig3.add_hline(y=SEUIL_PRESENCE, line_dash="dash", line_color="#375623",
                       annotation_text=f"Objectif présence {SEUIL_PRESENCE}%")
        fig3.update_layout(
            barmode="group", height=350,
            plot_bgcolor="#FAFBFC", paper_bgcolor="rgba(0,0,0,0)",
            yaxis=dict(range=[0, 115], ticksuffix="%"),
            legend=dict(orientation="h", y=1.08),
            margin=dict(l=10, r=10, t=40, b=30),
        )
        st.plotly_chart(fig3, use_container_width=True)

    # ── Tendance mensuelle ───────────────────────────────────────────────────
    _all_ev = []
    for _p in db.list_periodes():
        _rows = db.get_recaps_mois(_p["annee"], _p["mois"])
        for _r in _rows:
            _r["periode_label"] = f"{MOIS_FR[_p['mois']]} {_p['annee']}"
            _r["annee_p"] = _p["annee"]
            _r["mois_num"] = _p["mois"]
        _all_ev.extend(_rows)

    if len(_all_ev) > 1:
        st.subheader("📈 Tendance mensuelle")
        _df_ev = pd.DataFrame(_all_ev)
        _df_ev["sort_key"] = _df_ev["annee_p"]*100 + _df_ev["mois_num"]
        _df_agg = _df_ev.groupby(["sort_key","periode_label"]).agg(
            taux_presence=("taux_presence","mean"),
            taux_absenteisme=("taux_absenteisme","mean"),
            total_retards=("nb_retards","sum"),
            total_retard_min=("total_retard_min","sum"),
            total_absents=("jours_absents","sum"),
        ).reset_index().sort_values("sort_key")

        # Deltas vs mois précédent
        _sorted_keys = _df_agg["sort_key"].tolist()
        _cur_pos     = _sorted_keys.index(sel_annee*100+sel_mois) if (sel_annee*100+sel_mois) in _sorted_keys else -1
        _prev = _df_agg.iloc[_cur_pos - 1] if _cur_pos > 0 else None
        _cur  = _df_agg.iloc[_cur_pos] if _cur_pos >= 0 else None
        if _cur is not None:
            if _prev is not None:
                d1,d2,d3,d4 = st.columns(4)
                _dp = round(_cur["taux_presence"] - _prev["taux_presence"], 1)
                _da = round(_cur["taux_absenteisme"] - _prev["taux_absenteisme"], 1)
                _dr = int(_cur["total_retards"] - _prev["total_retards"])
                _dm = int(_cur["total_retard_min"] - _prev["total_retard_min"])
                d1.metric("📊 Présence ce mois",   f"{_cur['taux_presence']:.1f}%",
                          delta=f"{_dp:+.1f}% vs mois préc.", delta_color="normal")
                d2.metric("❌ Absentéisme",         f"{_cur['taux_absenteisme']:.1f}%",
                          delta=f"{_da:+.1f}%", delta_color="inverse")
                d3.metric("⚠️ Nb retards",          int(_cur["total_retards"]),
                          delta=f"{_dr:+d}", delta_color="inverse")
                d4.metric("⏱️ Min retard total",    int(_cur["total_retard_min"]),
                          delta=f"{_dm:+d} min", delta_color="inverse")

        # Barres groupées présence vs absentéisme par mois
        fig_trend = go.Figure()
        fig_trend.add_trace(go.Bar(
            name="% Présence",
            x=_df_agg["periode_label"],
            y=_df_agg["taux_presence"].round(1),
            marker_color="#2E75B6",
            text=_df_agg["taux_presence"].apply(lambda v: f"{v:.1f}%"),
            textposition="outside",
            textfont=dict(size=11, color="#2E75B6"),
            hovertemplate="%{x}<br>Présence : %{y:.1f}%<extra></extra>",
        ))
        fig_trend.add_trace(go.Bar(
            name="% Absentéisme",
            x=_df_agg["periode_label"],
            y=_df_agg["taux_absenteisme"].round(1),
            marker_color="#C00000",
            text=_df_agg["taux_absenteisme"].apply(lambda v: f"{v:.1f}%"),
            textposition="outside",
            textfont=dict(size=11, color="#C00000"),
            hovertemplate="%{x}<br>Absentéisme : %{y:.1f}%<extra></extra>",
        ))
        fig_trend.add_hline(y=SEUIL_PRESENCE, line_dash="dash", line_color="#375623",
                            annotation_text=f"Objectif présence {SEUIL_PRESENCE}%",
                            annotation_position="top right",
                            annotation_font=dict(color="#375623", size=11))
        fig_trend.update_layout(
            barmode="group", height=290,
            plot_bgcolor="#FAFBFC", paper_bgcolor="rgba(0,0,0,0)",
            yaxis=dict(range=[0, 115], ticksuffix="%", gridcolor="#EEE", showgrid=True),
            xaxis=dict(showgrid=False),
            legend=dict(orientation="h", y=1.12, x=0),
            margin=dict(l=10, r=80, t=30, b=30),
        )
        st.plotly_chart(fig_trend, use_container_width=True)

        # Mini tableau récapitulatif tendance
        _df_show_ev = _df_agg[["periode_label","taux_presence","taux_absenteisme",
                                "total_absents","total_retards","total_retard_min"]].rename(columns={
            "periode_label":"Période","taux_presence":"% Présence moy",
            "taux_absenteisme":"% Absence moy","total_absents":"Jours absents",
            "total_retards":"Nb retards","total_retard_min":"Min retard",
        })
        st.dataframe(
            _df_show_ev.style
                .background_gradient(subset=["% Présence moy"], cmap="RdYlGn")
                .background_gradient(subset=["% Absence moy"], cmap="RdYlGn_r")
                .format({"% Présence moy":"{:.1f}%","% Absence moy":"{:.1f}%"}),
            use_container_width=True, hide_index=True,
        )

    # Tableau
    st.subheader("Données complètes")
    df_show = df[["employe_nom","dept_code","jours_ouvres","jours_presents",
                  "jours_absents","taux_presence","taux_absenteisme",
                  "nb_retards","total_retard_min"]].rename(columns={
        "employe_nom":"Nom","dept_code":"Dept",
        "jours_ouvres":"Ouvrés","jours_presents":"Présents",
        "jours_absents":"Absents","taux_presence":"% Présence",
        "taux_absenteisme":"% Absence","nb_retards":"Retards",
        "total_retard_min":"Retard total (min)",
    }).sort_values("% Présence", ascending=False)

    st.dataframe(
        df_show.style
            .background_gradient(subset=["% Présence"],  cmap="RdYlGn")
            .background_gradient(subset=["% Absence"],   cmap="RdYlGn_r")
            .format({"% Présence":"{:.1f}%","% Absence":"{:.1f}%"}),
        use_container_width=True, hide_index=True,
    )
    download_buttons(df_show, f"presences_{sel_annee}_{sel_mois:02d}", "Rapport présences")

    # ── Export PDF ────────────────────────────────────────────────────────────
    st.divider()
    st.subheader("📄 Rapport PDF mensuel")
    st.caption("Rapport complet : indicateurs clés, tableau employés, graphiques, alertes RH, détail retards.")

    _pdf_key = f"pdf_{sel_annee}_{sel_mois}_{sel_dept or 'TOUS'}"

    if st.button("📄 Générer le rapport PDF", type="primary"):
        with st.spinner("Génération du PDF…"):
            _retards_pdf   = db.get_pointages_retard(sel_annee, sel_mois, sel_dept)
            _stats_abs_pdf = db.get_stats_types_absence(sel_annee, sel_mois, sel_dept)
            _dept_nom      = None
            if sel_dept:
                _d = next((d for d in db.list_departements() if d["code"] == sel_dept), None)
                _dept_nom = _d["nom"] if _d else sel_dept
            st.session_state[_pdf_key] = rpdf.generer_rapport_mensuel(
                annee           = sel_annee,
                mois            = sel_mois,
                recaps          = recaps,
                retards         = _retards_pdf,
                dept_code       = sel_dept,
                dept_nom        = _dept_nom,
                stats_absences  = _stats_abs_pdf,
            )

    if _pdf_key in st.session_state:
        st.download_button(
            label     = "⬇️ Télécharger le rapport PDF",
            data      = st.session_state[_pdf_key],
            file_name = f"rapport_{sel_annee}_{sel_mois:02d}_{(sel_dept or 'TOUS').upper()}.pdf",
            mime      = "application/pdf",
        )

# ════════════════════════════════════════════════════════════════════════════
# PAGE : RÉCAP RETARDS
# ════════════════════════════════════════════════════════════════════════════
elif page == "⏰ Récap retards":
    if not sel_annee:
        st.warning("Importez d'abord des données.")
        st.stop()

    heure_debut = db.get_heure_debut()
    st.title(f"⏰ Récap retards — {MOIS_FR[sel_mois]} {sel_annee}")
    st.caption(f"Heure de début officielle : **{heure_debut}** — modifiable dans ⚙️ Paramètres")

    retards = db.get_retards_mois(sel_annee, sel_mois)
    if not retards:
        st.warning("Aucune donnée de retard disponible.")
        st.stop()

    df_r = pd.DataFrame(retards)

    # Filtrer par département si sélectionné
    if sel_dept:
        df_r = df_r[df_r["dept_code"] == sel_dept]

    # KPIs retards
    k1,k2,k3,k4 = st.columns(4)
    avec_retard = df_r[df_r["nb_retards"]>0]
    k1.metric("👥 Employés analysés",   len(df_r))
    k2.metric("⚠️ Avec retards",        len(avec_retard))
    k3.metric("⏱️ Total minutes retard", int(df_r["total_retard_min"].sum()))
    k4.metric("📊 Moy. retard/employé",
              f"{df_r['total_retard_min'].mean():.0f} min")
    st.divider()

    # Graphique : top retardataires
    df_ret_sorted = df_r[df_r["nb_retards"]>0].sort_values("total_retard_min", ascending=False)

    if not df_ret_sorted.empty:
        c1, c2 = st.columns([3,2])
        with c1:
            st.subheader("Top retardataires (cumul minutes)")
            fig = px.bar(
                df_ret_sorted.head(20),
                x="total_retard_min", y="employe_nom",
                orientation="h",
                color="dept_code",
                text="total_retard_min",
                labels={"total_retard_min":"Minutes cumulées","employe_nom":"","dept_code":"Dept"},
                title="Minutes de retard cumulées par employé",
            )
            fig.update_layout(height=max(350, len(df_ret_sorted.head(20))*28),
                              plot_bgcolor="#FAFBFC", paper_bgcolor="rgba(0,0,0,0)",
                              margin=dict(l=10,r=40,t=30,b=30))
            st.plotly_chart(fig, use_container_width=True)

        with c2:
            st.subheader("Retards par département")
            df_dept_ret = df_r.groupby("dept_code").agg(
                total_retard_min=("total_retard_min","sum"),
                nb_retards=("nb_retards","sum"),
                nb_employes=("employe_nom","count"),
            ).reset_index()
            df_dept_ret["moy_retard"] = (
                df_dept_ret["total_retard_min"] / df_dept_ret["nb_employes"]
            ).round(1)

            fig2 = px.bar(df_dept_ret, x="dept_code", y="total_retard_min",
                          text="total_retard_min", color="dept_code",
                          labels={"dept_code":"Département","total_retard_min":"Total min"},
                          title="Total minutes retard par département")
            fig2.update_layout(plot_bgcolor="#FAFBFC", paper_bgcolor="rgba(0,0,0,0)",
                               showlegend=False, height=350)
            st.plotly_chart(fig2, use_container_width=True)

    # Tableau complet des retards
    st.subheader("Tableau récapitulatif — tous employés")
    df_show = df_r[[
        "dept_code","dept_nom","employe_nom","matricule",
        "nb_retards","total_retard_min","moy_retard_min","max_retard_min",
        "jours_presents","taux_presence"
    ]].rename(columns={
        "dept_code":"Code dept","dept_nom":"Département","employe_nom":"Nom","matricule":"Matricule",
        "nb_retards":"Nb retards","total_retard_min":"Total (min)",
        "moy_retard_min":"Moy (min)","max_retard_min":"Max (min)",
        "jours_presents":"Jours présents","taux_presence":"% Présence",
    }).sort_values(["Code dept","Total (min)"], ascending=[True,False])

    def highlight_retards(row):
        if row["Nb retards"] >= 5:
            return ["background-color:#FFC7CE"]*len(row)
        elif row["Nb retards"] >= 2:
            return ["background-color:#FFEB9C"]*len(row)
        return [""]*len(row)

    st.dataframe(
        df_show.style.apply(highlight_retards, axis=1)
            .format({"% Présence":"{:.1f}%","Moy (min)":"{:.1f}"}),
        use_container_width=True, hide_index=True,
    )

    st.caption("🔴 ≥5 retards  🟡 2-4 retards")
    download_buttons(df_show, f"retards_{sel_annee}_{sel_mois:02d}",
                     "Récap retards (tous depts)")

    # ── Détail des pointages en retard ────────────────────────────────────────
    st.divider()
    st.subheader("Détail des pointages en retard")
    pointages = db.get_pointages_retard(sel_annee, sel_mois, sel_dept)
    if pointages:
        df_pt = pd.DataFrame(pointages).rename(columns={
            "dept_code":    "Dept",
            "employe_nom":  "Nom",
            "matricule":    "Matricule",
            "jour_label":   "Jour",
            "heure_arrivee":"Arrivée",
            "heure_depart": "Départ",
            "retard_min":   "Retard (min)",
        })
        st.dataframe(
            df_pt.style.background_gradient(subset=["Retard (min)"], cmap="Reds"),
            use_container_width=True, hide_index=True,
        )
        download_buttons(df_pt, f"pointages_retards_{sel_annee}_{sel_mois:02d}",
                         "Pointages retards")
    else:
        st.info("Aucun pointage en retard pour cette période.")

# ════════════════════════════════════════════════════════════════════════════
# PAGE : SAISIE ABSENCES
# ════════════════════════════════════════════════════════════════════════════
elif page == "📋 Saisie absences":
    if not sel_annee:
        st.warning("Importez d'abord des données.")
        st.stop()

    st.title(f"📋 Qualification des absences — {MOIS_FR[sel_mois]} {sel_annee}")
    st.info(
        "Qualifiez chaque jour d'absence pour un suivi RH précis. "
        "Les absences non qualifiées apparaissent en **gris** dans les rapports."
    )

    TYPES_LABEL = {
        "":             "— Non qualifiée —",
        "CP":           "🏖️ Congé payé",
        "maladie":      "🏥 Arrêt maladie",
        "injustifiee":  "⛔ Absence injustifiée",
        "RTT":          "📅 RTT",
        "mission":      "✈️ Mission / déplacement",
        "autre":        "📌 Autre",
    }

    absences = db.get_absences_mois(sel_annee, sel_mois, sel_dept)

    if not absences:
        st.success("✅ Aucune absence à qualifier pour cette période / ce département.")
        st.stop()

    # Métriques rapides
    non_qualifiees = sum(1 for a in absences if not a["type_absence"])
    qualifiees     = len(absences) - non_qualifiees
    ka1, ka2, ka3 = st.columns(3)
    ka1.metric("📋 Total jours absents",     len(absences))
    ka2.metric("✅ Qualifiées",              qualifiees)
    ka3.metric("⚠️ Non qualifiées",          non_qualifiees,
               delta_color="inverse" if non_qualifiees > 0 else "off")
    st.divider()

    # Filtre par nom (recherche libre)
    filtre_nom = st.text_input(
        "🔍 Rechercher un employé",
        placeholder="Tapez un nom…",
        key="filtre_abs_nom"
    )
    if filtre_nom.strip():
        absences_view = [a for a in absences
                         if filtre_nom.strip().lower() in a["employe_nom"].lower()]
        if not absences_view:
            st.info(f"Aucun employé trouvé pour « {filtre_nom} ».")
            st.stop()
    else:
        absences_view = absences

    # Afficher en groupes par employé avec selectbox par ligne
    changements = {}
    emp_courant = None
    for absence in absences_view:
        if absence["employe_nom"] != emp_courant:
            emp_courant = absence["employe_nom"]
            st.markdown(f"**{emp_courant}** — `{absence['matricule']}` · {absence['dept_code']}")

        cols = st.columns([1, 3, 2])
        cols[0].markdown(f"📅 `{absence['jour_label']}`")

        type_actuel = absence["type_absence"] or ""
        opts_keys   = list(TYPES_LABEL.keys())
        idx_actuel  = opts_keys.index(type_actuel) if type_actuel in opts_keys else 0

        nouveau_type = cols[1].selectbox(
            "",
            options=opts_keys,
            format_func=lambda k: TYPES_LABEL[k],
            index=idx_actuel,
            key=f"abs_{absence['id']}",
            label_visibility="collapsed",
        )

        # Indicateur visuel du statut actuel
        if type_actuel == "":
            cols[2].markdown("🔘 *Non qualifiée*")
        elif type_actuel == "injustifiee":
            cols[2].markdown(f"⛔ {TYPES_LABEL[type_actuel]}")
        elif type_actuel == "maladie":
            cols[2].markdown(f"🏥 {TYPES_LABEL[type_actuel]}")
        else:
            cols[2].markdown(f"✅ {TYPES_LABEL[type_actuel]}")

        if nouveau_type != type_actuel:
            changements[absence["id"]] = nouveau_type

    if changements:
        st.divider()
        nb_ch = len(changements)
        if st.button(f"💾 Enregistrer {nb_ch} modification{'s' if nb_ch > 1 else ''}", type="primary"):
            for pid, tval in changements.items():
                db.set_type_absence(pid, tval if tval else None)
            st.success(f"✅ {nb_ch} absence{'s' if nb_ch > 1 else ''} mise{'s' if nb_ch > 1 else ''} à jour.")
            st.rerun()

    # ── Récapitulatif par type ────────────────────────────────────────────────
    st.divider()
    st.subheader("Répartition par type d'absence")
    stats_types = db.get_stats_types_absence(sel_annee, sel_mois, sel_dept)
    if stats_types:
        COULEURS_TYPE = {
            "CP":           "#2E75B6",
            "maladie":      "#FF8C00",
            "injustifiee":  "#C00000",
            "RTT":          "#375623",
            "mission":      "#7030A0",
            "autre":        "#808080",
            "non_qualifiee":"#CCCCCC",
        }
        LABELS_TYPE = {
            "CP":           "Congé payé",
            "maladie":      "Arrêt maladie",
            "injustifiee":  "Absence injustifiée",
            "RTT":          "RTT",
            "mission":      "Mission",
            "autre":        "Autre",
            "non_qualifiee":"Non qualifiée",
        }
        df_types = pd.DataFrame(stats_types)
        df_types["label"]   = df_types["type_absence"].map(LABELS_TYPE).fillna(df_types["type_absence"])
        df_types["couleur"] = df_types["type_absence"].map(COULEURS_TYPE).fillna("#AAAAAA")

        col_pie, col_tab = st.columns([2, 1])
        with col_pie:
            fig_types = go.Figure(go.Pie(
                labels=df_types["label"],
                values=df_types["nb_jours"],
                hole=0.45,
                marker_colors=df_types["couleur"].tolist(),
                textinfo="label+value+percent",
                hovertemplate="%{label} : %{value} j (%{percent})<extra></extra>",
            ))
            fig_types.update_layout(
                height=320, paper_bgcolor="rgba(0,0,0,0)",
                margin=dict(l=0, r=0, t=10, b=10), showlegend=False,
            )
            st.plotly_chart(fig_types, use_container_width=True)

        with col_tab:
            df_tab = df_types[["label","nb_jours"]].rename(columns={
                "label":"Type","nb_jours":"Jours"
            })
            st.dataframe(df_tab, use_container_width=True, hide_index=True)

        download_buttons(
            df_tab,
            f"absences_types_{sel_annee}_{sel_mois:02d}",
            "Répartition absences"
        )

# ════════════════════════════════════════════════════════════════════════════
# PAGE : FICHE EMPLOYÉ
# ════════════════════════════════════════════════════════════════════════════
elif page == "👤 Fiche employé":
    st.title("👤 Fiche employé")

    employes = db.list_employes()
    if not employes:
        st.warning("Aucun employé en base.")
        st.stop()

    opts = {f"{e['nom']} [{e['matricule']}]": e["matricule"] for e in employes}
    choix = st.selectbox("Sélectionner un employé", list(opts.keys()))
    mat   = opts[choix]

    historique = db.get_historique_employe(mat)
    if not historique:
        st.info("Aucun historique disponible.")
        st.stop()

    df_h = pd.DataFrame(historique)
    df_h["Période"] = df_h.apply(lambda r: f"{MOIS_FR[int(r['mois'])]} {int(r['annee'])}", axis=1)

    emp_info = next(e for e in employes if e["matricule"]==mat)
    st.subheader(f"{emp_info['nom']} — {emp_info.get('dept_nom','')}")
    st.caption(f"Matricule : {mat}")

    # KPIs avec delta si plusieurs mois
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("📅 Mois de données",   len(df_h))
    c2.metric("✅ Présence moyenne",  f"{df_h['taux_presence'].mean():.1f}%")
    c3.metric("❌ Absence moyenne",   f"{df_h['taux_absenteisme'].mean():.1f}%")
    c4.metric("⏱️ Total retards",     f"{int(df_h['total_retard_min'].sum())} min"
              + (f" / {int(df_h['nb_retards'].sum())} fois" if "nb_retards" in df_h.columns else ""))
    st.divider()

    if len(df_h) == 1:
        # Mois unique : anneau présence/absence + barre retard
        row = df_h.iloc[0]
        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown("**Présence vs Absence**")
            fig_donut = go.Figure(go.Pie(
                labels=["Présent", "Absent"],
                values=[row["jours_presents"], row["jours_absents"]],
                hole=0.55,
                marker_colors=["#2E75B6","#C00000"],
                textinfo="label+value+percent",
                hovertemplate="%{label} : %{value} jours (%{percent})<extra></extra>",
            ))
            fig_donut.add_annotation(
                text=f"{row['taux_presence']:.0f}%<br><span style='font-size:11px'>présence</span>",
                x=0.5, y=0.5, showarrow=False, font=dict(size=18, color="#2E75B6"),
            )
            fig_donut.update_layout(height=280, paper_bgcolor="rgba(0,0,0,0)",
                                    margin=dict(l=0,r=0,t=10,b=10), showlegend=False)
            st.plotly_chart(fig_donut, use_container_width=True)

        with col_b:
            st.markdown("**Répartition des jours**")
            categories = ["Présents", "Absents", "Retards"]
            values     = [int(row["jours_presents"]), int(row["jours_absents"]),
                          int(row.get("nb_retards", 0))]
            colors     = ["#2E75B6","#C00000","#FF8C00"]
            fig_bar = go.Figure(go.Bar(
                x=categories, y=values,
                marker_color=colors,
                text=values, textposition="outside",
            ))
            fig_bar.update_layout(height=280, plot_bgcolor="#FAFBFC",
                                  paper_bgcolor="rgba(0,0,0,0)",
                                  yaxis=dict(showgrid=True, gridcolor="#EEE"),
                                  margin=dict(l=10,r=10,t=10,b=30), showlegend=False)
            st.plotly_chart(fig_bar, use_container_width=True)

    else:
        # Plusieurs mois : area présence + barres retards côte à côte
        col_a, col_b = st.columns([3, 2])
        with col_a:
            st.markdown("**Évolution du taux de présence**")
            fig_area = go.Figure()
            fig_area.add_trace(go.Scatter(
                x=df_h["Période"], y=df_h["taux_presence"],
                fill="tozeroy", fillcolor="rgba(46,117,182,0.18)",
                line=dict(color="#2E75B6", width=2.5),
                mode="lines+markers+text",
                text=[f"{v:.0f}%" for v in df_h["taux_presence"]],
                textposition="top center",
                name="% Présence",
            ))
            fig_area.add_trace(go.Scatter(
                x=df_h["Période"], y=df_h["taux_absenteisme"],
                fill="tozeroy", fillcolor="rgba(192,0,0,0.10)",
                line=dict(color="#C00000", width=1.5, dash="dot"),
                mode="lines+markers",
                name="% Absence",
            ))
            fig_area.add_hline(y=SEUIL_PRESENCE, line_dash="dash", line_color="#375623",
                               annotation_text=f"Objectif {SEUIL_PRESENCE}%")
            fig_area.update_layout(
                height=310, plot_bgcolor="#FAFBFC", paper_bgcolor="rgba(0,0,0,0)",
                yaxis=dict(range=[0,110], ticksuffix="%"),
                legend=dict(orientation="h", y=1.12),
                margin=dict(l=10,r=60,t=30,b=30),
            )
            st.plotly_chart(fig_area, use_container_width=True)

        with col_b:
            st.markdown("**Retards par mois (min cumulées)**")
            fig_ret = go.Figure(go.Bar(
                x=df_h["Période"], y=df_h["total_retard_min"],
                marker_color=[
                    "#C00000" if v > 60 else "#FF8C00" if v > 0 else "#C6EFCE"
                    for v in df_h["total_retard_min"]
                ],
                text=df_h["total_retard_min"].apply(
                    lambda v: f"{v} min" if v > 0 else "0"),
                textposition="outside",
            ))
            fig_ret.update_layout(
                height=310, plot_bgcolor="#FAFBFC", paper_bgcolor="rgba(0,0,0,0)",
                yaxis=dict(showgrid=True, gridcolor="#EEE"),
                margin=dict(l=10,r=10,t=10,b=60), showlegend=False,
                xaxis_tickangle=-30,
            )
            st.plotly_chart(fig_ret, use_container_width=True)

    # Tableau historique
    df_show = df_h[["Période","jours_ouvres","jours_presents","jours_absents",
                     "taux_presence","nb_retards","total_retard_min"]].rename(columns={
        "jours_ouvres":"Jours ouvrés","jours_presents":"Présents","jours_absents":"Absents",
        "taux_presence":"% Présence","nb_retards":"Nb retards","total_retard_min":"Retard cumulé (min)"
    })
    st.dataframe(
        df_show.style
            .background_gradient(subset=["% Présence"], cmap="RdYlGn")
            .background_gradient(subset=["Retard cumulé (min)"], cmap="Reds")
            .format({"% Présence":"{:.1f}%"}),
        use_container_width=True, hide_index=True,
    )
    download_buttons(df_show, f"fiche_{mat}", f"Fiche {emp_info['nom']}")

    # ── Calendrier mensuel ────────────────────────────────────────────────────
    st.divider()
    st.subheader("📅 Calendrier mensuel")

    # Sélecteur de mois pour le calendrier
    periodes_emp = [(int(r["annee"]), int(r["mois"])) for _, r in df_h.iterrows()]
    opts_cal = [f"{MOIS_FR[m]} {a}" for a, m in periodes_emp]
    choix_cal = st.selectbox("Mois à afficher", opts_cal, index=len(opts_cal)-1, key="cal_mois")
    idx_cal   = opts_cal.index(choix_cal)
    cal_annee, cal_mois = periodes_emp[idx_cal]

    pointages = db.get_presences_employe_par_matricule(mat, cal_annee, cal_mois)

    if pointages:
        # Construire une grille 7 colonnes (Lun-Dim)
        import calendar
        cal_obj   = calendar.monthcalendar(cal_annee, cal_mois)
        jours_sem = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]

        # Map jour_num → pointage
        map_jour  = {p["jour"]: p for p in pointages}

        def _cell_html(jour_num):
            if jour_num == 0:
                return "<td style='background:#F8F9FA;border:1px solid #DDD;width:48px;height:48px;'></td>"
            p = map_jour.get(jour_num)
            if not p:
                # week-end ou hors période
                return (f"<td style='background:#F0F0F0;border:1px solid #DDD;text-align:center;"
                        f"width:48px;height:48px;font-size:11px;color:#AAA;'>{jour_num}</td>")
            s = p["statut"]
            if s == "absent":
                bg, tc = "#FFC7CE", "#C00000"
            elif s == "present" and p["retard_min"] > 0:
                bg, tc = "#FFEB9C", "#7F6000"
            elif s == "present":
                bg, tc = "#C6EFCE", "#375623"
            else:
                bg, tc = "#F0F0F0", "#888"
            arr = p["heure_arrivee"] or ""
            ret = f"+{p['retard_min']}m" if p["retard_min"] > 0 else ""
            return (
                f"<td style='background:{bg};border:1px solid #DDD;text-align:center;"
                f"width:48px;height:48px;vertical-align:top;padding:3px;'>"
                f"<span style='font-weight:700;color:{tc};font-size:13px;'>{jour_num}</span><br>"
                f"<span style='font-size:9px;color:{tc};'>{arr}</span>"
                f"<span style='font-size:9px;color:#C00000;'>{ret}</span>"
                f"</td>"
            )

        # En-tête
        html = "<table style='border-collapse:collapse;font-family:sans-serif;'><tr>"
        for j in jours_sem:
            bg_h = "#F0F0F0" if j in ("Sam", "Dim") else "#2E75B6"
            tc_h = "#888"    if j in ("Sam", "Dim") else "white"
            html += (f"<th style='background:{bg_h};color:{tc_h};width:48px;padding:6px;"
                     f"text-align:center;border:1px solid #DDD;font-size:11px;'>{j}</th>")
        html += "</tr>"

        for semaine in cal_obj:
            html += "<tr>"
            for jour_num in semaine:
                html += _cell_html(jour_num)
            html += "</tr>"

        html += "</table>"

        # Légende
        legende = (
            "<div style='margin-top:8px;font-size:11px;font-family:sans-serif;'>"
            "<span style='background:#C6EFCE;padding:2px 8px;margin-right:8px;border-radius:3px;'>✅ Présent</span>"
            "<span style='background:#FFEB9C;padding:2px 8px;margin-right:8px;border-radius:3px;'>⚠️ Retard</span>"
            "<span style='background:#FFC7CE;padding:2px 8px;margin-right:8px;border-radius:3px;'>❌ Absent</span>"
            "<span style='background:#F0F0F0;padding:2px 8px;border-radius:3px;'>— Week-end</span>"
            "</div>"
        )
        st.markdown(html + legende, unsafe_allow_html=True)
    else:
        st.info("Aucun pointage disponible pour ce mois.")

# ════════════════════════════════════════════════════════════════════════════
# PAGE : ÉVOLUTION MENSUELLE
# ════════════════════════════════════════════════════════════════════════════
elif page == "📈 Évolution mensuelle":
    st.title("📈 Évolution mensuelle — Tous départements")

    periodes = db.list_periodes()
    if not periodes:
        st.warning("Aucune donnée importée.")
        st.stop()

    # Construire df global toutes périodes
    all_rows = []
    for p in periodes:
        rows = db.get_recaps_mois(p["annee"], p["mois"])
        for r in rows:
            r["periode_label"] = f"{MOIS_FR[p['mois']]} {p['annee']}"
            r["annee"] = p["annee"]
            r["mois_num"] = p["mois"]
        all_rows.extend(rows)

    if not all_rows:
        st.warning("Données insuffisantes.")
        st.stop()

    df_all = pd.DataFrame(all_rows)
    df_all["sort_key"] = df_all["annee"]*100 + df_all["mois_num"]
    df_all = df_all.sort_values("sort_key")

    # Agrégation mensuelle
    df_mois = df_all.groupby(["sort_key","periode_label","annee","mois_num"]).agg(
        taux_presence=("taux_presence","mean"),
        taux_absenteisme=("taux_absenteisme","mean"),
        nb_employes=("employe_nom","count"),
        total_presents=("jours_presents","sum"),
        total_absents=("jours_absents","sum"),
        total_retards=("nb_retards","sum"),
        total_retard_min=("total_retard_min","sum"),
    ).reset_index().sort_values("sort_key")

    # ── KPIs comparatifs (dernier mois vs avant-dernier) ──────────────────────
    if len(df_mois) >= 2:
        last = df_mois.iloc[-1]
        prev = df_mois.iloc[-2]
        k1,k2,k3,k4 = st.columns(4)
        k1.metric(f"✅ Présence — {last['periode_label']}",
                  f"{last['taux_presence']:.1f}%",
                  delta=f"{last['taux_presence']-prev['taux_presence']:+.1f}% vs {prev['periode_label']}",
                  delta_color="normal")
        k2.metric(f"❌ Absentéisme",
                  f"{last['taux_absenteisme']:.1f}%",
                  delta=f"{last['taux_absenteisme']-prev['taux_absenteisme']:+.1f}%",
                  delta_color="inverse")
        k3.metric("⚠️ Retards (occurrences)",
                  int(last["total_retards"]),
                  delta=f"{int(last['total_retards']-prev['total_retards']):+d}",
                  delta_color="inverse")
        k4.metric("⏱️ Minutes de retard",
                  int(last["total_retard_min"]),
                  delta=f"{int(last['total_retard_min']-prev['total_retard_min']):+d} min",
                  delta_color="inverse")
        st.divider()
    elif len(df_mois) == 1:
        last = df_mois.iloc[0]
        k1,k2,k3,k4 = st.columns(4)
        k1.metric("✅ Taux de présence",   f"{last['taux_presence']:.1f}%")
        k2.metric("❌ Absentéisme",        f"{last['taux_absenteisme']:.1f}%")
        k3.metric("⚠️ Nb retards",         int(last["total_retards"]))
        k4.metric("⏱️ Minutes de retard",  int(last["total_retard_min"]))
        st.divider()

    # ── Graphique 1 : barres 100% horizontales présents / absents par mois ───
    st.subheader("Répartition Présents / Absents par mois")
    _total = df_mois["total_presents"] + df_mois["total_absents"]
    _pct_p = (df_mois["total_presents"] / _total * 100).round(1)
    _pct_a = (df_mois["total_absents"]  / _total * 100).round(1)

    fig_100 = go.Figure()
    fig_100.add_trace(go.Bar(
        name="Présents",
        y=df_mois["periode_label"],
        x=_pct_p,
        orientation="h",
        marker_color="#2E75B6",
        text=_pct_p.apply(lambda v: f"{v:.1f}%"),
        textposition="inside",
        textfont=dict(color="white", size=12),
        customdata=df_mois["total_presents"],
        hovertemplate="%{y}<br>Présents : %{customdata} j (%{x:.1f}%)<extra></extra>",
    ))
    fig_100.add_trace(go.Bar(
        name="Absents",
        y=df_mois["periode_label"],
        x=_pct_a,
        orientation="h",
        marker_color="#C00000",
        text=_pct_a.apply(lambda v: f"{v:.1f}%" if v >= 5 else ""),
        textposition="inside",
        textfont=dict(color="white", size=12),
        customdata=df_mois["total_absents"],
        hovertemplate="%{y}<br>Absents : %{customdata} j (%{x:.1f}%)<extra></extra>",
    ))
    fig_100.add_vline(x=SEUIL_PRESENCE, line_dash="dash", line_color="#375623",
                      annotation_text=f"Objectif {SEUIL_PRESENCE}%", annotation_position="top right",
                      annotation_font=dict(color="#375623", size=11))
    fig_100.update_layout(
        barmode="stack",
        height=max(220, len(df_mois) * 52),
        plot_bgcolor="#FAFBFC", paper_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(range=[0, 100], ticksuffix="%", gridcolor="#DDD", showgrid=True),
        yaxis=dict(showgrid=False, autorange="reversed"),
        legend=dict(orientation="h", y=1.08, x=0),
        margin=dict(l=10, r=80, t=30, b=30),
    )
    st.plotly_chart(fig_100, use_container_width=True)
    st.caption("Chaque barre = 100 % des jours travaillés du mois · Ligne = objectif présence 70 %")

    # ── Graphique 2 : absences + retards côte à côte ──────────────────────────
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Jours d'absence par mois")
        fig_abs = go.Figure(go.Bar(
            x=df_mois["periode_label"], y=df_mois["total_absents"],
            marker_color=[
                "#C00000" if v > df_mois["total_absents"].mean()*1.3
                else "#FF8C00" if v > df_mois["total_absents"].mean()*0.7
                else "#2E75B6"
                for v in df_mois["total_absents"]
            ],
            text=df_mois["total_absents"].apply(lambda v: f"{v:.0f} j"),
            textposition="outside",
        ))
        fig_abs.update_layout(
            height=290, plot_bgcolor="#FAFBFC", paper_bgcolor="rgba(0,0,0,0)",
            yaxis=dict(gridcolor="#EEE"),
            margin=dict(l=10,r=10,t=10,b=50),
            xaxis_tickangle=-30, showlegend=False,
        )
        st.plotly_chart(fig_abs, use_container_width=True)
        st.caption("🔴 Au-dessus de la moyenne  🟡 Dans la moyenne  🔵 Bien en dessous")

    with c2:
        st.subheader("Minutes de retard cumulées par mois")
        fig_ret2 = go.Figure(go.Bar(
            x=df_mois["periode_label"], y=df_mois["total_retard_min"],
            marker_color=[
                "#C00000" if v > 120 else "#FF8C00" if v > 30 else "#C6EFCE"
                for v in df_mois["total_retard_min"]
            ],
            text=df_mois["total_retard_min"].apply(
                lambda v: f"{v//60}h{v%60:02d}" if v >= 60 else f"{v} min"),
            textposition="outside",
        ))
        fig_ret2.update_layout(
            height=290, plot_bgcolor="#FAFBFC", paper_bgcolor="rgba(0,0,0,0)",
            yaxis=dict(gridcolor="#EEE"),
            margin=dict(l=10,r=10,t=10,b=50),
            xaxis_tickangle=-30, showlegend=False,
        )
        st.plotly_chart(fig_ret2, use_container_width=True)
        st.caption("🔴 >2h  🟡 30–120 min  🟢 <30 min")

    # ── Évolution par département si plusieurs ────────────────────────────────
    depts = df_all["dept_code"].unique()
    if len(depts) > 1:
        st.subheader("Comparaison des départements dans le temps")
        df_dept_mois = df_all.groupby(["sort_key","periode_label","dept_code"]).agg(
            taux_presence=("taux_presence","mean"),
            total_retard_min=("total_retard_min","sum"),
        ).reset_index().sort_values("sort_key")

        tab_pres, tab_ret = st.tabs(["Taux de présence", "Minutes de retard"])
        with tab_pres:
            fig_dp = px.line(df_dept_mois, x="periode_label", y="taux_presence",
                             color="dept_code", markers=True,
                             labels={"periode_label":"Mois","taux_presence":"% Présence","dept_code":"Dept"})
            fig_dp.add_hline(y=SEUIL_PRESENCE, line_dash="dash", line_color="#375623",
                             annotation_text=f"Objectif {SEUIL_PRESENCE}%")
            fig_dp.update_layout(height=320, plot_bgcolor="#FAFBFC",
                                 paper_bgcolor="rgba(0,0,0,0)",
                                 yaxis=dict(range=[0,105], ticksuffix="%"))
            st.plotly_chart(fig_dp, use_container_width=True)
        with tab_ret:
            fig_dr = px.bar(df_dept_mois, x="periode_label", y="total_retard_min",
                            color="dept_code", barmode="group",
                            labels={"periode_label":"Mois","total_retard_min":"Minutes","dept_code":"Dept"})
            fig_dr.update_layout(height=320, plot_bgcolor="#FAFBFC",
                                 paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_dr, use_container_width=True)

    # ── Tableau récapitulatif ─────────────────────────────────────────────────
    st.divider()
    st.subheader("Récapitulatif mensuel")
    df_exp = df_mois[["periode_label","taux_presence","taux_absenteisme",
                       "nb_employes","total_absents","total_retards","total_retard_min"]].rename(columns={
        "periode_label":"Période","taux_presence":"% Présence moy",
        "taux_absenteisme":"% Absence moy","nb_employes":"Nb employés",
        "total_absents":"Jours absents","total_retards":"Nb retards",
        "total_retard_min":"Min retard total",
    })
    df_exp["Min retard total"] = df_exp["Min retard total"].apply(
        lambda v: f"{int(v)//60}h{int(v)%60:02d}" if v >= 60 else f"{int(v)} min"
    )
    st.dataframe(
        df_exp.style
            .background_gradient(subset=["% Présence moy"], cmap="RdYlGn")
            .background_gradient(subset=["% Absence moy"], cmap="RdYlGn_r")
            .format({"% Présence moy":"{:.1f}%","% Absence moy":"{:.1f}%"}),
        use_container_width=True, hide_index=True,
    )
    download_buttons(
        df_mois[["periode_label","taux_presence","taux_absenteisme",
                 "nb_employes","total_absents","total_retards","total_retard_min"]].rename(columns={
            "periode_label":"Période","taux_presence":"% Présence moy",
            "taux_absenteisme":"% Absence moy","nb_employes":"Nb employés",
            "total_absents":"Jours absents","total_retards":"Nb retards",
            "total_retard_min":"Min retard total",
        }),
        "evolution_mensuelle", "Évolution mensuelle",
    )

    # ── Export multi-mois détaillé (tous employés) ────────────────────────────
    st.divider()
    st.subheader("📦 Export multi-mois — détail par employé")
    st.caption("Exporte un fichier unique avec toutes les lignes employé sur la plage de mois choisie.")

    _periodes_sorted = sorted(db.list_periodes(), key=lambda p: p["annee"]*100 + p["mois"])
    if _periodes_sorted:
        _opts_p = [f"{MOIS_FR[int(p['mois'])]} {p['annee']}" for p in _periodes_sorted]
        _opts_p_uniq = list(dict.fromkeys(_opts_p))

        exp_col1, exp_col2 = st.columns(2)
        exp_debut = exp_col1.selectbox("De", _opts_p_uniq, index=0, key="exp_debut")
        exp_fin   = exp_col2.selectbox("À",  _opts_p_uniq, index=len(_opts_p_uniq)-1, key="exp_fin")

        _idx_debut = _opts_p_uniq.index(exp_debut)
        _idx_fin   = _opts_p_uniq.index(exp_fin)
        if _idx_debut > _idx_fin:
            st.warning("La date de début doit être antérieure à la date de fin.")
        else:
            def _parse_label(lbl):
                parts = lbl.rsplit(" ", 1)
                return int(parts[1]), MOIS_FR.index(parts[0])

            _ad, _md = _parse_label(exp_debut)
            _af, _mf = _parse_label(exp_fin)
            _rows_multi = db.get_recaps_plage(_ad, _md, _af, _mf)

            if _rows_multi:
                _df_multi = pd.DataFrame(_rows_multi)
                _df_multi["Période"] = _df_multi.apply(
                    lambda r: f"{MOIS_FR[int(r['mois'])]} {int(r['annee'])}", axis=1)
                _df_export = _df_multi[[
                    "Période","dept_code","dept_nom","employe_nom","matricule",
                    "jours_ouvres","jours_presents","jours_absents",
                    "taux_presence","taux_absenteisme",
                    "nb_retards","total_retard_min","moy_retard_min","max_retard_min",
                    "heures_requises","heures_reelles",
                ]].rename(columns={
                    "dept_code":"Code dept","dept_nom":"Département","employe_nom":"Nom","matricule":"Matricule",
                    "jours_ouvres":"Jours ouvrés","jours_presents":"Présents","jours_absents":"Absents",
                    "taux_presence":"% Présence","taux_absenteisme":"% Absence",
                    "nb_retards":"Nb retards","total_retard_min":"Total retard (min)",
                    "moy_retard_min":"Moy retard (min)","max_retard_min":"Max retard (min)",
                    "heures_requises":"H. requises","heures_reelles":"H. réelles",
                })
                st.info(f"{len(_df_export)} lignes sur {_idx_fin - _idx_debut + 1} mois — {exp_debut} → {exp_fin}")
                download_buttons(_df_export,
                                 f"export_{_ad}{_md:02d}_{_af}{_mf:02d}",
                                 "Export multi-mois")
            else:
                st.info("Aucune donnée sur cette plage.")

# ════════════════════════════════════════════════════════════════════════════
# PAGE : PARAMÈTRES
# ════════════════════════════════════════════════════════════════════════════
elif page == "⚙️ Paramètres":
    st.title("⚙️ Paramètres")

    # ── Heure de début officielle ─────────────────────────────────────────────
    st.subheader("Heure de début officielle")
    st.info(
        "Cette heure sert à calculer les retards. "
        "Si vous changez l'heure, cliquez **Recalculer** pour mettre à jour toutes les données."
    )

    heure_actuelle = db.get_heure_debut()
    heure_input = st.text_input(
        "Heure de début (format HH:MM)",
        value=heure_actuelle,
        placeholder="09:30",
    )

    heure_valide = False
    try:
        hh, mm = heure_input.split(":")
        if 0 <= int(hh) <= 23 and 0 <= int(mm) <= 59:
            heure_valide = True
    except Exception:
        pass

    if not heure_valide and heure_input:
        st.warning("Format invalide. Utilisez HH:MM (ex: 09:30)")

    col_btn, _ = st.columns([1, 3])
    with col_btn:
        recalc = st.button(
            "🔄 Recalculer tous les retards",
            type="primary",
            disabled=not heure_valide,
        )

    if recalc and heure_valide:
        with st.spinner("Recalcul en cours…"):
            n = db.recalculer_retards(heure_input)
        st.success(f"Retards recalculés pour {n} combinaisons employé/période avec l'heure **{heure_input}**.")
        st.balloons()

    st.divider()

    # ── Seuils d'alerte RH ────────────────────────────────────────────────────
    st.subheader("Seuils d'alerte RH")
    st.info("Ces seuils déterminent les couleurs et alertes dans tous les graphiques et rapports PDF.")

    col_s1, col_s2 = st.columns(2)
    seuil_pres_actuel = db.get_seuil_presence()
    seuil_ret_actuel  = db.get_seuil_retard()

    seuil_pres_input = col_s1.number_input(
        "Seuil présence objectif (%)",
        min_value=1, max_value=100,
        value=seuil_pres_actuel,
        help="En-dessous de ce seuil, l'employé est signalé (orange). Défaut : 70 %",
    )
    seuil_ret_input = col_s2.number_input(
        "Seuil retards répétés (occurrences)",
        min_value=1, max_value=30,
        value=seuil_ret_actuel,
        help="À partir de ce nombre de retards, l'employé est signalé. Défaut : 3",
    )

    if st.button("💾 Sauvegarder les seuils", type="primary"):
        db.set_seuil_presence(int(seuil_pres_input))
        db.set_seuil_retard(int(seuil_ret_input))
        st.success(f"Seuils mis à jour : présence **{seuil_pres_input} %**, retards **{seuil_ret_input} occ.**")
        st.rerun()

    st.divider()

    # ── Informations base de données ──────────────────────────────────────────
    st.subheader("Informations sur la base de données")

    try:
        stats = db.get_db_stats()
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("🏢 Départements",    stats["nb_depts"])
        c2.metric("👥 Employés actifs", stats["nb_employes"])
        c3.metric("📅 Périodes",        stats["nb_periodes"])
        c4.metric("📋 Pointages",       stats["nb_pointages"])
        c5.metric("💾 Taille DB",       f"{stats['taille_mo']:.2f} Mo")
    except Exception as e:
        st.error(f"Erreur lecture base : {e}")

    st.divider()

    # ── Gestion des départements ───────────────────────────────────────────────
    st.subheader("Départements enregistrés")
    depts = db.list_departements()
    if depts:
        df_depts = pd.DataFrame(depts)[["code","nom","actif"]].rename(columns={
            "code":"Code","nom":"Nom","actif":"Actif"
        })
        st.dataframe(df_depts, use_container_width=True, hide_index=True)
    else:
        st.info("Aucun département enregistré. Importez des fichiers pour en créer.")

    st.divider()

    # ── Suppression d'une période ─────────────────────────────────────────────
    st.subheader("🗑️ Supprimer une période importée")
    st.warning("Cette action supprime définitivement toutes les présences et récaps de la période choisie. Un backup est créé automatiquement avant la suppression.")

    periodes_all = db.list_periodes()
    if periodes_all:
        opts_suppr = {
            f"{MOIS_FR[int(p['mois'])]} {p['annee']} — {p['dept_code']}": p
            for p in periodes_all
        }
        choix_suppr = st.selectbox("Période à supprimer", list(opts_suppr.keys()), key="suppr_periode")
        p_sel = opts_suppr[choix_suppr]

        confirm_suppr = st.checkbox(f"Je confirme vouloir supprimer **{choix_suppr}**", key="confirm_suppr")
        if st.button("🗑️ Supprimer cette période", type="primary", disabled=not confirm_suppr):
            backup_path = db.backup_db()
            try:
                db.delete_periode(p_sel["annee"], p_sel["mois"], p_sel["dept_code"])
                st.success(f"Période **{choix_suppr}** supprimée. Backup : `{backup_path}`")
                st.rerun()
            except Exception as e:
                st.error(f"Erreur lors de la suppression : {e}")
    else:
        st.info("Aucune période importée.")

    st.divider()

    # ── Gestion des employés ──────────────────────────────────────────────────
    st.subheader("👤 Gestion des employés")
    all_employes = db.list_employes.__wrapped__(None) if hasattr(db.list_employes, "__wrapped__") else None

    # On récupère tous les employés (actifs et inactifs) directement
    import sqlite3 as _sqlite3
    with db.get_conn() as _conn:
        _all_emps = [dict(r) for r in _conn.execute(
            "SELECT e.matricule, e.nom, d.code as dept_code, e.actif "
            "FROM employes e JOIN departements d ON d.id=e.departement_id "
            "ORDER BY d.code, e.nom"
        ).fetchall()]

    if _all_emps:
        df_emps = pd.DataFrame(_all_emps)
        df_emps["Statut"] = df_emps["actif"].map({1: "✅ Actif", 0: "❌ Inactif"})
        st.dataframe(
            df_emps[["matricule","nom","dept_code","Statut"]].rename(columns={
                "matricule":"Matricule","nom":"Nom","dept_code":"Dept"
            }),
            use_container_width=True, hide_index=True
        )

        col_emp1, col_emp2 = st.columns(2)
        with col_emp1:
            actifs = [e for e in _all_emps if e["actif"] == 1]
            if actifs:
                opts_desact = {f"{e['nom']} [{e['matricule']}]": e["matricule"] for e in actifs}
                choix_desact = st.selectbox("Désactiver un employé (parti)", list(opts_desact.keys()), key="desact_emp")
                if st.button("❌ Désactiver", key="btn_desact"):
                    db.desactiver_employe(opts_desact[choix_desact])
                    st.success(f"Employé **{choix_desact}** désactivé.")
                    st.rerun()

        with col_emp2:
            inactifs = [e for e in _all_emps if e["actif"] == 0]
            if inactifs:
                opts_react = {f"{e['nom']} [{e['matricule']}]": e["matricule"] for e in inactifs}
                choix_react = st.selectbox("Réactiver un employé", list(opts_react.keys()), key="react_emp")
                if st.button("✅ Réactiver", key="btn_react"):
                    db.reactiver_employe(opts_react[choix_react])
                    st.success(f"Employé **{choix_react}** réactivé.")
                    st.rerun()
    else:
        st.info("Aucun employé en base.")
