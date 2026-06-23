"""
Génération PDF — Rapport mensuel de présence RH
ReportLab uniquement, sans dépendance externe.
"""
import io
from datetime import date
import db as _db

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame,
    Paragraph, Spacer, Table, TableStyle,
    HRFlowable, PageBreak, KeepTogether,
)
from reportlab.graphics.shapes import Drawing, Line
from reportlab.graphics.charts.barcharts import HorizontalBarChart
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics import renderPDF

# ── Dimensions page ────────────────────────────────────────────────────────────
PAGE_W, PAGE_H = A4
MARGIN_L  = 1.5 * cm
MARGIN_R  = 1.5 * cm
MARGIN_T  = 2.1 * cm   # doit laisser place au bandeau header
MARGIN_B  = 1.7 * cm   # doit laisser place au footer
CONTENT_W = PAGE_W - MARGIN_L - MARGIN_R
HDR_H     = 1.25 * cm
FTR_Y     = 0.85 * cm

# ── Palette ────────────────────────────────────────────────────────────────────
BLEU      = colors.HexColor("#2E75B6")
BLEU_D    = colors.HexColor("#1A4F8A")
BLEU_C    = colors.HexColor("#DBEAFE")
ROUGE     = colors.HexColor("#C00000")
ROUGE_C   = colors.HexColor("#FFC7CE")
ORANGE    = colors.HexColor("#FF8C00")
ORANGE_C  = colors.HexColor("#FFEB9C")
VERT      = colors.HexColor("#375623")
VERT_C    = colors.HexColor("#E2EFDA")
GRIS      = colors.HexColor("#F7F7F7")
GRIS_B    = colors.HexColor("#DDDDDD")
GRIS_TXT  = colors.HexColor("#666666")
NOIR      = colors.HexColor("#1A1A1A")

MOIS_FR = ["","Janvier","Fevrier","Mars","Avril","Mai","Juin",
           "Juillet","Aout","Septembre","Octobre","Novembre","Decembre"]

LABELS_TYPE_ABS = {
    "CP":           "Conge paye",
    "maladie":      "Arret maladie",
    "injustifiee":  "Absence injustifiee",
    "RTT":          "RTT",
    "mission":      "Mission / deplacement",
    "autre":        "Autre",
    "non_qualifiee":"Non qualifiee",
}
COULEURS_TYPE_ABS = {
    "CP":           BLEU,
    "maladie":      ORANGE,
    "injustifiee":  ROUGE,
    "RTT":          VERT,
    "mission":      colors.HexColor("#7030A0"),
    "autre":        colors.HexColor("#808080"),
    "non_qualifiee":GRIS_B,
}


# ── Utilitaire ─────────────────────────────────────────────────────────────────
def _fmt_min(m: int) -> str:
    m = int(m)
    if m >= 60:
        return f"{m // 60}h{m % 60:02d}"
    return f"{m} min"


# ── Template de page (header + footer sur chaque page) ────────────────────────
def _make_doc(buf, doc_title: str, periode_str: str, titre_dept_str: str):

    def _draw_page(canv, doc):
        canv.saveState()

        # Bandeau header
        canv.setFillColor(BLEU_D)
        canv.rect(0, PAGE_H - HDR_H, PAGE_W, HDR_H, fill=1, stroke=0)
        canv.setFillColor(colors.white)
        canv.setFont("Helvetica-Bold", 8.5)
        canv.drawString(MARGIN_L, PAGE_H - HDR_H * 0.63,
                        "RAPPORT MENSUEL DE PRESENCE RH")
        canv.setFont("Helvetica", 8)
        canv.drawRightString(PAGE_W - MARGIN_R, PAGE_H - HDR_H * 0.63,
                             f"{titre_dept_str}  |  {periode_str}")

        # Filet footer
        canv.setStrokeColor(GRIS_B)
        canv.setLineWidth(0.5)
        canv.line(MARGIN_L, FTR_Y + 0.38*cm, PAGE_W - MARGIN_R, FTR_Y + 0.38*cm)
        # Texte footer
        canv.setFillColor(GRIS_TXT)
        canv.setFont("Helvetica", 7)
        canv.drawString(MARGIN_L, FTR_Y, "CONFIDENTIEL — Usage interne RH")
        canv.drawCentredString(PAGE_W / 2, FTR_Y,
                               f"{titre_dept_str}  —  {periode_str}")
        canv.drawRightString(PAGE_W - MARGIN_R, FTR_Y, f"Page {doc.page}")
        canv.restoreState()

    frame = Frame(
        MARGIN_L, MARGIN_B, CONTENT_W,
        PAGE_H - MARGIN_T - MARGIN_B,
        id="main", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0,
    )
    template = PageTemplate(id="main", frames=[frame], onPage=_draw_page)
    return BaseDocTemplate(
        buf, pagesize=A4, pageTemplates=[template],
        title=doc_title, author="GDP — Gestion des Presences RH",
    )


# ── Styles ─────────────────────────────────────────────────────────────────────
def _styles():
    s = {}
    s["titre"]   = ParagraphStyle("titre",   fontName="Helvetica-Bold",
                                  fontSize=20, leading=24, textColor=BLEU,
                                  alignment=TA_CENTER)
    s["sous"]    = ParagraphStyle("sous",    fontName="Helvetica",
                                  fontSize=11, leading=14, textColor=GRIS_TXT,
                                  alignment=TA_CENTER)
    s["date"]    = ParagraphStyle("date",    fontName="Helvetica",
                                  fontSize=8,  leading=10, textColor=GRIS_TXT,
                                  alignment=TA_CENTER)
    s["section"] = ParagraphStyle("section", fontName="Helvetica-Bold",
                                  fontSize=11, leading=14, textColor=BLEU)
    s["normal"]  = ParagraphStyle("normal",  fontName="Helvetica",
                                  fontSize=9,  leading=12, textColor=NOIR)
    s["small"]   = ParagraphStyle("small",   fontName="Helvetica",
                                  fontSize=7.5,leading=10, textColor=GRIS_TXT)
    s["alerte"]  = ParagraphStyle("alerte",  fontName="Helvetica-Bold",
                                  fontSize=9,  leading=12, textColor=ROUGE)
    s["kpi_val"] = ParagraphStyle("kpi_val", fontName="Helvetica-Bold",
                                  fontSize=17, leading=20, textColor=NOIR,
                                  alignment=TA_CENTER)
    s["kpi_lbl"] = ParagraphStyle("kpi_lbl", fontName="Helvetica",
                                  fontSize=7.5,leading=10, textColor=GRIS_TXT,
                                  alignment=TA_CENTER)
    s["nom_emp"] = ParagraphStyle("nom_emp", fontName="Helvetica",
                                  fontSize=7.5,leading=10, textColor=NOIR,
                                  alignment=TA_LEFT)
    return s


# ── Blocs réutilisables ────────────────────────────────────────────────────────
def _section_block(title, S, accent_color=BLEU):
    """Titre de section avec barre d'accent a gauche et fond gris."""
    inner = Table(
        [[Paragraph(title, S["section"])]],
        colWidths=[CONTENT_W - 0.45*cm],
    )
    inner.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,-1), GRIS),
        ("LEFTPADDING",   (0,0), (-1,-1), 8),
        ("RIGHTPADDING",  (0,0), (-1,-1), 6),
        ("TOPPADDING",    (0,0), (-1,-1), 6),
        ("BOTTOMPADDING", (0,0), (-1,-1), 6),
    ]))
    outer = Table([[Spacer(0.45*cm, 0.45*cm), inner]],
                  colWidths=[0.45*cm, CONTENT_W - 0.45*cm])
    outer.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (0,-1), accent_color),
        ("TOPPADDING",    (0,0), (-1,-1), 0),
        ("BOTTOMPADDING", (0,0), (-1,-1), 0),
        ("LEFTPADDING",   (0,0), (-1,-1), 0),
        ("RIGHTPADDING",  (0,0), (-1,-1), 0),
    ]))
    return outer


def _kpi_table(kpis, S):
    """kpis = [(label, valeur, couleur_fond), ...]"""
    n = len(kpis)
    col_w = CONTENT_W / n
    data = [
        [Paragraph(f"<b>{v}</b>", S["kpi_val"]) for _, v, _ in kpis],
        [Paragraph(l, S["kpi_lbl"]) for l, _, _ in kpis],
    ]
    ts = TableStyle([
        ("VALIGN",        (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING",    (0,0), (-1,0),  12),
        ("BOTTOMPADDING", (0,0), (-1,0),  8),
        ("TOPPADDING",    (0,1), (-1,1),  4),
        ("BOTTOMPADDING", (0,1), (-1,1),  10),
        ("BOX",           (0,0), (-1,-1), 0.5, GRIS_B),
        ("INNERGRID",     (0,0), (-1,-1), 0.3, GRIS_B),
        ("LINEBELOW",     (0,0), (-1,0),  0.5, GRIS_B),
    ])
    for i, (_, _, bg) in enumerate(kpis):
        ts.add("BACKGROUND", (i,0), (i,0), bg)
        ts.add("BACKGROUND", (i,1), (i,1), GRIS)
        # Ligne d'accent en haut de chaque KPI
        accent = (VERT if bg == VERT_C
                  else ROUGE if bg == ROUGE_C or bg == colors.HexColor("#FFC7CE")
                  else ORANGE if bg == ORANGE_C or bg == colors.HexColor("#FFEB9C")
                  else BLEU)
        ts.add("LINEABOVE", (i,0), (i,0), 3, accent)
    t = Table(data, colWidths=[col_w]*n)
    t.setStyle(ts)
    return t


def _data_table(headers, rows, col_widths, zebra=True, left_cols=None):
    """
    left_cols : liste d'indices de colonnes a aligner a gauche (defaut: tout centre).
    """
    data = [headers] + rows
    ts = TableStyle([
        ("BACKGROUND",    (0,0), (-1,0),  BLEU),
        ("TEXTCOLOR",     (0,0), (-1,0),  colors.white),
        ("FONTNAME",      (0,0), (-1,0),  "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,0),  8),
        ("ALIGN",         (0,0), (-1,-1), "CENTER"),
        ("VALIGN",        (0,0), (-1,-1), "MIDDLE"),
        ("FONTNAME",      (0,1), (-1,-1), "Helvetica"),
        ("FONTSIZE",      (0,1), (-1,-1), 7.5),
        ("TOPPADDING",    (0,0), (-1,-1), 4),
        ("BOTTOMPADDING", (0,0), (-1,-1), 4),
        ("GRID",          (0,0), (-1,-1), 0.3, GRIS_B),
    ])
    if zebra:
        for i in range(1, len(data)):
            if i % 2 == 0:
                ts.add("BACKGROUND", (0,i), (-1,i), GRIS)
    if left_cols:
        for c in left_cols:
            ts.add("ALIGN",       (c,0), (c,-1), "LEFT")
            ts.add("LEFTPADDING", (c,1), (c,-1), 6)
    t = Table(data, colWidths=col_widths, repeatRows=1)
    t.setStyle(ts)
    return t


def _horiz_bar_chart(noms, valeurs, seuil, height=None):
    """Barres horizontales taux de presence — lisibles quel que soit le nb d'employes."""
    n = len(noms)
    width  = float(CONTENT_W)
    if height is None:
        height = max(4.0*cm, min(18*cm, n * 0.52*cm + 2.0*cm))
    height = float(height)

    d     = Drawing(width, height)
    chart = HorizontalBarChart()
    chart.x        = 4.5 * cm
    chart.y        = 0.5 * cm
    chart.width    = width - 5.5 * cm
    chart.height   = height - 1.0 * cm
    chart.data     = [valeurs]

    chart.categoryAxis.categoryNames     = noms
    chart.categoryAxis.labels.fontSize   = 7
    chart.categoryAxis.labels.dx         = -4
    chart.categoryAxis.labels.textAnchor = "end"
    chart.categoryAxis.visibleTicks      = False
    chart.categoryAxis.visibleAxis       = False

    chart.valueAxis.valueMin   = 0
    chart.valueAxis.valueMax   = 105
    chart.valueAxis.valueStep  = 20
    chart.valueAxis.labels.fontSize = 7
    chart.valueAxis.tickUp    = 2
    chart.valueAxis.tickDown  = 2

    chart.bars[0].fillColor   = BLEU
    chart.bars[0].strokeColor = None
    chart.barSpacing          = 1

    for i, v in enumerate(valeurs):
        if v < 40:
            chart.bars[(0,i)].fillColor = ROUGE
        elif v < seuil:
            chart.bars[(0,i)].fillColor = ORANGE
        else:
            chart.bars[(0,i)].fillColor = VERT

    # Ligne de seuil verticale
    x_seuil = chart.x + (seuil / 105.0) * chart.width
    line = Line(x_seuil, chart.y, x_seuil, chart.y + chart.height)
    line.strokeColor     = BLEU_D
    line.strokeWidth     = 1
    line.strokeDashArray = [3, 2]
    d.add(chart)
    d.add(line)
    return d, height


def _pie_with_legend(data_dict, color_list, S):
    """Camembert sans label sur les portions + legende tableau a droite."""
    labels = list(data_dict.keys())
    vals   = [data_dict[l] for l in labels]
    total  = sum(vals)
    if total == 0:
        return None

    PIE_D = 4.8 * cm
    d = Drawing(PIE_D, PIE_D)
    pie = Pie()
    pie.x = pie.y = 0.2 * cm
    pie.width = pie.height = PIE_D - 0.4*cm
    pie.data = vals
    for i, c in enumerate(color_list[:len(vals)]):
        pie.slices[i].fillColor   = c
        pie.slices[i].strokeColor = colors.white
        pie.slices[i].strokeWidth = 1.5
        pie.slices[i].label_visible = 0
    d.add(pie)

    leg_rows = []
    for i, (l, v) in enumerate(zip(labels, vals)):
        dot = Table([[""]], colWidths=[0.4*cm], rowHeights=[0.4*cm])
        dot.setStyle(TableStyle([
            ("BACKGROUND", (0,0), (-1,-1),
             color_list[i] if i < len(color_list) else GRIS_B),
            ("BOX", (0,0), (-1,-1), 0.3, GRIS_B),
        ]))
        leg_rows.append([
            dot,
            Paragraph(l, S["normal"]),
            Paragraph(f"<b>{v}</b>", S["normal"]),
            Paragraph(f"{v/total*100:.0f}%", S["small"]),
        ])

    t_leg = Table(leg_rows, colWidths=[0.6*cm, 4.8*cm, 1.0*cm, 1.0*cm])
    t_leg.setStyle(TableStyle([
        ("VALIGN",       (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING",   (0,0), (-1,-1), 3),
        ("BOTTOMPADDING",(0,0), (-1,-1), 3),
        ("LEFTPADDING",  (0,0), (-1,-1), 2),
    ]))

    combo = Table(
        [[d, t_leg]],
        colWidths=[PIE_D + 0.8*cm, CONTENT_W - PIE_D - 0.8*cm],
    )
    combo.setStyle(TableStyle([
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
    ]))
    return combo


def _alert_box(paragraphs, bg=ROUGE_C, border=ROUGE):
    """Encadre des paragraphes dans une box coloree avec bordure gauche."""
    inner = Table(
        [[p] for p in paragraphs],
        colWidths=[CONTENT_W - 0.45*cm],
    )
    inner.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,-1), bg),
        ("LEFTPADDING",   (0,0), (-1,-1), 8),
        ("RIGHTPADDING",  (0,0), (-1,-1), 8),
        ("TOPPADDING",    (0,0), (-1,-1), 5),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
    ]))
    outer = Table([[Spacer(0.45*cm, 1), inner]],
                  colWidths=[0.45*cm, CONTENT_W - 0.45*cm])
    outer.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (0,-1), border),
        ("TOPPADDING",    (0,0), (-1,-1), 0),
        ("BOTTOMPADDING", (0,0), (-1,-1), 0),
        ("LEFTPADDING",   (0,0), (-1,-1), 0),
        ("RIGHTPADDING",  (0,0), (-1,-1), 0),
    ]))
    return outer


# ── Générateur principal ───────────────────────────────────────────────────────
def generer_rapport_mensuel(annee: int, mois: int, recaps: list,
                             retards: list, dept_code: str = None,
                             dept_nom: str = None,
                             stats_absences: list = None) -> bytes:
    """
    Génère le PDF et retourne les bytes.
    recaps         : db.get_recaps_mois()
    retards        : db.get_pointages_retard()
    stats_absences : db.get_stats_types_absence() (optionnel)
    """
    seuil     = _db.get_seuil_presence()
    seuil_ret = _db.get_seuil_retard()

    buf        = io.BytesIO()
    titre_dept = dept_nom or (dept_code if dept_code else "Tous les departements")
    periode    = f"{MOIS_FR[mois]} {annee}"

    doc   = _make_doc(buf, f"Rapport presences {periode}", periode, titre_dept)
    S     = _styles()
    story = []

    # ── Page de titre ─────────────────────────────────────────────────────────
    titre_tbl = Table(
        [
            [Paragraph("RAPPORT MENSUEL DE PRESENCE", S["titre"])],
            [Paragraph(f"{titre_dept}  ·  {periode}", S["sous"])],
            [Spacer(1, 0.15*cm)],
            [Paragraph(
                f"Genere le {date.today().strftime('%d/%m/%Y')}",
                S["date"]
            )],
        ],
        colWidths=[CONTENT_W],
    )
    titre_tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,-1), BLEU_C),
        ("ALIGN",         (0,0), (-1,-1), "CENTER"),
        ("TOPPADDING",    (0,0), (-1,-1), 12),
        ("BOTTOMPADDING", (0,0), (-1,-1), 12),
        ("LINEABOVE",     (0,0), (-1,0),  3, BLEU_D),
        ("LINEBELOW",     (0,-1),(-1,-1), 2, BLEU),
    ]))
    story.append(titre_tbl)
    story.append(Spacer(1, 0.5*cm))

    if not recaps:
        story.append(Paragraph("Aucune donnee disponible pour cette periode.", S["normal"]))
        doc.build(story)
        return buf.getvalue()

    import pandas as pd
    df = pd.DataFrame(recaps)

    # ── KPIs ──────────────────────────────────────────────────────────────────
    nb_emp           = len(df)
    taux_pres        = df["taux_presence"].mean()
    taux_abs         = df["taux_absenteisme"].mean()
    nb_absents_m     = int((df["jours_presents"] == 0).sum())
    total_ret_min    = int(df["total_retard_min"].sum())
    nb_retardataires = int((df["nb_retards"] > 0).sum())

    kpis = [
        ("Effectif analyse",      str(nb_emp),
         BLEU_C),
        ("Taux de presence moy.", f"{taux_pres:.1f} %",
         VERT_C if taux_pres >= seuil else ORANGE_C),
        ("Taux d'absenteisme",    f"{taux_abs:.1f} %",
         ORANGE_C if taux_abs < 15 else ROUGE_C),
        ("Absents tout le mois",  str(nb_absents_m),
         ROUGE_C if nb_absents_m > 0 else GRIS),
        ("Employes en retard",    str(nb_retardataires),
         ORANGE_C if nb_retardataires > 0 else GRIS),
        ("Retards cumules",       _fmt_min(total_ret_min),
         ORANGE_C if total_ret_min > 0 else GRIS),
    ]
    story.append(KeepTogether([
        _section_block("Indicateurs cles du mois", S),
        Spacer(1, 0.3*cm),
        _kpi_table(kpis, S),
    ]))
    story.append(Spacer(1, 0.5*cm))

    # ── Tableau détaillé par employé ──────────────────────────────────────────
    df_s = df.sort_values("taux_presence", ascending=False)

    headers = ["", "Nom", "Dept", "Ouvres", "Presents", "Absents",
               "% Presence", "% Absence", "Retards", "Retard"]
    col_w   = [0.4*cm, 4.1*cm, 1.4*cm, 1.2*cm, 1.3*cm, 1.2*cm,
               1.55*cm, 1.55*cm, 1.2*cm, 1.55*cm]

    rows = []
    for _, r in df_s.iterrows():
        tp = r["taux_presence"]
        rows.append([
            "",                               # colonne indicateur (coloree ci-dessous)
            Paragraph(r["employe_nom"], S["nom_emp"]),
            r.get("dept_code", ""),
            int(r["jours_ouvres"]),
            int(r["jours_presents"]),
            int(r["jours_absents"]),
            f"{tp:.1f}%",
            f"{r['taux_absenteisme']:.1f}%",
            int(r["nb_retards"]),
            _fmt_min(int(r["total_retard_min"])),
        ])

    t_emp = _data_table(headers, rows, col_w, left_cols=[1])

    # Coloriser : colonne indicateur + ligne entiere
    ts_extra = TableStyle([])
    for i, (_, r) in enumerate(df_s.iterrows(), start=1):
        tp = r["taux_presence"]
        if r["jours_presents"] == 0 or tp < 40:
            ts_extra.add("BACKGROUND", (0,i), (0,i), ROUGE)
            ts_extra.add("BACKGROUND", (1,i), (-1,i), ROUGE_C)
        elif tp < seuil:
            ts_extra.add("BACKGROUND", (0,i), (0,i), ORANGE)
            ts_extra.add("BACKGROUND", (1,i), (-1,i), ORANGE_C)
        else:
            ts_extra.add("BACKGROUND", (0,i), (0,i), VERT)
    t_emp.setStyle(ts_extra)

    legende = Paragraph(
        f"Indicateur :  VERT = presence >= {seuil}%   "
        f"ORANGE = 40-{seuil-1}%   "
        f"ROUGE = < 40% ou absent tout le mois",
        S["small"]
    )
    story.append(KeepTogether([
        _section_block("Detail par employe", S),
        Spacer(1, 0.3*cm),
        t_emp,
        Spacer(1, 0.2*cm),
        legende,
    ]))
    story.append(Spacer(1, 0.5*cm))

    # ── Graphique barres horizontales ─────────────────────────────────────────
    df_asc  = df.sort_values("taux_presence", ascending=True)
    noms    = [n[:20] for n in df_asc["employe_nom"].tolist()]
    valeurs = [round(float(v), 1) for v in df_asc["taux_presence"]]

    bar_chart, bar_h = _horiz_bar_chart(noms, valeurs, seuil)
    legende_chart = Paragraph(
        f"Ligne pointillee = objectif {seuil}% de presence",
        S["small"]
    )

    story.append(KeepTogether([
        _section_block("Taux de presence par employe", S),
        Spacer(1, 0.3*cm),
        bar_chart,
        Spacer(1, 0.15*cm),
        legende_chart,
    ]))
    story.append(Spacer(1, 0.5*cm))

    # ── Répartition assiduité ─────────────────────────────────────────────────
    assid = {
        f"Assidus (>= {seuil}%)":    int((df["taux_presence"] >= seuil).sum()),
        f"Moyens (40-{seuil-1}%)":   int(((df["taux_presence"] >= 40) & (df["taux_presence"] < seuil)).sum()),
        "Critiques (< 40%)":         int(((df["taux_presence"] > 0) & (df["taux_presence"] < 40)).sum()),
        "Absents tout le mois":      int((df["jours_presents"] == 0).sum()),
    }
    pie_combo = _pie_with_legend(assid, [VERT, ORANGE, ROUGE, colors.HexColor("#6B0000")], S)
    if pie_combo:
        story.append(KeepTogether([
            _section_block("Repartition de l'assiduite", S),
            Spacer(1, 0.3*cm),
            pie_combo,
        ]))
    story.append(Spacer(1, 0.3*cm))

    # ── Alertes RH ────────────────────────────────────────────────────────────
    absents_mois  = df[df["jours_presents"] == 0]
    tres_faibles  = df[(df["taux_presence"] > 0) & (df["taux_presence"] < 40)]
    retardataires = df[df["nb_retards"] >= seuil_ret].sort_values(
        "total_retard_min", ascending=False)

    if len(absents_mois) + len(tres_faibles) + len(retardataires) > 0:
        story.append(PageBreak())
        story.append(_section_block("Alertes RH", S, accent_color=ROUGE))
        story.append(Spacer(1, 0.4*cm))

        if not absents_mois.empty:
            rows_a = [[r["employe_nom"], r.get("dept_code",""),
                       f"{r['jours_ouvres']} jours ouvres"]
                      for _, r in absents_mois.iterrows()]
            story.append(KeepTogether([
                _alert_box([Paragraph("Employes absents tout le mois", S["alerte"])],
                           bg=ROUGE_C, border=ROUGE),
                Spacer(1, 0.2*cm),
                _data_table(["Nom","Dept","Periode"], rows_a,
                            [6*cm, 2*cm, 5*cm], left_cols=[0]),
                Spacer(1, 0.4*cm),
            ]))

        if not tres_faibles.empty:
            rows_f = [[r["employe_nom"], r.get("dept_code",""),
                       f"{r['taux_presence']:.1f}%",
                       f"{int(r['jours_presents'])}/{int(r['jours_ouvres'])} j"]
                      for _, r in tres_faibles.iterrows()]
            story.append(KeepTogether([
                _alert_box([Paragraph("Presence tres faible (< 40 %)", S["alerte"])],
                           bg=ROUGE_C, border=ROUGE),
                Spacer(1, 0.2*cm),
                _data_table(["Nom","Dept","% Presence","Jours"], rows_f,
                            [5.5*cm, 2*cm, 2.5*cm, 3*cm], left_cols=[0]),
                Spacer(1, 0.4*cm),
            ]))

        if not retardataires.empty:
            rows_r = [[r["employe_nom"], r.get("dept_code",""),
                       int(r["nb_retards"]),
                       _fmt_min(int(r["total_retard_min"])),
                       _fmt_min(int(r["max_retard_min"]))]
                      for _, r in retardataires.iterrows()]
            story.append(KeepTogether([
                _alert_box(
                    [Paragraph(f"Retards repetes (>= {seuil_ret} occurrences)", S["alerte"])],
                    bg=ORANGE_C, border=ORANGE,
                ),
                Spacer(1, 0.2*cm),
                _data_table(
                    ["Nom","Dept","Nb retards","Total","Max"],
                    rows_r,
                    [5*cm, 2*cm, 2.5*cm, 2.5*cm, 2*cm],
                    left_cols=[0],
                ),
            ]))

    # ── Types d'absence ───────────────────────────────────────────────────────
    if stats_absences:
        story.append(PageBreak())
        total_jours = sum(r["nb_jours"] for r in stats_absences)
        rows_t = [
            [LABELS_TYPE_ABS.get(r["type_absence"], r["type_absence"]),
             str(r["nb_jours"]),
             f"{r['nb_jours'] / total_jours * 100:.1f} %"]
            for r in stats_absences
        ]
        col_colors_abs = [COULEURS_TYPE_ABS.get(r["type_absence"], GRIS_B)
                          for r in stats_absences]
        data_dict_abs  = {
            LABELS_TYPE_ABS.get(r["type_absence"], r["type_absence"]): r["nb_jours"]
            for r in stats_absences
        }

        pie_abs = _pie_with_legend(data_dict_abs, col_colors_abs, S)
        t_abs   = _data_table(
            ["Type d'absence", "Jours", "Part"],
            rows_t,
            [8*cm, 3*cm, 3*cm],
            left_cols=[0],
        )

        injust = sum(r["nb_jours"] for r in stats_absences
                     if r["type_absence"] == "injustifiee")
        nonq   = sum(r["nb_jours"] for r in stats_absences
                     if r["type_absence"] == "non_qualifiee")

        block = [
            _section_block("Repartition des types d'absence", S, accent_color=ORANGE),
            Spacer(1, 0.3*cm),
        ]
        if pie_abs:
            block.append(pie_abs)
            block.append(Spacer(1, 0.4*cm))
        block.append(t_abs)
        if injust > 0:
            block.append(Spacer(1, 0.3*cm))
            block.append(_alert_box(
                [Paragraph(
                    f"ATTENTION : {injust} jour(s) d'absence injustifiee — traitement RH requis.",
                    S["alerte"]
                )],
                bg=ROUGE_C, border=ROUGE,
            ))
        if nonq > 0:
            block.append(Spacer(1, 0.2*cm))
            block.append(_alert_box(
                [Paragraph(
                    f"{nonq} absence(s) non qualifiee(s) — a saisir dans l'application (page Saisie absences).",
                    S["small"]
                )],
                bg=ORANGE_C, border=ORANGE,
            ))
        story.append(KeepTogether(block[:3]))  # section + spacer + pie ensemble
        for elem in block[3:]:
            story.append(elem)

    # ── Récap retards détaillé ────────────────────────────────────────────────
    if retards:
        story.append(PageBreak())
        rows_pt = [
            [r.get("dept_code",""), r.get("employe_nom",""), r.get("matricule",""),
             r.get("jour_label",""), r.get("heure_arrivee","—"),
             _fmt_min(int(r.get("retard_min", 0)))]
            for r in retards
        ]
        bloc_ret = [
            _section_block("Recapitulatif des retards — detail par jour", S,
                           accent_color=ORANGE),
            Spacer(1, 0.3*cm),
        ]
        if rows_pt:
            bloc_ret.append(
                _data_table(
                    ["Dept","Nom","Matricule","Jour","Arrivee","Retard"],
                    rows_pt,
                    [1.8*cm, 4.5*cm, 2.2*cm, 1.8*cm, 1.8*cm, 1.9*cm],
                    left_cols=[1],
                )
            )
        else:
            bloc_ret.append(Paragraph("Aucun retard enregistre ce mois.", S["normal"]))
        story.append(KeepTogether(bloc_ret[:2]))
        for elem in bloc_ret[2:]:
            story.append(elem)

    doc.build(story)
    return buf.getvalue()
