"""Composants et styles DSFR (Système de Design de l'État) hors-ligne."""
# pyright: reportUnknownMemberType=false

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

COULEURS_REGIONS: dict[str, str] = {
    "Île-de-France": "#000091",
    "Auvergne-Rhône-Alpes": "#00897B",
    "Occitanie": "#D55E00",
}
COULEURS_REGIONS_FALLBACK: list[str] = [
    "#CC79A7",
    "#E69F00",
    "#56B4E9",
    "#666666",
    "#332288",
    "#882255",
    "#44AA99",
    "#999933",
    "#AA4499",
    "#117733",
]
COULEURS_FILIERES: dict[str, str] = {
    "Nucléaire": "#4B3F72",
    "Hydraulique": "#0072B2",
    "Éolien": "#009E73",
    "Solaire": "#E69F00",
    "Bioénergies": "#8C564B",
    "Thermique": "#D55E00",
}
ORDRE_FILIERES: list[str] = [
    "Nucléaire",
    "Hydraulique",
    "Éolien",
    "Solaire",
    "Bioénergies",
    "Thermique",
]
COULEUR_EXPORT = "#00897B"
COULEUR_IMPORT = "#C94A00"


def couleurs_pour_regions(regions: list[str]) -> tuple[list[str], list[str]]:
    """Retourne (domaine, palette) accessible et cohérent pour une liste de régions."""
    domaine: list[str] = []
    palette: list[str] = []
    idx_fallback = 0
    for region in regions:
        if region in domaine:
            continue
        domaine.append(region)
        if region in COULEURS_REGIONS:
            palette.append(COULEURS_REGIONS[region])
        else:
            palette.append(
                COULEURS_REGIONS_FALLBACK[
                    idx_fallback % len(COULEURS_REGIONS_FALLBACK)
                ]
            )
            idx_fallback += 1
    return domaine, palette

POLICE_DSFR = (
    '"Marianne", "Segoe UI", -apple-system, BlinkMacSystemFont, '
    '"Helvetica Neue", Arial, sans-serif'
)
POLICE_ALTAIR = "Marianne, Segoe UI, Helvetica Neue, Arial, sans-serif"

DOSSIER_ASSETS = Path(__file__).resolve().parent / "assets"
LOGOS_REGIONS: dict[str, str] = {
    "Île-de-France": "region_idf.webp",
    "Auvergne-Rhône-Alpes": "region_aura.png",
    "Occitanie": "region_occitanie.png",
}
LOGOS_REGIONS_DARK: dict[str, str] = {
    "Occitanie": "region_occitanie_dark.png",
}
DESCRIPTIONS_REGIONS: dict[str, str] = {
    "Île-de-France": (
        "Très forte demande (19 % de la pop.), presque aucune production locale : "
        "importe 95 % de son électricité."
    ),
    "Auvergne-Rhône-Alpes": (
        "1er producteur français grâce au nucléaire et aux barrages hydrauliques : "
        "exportateur massif."
    ),
    "Occitanie": (
        "Production majoritairement renouvelable (hydraulique, solaire, éolien), "
        "complétée par le nucléaire."
    ),
}
MIME_PAR_EXTENSION = {
    ".png": "image/png",
    ".webp": "image/webp",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
}
CHEVRON_SVG = (
    '<svg class="fr-region-arrow" width="16" height="16" '
    'viewBox="0 0 16 16" xmlns="http://www.w3.org/2000/svg" '
    'aria-hidden="true">'
    f'<path d="M4 6l4 4 4-4" stroke="{BLEU_FRANCE}" stroke-width="2" '
    'stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
    "</svg>"
)


def _compacter_html(fragment: str) -> str:
    """Supprime lignes vides et indentation pour éviter les blocs code Markdown."""
    return "\n".join(
        ligne.strip() for ligne in fragment.splitlines() if ligne.strip()
    )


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

:root {{
    interpolate-size: allow-keywords;
}}

@keyframes derouler-doux {{
    from {{
        opacity: 0;
        transform: translateY(-8px);
    }}
    to {{
        opacity: 1;
        transform: translateY(0);
    }}
}}

[data-testid="stDecoration"] {{
    display: none;
}}

header[data-testid="stHeader"] {{
    background-color: #FFFFFF !important;
    background-image: none !important;
    backdrop-filter: none !important;
    height: 2.75rem !important;
    min-height: 2.75rem !important;
    border-bottom: 1px solid #ECECEC;
}}

section[data-testid="stMain"] .block-container,
.stMainBlockContainer,
.block-container {{
    padding-top: 3.75rem !important;
    padding-bottom: 2.5rem;
    max-width: 1280px;
}}

/* Bloc Marque officiel */
.fr-logo-img {{
    height: 108px;
    width: auto;
    object-fit: contain;
    display: block;
    flex-shrink: 0;
}}

.fr-logo-img--compact {{
    height: 82px;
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
    margin-top: 0.25rem;
    margin-bottom: 0.75rem;
    position: relative;
    z-index: 1;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1.25rem;
    flex-wrap: wrap;
}}

.fr-header__brand {{
    display: flex;
    align-items: center;
    gap: 1.25rem;
    flex: 1 1 520px;
}}

.fr-header__separator {{
    width: 1px;
    align-self: stretch;
    background-color: {BORDURE_GRISE};
}}

.fr-header__service-title {{
    margin: 0;
    font-size: 1.24rem;
    font-weight: 800;
    line-height: 1.28;
    color: {TEXTE_TITRE};
}}

.fr-header__service-tagline {{
    margin: 0.25rem 0 0 0;
    font-size: 0.88rem;
    color: {TEXTE_COURANT};
    line-height: 1.4;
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

/* Bandeau de périmètre actif */
.fr-perimeter-bar {{
    background-color: {BLEU_FRANCE_FOND};
    border-left: 4px solid {BLEU_FRANCE};
    border-radius: 0;
    padding: 0.65rem 1rem;
    margin-bottom: 0.9rem;
    font-size: 0.88rem;
    color: {TEXTE_TITRE};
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

/* Fiches régionales cliquables en 2 niveaux (sans texte parasite) */
.fr-regions-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
    gap: 0.85rem;
    align-items: start;
    margin-bottom: 1rem;
}}

.fr-region-accordion {{
    background-color: #FFFFFF;
    border: 1px solid {BORDURE_GRISE};
    border-left: 4px solid {BLEU_FRANCE};
    border-radius: 0;
    box-sizing: border-box;
    min-width: 0;
    overflow: hidden;
    transition: box-shadow 0.22s ease, border-color 0.2s ease;
}}

.fr-region-accordion:hover {{
    box-shadow: 0 4px 14px rgba(0, 0, 145, 0.08);
}}

.fr-region-accordion::details-content {{
    transition: block-size 0.3s cubic-bezier(0.22, 1, 0.36, 1),
        opacity 0.25s ease,
        content-visibility 0.3s allow-discrete;
    block-size: 0;
    opacity: 0;
    overflow: hidden;
}}

.fr-region-accordion[open]::details-content {{
    block-size: auto;
    opacity: 1;
}}

.fr-region-summary {{
    list-style: none;
    cursor: pointer;
    padding: 0.65rem 0.9rem;
    display: flex;
    flex-direction: column;
    gap: 0.55rem;
    box-sizing: border-box;
    transition: background-color 0.15s ease;
}}

.fr-region-summary::-webkit-details-marker {{
    display: none;
}}

.fr-region-summary:hover {{
    background-color: {BLEU_FRANCE_FOND};
}}

.fr-region-summary__top {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.5rem;
    min-height: 50px;
}}

.fr-region-logo {{
    height: 36px;
    max-width: 170px;
    width: auto;
    object-fit: contain;
    display: block;
}}

.fr-region-logo--occitanie {{
    height: 50px;
    max-width: 185px;
}}

.fr-region-logo--dark {{
    display: none;
}}

.stApp[data-theme="dark"] .fr-region-logo--light {{
    display: none;
}}

.stApp[data-theme="dark"] .fr-region-logo--dark {{
    display: block;
}}

.fr-region-name {{
    font-size: 0.92rem;
    font-weight: 700;
    color: {TEXTE_TITRE};
}}

.fr-region-arrow {{
    flex-shrink: 0;
    transition: transform 0.25s cubic-bezier(0.22, 1, 0.36, 1);
}}

.fr-region-accordion[open] .fr-region-arrow {{
    transform: rotate(180deg);
}}

.fr-region-summary__bottom {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.5rem;
    padding-top: 0.45rem;
    border-top: 1px solid #F0F0F0;
}}

.fr-region-label {{
    font-size: 0.8rem;
    font-weight: 600;
    color: {TEXTE_COURANT};
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}}

.fr-region-summary__bottom .fr-badge {{
    flex-shrink: 0;
}}

.fr-region-body {{
    border-top: 1px solid #EEEEEE;
    padding: 0.85rem 1rem;
    background-color: #FFFFFF;
}}

.fr-region-accordion[open] .fr-region-body {{
    animation: derouler-doux 0.28s cubic-bezier(0.22, 1, 0.36, 1);
}}

.fr-region-body__title {{
    margin: 0 0 0.25rem 0;
    font-size: 0.94rem;
    font-weight: 700;
    color: {TEXTE_TITRE};
}}

.fr-region-body__sub {{
    margin: 0 0 0.5rem 0;
    font-size: 0.78rem;
    color: {BLEU_FRANCE};
    font-weight: 600;
}}

.fr-region-desc {{
    margin: 0 0 0.75rem 0;
    font-size: 0.82rem;
    color: {TEXTE_COURANT};
    line-height: 1.45;
}}

.fr-region-stats {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 0.5rem 0.75rem;
    background-color: {FOND_ALT};
    padding: 0.65rem 0.75rem;
    border: 1px solid #EAEAEA;
}}

.fr-region-stat-label {{
    font-size: 0.7rem;
    font-weight: 700;
    text-transform: uppercase;
    color: {TEXTE_SECONDAIRE};
}}

.fr-region-stat-value {{
    font-size: 0.88rem;
    font-weight: 700;
    color: {TEXTE_TITRE};
    font-variant-numeric: tabular-nums;
}}

/* Grille KPI DSFR (5 tuiles) */
.fr-kpi-caption {{
    font-size: 0.78rem;
    color: {TEXTE_SECONDAIRE};
    margin: 0 0 0.45rem 0;
    font-weight: 500;
}}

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
    box-sizing: border-box;
    min-width: 0;
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}}

.fr-kpi-card:hover {{
    transform: translateY(-2px);
    box-shadow: 0 6px 16px rgba(0, 0, 145, 0.08);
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
    background-color: #D6F5F1;
    color: #005A50;
    border: 1px solid {COULEUR_EXPORT};
}}

.fr-badge-warning {{
    background-color: #FFE8D6;
    color: #8A3000;
    border: 1px solid {COULEUR_IMPORT};
}}

/* Onglets Streamlit -> style DSFR */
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

/* Barre latérale DSFR */
[data-testid="stSidebar"] {{
    background-color: #F6F6F6;
    border-right: 1px solid #E5E5E5;
}}

.fr-sidebar-header {{
    border-bottom: 1px solid {BORDURE_GRISE};
    padding-bottom: 0.65rem;
    margin: 0.15rem 0 1.05rem 0;
}}

.fr-sidebar-eyebrow {{
    margin: 0 0 0.18rem 0;
    font-size: 0.7rem;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: {BLEU_FRANCE};
}}

.fr-sidebar-title {{
    margin: 0;
    font-size: 1.08rem;
    font-weight: 800;
    color: {TEXTE_TITRE};
    line-height: 1.25;
}}

[data-testid="stSidebar"] label,
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {{
    color: {TEXTE_TITRE} !important;
    font-weight: 600 !important;
    font-size: 0.875rem !important;
    opacity: 1 !important;
}}

[data-testid="stSidebar"] [data-baseweb="select"] > div {{
    background-color: #FFFFFF !important;
    border: 1px solid #E5E5E5 !important;
    border-bottom: 2px solid {TEXTE_COURANT} !important;
    border-radius: 0 !important;
    min-height: 2.5rem;
}}

[data-testid="stSidebar"] [data-baseweb="select"] > div:focus-within {{
    border-bottom: 2px solid {BLEU_FRANCE} !important;
    box-shadow: none !important;
}}

[data-testid="stSidebar"] span[data-baseweb="tag"] {{
    background-color: {BLEU_FRANCE} !important;
    color: #FFFFFF !important;
    border-radius: 2px !important;
    font-weight: 600 !important;
    transition: background-color 0.15s ease;
}}

[data-testid="stSidebar"] span[data-baseweb="tag"]:hover {{
    background-color: {BLEU_FRANCE_HOVER} !important;
}}

[data-testid="stSidebar"] span[data-baseweb="tag"] span,
[data-testid="stSidebar"] span[data-baseweb="tag"] svg {{
    color: #FFFFFF !important;
    fill: #FFFFFF !important;
    opacity: 1 !important;
}}

[data-testid="stSidebar"] [data-testid="stDateInput"] > div > div {{
    background-color: #FFFFFF !important;
    border: 1px solid #E5E5E5 !important;
    border-bottom: 2px solid {TEXTE_COURANT} !important;
    border-radius: 0 !important;
}}

[data-testid="stSidebar"] [data-testid="stDateInput"] > div > div:focus-within {{
    border-bottom: 2px solid {BLEU_FRANCE} !important;
}}

[data-testid="stSidebar"] [data-testid="stDateInput"] input {{
    color: {TEXTE_TITRE} !important;
    -webkit-text-fill-color: {TEXTE_TITRE} !important;
    opacity: 1 !important;
    font-weight: 600 !important;
    background-color: #FFFFFF !important;
}}

[data-testid="stSidebar"] [data-testid="stDateInput"] svg {{
    fill: {BLEU_FRANCE} !important;
    color: {BLEU_FRANCE} !important;
}}

.fr-sidebar-sep {{
    border: 0;
    border-top: 1px solid #E0E0E0;
    margin: 1.05rem 0;
}}

[data-testid="stSidebar"] .stDownloadButton {{
    margin: 0.25rem 0 0.25rem 0;
}}

[data-testid="stSidebar"] .stDownloadButton > button {{
    background-color: {BLEU_FRANCE} !important;
    color: #FFFFFF !important;
    border: 1.5px solid {BLEU_FRANCE} !important;
    border-radius: 0 !important;
    font-weight: 700 !important;
    font-size: 0.875rem !important;
    min-height: 2.65rem;
    width: 100%;
    transition: background-color 0.18s ease, border-color 0.18s ease;
}}

[data-testid="stSidebar"] .stDownloadButton > button:hover {{
    background-color: {BLEU_FRANCE_HOVER} !important;
    border-color: {BLEU_FRANCE_HOVER} !important;
    color: #FFFFFF !important;
}}

.fr-sidebar-note {{
    background-color: #FFFFFF;
    border: none;
    border-left: 4px solid {BLEU_FRANCE};
    padding: 1rem;
    margin-top: 0.35rem;
    font-size: 0.8rem;
    color: {TEXTE_COURANT};
    line-height: 1.45;
}}

.fr-sidebar-note__title {{
    margin: 0 0 0.55rem 0;
    font-size: 0.82rem;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.03em;
    color: {TEXTE_TITRE};
}}

.fr-sidebar-ref {{
    display: flex;
    align-items: baseline;
    gap: 0.45rem;
    margin-bottom: 0.35rem;
}}

.fr-sidebar-ref:last-child {{
    margin-bottom: 0;
}}

.fr-sidebar-ref__tag {{
    display: inline-block;
    min-width: 3.1rem;
    font-size: 0.72rem;
    font-weight: 800;
    text-transform: uppercase;
    color: {BLEU_FRANCE};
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

/* Mini-FAQ DSFR (.fr-faq) */
.fr-faq {{
    margin: 1rem 0 1.25rem 0;
    border-top: 1px solid {BORDURE_GRISE};
}}

.fr-faq__heading {{
    margin: 1rem 0 0.5rem 0;
    font-size: 1rem;
    font-weight: 700;
    color: {TEXTE_TITRE};
}}

.fr-faq-item {{
    background-color: #FFFFFF;
    border-bottom: 1px solid {BORDURE_GRISE};
    border-left: 3px solid transparent;
    transition: border-color 0.2s ease;
}}

.fr-faq-item::details-content {{
    transition: block-size 0.28s cubic-bezier(0.22, 1, 0.36, 1),
        opacity 0.22s ease,
        content-visibility 0.28s allow-discrete;
    block-size: 0;
    opacity: 0;
    overflow: hidden;
}}

.fr-faq-item[open]::details-content {{
    block-size: auto;
    opacity: 1;
}}

.fr-faq-item[open] {{
    border-left-color: {BLEU_FRANCE};
}}

.fr-faq-question {{
    list-style: none;
    cursor: pointer;
    padding: 0.75rem 0.9rem;
    font-size: 0.92rem;
    font-weight: 700;
    color: {BLEU_FRANCE};
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.75rem;
}}

.fr-faq-question::-webkit-details-marker {{
    display: none;
}}

.fr-faq-question:hover {{
    background-color: {BLEU_FRANCE_FOND};
}}

.fr-faq-item[open] .fr-region-arrow {{
    transform: rotate(180deg);
}}

.fr-faq-answer {{
    padding: 0 0.9rem 0.85rem 0.9rem;
    font-size: 0.88rem;
    color: {TEXTE_COURANT};
    line-height: 1.5;
}}

.fr-faq-item[open] .fr-faq-answer {{
    animation: derouler-doux 0.28s cubic-bezier(0.22, 1, 0.36, 1);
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
    _ = st.markdown(_compacter_html(css), unsafe_allow_html=True)


def afficher_entete_dsfr(
    titre: str,
    sous_titre: str = "",
    periode_label: str = "Données officielles · 2021–2026",
) -> None:
    """Affiche l'en-tête République Française et le fil d'Ariane."""
    titre_safe = html.escape(titre)
    periode_safe = html.escape(periode_label)
    sous_titre_html = (
        f'<p class="fr-header__service-tagline">{html.escape(sous_titre)}</p>'
        if sous_titre
        else ""
    )
    bloc_html = f"""
<header class="fr-header">
<div class="fr-header__brand">
{bloc_marque_html(compact=False)}
<div class="fr-header__separator"></div>
<div>
<p class="fr-header__service-title">{titre_safe}</p>
{sous_titre_html}
</div>
</div>
<div class="fr-header__badges">
<span class="fr-pill">{periode_safe}</span>
<span class="fr-pill fr-pill--neutral">Analyse descriptive</span>
</div>
</header>
<nav class="fr-breadcrumb" aria-label="Fil d'Ariane">
Accueil &rsaquo; Transition énergétique &rsaquo;
<strong>Observatoire régional du mix électrique</strong>
</nav>
"""
    _ = st.markdown(_compacter_html(bloc_html), unsafe_allow_html=True)


def afficher_bandeau_perimetre(
    regions: list[str],
    debut_str: str,
    fin_str: str,
    nb_lignes: int,
) -> None:
    """Affiche le bandeau Bleu France résumant le périmètre filtré."""
    regions_safe = html.escape(", ".join(regions))
    debut_safe = html.escape(debut_str)
    fin_safe = html.escape(fin_str)
    nb_formate = f"{nb_lignes:,}".replace(",", " ")
    bandeau_html = f"""
<div class="fr-perimeter-bar">
<div>
<strong>Périmètre actif :</strong> {regions_safe}
&nbsp;|&nbsp; Du <strong>{debut_safe}</strong> au <strong>{fin_safe}</strong>
</div>
<div class="fr-perimeter-bar__meta">
{nb_formate} relevés demi-horaires analysés
</div>
</div>
"""
    _ = st.markdown(_compacter_html(bandeau_html), unsafe_allow_html=True)


def afficher_fiches_regions_dsfr(fiches: list[dict[str, str]]) -> None:
    """Affiche des cartes-logos régionales cliquables en 2 niveaux."""
    cartes_html: list[str] = []
    for fiche in fiches:
        nom = fiche.get("nom", "")
        nom_safe = html.escape(nom)
        fichier_logo = LOGOS_REGIONS.get(nom)
        uri_logo = charger_logo_data_uri(fichier_logo) if fichier_logo else ""
        classe_region = (
            "fr-region-logo fr-region-logo--occitanie"
            if nom == "Occitanie"
            else "fr-region-logo"
        )
        fichier_logo_dark = LOGOS_REGIONS_DARK.get(nom)
        uri_dark = (
            charger_logo_data_uri(fichier_logo_dark) if fichier_logo_dark else ""
        )
        if uri_logo and uri_dark:
            entete_region = (
                f'<img class="{classe_region} fr-region-logo--light" '
                f'src="{uri_logo}" alt="Logo {nom_safe}" />'
                f'<img class="{classe_region} fr-region-logo--dark" '
                f'src="{uri_dark}" alt="Logo {nom_safe}" />'
            )
        elif uri_logo:
            entete_region = (
                f'<img class="{classe_region}" src="{uri_logo}" '
                f'alt="Logo {nom_safe}" />'
            )
        else:
            entete_region = f'<span class="fr-region-name">{nom_safe}</span>'

        variante = fiche.get("variante_solde", "info")
        if variante not in {"info", "success", "warning"}:
            variante = "info"
        sens_safe = html.escape(fiche.get("sens_solde", ""))
        resume_prod_safe = html.escape(
            fiche.get("resume_prod", fiche.get("filiere_dominante", ""))
        )
        desc_safe = html.escape(
            DESCRIPTIONS_REGIONS.get(
                nom,
                "Profil énergétique régional issu des données RTE éCO2mix et INSEE.",
            )
        )
        stats = [
            ("Population INSEE", fiche.get("population", "-")),
            ("Consommation", fiche.get("conso", "-")),
            ("Intensité / hab", fiche.get("conso_hab", "-")),
            ("Conso couverte en EnR", fiche.get("taux_enr", "-")),
            ("Solde échanges", fiche.get("solde", "-")),
            ("Pointe max", fiche.get("pointe", "-")),
        ]
        stats_html = "".join(
            "".join(
                [
                    f'<div><div class="fr-region-stat-label">{html.escape(k)}</div>',
                    f'<div class="fr-region-stat-value">{html.escape(v)}</div></div>',
                ]
            )
            for k, v in stats
        )
        cartes_html.append(
            "".join(
                [
                    '<details class="fr-region-accordion">',
                    '<summary class="fr-region-summary">',
                    f'<div class="fr-region-summary__top">{entete_region}{CHEVRON_SVG}</div>',
                    '<div class="fr-region-summary__bottom">',
                    f'<span class="fr-region-label">{nom_safe}</span>',
                    f'<span class="fr-badge fr-badge-{variante}">{sens_safe}</span>',
                    "</div>",
                    "</summary>",
                    '<div class="fr-region-body">',
                    f'<p class="fr-region-body__title">{nom_safe}</p>',
                    f'<p class="fr-region-body__sub">{resume_prod_safe}</p>',
                    f'<p class="fr-region-desc">{desc_safe}</p>',
                    f'<div class="fr-region-stats">{stats_html}</div>',
                    "</div>",
                    "</details>",
                ]
            )
        )

    _ = st.markdown(
        _compacter_html(f'<div class="fr-regions-grid">{"".join(cartes_html)}</div>'),
        unsafe_allow_html=True,
    )


def afficher_kpis_dsfr(
    cartes: list[dict[str, str]],
    legende: str = "",
) -> None:
    """Affiche la grille de tuiles KPI au format DSFR."""
    tuiles: list[str] = []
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
            "".join(
                [
                    f'<div class="fr-kpi-card" title="{infobulle}">',
                    f'<div><div class="fr-kpi-card__label">{label}</div>',
                    f'<div class="fr-kpi-card__value">{valeur}</div></div>',
                    f"{badge_html}",
                    "</div>",
                ]
            )
        )
    legende_html = (
        f'<p class="fr-kpi-caption">{html.escape(legende)}</p>' if legende else ""
    )
    _ = st.markdown(
        _compacter_html(
            f'{legende_html}<div class="fr-kpi-grid">{"".join(tuiles)}</div>'
        ),
        unsafe_allow_html=True,
    )


def afficher_callout_dsfr(titre: str, contenu_html: str) -> None:
    """Affiche un bloc de mise en avant officiel (.fr-callout)."""
    titre_safe = html.escape(titre)
    bloc_html = f"""
<div class="fr-callout">
<p class="fr-callout__title">{titre_safe}</p>
<div class="fr-callout__body">{contenu_html}</div>
</div>
"""
    _ = st.markdown(_compacter_html(bloc_html), unsafe_allow_html=True)


def afficher_faq_dsfr(titre: str, questions: list[tuple[str, str]]) -> None:
    """Affiche un accordéon mini-FAQ au format DSFR."""
    titre_safe = html.escape(titre)
    items_html = "".join(
        "".join(
            [
                '<details class="fr-faq-item">',
                '<summary class="fr-faq-question">',
                f"<span>{html.escape(q)}</span>{CHEVRON_SVG}",
                "</summary>",
                f'<div class="fr-faq-answer">{r}</div>',
                "</details>",
            ]
        )
        for q, r in questions
    )
    bloc_html = f"""
<p class="fr-faq__heading">{titre_safe}</p>
<div class="fr-faq">{items_html}</div>
"""
    _ = st.markdown(_compacter_html(bloc_html), unsafe_allow_html=True)


def afficher_pied_de_page_dsfr(date_max_str: str) -> None:
    """Affiche le pied de page institutionnel avec sources et licence."""
    date_safe = html.escape(date_max_str)
    footer_html = f"""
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
"""
    _ = st.markdown(_compacter_html(footer_html), unsafe_allow_html=True)


def configurer_altair_dsfr(
    chart: alt.Chart | alt.LayerChart | alt.FacetChart,
) -> alt.Chart | alt.LayerChart | alt.FacetChart:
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
