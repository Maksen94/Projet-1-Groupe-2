"""Composants et styles DSFR (Système de Design de l'État) hors-ligne."""

import base64
import html
from functools import lru_cache
from pathlib import Path

import altair as alt
import streamlit as st

BLEU_FRANCE = "#000091"
BLEU_FRANCE_HOVER = "#1212FF"
BLEU_FRANCE_FOND = "#F5F5FE"
BLEU_FRANCE_BORDURE = "#E3E3FD"
ROUGE_MARIANNE = "#E1000F"
TEXTE_TITRE = "#161616"
TEXTE_COURANT = "#3A3A3A"
TEXTE_SECONDAIRE = "#666666"
FOND_ALT = "#F6F6F6"
BORDURE_GRISE = "#DDDDDD"

POLICE_DSFR = (
    '"Marianne", "Segoe UI", -apple-system, BlinkMacSystemFont, '
    '"Helvetica Neue", Arial, sans-serif'
)
POLICE_ALTAIR = "Marianne, Segoe UI, Helvetica Neue, Arial, sans-serif"

DOSSIER_ASSETS = Path(__file__).resolve().parent / "assets"
LOGOS_REGIONS: dict[str, str] = {
    "Île-de-France": "region_idf.webp",
    "Auvergne-Rhône-Alpes": "region_aura.png",
    "Occitanie": "region_occitanie.webp",
}
MIME_PAR_EXTENSION = {
    ".png": "image/png",
    ".webp": "image/webp",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
}


@lru_cache(maxsize=16)
def charger_logo_data_uri(nom_fichier: str) -> str:
    """Charge un logo local en Data URI base64 pour un rendu hors-ligne."""
    chemin = DOSSIER_ASSETS / nom_fichier
    if not chemin.is_file():
        return ""
    mime = MIME_PAR_EXTENSION.get(chemin.suffix.lower(), "image/png")
    contenu_b64 = base64.b64encode(chemin.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{contenu_b64}"


def bloc_marque_html(compact: bool = False) -> str:
    """Génère le Bloc Marque République Française (PNG officiel ou fallback SVG)."""
    uri_officiel = charger_logo_data_uri("republique_francaise.png")
    if uri_officiel:
        classe_img = (
            "fr-logo-img fr-logo-img--compact" if compact else "fr-logo-img"
        )
        return (
            f'<img class="{classe_img}" src="{uri_officiel}" '
            'alt="République Française" />'
        )

    classe = "fr-logo fr-logo--compact" if compact else "fr-logo"
    largeur_svg = 34 if compact else 44
    hauteur_svg = 14 if compact else 18
    svg_tricolore = (
        f'<svg width="{largeur_svg}" height="{hauteur_svg}" viewBox="0 0 44 18" '
        'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
        f'<rect x="0" y="0" width="14.6" height="10" fill="{BLEU_FRANCE}"/>'
        '<rect x="14.6" y="0" width="14.8" height="10" fill="#FFFFFF"/>'
        f'<rect x="29.4" y="0" width="14.6" height="10" fill="{ROUGE_MARIANNE}"/>'
        f'<path d="M18.5 11.5 C20 9 24 9 25.5 11.5" '
        f'stroke="{TEXTE_TITRE}" stroke-width="1.1" fill="none"/>'
        "</svg>"
    )
    return (
        f'<div class="{classe}">'
        f'<div class="fr-logo__flag">{svg_tricolore}</div>'
        '<div class="fr-logo__title">RÉPUBLIQUE<br>FRANÇAISE</div>'
        '<div class="fr-logo__motto">Liberté<br>Égalité<br>Fraternité</div>'
        "</div>"
    )


def injecter_css_dsfr() -> None:
    """Injecte la feuille de style DSFR complète dans l'application."""
    css = f"""
<style>
html, body, [class*="css"], .stApp {{
    font-family: {POLICE_DSFR};
    background-color: #FFFFFF;
    color: {TEXTE_TITRE};
}}

[data-testid="stDecoration"] {{
    display: none;
}}

header[data-testid="stHeader"] {{
    background: rgba(255, 255, 255, 0.9);
    height: 2.6rem;
}}

.block-container {{
    padding-top: 2.85rem !important;
    padding-bottom: 2.5rem;
    max-width: 1280px;
}}

/* Bloc Marque officiel */
.fr-logo-img {{
    height: 76px;
    width: auto;
    object-fit: contain;
    display: block;
    flex-shrink: 0;
}}

.fr-logo-img--compact {{
    height: 60px;
}}

.fr-logo {{
    display: inline-flex;
    flex-direction: column;
    align-items: flex-start;
    line-height: 1.05;
    color: {TEXTE_TITRE};
    flex-shrink: 0;
}}

.fr-logo__flag {{
    margin-bottom: 0.3rem;
}}

.fr-logo__title {{
    font-size: 0.92rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    text-transform: uppercase;
    color: {TEXTE_TITRE};
}}

.fr-logo--compact .fr-logo__title {{
    font-size: 0.78rem;
}}

.fr-logo__motto {{
    margin-top: 0.25rem;
    font-size: 0.62rem;
    font-style: italic;
    font-weight: 500;
    line-height: 1.1;
    color: {TEXTE_COURANT};
}}

/* En-tête institutionnel DSFR */
.fr-header {{
    background-color: #FFFFFF;
    border-top: 4px solid {BLEU_FRANCE};
    border-bottom: 1px solid {BORDURE_GRISE};
    box-shadow: 0 4px 12px rgba(0, 0, 18, 0.06);
    padding: 0.9rem 1.4rem;
    margin-bottom: 0.75rem;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1.25rem;
    flex-wrap: wrap;
}}

.fr-header__brand {{
    display: flex;
    align-items: center;
    gap: 1.15rem;
    flex: 1 1 480px;
}}

.fr-header__separator {{
    width: 1px;
    align-self: stretch;
    background-color: {BORDURE_GRISE};
}}

.fr-header__service-title {{
    margin: 0;
    font-size: 1.32rem;
    font-weight: 700;
    line-height: 1.25;
    color: {TEXTE_TITRE};
}}

.fr-header__service-tagline {{
    margin: 0.2rem 0 0 0;
    font-size: 0.86rem;
    color: {TEXTE_SECONDAIRE};
}}

.fr-header__right {{
    display: flex;
    align-items: center;
    gap: 0.9rem;
    flex-wrap: wrap;
}}

.fr-partner-logo {{
    height: 44px;
    width: auto;
    object-fit: contain;
    display: block;
    padding-right: 0.85rem;
    border-right: 1px solid {BORDURE_GRISE};
}}

.fr-header__badges {{
    display: flex;
    align-items: center;
    gap: 0.45rem;
    flex-wrap: wrap;
}}

.fr-pill {{
    display: inline-block;
    padding: 0.28rem 0.7rem;
    font-size: 0.74rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.02em;
    border-radius: 999px;
    background-color: {BLEU_FRANCE_FOND};
    color: {BLEU_FRANCE};
    border: 1px solid {BLEU_FRANCE_BORDURE};
}}

.fr-pill--neutral {{
    background-color: {FOND_ALT};
    color: {TEXTE_COURANT};
    border-color: {BORDURE_GRISE};
}}

/* Fil d'Ariane */
.fr-breadcrumb {{
    font-size: 0.78rem;
    color: {TEXTE_SECONDAIRE};
    margin: 0.25rem 0 0.85rem 0;
}}

.fr-breadcrumb strong {{
    color: {TEXTE_TITRE};
    font-weight: 600;
}}

/* Bandeau de périmètre actif + logos régionaux dynamiques */
.fr-perimeter-bar {{
    background-color: {BLEU_FRANCE_FOND};
    border-left: 4px solid {BLEU_FRANCE};
    border-radius: 0;
    padding: 0.7rem 1rem;
    margin-bottom: 1rem;
    font-size: 0.88rem;
    color: {TEXTE_TITRE};
}}

.fr-perimeter-bar__top {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    flex-wrap: wrap;
}}

.fr-perimeter-bar__meta {{
    font-size: 0.8rem;
    color: {TEXTE_SECONDAIRE};
    font-variant-numeric: tabular-nums;
}}

.fr-regions-strip {{
    display: flex;
    align-items: center;
    gap: 0.65rem;
    flex-wrap: wrap;
    margin-top: 0.6rem;
    width: 100%;
}}

.fr-region-logo-card {{
    background-color: #FFFFFF;
    border: 1px solid {BORDURE_GRISE};
    border-bottom: 2px solid {BLEU_FRANCE};
    padding: 0.35rem 0.75rem;
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
}}

.fr-region-logo-img {{
    max-height: 36px;
    max-width: 155px;
    width: auto;
    object-fit: contain;
    display: block;
}}

.fr-region-pill {{
    background-color: #FFFFFF;
    border: 1px solid {BLEU_FRANCE_BORDURE};
    border-bottom: 2px solid {BLEU_FRANCE};
    color: {BLEU_FRANCE};
    font-size: 0.8rem;
    font-weight: 700;
    padding: 0.4rem 0.75rem;
}}

/* Grille KPI DSFR (5 tuiles) */
.fr-kpi-grid {{
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 0.85rem;
    margin-bottom: 1.25rem;
}}

@media (max-width: 1100px) {{
    .fr-kpi-grid {{
        grid-template-columns: repeat(3, minmax(0, 1fr));
    }}
}}

@media (max-width: 720px) {{
    .fr-kpi-grid {{
        grid-template-columns: 1fr;
    }}
}}

.fr-kpi-card {{
    background-color: #FFFFFF;
    border: 1px solid {BORDURE_GRISE};
    border-bottom: 4px solid {BLEU_FRANCE};
    border-radius: 0;
    padding: 0.9rem 1rem;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    min-height: 112px;
}}

.fr-kpi-card__label {{
    font-size: 0.76rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.03em;
    color: {TEXTE_SECONDAIRE};
    margin-bottom: 0.45rem;
}}

.fr-kpi-card__value {{
    font-size: 1.5rem;
    font-weight: 800;
    color: {TEXTE_TITRE};
    font-variant-numeric: tabular-nums;
    line-height: 1.15;
    margin-bottom: 0.5rem;
}}

.fr-badge {{
    display: inline-block;
    align-self: flex-start;
    padding: 0.16rem 0.5rem;
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.02em;
    border-radius: 2px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    max-width: 100%;
}}

.fr-badge-info {{
    background-color: #E8EDFF;
    color: {BLEU_FRANCE};
}}

.fr-badge-success {{
    background-color: #B8FEC9;
    color: #18753C;
}}

.fr-badge-warning {{
    background-color: #FFE9E6;
    color: #B34000;
}}

/* Onglets Streamlit -> style DSFR (spécificité renforcée) */
.stTabs [data-baseweb="tab-list"] {{
    gap: 0.35rem !important;
    border-bottom: 1px solid {BORDURE_GRISE} !important;
    padding-bottom: 0 !important;
    margin-bottom: 0 !important;
}}

.stTabs button[data-baseweb="tab"] {{
    background-color: {BLEU_FRANCE_BORDURE} !important;
    color: {TEXTE_TITRE} !important;
    border-radius: 0 !important;
    border: 1px solid {BORDURE_GRISE} !important;
    border-bottom: none !important;
    padding: 0.55rem 1rem !important;
    font-weight: 600 !important;
    font-size: 0.9rem !important;
    height: auto !important;
}}

.stTabs button[data-baseweb="tab"] p {{
    font-weight: inherit !important;
    color: inherit !important;
    margin: 0 !important;
}}

.stTabs button[data-baseweb="tab"][aria-selected="true"] {{
    background-color: #FFFFFF !important;
    color: {BLEU_FRANCE} !important;
    border-top: 3px solid {BLEU_FRANCE} !important;
    font-weight: 700 !important;
}}

.stTabs [data-baseweb="tab-highlight"] {{
    display: none !important;
}}

.stTabs [data-baseweb="tab-panel"] {{
    padding-top: 1.25rem !important;
    overflow: visible !important;
}}

[data-testid="stVegaLiteChart"],
[data-testid="stVegaLiteChart"] > div,
.vega-embed {{
    overflow: visible !important;
    padding-top: 0.4rem;
}}

/* Barre latérale */
[data-testid="stSidebar"] {{
    background-color: {FOND_ALT};
    border-right: 1px solid {BORDURE_GRISE};
}}

.fr-sidebar-title {{
    font-size: 1rem;
    font-weight: 700;
    color: {TEXTE_TITRE};
    border-left: 4px solid {BLEU_FRANCE};
    padding-left: 0.6rem;
    margin: 0.25rem 0 1rem 0;
}}

[data-testid="stSidebar"] [data-baseweb="tag"] {{
    background-color: {BLEU_FRANCE} !important;
    color: #FFFFFF !important;
    border-radius: 0 !important;
}}

[data-testid="stSidebar"] .stDownloadButton > button {{
    background-color: #FFFFFF;
    color: {BLEU_FRANCE};
    border: 1px solid {BLEU_FRANCE};
    border-radius: 0;
    font-weight: 600;
    width: 100%;
}}

[data-testid="stSidebar"] .stDownloadButton > button:hover {{
    background-color: {BLEU_FRANCE_FOND};
    border-color: {BLEU_FRANCE_HOVER};
    color: {BLEU_FRANCE_HOVER};
}}

.fr-sidebar-note {{
    background-color: #FFFFFF;
    border: 1px solid {BORDURE_GRISE};
    border-left: 3px solid {BLEU_FRANCE};
    padding: 0.75rem;
    margin-top: 1rem;
    font-size: 0.8rem;
    color: {TEXTE_COURANT};
    line-height: 1.45;
}}

/* Mise en avant DSFR (.fr-callout) */
.fr-callout {{
    background-color: {FOND_ALT};
    border-left: 4px solid {BLEU_FRANCE};
    border-radius: 0;
    padding: 1rem 1.25rem;
    margin: 0.85rem 0 1.25rem 0;
}}

.fr-callout__title {{
    margin: 0 0 0.45rem 0;
    font-size: 1rem;
    font-weight: 700;
    color: {TEXTE_TITRE};
}}

.fr-callout__body {{
    font-size: 0.9rem;
    color: {TEXTE_COURANT};
    line-height: 1.5;
}}

.fr-callout__body ul {{
    margin: 0.35rem 0 0 1.15rem;
    padding: 0;
}}

.fr-callout__body li {{
    margin-bottom: 0.35rem;
}}

/* Pied de page officiel DSFR */
.fr-footer {{
    border-top: 2px solid {BLEU_FRANCE};
    background-color: #FFFFFF;
    margin-top: 2.25rem;
    padding: 1.5rem 0.25rem 0.5rem 0.25rem;
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 2rem;
    flex-wrap: wrap;
}}

.fr-footer__content {{
    flex: 1 1 480px;
    font-size: 0.82rem;
    color: {TEXTE_COURANT};
    line-height: 1.5;
}}

.fr-footer__links {{
    margin-top: 0.6rem;
    padding-top: 0.6rem;
    border-top: 1px solid {BORDURE_GRISE};
    font-size: 0.76rem;
    color: {TEXTE_SECONDAIRE};
}}
</style>
"""
    st.markdown(css, unsafe_allow_html=True)


def afficher_entete_dsfr(
    titre: str,
    sous_titre: str,
    periode_label: str,
) -> None:
    """Affiche l'en-tête République Française, partenaire et fil d'Ariane."""
    titre_safe = html.escape(titre)
    sous_titre_safe = html.escape(sous_titre)
    periode_safe = html.escape(periode_label)
    uri_mediateur = charger_logo_data_uri("mediateur_energie.png")
    partenaire_html = (
        f'<img class="fr-partner-logo" src="{uri_mediateur}" '
        'alt="Le médiateur national de l\'énergie" />'
        if uri_mediateur
        else ""
    )
    bloc_html = f"""
<header class="fr-header">
  <div class="fr-header__brand">
    {bloc_marque_html(compact=False)}
    <div class="fr-header__separator"></div>
    <div>
      <p class="fr-header__service-title">{titre_safe}</p>
      <p class="fr-header__service-tagline">{sous_titre_safe}</p>
    </div>
  </div>
  <div class="fr-header__right">
    {partenaire_html}
    <div class="fr-header__badges">
      <span class="fr-pill">{periode_safe}</span>
      <span class="fr-pill fr-pill--neutral">Analyse descriptive</span>
    </div>
  </div>
</header>
<nav class="fr-breadcrumb" aria-label="Fil d'Ariane">
  Accueil &rsaquo; Transition énergétique &rsaquo;
  <strong>Observatoire régional du mix électrique</strong>
</nav>
"""
    st.markdown(bloc_html, unsafe_allow_html=True)


def afficher_bandeau_perimetre(
    regions: list[str],
    debut_str: str,
    fin_str: str,
    nb_lignes: int,
) -> None:
    """Affiche le périmètre filtré et les logos des régions sélectionnées."""
    regions_safe = html.escape(", ".join(regions))
    debut_safe = html.escape(debut_str)
    fin_safe = html.escape(fin_str)
    nb_formate = f"{nb_lignes:,}".replace(",", " ")

    vignettes_regions: list[str] = []
    for region in regions:
        nom_safe = html.escape(region)
        fichier_logo = LOGOS_REGIONS.get(region)
        uri_region = charger_logo_data_uri(fichier_logo) if fichier_logo else ""
        if uri_region:
            vignettes_regions.append(
                f'<div class="fr-region-logo-card" title="{nom_safe}">'
                f'<img class="fr-region-logo-img" src="{uri_region}" '
                f'alt="Logo {nom_safe}" />'
                "</div>"
            )
        else:
            vignettes_regions.append(
                f'<span class="fr-region-pill">{nom_safe}</span>'
            )

    bandeau_html = f"""
<div class="fr-perimeter-bar">
  <div class="fr-perimeter-bar__top">
    <div>
      <strong>Périmètre actif :</strong> {regions_safe}
      &nbsp;|&nbsp; Du <strong>{debut_safe}</strong> au <strong>{fin_safe}</strong>
    </div>
    <div class="fr-perimeter-bar__meta">
      {nb_formate} relevés demi-horaires analysés
    </div>
  </div>
  <div class="fr-regions-strip">{"".join(vignettes_regions)}</div>
</div>
"""
    st.markdown(bandeau_html, unsafe_allow_html=True)


def afficher_kpis_dsfr(cartes: list[dict[str, str]]) -> None:
    """Affiche la grille de tuiles KPI au format DSFR."""
    tuiles = []
    for carte in cartes:
        label = html.escape(carte.get("label", ""))
        valeur = html.escape(carte.get("valeur", ""))
        badge = html.escape(carte.get("badge", ""))
        variante = carte.get("variante", "info")
        if variante not in {"info", "success", "warning"}:
            variante = "info"
        infobulle = html.escape(carte.get("aide", ""))
        badge_html = (
            f'<span class="fr-badge fr-badge-{variante}">{badge}</span>'
            if badge
            else ""
        )
        tuiles.append(
            f'<div class="fr-kpi-card" title="{infobulle}">'
            f'<div><div class="fr-kpi-card__label">{label}</div>'
            f'<div class="fr-kpi-card__value">{valeur}</div></div>'
            f"{badge_html}"
            "</div>"
        )
    st.markdown(
        f'<div class="fr-kpi-grid">{"".join(tuiles)}</div>',
        unsafe_allow_html=True,
    )


def afficher_callout_dsfr(titre: str, contenu_html: str) -> None:
    """Affiche un bloc de mise en avant officiel (.fr-callout)."""
    titre_safe = html.escape(titre)
    st.markdown(
        f"""
<div class="fr-callout">
  <p class="fr-callout__title">{titre_safe}</p>
  <div class="fr-callout__body">{contenu_html}</div>
</div>
""",
        unsafe_allow_html=True,
    )


def afficher_pied_de_page_dsfr(date_max_str: str) -> None:
    """Affiche le pied de page institutionnel avec sources et licence."""
    date_safe = html.escape(date_max_str)
    st.markdown(
        f"""
<footer class="fr-footer">
  <div>{bloc_marque_html(compact=True)}</div>
  <div class="fr-footer__content">
    <div>
      <strong>Agence Régionale de l'Énergie et du Climat (AREC)</strong> —
      Restitution exploratoire du mix électrique régional à partir des données
      publiques RTE (éCO2mix régional consolidé et définitif) et INSEE
      (Recensement de la population 2021).
    </div>
    <div class="fr-footer__links">
      Licence Ouverte / Open Licence Etalab 2.0 &nbsp;|&nbsp;
      Dernière date disponible dans les données : <strong>{date_safe}</strong>
      &nbsp;|&nbsp; Périmètre strictement descriptif (sans modèle prédictif)
    </div>
  </div>
</footer>
""",
        unsafe_allow_html=True,
    )


def configurer_altair_dsfr(
    chart: alt.Chart | alt.LayerChart,
) -> alt.Chart | alt.LayerChart:
    """Applique la typographie, les marges, les axes et les titres DSFR."""
    return (
        chart.properties(
            background="#FFFFFF",
            padding={"top": 32, "left": 10, "right": 16, "bottom": 10},
        )
        .configure_view(stroke=None)
        .configure_title(
            font=POLICE_ALTAIR,
            fontSize=15,
            fontWeight="bold",
            color=TEXTE_TITRE,
            subtitleFont=POLICE_ALTAIR,
            subtitleFontSize=12,
            subtitleColor=TEXTE_SECONDAIRE,
            subtitlePadding=4,
            anchor="start",
            offset=10,
        )
        .configure_axis(
            labelFont=POLICE_ALTAIR,
            labelFontSize=11,
            labelColor=TEXTE_COURANT,
            titleFont=POLICE_ALTAIR,
            titleFontSize=12,
            titleFontWeight="bold",
            titleColor=TEXTE_TITRE,
            gridColor="#ECECEC",
            domainColor=BORDURE_GRISE,
            tickColor=BORDURE_GRISE,
        )
        .configure_legend(
            labelFont=POLICE_ALTAIR,
            labelFontSize=11,
            labelColor=TEXTE_COURANT,
            titleFont=POLICE_ALTAIR,
            titleFontSize=12,
            titleFontWeight="bold",
            titleColor=TEXTE_TITRE,
        )
    )
