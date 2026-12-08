"""Carte de France interactive des 13 régions et flux animés (hors-ligne)."""

import html
import json
import math
from collections.abc import Iterable
from functools import lru_cache
from pathlib import Path
from typing import Protocol, TypedDict, cast

import streamlit.components.v1 as components

from app.dsfr_theme import (
    COULEUR_EXPORT,
    COULEUR_IMPORT,
    COULEURS_REGIONS,
    COULEURS_REGIONS_FALLBACK,
)
from app.dsfr_theme import (
    COULEURS_FILIERES as PALETTE_FILIERES_DSFR,
)
from src.indicators import COLONNES_ENR, COLONNES_PRODUCTION

CHEMIN_REGIONS_SVG = (
    Path(__file__).resolve().parent / "assets" / "regions_france.json"
)


class RegionSvg(TypedDict):
    """Géométrie et centroïde d'une région sur la carte SVG."""

    code: str
    d: str
    centre: list[float]


class DonneeRegion(TypedDict):
    """Indicateurs agrégés d'une région sélectionnée."""

    nom: str
    conso: float
    taux_enr: float
    part_enr_prod: float
    solde: float


class FiliereInfo(TypedDict):
    """Détail d'une filière de production pour le panneau interactif."""

    nom: str
    twh: float
    twh_str: str
    pct: float
    pct_str: str
    est_enr: bool
    couleur: str


class FluxInfo(TypedDict):
    """Flux directionnel animé entre deux régions."""

    id: str
    src_nom: str
    dst_nom: str
    path: str
    volume: float
    principal: bool

COULEURS_FILIERES: dict[str, str] = {
    "Hydraulique": PALETTE_FILIERES_DSFR["Hydraulique"],
    "Eolien": PALETTE_FILIERES_DSFR["Éolien"],
    "Solaire": PALETTE_FILIERES_DSFR["Solaire"],
    "Bioénergies": PALETTE_FILIERES_DSFR["Bioénergies"],
    "Nucléaire": PALETTE_FILIERES_DSFR["Nucléaire"],
    "Thermique": PALETTE_FILIERES_DSFR["Thermique"],
}
LIBELLES_FILIERES: dict[str, str] = {
    "Hydraulique": "Hydraulique (barrages)",
    "Solaire": "Solaire",
    "Eolien": "Éolien",
    "Bioénergies": "Bioénergies (bois, biogaz, déchets)",
    "Nucléaire": "Nucléaire",
    "Thermique": "Thermique (gaz, fossile)",
}


@lru_cache(maxsize=1)
def _charger_regions_svg() -> dict[str, RegionSvg]:
    """Charge les tracés SVG et centroïdes des 13 régions métropolitaines."""
    contenu = CHEMIN_REGIONS_SVG.read_text(encoding="utf-8")
    decode = json.JSONDecoder().raw_decode
    resultat: dict[str, RegionSvg] = {}
    brut, _ = cast(tuple[object, int], decode(contenu.lstrip()))
    if isinstance(brut, dict):
        return cast(dict[str, RegionSvg], brut)
    return resultat


def _centre_region(
    regions_svg: dict[str, RegionSvg],
    nom: str,
) -> tuple[float, float]:
    """Retourne les coordonnées projetées (x, y) du centroïde d'une région."""
    info = regions_svg.get(nom)
    if not info:
        return 280.0, 270.0
    centre = info["centre"]
    return float(centre[0]), float(centre[1])


def _chemin_courbe(
    src: tuple[float, float],
    dst: tuple[float, float],
    courbure: float,
) -> str:
    """Calcule une courbe de Bézier quadratique raccourcie avant la cible."""
    x1, y1 = src
    x2, y2 = dst
    dx = x2 - x1
    dy = y2 - y1
    dist = math.hypot(dx, dy) or 1.0
    ux, uy = dx / dist, dy / dist

    sx = x1 + ux * 12.0
    sy = y1 + uy * 12.0
    ex = x2 - ux * 15.0
    ey = y2 - uy * 15.0

    mx = (sx + ex) / 2.0 - uy * courbure
    my = (sy + ey) / 2.0 + ux * courbure
    return f"M {sx:.1f},{sy:.1f} Q {mx:.1f},{my:.1f} {ex:.1f},{ey:.1f}"


def _construire_flux(
    donnees_regions: list[DonneeRegion],
    regions_svg: dict[str, RegionSvg],
) -> list[FluxInfo]:
    """Relie les régions exportatrices sélectionnées aux importatrices."""
    exportatrices = [r for r in donnees_regions if r["solde"] < 0]
    importatrices = [r for r in donnees_regions if r["solde"] > 0]

    if not exportatrices or not importatrices:
        return []

    total_imp = sum(r["solde"] for r in importatrices) or 1.0
    flux: list[FluxInfo] = []
    paires_creees = 0

    for exp in exportatrices:
        nom_exp = exp["nom"]
        pos_exp = _centre_region(regions_svg, nom_exp)
        cap_exp = abs(exp["solde"])
        for idx, imp in enumerate(importatrices):
            nom_imp = imp["nom"]
            pos_imp = _centre_region(regions_svg, nom_imp)
            part = imp["solde"] / total_imp
            volume = round(min(cap_exp, total_imp) * part, 1)
            courbure = 26.0 if idx % 2 == 0 else -26.0
            flux.append(
                {
                    "id": f"flux-{paires_creees}",
                    "src_nom": nom_exp,
                    "dst_nom": nom_imp,
                    "path": _chemin_courbe(pos_exp, pos_imp, courbure),
                    "volume": max(volume, 5.0),
                    "principal": volume >= 50.0,
                }
            )
            paires_creees += 1

    return flux


def _formater_fr(nombre: float, decimales: int = 1) -> str:
    """Formate un nombre avec espace milliers et virgule."""
    return f"{nombre:,.{decimales}f}".replace(",", " ").replace(".", ",")


class _ScalaireItem(Protocol):
    def item(self) -> object: ...


class TableauRecap(Protocol):
    @property
    def columns(self) -> object: ...

    def itertuples(
        self,
        index: bool = ...,
        name: str | None = ...,
    ) -> Iterable[tuple[object, ...]]: ...


def vers_float(valeur: object) -> float:
    """Convertit proprement un scalaire (Python, NumPy ou Pandas) en float."""
    if isinstance(valeur, (int, float, str)):
        return float(valeur)
    if hasattr(valeur, "item"):
        brut = cast(_ScalaireItem, valeur).item()
        if isinstance(brut, (int, float, str)):
            return float(brut)
    return 0.0


def _indexer_recapitulatif(
    recap_df: TableauRecap,
) -> dict[str, dict[str, float]]:
    """Indexe les colonnes numériques du récapitulatif régional par nom."""
    colonnes_brutes = recap_df.columns
    if not isinstance(colonnes_brutes, Iterable):
        return {}
    colonnes = [str(col) for col in colonnes_brutes]
    if "Région" not in colonnes:
        return {}
    idx_reg = colonnes.index("Région")
    par_region: dict[str, dict[str, float]] = {}
    for tuple_ligne in recap_df.itertuples(index=False, name=None):
        nom_reg = str(tuple_ligne[idx_reg])
        valeurs: dict[str, float] = {}
        for i, col in enumerate(colonnes):
            if i != idx_reg:
                valeurs[col] = vers_float(tuple_ligne[i])
        par_region[nom_reg] = valeurs
    return par_region


def _extraire_filieres_region(
    row: dict[str, float],
    filieres_twh: list[str],
    enr_noms: set[str],
    prod_tot: float,
) -> list[FiliereInfo]:
    """Construit la liste triée et explicite des filières d'une région."""
    if prod_tot <= 0:
        return []
    filieres: list[FiliereInfo] = []
    for col_twh in filieres_twh:
        nom_brut = col_twh.replace(" (TWh)", "")
        val_twh = vers_float(row.get(col_twh, 0.0))
        if val_twh <= 0:
            continue
        pct = round(val_twh / prod_tot * 100.0, 1)
        filieres.append(
            {
                "nom": LIBELLES_FILIERES.get(nom_brut, nom_brut),
                "twh": val_twh,
                "twh_str": f"{_formater_fr(val_twh, 2)} TWh",
                "pct": pct,
                "pct_str": f"{_formater_fr(pct, 1)} %",
                "est_enr": nom_fil_enr(nom_brut, enr_noms),
                "couleur": COULEURS_FILIERES.get(nom_brut, "#666666"),
            }
        )
    filieres.sort(key=lambda f: f["twh"], reverse=True)
    return filieres


def nom_fil_enr(nom_brut: str, enr_noms: set[str]) -> bool:
    """Indique si une filière appartient aux énergies renouvelables."""
    return nom_brut in enr_noms


def generer_html_carte_flux(
    recap_df: TableauRecap,
    regions_choisies: list[str],
    periode_label: str = "2021–2026",
) -> str:
    """Génère la carte interactive des 13 régions avec animations fluides."""
    regions_svg = _charger_regions_svg()
    recap_par_nom = _indexer_recapitulatif(recap_df)
    filieres_twh = [c.replace(" (MW)", " (TWh)") for c in COLONNES_PRODUCTION]
    enr_twh = [c.replace(" (MW)", " (TWh)") for c in COLONNES_ENR]
    enr_noms = {c.replace(" (MW)", "") for c in COLONNES_ENR}

    donnees_regions: list[DonneeRegion] = []
    donnees_par_nom: dict[str, DonneeRegion] = {}
    regions_json: dict[str, dict[str, object]] = {}

    for reg in regions_choisies:
        nom_str = str(reg)
        if nom_str not in recap_par_nom:
            continue
        row = recap_par_nom[nom_str]
        prod_tot = sum(row.get(col, 0.0) for col in filieres_twh)
        prod_enr = sum(row.get(col, 0.0) for col in enr_twh)
        prod_non_enr = max(0.0, prod_tot - prod_enr)
        part_enr_prod = (prod_enr / prod_tot * 100.0) if prod_tot > 0 else 0.0
        part_non_enr = max(0.0, 100.0 - part_enr_prod) if prod_tot > 0 else 0.0
        solde = row.get("Solde échanges (TWh)", 0.0)
        conso_reg = row.get("Conso (TWh)", 0.0)
        taux_enr_reg = row.get("Taux EnR (%)", 0.0)
        est_export = solde < 0
        signe = "" if est_export else "+"
        solde_str = f"{signe}{_formater_fr(solde, 1)} TWh"
        px, py = _centre_region(regions_svg, nom_str)
        filieres = _extraire_filieres_region(row, filieres_twh, enr_noms, prod_tot)

        entree: DonneeRegion = {
            "nom": nom_str,
            "conso": conso_reg,
            "taux_enr": taux_enr_reg,
            "part_enr_prod": part_enr_prod,
            "solde": solde,
        }
        donnees_regions.append(entree)
        donnees_par_nom[nom_str] = entree
        regions_json[nom_str] = {
            "nom": nom_str,
            "px": px,
            "py": py,
            "est_export": est_export,
            "statut": "↗ Exportateur" if est_export else "↙ Importateur",
            "solde_str": solde_str,
            "conso_str": f"{_formater_fr(conso_reg, 1)} TWh",
            "prod_tot_str": f"{_formater_fr(prod_tot, 1)} TWh",
            "prod_enr_str": f"{_formater_fr(prod_enr, 1)} TWh",
            "prod_non_enr_str": f"{_formater_fr(prod_non_enr, 1)} TWh",
            "taux_enr_str": f"{_formater_fr(taux_enr_reg, 1)} %",
            "part_enr_prod_str": f"{_formater_fr(part_enr_prod, 0)} %",
            "part_non_enr_str": f"{_formater_fr(part_non_enr, 0)} %",
            "flux_dir": (
                "Exporte son surplus d'électricité vers les régions en déficit."
                if est_export
                else "Reçoit de l'électricité depuis les régions exportatrices."
            ),
            "filieres": filieres,
        }

    flux = _construire_flux(donnees_regions, regions_svg)

    # Polygones des 13 régions métropolitaines
    polygones_fond: list[str] = []
    polygones_actifs: list[str] = []
    for nom_reg, info in regions_svg.items():
        chemin_d = str(info["d"])
        nom_safe = html.escape(nom_reg)
        if nom_reg not in donnees_par_nom:
            if nom_reg == "Corse":
                cx, cy = info["centre"]
                libelle_corse = "Corse — Hors périmètre éCO2mix continental"
                polygones_fond.append(
                    "".join(
                        [
                            '<g class="region-corse" ',
                            f'aria-label="{libelle_corse}">',
                            f"<title>{libelle_corse}</title>",
                            f'<path d="{chemin_d}" fill="#D6DCE5" ',
                            'stroke="#94A3B8" stroke-width="1.3" ',
                            'stroke-dasharray="3 2" stroke-linejoin="round" />',
                            f'<text x="{cx:.1f}" y="{float(cy) + 52:.1f}" ',
                            'text-anchor="middle" font-size="8.2" ',
                            'font-weight="600" fill="#5C6672">',
                            "Corse · hors périmètre</text></g>",
                        ]
                    )
                )
            else:
                polygones_fond.append(
                    "".join(
                        [
                            f'<path d="{chemin_d}" fill="#EEF2F7" ',
                            'stroke="#FFFFFF" stroke-width="1.3" ',
                            'stroke-linejoin="round" />',
                        ]
                    )
                )
            continue
        solde = donnees_par_nom[nom_reg]["solde"]
        est_export = solde < 0
        classe_poly = "region-poly--exp" if est_export else "region-poly--imp"
        polygones_actifs.append(
            "".join(
                [
                    f'<g class="region-noeud" data-region="{nom_safe}" ',
                    f'role="button" tabindex="0" aria-label="Zoomer sur {nom_safe}">',
                    f'<path d="{chemin_d}" class="region-poly {classe_poly}" />',
                    "</g>",
                ]
            )
        )

    # Flux animés avec 3 particules échelonnées
    defs_chemins: list[str] = []
    couches_flux: list[str] = []
    for item in flux:
        fid = str(item["id"])
        chemin = str(item["path"])
        src_nom = html.escape(str(item.get("src_nom", "")))
        dst_nom = html.escape(str(item.get("dst_nom", "")))
        principal = bool(item["principal"])
        largeur = 4.2 if principal else 2.6
        duree_sec = 2.1 if principal else 2.9
        d1 = f"{duree_sec / 3:.2f}s"
        d2 = f"{2 * duree_sec / 3:.2f}s"
        couleur = "#000091"

        defs_chemins.append(f'<path id="{fid}" d="{chemin}" />')
        couches_flux.append(
            "".join(
                [
                    f'<g class="flux-groupe" data-src="{src_nom}" ',
                    f'data-dst="{dst_nom}">',
                    f'<path d="{chemin}" fill="none" stroke="{couleur}" ',
                    f'stroke-opacity="0.18" stroke-width="{largeur + 4.0}" ',
                    'stroke-linecap="round" />',
                    f'<path d="{chemin}" fill="none" stroke="{couleur}" ',
                    f'stroke-width="{largeur}" stroke-dasharray="10 8" ',
                    'marker-end="url(#fleche-principale)" class="flux-anime" />',
                    f'<circle r="4.0" fill="#FFFFFF" stroke="{couleur}" ',
                    'stroke-width="2">',
                    f'<animateMotion dur="{duree_sec:.1f}s" ',
                    'repeatCount="indefinite">',
                    f'<mpath href="#{fid}" /></animateMotion></circle>',
                    f'<circle r="4.0" fill="#FFFFFF" stroke="{couleur}" ',
                    'stroke-width="2">',
                    f'<animateMotion dur="{duree_sec:.1f}s" begin="{d1}" ',
                    'repeatCount="indefinite"><mpath href="#',
                    fid,
                    '" /></animateMotion></circle>',
                    f'<circle r="4.0" fill="#FFFFFF" stroke="{couleur}" ',
                    'stroke-width="2">',
                    f'<animateMotion dur="{duree_sec:.1f}s" begin="{d2}" ',
                    'repeatCount="indefinite"><mpath href="#',
                    fid,
                    '" /></animateMotion></circle></g>',
                ]
            )
        )

    offsets_labels: dict[str, tuple[float, float]] = {
        "Île-de-France": (0.0, -34.0),
        "Auvergne-Rhône-Alpes": (14.0, -36.0),
        "Occitanie": (0.0, 28.0),
    }

    etiquettes_actives: list[str] = []
    for reg in donnees_regions:
        nom = reg["nom"]
        nom_safe = html.escape(nom)
        solde = reg["solde"]
        est_export = solde < 0
        couleur = "#005A50" if est_export else "#8A3000"
        bordure = COULEUR_EXPORT if est_export else COULEUR_IMPORT
        fond_badge = "#D6F5F1" if est_export else "#FFE8D6"
        signe = "" if est_export else "+"
        verbe = "Exporte" if est_export else "Importe"
        fleche = "↗" if est_export else "↙"
        solde_label = f"{fleche} {signe}{_formater_fr(solde, 1)} TWh · {verbe}"

        px, py = _centre_region(regions_svg, nom)
        ox, oy = offsets_labels.get(nom, (0.0, -28.0))
        largeur_box = max(
            142.0,
            len(nom) * 6.5 + 22.0,
            len(solde_label) * 5.8 + 20.0,
        )
        marge_x = largeur_box / 2.0 + 6.0
        lx = max(marge_x, min(560.0 - marge_x, px + ox))
        ly = max(24.0, min(500.0, py + oy))
        w_badge = largeur_box - 16.0

        etiquettes_actives.append(
            "".join(
                [
                    f'<g class="region-noeud" data-region="{nom_safe}" ',
                    f'role="button" tabindex="0" aria-label="Zoomer sur {nom_safe}">',
                    f'<circle cx="{px}" cy="{py}" r="14" fill="{bordure}" ',
                    'fill-opacity="0.22" class="halo-pulsant" />',
                    f'<circle cx="{px}" cy="{py}" r="6.8" fill="{bordure}" ',
                    'stroke="#FFFFFF" stroke-width="2.2" />',
                    f'<g transform="translate({lx:.1f}, {ly:.1f})" ',
                    'filter="url(#ombre-label)">',
                    f'<rect x="{-largeur_box / 2:.1f}" y="-17" ',
                    f'width="{largeur_box:.1f}" height="35" rx="2" ',
                    'fill="#FFFFFF" stroke="#DDDDDD" stroke-width="1" ',
                    'class="region-box" />',
                    f'<rect x="{-largeur_box / 2:.1f}" y="-17" width="4" ',
                    f'height="35" fill="{bordure}" />',
                    '<text x="2" y="-4" text-anchor="middle" ',
                    'font-size="10.5" font-weight="700" fill="#161616">',
                    f"{nom_safe}</text>",
                    f'<rect x="{-w_badge / 2:.1f}" y="1.5" ',
                    f'width="{w_badge:.1f}" height="13.5" rx="2" ',
                    f'fill="{fond_badge}" />',
                    '<text x="0" y="11" text-anchor="middle" ',
                    f'font-size="9.2" font-weight="700" fill="{couleur}">',
                    f"{html.escape(solde_label)}</text></g></g>",
                ]
            )
        )

    boutons_regions: list[str] = []
    idx_fallback = 0
    for reg in donnees_regions:
        nom_brut = reg["nom"]
        nom = html.escape(nom_brut)
        if nom_brut in COULEURS_REGIONS:
            pastille = COULEURS_REGIONS[nom_brut]
        else:
            pastille = COULEURS_REGIONS_FALLBACK[
                idx_fallback % len(COULEURS_REGIONS_FALLBACK)
            ]
            idx_fallback += 1
        solde = reg["solde"]
        est_export = solde < 0
        classe_badge = "badge-exp" if est_export else "badge-imp"
        statut = "↗ Exportateur" if est_export else "↙ Importateur"
        signe = "" if est_export else "+"
        solde_str = f"{signe}{_formater_fr(solde, 1)} TWh"
        boutons_regions.append(
            "".join(
                [
                    '<button type="button" class="region-btn" ',
                    f'data-region="{nom}">',
                    '<span class="region-btn__dot" ',
                    f'style="background:{pastille};"></span>',
                    f'<span class="region-btn__name">{nom}</span>',
                    f'<span class="reg-badge {classe_badge}">',
                    f"{statut} ({html.escape(solde_str)})</span>",
                    "</button>",
                ]
            )
        )

    periode_glob = html.escape(periode_label)
    json_donnees = json.dumps(regions_json, ensure_ascii=False).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8" />
<style>
* {{ box-sizing: border-box; }}
body {{
  margin: 0;
  padding: 0;
  overflow: hidden;
  font-family: "Marianne", "Segoe UI", -apple-system, BlinkMacSystemFont, Arial, sans-serif;
  color: #161616;
  background: #FFFFFF;
}}
.carte-shell {{
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  width: 100%;
}}
.carte-panel {{
  border: 1px solid #DDDDDD;
  border-top: 3px solid #000091;
  background: #FAFBFF;
  padding: 0.6rem 0.9rem;
  width: 100%;
}}
.carte-titre {{
  font-size: 0.95rem;
  font-weight: 800;
  color: #161616;
  margin: 0 0 0.15rem 0;
}}
.carte-indice {{
  font-size: 0.74rem;
  color: #666666;
  margin: 0 0 0.35rem 0;
}}
.carte-stage {{
  position: relative;
  width: 100%;
  background: #FAFBFF;
}}
.carte-focus-pill {{
  display: none;
  position: absolute;
  top: 6px;
  left: 6px;
  background: #FFFFFF;
  border: 1px solid #000091;
  color: #000091;
  font-size: 0.74rem;
  font-weight: 700;
  padding: 0.22rem 0.55rem;
  align-items: center;
  gap: 0.45rem;
  z-index: 8;
  animation: derouler-panneau 0.25s cubic-bezier(0.22, 1, 0.36, 1);
}}
.carte-focus-pill.visible {{
  display: inline-flex;
}}
.focus-close {{
  background: transparent;
  border: none;
  color: #000091;
  font-weight: 800;
  cursor: pointer;
  padding: 0;
  line-height: 1;
}}
.zoom-controls {{
  position: absolute;
  top: 6px;
  right: 6px;
  display: flex;
  gap: 4px;
  z-index: 8;
}}
.zoom-btn {{
  background: #FFFFFF;
  color: #000091;
  border: 1px solid #000091;
  border-radius: 0;
  font-size: 0.75rem;
  font-weight: 700;
  padding: 0.2rem 0.48rem;
  cursor: pointer;
  line-height: 1.2;
  transition: background-color 0.15s ease;
}}
.zoom-btn:hover {{
  background: #F5F5FE;
}}
.region-noeud {{
  cursor: pointer;
}}
.region-poly {{
  stroke-linejoin: round;
  transition: fill 0.22s ease, stroke-width 0.2s ease, filter 0.2s ease;
}}
.region-poly--exp {{
  fill: #BCEAE5;
  stroke: #00897B;
  stroke-width: 1.8;
}}
.region-poly--imp {{
  fill: #FAD7BF;
  stroke: #C94A00;
  stroke-width: 1.8;
}}
.region-noeud:hover .region-poly--exp {{
  fill: #9ADCD5;
}}
.region-noeud:hover .region-poly--imp {{
  fill: #F6C09C;
}}
.region-noeud.noeud-actif .region-poly--exp {{
  fill: #7ECFC7;
  stroke-width: 2.5;
}}
.region-noeud.noeud-actif .region-poly--imp {{
  fill: #F0AB7C;
  stroke-width: 2.5;
}}
.region-noeud:hover .region-box {{
  stroke: #000091;
  stroke-width: 1.8;
}}
.region-noeud.noeud-actif .region-box {{
  stroke: #000091;
  stroke-width: 2.2;
}}
.flux-groupe {{
  transition: opacity 0.28s ease;
}}
.flux-groupe.flux-attenue {{
  opacity: 0.22;
}}
.flux-groupe.flux-actif {{
  opacity: 1;
}}
.carte-legende {{
  display: flex;
  gap: 0.75rem;
  flex-wrap: wrap;
  font-size: 0.72rem;
  color: #3A3A3A;
  padding-top: 0.45rem;
  border-top: 1px solid #E5E7EB;
}}
.carte-legende-note {{
  font-size: 0.71rem;
  color: #555555;
  line-height: 1.35;
  margin: 0.32rem 0 0 0;
}}
.leg-item {{
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  font-weight: 600;
}}
.leg-dot {{
  width: 10px;
  height: 10px;
  border-radius: 50%;
  display: inline-block;
}}
.flux-anime {{
  animation: defilement-flux 1.3s linear infinite;
}}
@keyframes defilement-flux {{
  from {{ stroke-dashoffset: 36; }}
  to {{ stroke-dashoffset: 0; }}
}}
.halo-pulsant {{
  animation: pulsation 2.2s ease-in-out infinite;
  transform-box: fill-box;
  transform-origin: center;
}}
@keyframes pulsation {{
  0%, 100% {{ opacity: 0.28; transform: scale(1); }}
  50% {{ opacity: 0.72; transform: scale(1.22); }}
}}
@keyframes derouler-panneau {{
  from {{
    opacity: 0;
    transform: translateY(-8px);
  }}
  to {{
    opacity: 1;
    transform: translateY(0);
  }}
}}
.region-bar {{
  display: flex;
  flex-wrap: wrap;
  gap: 0.55rem;
  align-items: center;
}}
.region-btn {{
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.4rem 0.78rem;
  background: #FFFFFF;
  border: 1px solid #DDDDDD;
  border-bottom: 2px solid #CCCCCC;
  cursor: pointer;
  font-family: inherit;
  font-size: 0.84rem;
  font-weight: 700;
  color: #161616;
  transition: border-color 0.18s ease, background-color 0.18s ease, transform 0.18s ease;
}}
.region-btn:hover {{
  background: #F5F5FE;
  border-color: #000091;
  transform: translateY(-1px);
}}
.region-btn.region-btn--active {{
  background: #F5F5FE;
  border-color: #000091;
  border-bottom: 3px solid #000091;
}}
.region-btn__dot {{
  width: 10px;
  height: 10px;
  border-radius: 50%;
  flex-shrink: 0;
}}
.region-btn__name {{
  white-space: nowrap;
}}
.reg-badge {{
  font-size: 0.68rem;
  font-weight: 700;
  text-transform: uppercase;
  padding: 0.16rem 0.5rem;
  border-radius: 2px;
  white-space: nowrap;
}}
.badge-exp {{
  background: #D6F5F1;
  color: #005A50;
  border: 1px solid #00897B;
}}
.badge-imp {{
  background: #FFE8D6;
  color: #8A3000;
  border: 1px solid #C94A00;
}}
.detail-region {{
  border: 1px solid #DDDDDD;
  border-left: 4px solid #000091;
  background: #FFFFFF;
  padding: 0.65rem 0.9rem;
}}
.detail-placeholder {{
  font-size: 0.82rem;
  color: #666666;
  margin: 0;
}}
.detail-content {{
  display: none;
}}
.detail-content.visible {{
  display: block;
  animation: derouler-panneau 0.34s cubic-bezier(0.22, 1, 0.36, 1);
}}
.detail-head {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.45rem;
  margin-bottom: 0.25rem;
}}
.detail-title {{
  font-size: 0.96rem;
  font-weight: 800;
  color: #161616;
  margin: 0;
}}
.detail-meta {{
  font-size: 0.78rem;
  color: #3A3A3A;
  margin-bottom: 0.45rem;
  font-variant-numeric: tabular-nums;
}}
.detail-groups-grid {{
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 0.75rem;
}}
.group-heading {{
  font-size: 0.72rem;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.02em;
  color: #000091;
  margin: 0.1rem 0 0.28rem 0;
  display: flex;
  justify-content: space-between;
}}
.group-heading--non-enr {{
  color: #3A3A3A;
}}
.bar-row {{
  font-size: 0.75rem;
  margin-bottom: 0.24rem;
}}
.bar-top {{
  display: flex;
  justify-content: space-between;
  color: #161616;
  margin-bottom: 2px;
  font-variant-numeric: tabular-nums;
}}
.bar-track {{
  width: 100%;
  height: 7px;
  background: #EEEEEE;
  overflow: hidden;
}}
.bar-fill {{
  width: 0%;
  height: 7px;
  transition: width 0.55s cubic-bezier(0.22, 1, 0.36, 1);
}}
.detail-flux {{
  font-size: 0.74rem;
  color: #000091;
  font-weight: 600;
  margin: 0.55rem 0 0 0;
  padding-top: 0.4rem;
  border-top: 1px solid #EEEEEE;
}}
</style>
</head>
<body>
<div class="carte-shell">
  <div class="carte-panel">
    <div>
      <p class="carte-titre">Flux électriques nets entre régions ({periode_glob})</p>
      <p class="carte-indice">
        Cliquez sur une région (sur la carte ou les boutons ci-dessous) pour zoomer et dérouler son mix.
      </p>
    </div>
    <div class="carte-stage">
      <div class="carte-focus-pill" id="focus-pill">
        <span id="focus-text"></span>
        <button type="button" class="focus-close" id="focus-close"
                aria-label="Revenir à la vue France">&times;</button>
      </div>
      <div class="zoom-controls">
        <button type="button" class="zoom-btn" id="btn-zoom-in"
                title="Zoomer">+</button>
        <button type="button" class="zoom-btn" id="btn-zoom-out"
                title="Dézoomer">&minus;</button>
        <button type="button" class="zoom-btn" id="btn-zoom-reset">Vue France</button>
      </div>
      <svg id="carte-svg" viewBox="0 0 560 540" width="100%" height="415"
           xmlns="http://www.w3.org/2000/svg" role="img"
           aria-label="Carte interactive des 13 régions et flux électriques">
        <defs>
          <filter id="ombre-carte" x="-5%" y="-5%" width="110%" height="110%">
            <feDropShadow dx="0" dy="3" stdDeviation="4"
                          flood-color="#000033" flood-opacity="0.08" />
          </filter>
          <filter id="ombre-label" x="-10%" y="-15%" width="120%" height="140%">
            <feDropShadow dx="0" dy="2" stdDeviation="2.5"
                          flood-color="#000022" flood-opacity="0.14" />
          </filter>
          <marker id="fleche-principale" viewBox="0 0 10 10" refX="8" refY="5"
                  markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="#000091" />
          </marker>
          {"".join(defs_chemins)}
        </defs>
        <g filter="url(#ombre-carte)">
          {"".join(polygones_fond)}
          {"".join(polygones_actifs)}
        </g>
        {"".join(couches_flux)}
        {"".join(etiquettes_actives)}
      </svg>
    </div>
    <div class="carte-legende">
      <span class="leg-item">
        <span class="leg-dot" style="background:#00897B;"></span>
        ↗ Exportateur (produit plus qu'il ne consomme)
      </span>
      <span class="leg-item">
        <span class="leg-dot" style="background:#C94A00;"></span>
        ↙ Importateur (reçoit de l'électricité)
      </span>
      <span class="leg-item">
        <span class="leg-dot" style="background:#000091;"></span>Flux animé
      </span>
      <span class="leg-item">
        <span class="leg-dot" style="background:#D6DCE5;border:1px dashed #94A3B8;"></span>
        Corse — Hors périmètre éCO2mix continental
      </span>
    </div>
    <p class="carte-legende-note">
      Flux schématiques issus des soldes physiques nets RTE (hors échanges bilatéraux région à région).
    </p>
  </div>
  <div class="region-bar" role="group" aria-label="Sélection rapide des régions">
    {"".join(boutons_regions)}
  </div>
  <div class="detail-region" id="detail-region" aria-live="polite">
    <p class="detail-placeholder" id="detail-placeholder">
      Cliquez sur une région (carte ou bouton ci-dessus) pour dérouler son mix de production
      (énergies renouvelables vs nucléaire / thermique).
    </p>
    <div class="detail-content" id="detail-content">
      <div class="detail-head">
        <p class="detail-title" id="det-title"></p>
        <span class="reg-badge" id="det-badge"></span>
      </div>
      <div class="detail-meta" id="det-meta"></div>
      <div id="det-groups" class="detail-groups-grid"></div>
      <p class="detail-flux" id="det-flux"></p>
    </div>
  </div>
</div>
<script>
(function() {{
  const REGIONS = {json_donnees};
  const svg = document.getElementById("carte-svg");
  const focusPill = document.getElementById("focus-pill");
  const focusText = document.getElementById("focus-text");
  const placeholder = document.getElementById("detail-placeholder");
  const detailContent = document.getElementById("detail-content");
  const detTitle = document.getElementById("det-title");
  const detBadge = document.getElementById("det-badge");
  const detMeta = document.getElementById("det-meta");
  const detGroups = document.getElementById("det-groups");
  const detFlux = document.getElementById("det-flux");
  const FULL_VB = {{ x: 0, y: 0, w: 560, h: 540 }};
  let vbActuel = {{ ...FULL_VB }};
  let regionActive = null;
  let animId = null;

  function animerViewBox(cible) {{
    if (animId) cancelAnimationFrame(animId);
    const depart = {{ ...vbActuel }};
    const debut = performance.now();
    const duree = 380;
    function etape(maintenant) {{
      const t = Math.min(1, (maintenant - debut) / duree);
      const ease = 1 - Math.pow(1 - t, 3);
      vbActuel = {{
        x: depart.x + (cible.x - depart.x) * ease,
        y: depart.y + (cible.y - depart.y) * ease,
        w: depart.w + (cible.w - depart.w) * ease,
        h: depart.h + (cible.h - depart.h) * ease,
      }};
      svg.setAttribute(
        "viewBox",
        vbActuel.x.toFixed(1) + " " + vbActuel.y.toFixed(1) + " " +
        vbActuel.w.toFixed(1) + " " + vbActuel.h.toFixed(1)
      );
      if (t < 1) animId = requestAnimationFrame(etape);
    }}
    animId = requestAnimationFrame(etape);
  }}

  function bornerViewBox(cx, cy, w) {{
    const width = Math.max(220, Math.min(560, w));
    const height = width * (540 / 560);
    const x = Math.max(0, Math.min(560 - width, cx - width / 2));
    const y = Math.max(0, Math.min(540 - height, cy - height / 2));
    return {{ x, y, w: width, h: height }};
  }}

  function mettreAJourSurbrillance(nom) {{
    document.querySelectorAll(".flux-groupe").forEach((g) => {{
      if (!nom) {{
        g.classList.remove("flux-attenue", "flux-actif");
      }} else if (g.dataset.src === nom || g.dataset.dst === nom) {{
        g.classList.add("flux-actif");
        g.classList.remove("flux-attenue");
      }} else {{
        g.classList.add("flux-attenue");
        g.classList.remove("flux-actif");
      }}
    }});
    document.querySelectorAll(".region-noeud").forEach((n) => {{
      n.classList.toggle("noeud-actif", n.dataset.region === nom);
    }});
    document.querySelectorAll(".region-btn").forEach((r) => {{
      r.classList.toggle("region-btn--active", r.dataset.region === nom);
    }});
  }}

  function ajouterGroupe(titre, totalTxt, items, estNonEnr) {{
    if (!items.length) return [];
    const col = document.createElement("div");
    const head = document.createElement("div");
    head.className = "group-heading" + (estNonEnr ? " group-heading--non-enr" : "");
    const tSpan = document.createElement("span");
    tSpan.textContent = titre;
    const vSpan = document.createElement("span");
    vSpan.textContent = totalTxt;
    head.append(tSpan, vSpan);
    col.append(head);

    const barres = [];
    items.forEach((f) => {{
      const row = document.createElement("div");
      row.className = "bar-row";
      const top = document.createElement("div");
      top.className = "bar-top";
      const lbl = document.createElement("span");
      lbl.textContent = f.nom;
      const val = document.createElement("strong");
      val.textContent = f.twh_str + " · " + f.pct_str;
      top.append(lbl, val);

      const track = document.createElement("div");
      track.className = "bar-track";
      const fill = document.createElement("div");
      fill.className = "bar-fill";
      fill.style.width = "0%";
      fill.dataset.targetWidth = Math.max(2, f.pct) + "%";
      fill.style.backgroundColor = f.couleur;
      track.append(fill);

      row.append(top, track);
      col.append(row);
      barres.push(fill);
    }});
    detGroups.append(col);
    return barres;
  }}

  function afficherDetail(data) {{
    focusText.textContent = "Focus : " + data.nom;
    focusPill.classList.add("visible");

    detTitle.textContent = data.nom;
    detBadge.textContent = data.statut + " (" + data.solde_str + ")";
    detBadge.className = "reg-badge " + (data.est_export ? "badge-exp" : "badge-imp");
    detMeta.textContent =
      "Conso : " + data.conso_str + " (couverte à " + data.taux_enr_str +
      " par les EnR) · Production locale : " + data.prod_tot_str;

    detGroups.replaceChildren();
    const enrItems = data.filieres.filter((f) => f.est_enr);
    const nonEnrItems = data.filieres.filter((f) => !f.est_enr);
    const b1 = ajouterGroupe(
      "Énergies renouvelables (EnR)",
      data.part_enr_prod_str + " (" + data.prod_enr_str + ")",
      enrItems,
      false
    );
    const b2 = ajouterGroupe(
      "Autres productions (non renouvelables)",
      data.part_non_enr_str + " (" + data.prod_non_enr_str + ")",
      nonEnrItems,
      true
    );
    detFlux.textContent = data.flux_dir;

    placeholder.style.display = "none";
    detailContent.classList.remove("visible");
    void detailContent.offsetWidth;
    detailContent.classList.add("visible");

    requestAnimationFrame(() => {{
      requestAnimationFrame(() => {{
        b1.concat(b2).forEach((el) => {{
          el.style.width = el.dataset.targetWidth;
        }});
      }});
    }});
  }}

  function reinitialiserVue() {{
    regionActive = null;
    focusPill.classList.remove("visible");
    detailContent.classList.remove("visible");
    placeholder.style.display = "block";
    mettreAJourSurbrillance(null);
    animerViewBox(FULL_VB);
  }}

  function selectionnerRegion(nom) {{
    if (!nom || !REGIONS[nom]) return;
    if (regionActive === nom) {{
      reinitialiserVue();
      return;
    }}
    regionActive = nom;
    const d = REGIONS[nom];
    animerViewBox(bornerViewBox(d.px, d.py, 390));
    mettreAJourSurbrillance(nom);
    afficherDetail(d);
  }}

  document.querySelectorAll(".region-noeud, .region-btn").forEach((el) => {{
    el.addEventListener("click", () => selectionnerRegion(el.dataset.region));
    el.addEventListener("keydown", (ev) => {{
      if (ev.key === "Enter" || ev.key === " ") {{
        ev.preventDefault();
        selectionnerRegion(el.dataset.region);
      }}
    }});
  }});

  document.getElementById("focus-close").addEventListener("click", reinitialiserVue);
  document.getElementById("btn-zoom-reset").addEventListener("click", reinitialiserVue);
  document.getElementById("btn-zoom-in").addEventListener("click", () => {{
    const cx = vbActuel.x + vbActuel.w / 2;
    const cy = vbActuel.y + vbActuel.h / 2;
    animerViewBox(bornerViewBox(cx, cy, vbActuel.w * 0.78));
  }});
  document.getElementById("btn-zoom-out").addEventListener("click", () => {{
    const cx = vbActuel.x + vbActuel.w / 2;
    const cy = vbActuel.y + vbActuel.h / 2;
    animerViewBox(bornerViewBox(cx, cy, vbActuel.w * 1.28));
  }});
}})();
</script>
</body>
</html>"""


def afficher_carte_flux_france(
    recap_df: TableauRecap,
    regions_choisies: list[str],
    periode_label: str = "2021–2026",
) -> None:
    """Intègre la carte interactive animée des flux dans Streamlit."""
    html_carte = generer_html_carte_flux(
        recap_df,
        regions_choisies,
        periode_label,
    )
    _ = components.html(html_carte, height=840, scrolling=False)
