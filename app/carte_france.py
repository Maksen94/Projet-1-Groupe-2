"""Carte de France animée hors-ligne des flux électriques régionaux."""

import html
import math

import pandas as pd
import streamlit as st

from src.indicators import COLONNES_ENR, COLONNES_PRODUCTION

LON_MIN = -5.4
LAT_MIN = 41.2
COS_LAT = math.cos(math.radians(46.5))
ECHELLE = 46.2

CONTOUR_HEXAGONE: list[tuple[float, float]] = [
    (2.55, 51.09),
    (1.85, 50.95),
    (1.55, 50.55),
    (1.38, 50.05),
    (0.10, 49.49),
    (-1.20, 49.40),
    (-1.95, 49.68),
    (-1.60, 48.65),
    (-2.90, 48.85),
    (-4.78, 48.40),
    (-4.45, 47.80),
    (-2.85, 47.48),
    (-2.15, 46.90),
    (-1.20, 46.15),
    (-1.15, 45.55),
    (-1.25, 44.50),
    (-1.78, 43.38),
    (-0.60, 42.90),
    (0.85, 42.70),
    (2.10, 42.40),
    (3.15, 42.45),
    (3.05, 43.25),
    (3.95, 43.55),
    (4.85, 43.35),
    (5.40, 43.28),
    (6.45, 43.15),
    (7.50, 43.78),
    (7.65, 44.35),
    (6.75, 45.10),
    (7.05, 45.85),
    (6.15, 46.25),
    (6.10, 46.85),
    (7.15, 47.45),
    (7.55, 47.60),
    (7.75, 48.55),
    (8.22, 48.97),
    (7.55, 49.05),
    (6.35, 49.45),
    (5.50, 49.55),
    (4.80, 50.15),
    (4.15, 50.00),
    (3.60, 50.35),
    (3.15, 50.75),
    (2.55, 51.09),
]

CONTOUR_CORSE: list[tuple[float, float]] = [
    (9.35, 43.00),
    (9.55, 42.30),
    (9.35, 41.55),
    (9.10, 41.38),
    (8.75, 41.70),
    (8.60, 42.25),
    (8.95, 42.70),
    (9.35, 43.00),
]

CENTROIDES_REGIONS: dict[str, tuple[float, float]] = {
    "Île-de-France": (2.45, 48.75),
    "Auvergne-Rhône-Alpes": (4.55, 45.55),
    "Occitanie": (2.35, 43.75),
    "Hauts-de-France": (2.75, 49.95),
    "Normandie": (0.15, 49.05),
    "Bretagne": (-2.85, 48.15),
    "Pays de la Loire": (-0.85, 47.45),
    "Centre-Val de Loire": (1.65, 47.45),
    "Grand Est": (5.65, 48.70),
    "Bourgogne-Franche-Comté": (4.85, 47.20),
    "Nouvelle-Aquitaine": (-0.15, 45.40),
    "Provence-Alpes-Côte d'Azur": (5.95, 43.95),
}
NOEUD_RESEAU: tuple[float, float] = (1.65, 46.60)


def _projeter(lon: float, lat: float) -> tuple[float, float]:
    """Convertit des coordonnées (lon, lat) en pixels SVG (560x540)."""
    x = 36.0 + ((lon - LON_MIN) * COS_LAT) * ECHELLE
    y = 504.0 - (lat - LAT_MIN) * ECHELLE
    return round(x, 1), round(y, 1)


def _contour_svg(points: list[tuple[float, float]]) -> str:
    """Construit l'attribut points d'un polygone SVG."""
    return " ".join(f"{x},{y}" for x, y in (_projeter(lon, lat) for lon, lat in points))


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

    # Raccourcit légèrement départ et arrivée pour dégager les pastilles
    sx = x1 + ux * 12.0
    sy = y1 + uy * 12.0
    ex = x2 - ux * 15.0
    ey = y2 - uy * 15.0

    mx = (sx + ex) / 2.0 - uy * courbure
    my = (sy + ey) / 2.0 + ux * courbure
    return f"M {sx:.1f},{sy:.1f} Q {mx:.1f},{my:.1f} {ex:.1f},{ey:.1f}"


def _construire_flux(
    donnees_regions: list[dict[str, float | str]],
) -> list[dict[str, object]]:
    """Détermine les flux directionnels animés entre régions et réseau."""
    exportatrices = [r for r in donnees_regions if float(r["solde"]) < 0]
    importatrices = [r for r in donnees_regions if float(r["solde"]) > 0]

    flux: list[dict[str, object]] = []
    paires_creees = 0

    if exportatrices and importatrices:
        total_imp = sum(float(r["solde"]) for r in importatrices) or 1.0
        total_exp = sum(abs(float(r["solde"])) for r in exportatrices)

        for exp in exportatrices:
            pos_exp = CENTROIDES_REGIONS.get(str(exp["nom"]), NOEUD_RESEAU)
            cap_exp = abs(float(exp["solde"]))
            for idx, imp in enumerate(importatrices):
                pos_imp = CENTROIDES_REGIONS.get(str(imp["nom"]), NOEUD_RESEAU)
                part = float(imp["solde"]) / total_imp
                volume = round(min(cap_exp, total_imp) * part, 1)
                courbure = 26.0 if idx % 2 == 0 else -26.0
                flux.append(
                    {
                        "id": f"flux-{paires_creees}",
                        "src": pos_exp,
                        "dst": pos_imp,
                        "courbure": courbure,
                        "volume": max(volume, 5.0),
                        "principal": volume >= 50.0,
                        "label": f"{exp['nom']} → {imp['nom']}",
                    }
                )
                paires_creees += 1

        # Complément depuis le réseau national si l'import net dépasse l'export
        if total_imp > total_exp + 10.0:
            cible = max(importatrices, key=lambda r: float(r["solde"]))
            pos_cible = CENTROIDES_REGIONS.get(str(cible["nom"]), NOEUD_RESEAU)
            reste = round(total_imp - total_exp, 1)
            flux.append(
                {
                    "id": f"flux-{paires_creees}",
                    "src": NOEUD_RESEAU,
                    "dst": pos_cible,
                    "courbure": -22.0,
                    "volume": reste,
                    "principal": False,
                    "reseau": True,
                    "label": f"Réseau national → {cible['nom']}",
                }
            )
            paires_creees += 1
    else:
        for idx, reg in enumerate(donnees_regions):
            solde = float(reg["solde"])
            if solde == 0:
                continue
            pos_reg = CENTROIDES_REGIONS.get(str(reg["nom"]), NOEUD_RESEAU)
            est_export = solde < 0
            src_geo = pos_reg if est_export else NOEUD_RESEAU
            dst_geo = NOEUD_RESEAU if est_export else pos_reg
            courbure = 24.0 if idx % 2 == 0 else -24.0
            flux.append(
                {
                    "id": f"flux-{paires_creees}",
                    "src": src_geo,
                    "dst": dst_geo,
                    "courbure": courbure,
                    "volume": max(abs(solde), 5.0),
                    "principal": True,
                    "reseau": True,
                    "label": (
                        f"{reg['nom']} → Réseau national"
                        if est_export
                        else f"Réseau national → {reg['nom']}"
                    ),
                }
            )
            paires_creees += 1

    # Normalise src/dst en coordonnées projetées
    flux_final: list[dict[str, object]] = []
    for item in flux:
        src_px = _projeter(*item["src"])  # type: ignore[misc]
        dst_px = _projeter(*item["dst"])  # type: ignore[misc]
        item["path"] = _chemin_courbe(src_px, dst_px, float(item["courbure"]))
        flux_final.append(item)
    return flux_final


def _formater_fr(nombre: float, decimales: int = 1) -> str:
    """Formate un nombre avec espace milliers et virgule."""
    return f"{nombre:,.{decimales}f}".replace(",", " ").replace(".", ",")


def generer_html_carte_flux(
    recap_df: pd.DataFrame,
    regions_choisies: list[str],
    resume_global: dict[str, str],
) -> str:
    """Génère le composant HTML/SVG complet de la carte animée des flux."""
    recap_idx = recap_df.set_index("Région")
    filieres_twh = [c.replace(" (MW)", " (TWh)") for c in COLONNES_PRODUCTION]
    enr_twh = [c.replace(" (MW)", " (TWh)") for c in COLONNES_ENR]

    donnees_regions: list[dict[str, float | str]] = []
    for reg in regions_choisies:
        if reg not in recap_idx.index:
            continue
        row = recap_idx.loc[reg]
        prod_tot = float(row[filieres_twh].astype(float).sum())
        prod_enr = float(row[enr_twh].astype(float).sum())
        part_enr_prod = (prod_enr / prod_tot * 100.0) if prod_tot > 0 else 0.0
        donnees_regions.append(
            {
                "nom": str(reg),
                "conso": float(row["Conso (TWh)"]),
                "taux_enr": float(row["Taux EnR (%)"]),
                "part_enr_prod": part_enr_prod,
                "solde": float(row["Solde échanges (TWh)"]),
            }
        )

    flux = _construire_flux(donnees_regions)
    affiche_noeud_reseau = any(bool(f.get("reseau")) for f in flux)

    # SVG : contours de la France et de la Corse
    poly_hexagone = _contour_svg(CONTOUR_HEXAGONE)
    poly_corse = _contour_svg(CONTOUR_CORSE)

    # SVG : courbes de flux et particules animées
    defs_chemins: list[str] = []
    couches_flux: list[str] = []
    for item in flux:
        fid = str(item["id"])
        chemin = str(item["path"])
        principal = bool(item["principal"])
        est_reseau = bool(item.get("reseau"))
        largeur = 4.5 if principal else 2.6
        duree = "2.2s" if principal else "3.1s"
        duree_demi = "1.1s" if principal else "1.55s"
        couleur = "#000091" if not est_reseau else "#4E68B2"
        marker = "url(#fleche-principale)" if not est_reseau else "url(#fleche-reseau)"

        defs_chemins.append(f'<path id="{fid}" d="{chemin}" />')
        couches_flux.append(
            f'<path d="{chemin}" fill="none" stroke="{couleur}" '
            f'stroke-opacity="0.22" stroke-width="{largeur + 2.5}" '
            'stroke-linecap="round" />'
            f'<path d="{chemin}" fill="none" stroke="{couleur}" '
            f'stroke-width="{largeur}" stroke-dasharray="10 8" '
            f'marker-end="{marker}" class="flux-anime" />'
            f'<circle r="4.2" fill="#FFFFFF" stroke="{couleur}" stroke-width="2">'
            f'<animateMotion dur="{duree}" repeatCount="indefinite">'
            f'<mpath href="#{fid}" /></animateMotion></circle>'
            f'<circle r="4.2" fill="#FFFFFF" stroke="{couleur}" stroke-width="2">'
            f'<animateMotion dur="{duree}" begin="{duree_demi}" '
            f'repeatCount="indefinite"><mpath href="#{fid}" /></animateMotion>'
            "</circle>"
        )

    # SVG : points des régions non sélectionnées + régions actives
    points_fond: list[str] = []
    selection_set = {str(r["nom"]) for r in donnees_regions}
    for nom_reg, coords in CENTROIDES_REGIONS.items():
        if nom_reg in selection_set:
            continue
        px, py = _projeter(*coords)
        points_fond.append(
            f'<circle cx="{px}" cy="{py}" r="3.5" fill="#CBD5E1" '
            'stroke="#FFFFFF" stroke-width="1" />'
        )

    noeuds_actifs: list[str] = []
    if affiche_noeud_reseau:
        rx, ry = _projeter(*NOEUD_RESEAU)
        noeuds_actifs.append(
            f'<g class="noeud-reseau">'
            f'<circle cx="{rx}" cy="{ry}" r="6" fill="#4E68B2" '
            'stroke="#FFFFFF" stroke-width="2" />'
            f'<rect x="{rx - 46}" y="{ry + 10}" width="92" height="19" rx="3" '
            'fill="#F5F5FE" stroke="#4E68B2" stroke-width="1" />'
            f'<text x="{rx}" y="{ry + 23}" text-anchor="middle" '
            'font-size="10" font-weight="700" fill="#000091">Réseau national</text>'
            "</g>"
        )

    offsets_labels: dict[str, tuple[float, float]] = {
        "Île-de-France": (0.0, -34.0),
        "Auvergne-Rhône-Alpes": (90.0, 4.0),
        "Occitanie": (0.0, 26.0),
    }

    for reg in donnees_regions:
        nom = str(reg["nom"])
        solde = float(reg["solde"])
        est_export = solde < 0
        couleur = "#18753C" if est_export else "#B34000"
        fond_badge = "#E9FBF0" if est_export else "#FFF1EE"
        signe = "" if est_export else "+"
        solde_txt = f"{signe}{_formater_fr(solde, 1)} TWh"
        coords = CENTROIDES_REGIONS.get(nom, NOEUD_RESEAU)
        px, py = _projeter(*coords)
        ox, oy = offsets_labels.get(nom, (0.0, -28.0))
        largeur_box = max(116, len(nom) * 6 + 18)
        marge_x = largeur_box / 2.0 + 6.0
        lx = max(marge_x, min(560.0 - marge_x, px + ox))
        ly = max(24.0, min(500.0, py + oy))

        noeuds_actifs.append(
            f'<circle cx="{px}" cy="{py}" r="14" fill="{couleur}" '
            'fill-opacity="0.18" class="halo-pulsant" />'
            f'<circle cx="{px}" cy="{py}" r="7.5" fill="{couleur}" '
            'stroke="#FFFFFF" stroke-width="2.5" />'
            f'<g transform="translate({lx:.1f}, {ly:.1f})">'
            f'<rect x="{-largeur_box / 2:.1f}" y="-16" width="{largeur_box}" '
            'height="33" rx="2" fill="#FFFFFF" stroke="#DDDDDD" stroke-width="1" />'
            f'<rect x="{-largeur_box / 2:.1f}" y="-16" width="4" height="33" '
            f'fill="{couleur}" />'
            f'<text x="2" y="-3" text-anchor="middle" font-size="10.5" '
            f'font-weight="700" fill="#161616">{html.escape(nom)}</text>'
            f'<rect x="-42" y="2" width="84" height="13" rx="2" '
            f'fill="{fond_badge}" />'
            f'<text x="0" y="11.5" text-anchor="middle" font-size="9.5" '
            f'font-weight="700" fill="{couleur}">{html.escape(solde_txt)}</text>'
            "</g>"
        )

    # Panneau droit : synthèse générale + 1 ligne par région
    cartes_droite: list[str] = []
    for reg in donnees_regions:
        nom = html.escape(str(reg["nom"]))
        solde = float(reg["solde"])
        est_export = solde < 0
        classe_badge = "badge-exp" if est_export else "badge-imp"
        statut = "Exportateur net" if est_export else "Importateur net"
        signe = "" if est_export else "+"
        solde_str = f"{signe}{_formater_fr(solde, 1)} TWh"
        enr_conso = _formater_fr(float(reg["taux_enr"]), 1)
        enr_prod = _formater_fr(float(reg["part_enr_prod"]), 0)
        cartes_droite.append(
            '<div class="reg-row">'
            '<div class="reg-row__head">'
            f'<span class="reg-row__name">{nom}</span>'
            f'<span class="reg-badge {classe_badge}">{statut}</span>'
            "</div>"
            '<div class="reg-row__metrics">'
            f'<span>Solde : <strong>{html.escape(solde_str)}</strong></span>'
            f'<span>EnR / conso : <strong>{enr_conso} %</strong></span>'
            f'<span>EnR / prod : <strong>{enr_prod} %</strong></span>'
            "</div>"
            "</div>"
        )

    conso_glob = html.escape(resume_global.get("conso", "-"))
    enr_glob = html.escape(resume_global.get("taux_enr", "-"))
    solde_glob = html.escape(resume_global.get("solde", "-"))
    periode_glob = html.escape(resume_global.get("periode", "-"))

    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8" />
<style>
* {{ box-sizing: border-box; }}
body {{
  margin: 0;
  padding: 0;
  font-family: "Marianne", "Segoe UI", -apple-system, BlinkMacSystemFont, Arial, sans-serif;
  color: #161616;
  background: #FFFFFF;
}}
.carte-layout {{
  display: grid;
  grid-template-columns: 1.25fr 1fr;
  gap: 1.25rem;
  align-items: stretch;
}}
@media (max-width: 860px) {{
  .carte-layout {{
    grid-template-columns: 1fr;
  }}
}}
.carte-panel {{
  border: 1px solid #DDDDDD;
  border-top: 3px solid #000091;
  background: #FAFBFF;
  padding: 0.75rem 0.9rem;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}}
.carte-titre {{
  font-size: 0.95rem;
  font-weight: 800;
  color: #161616;
  margin: 0 0 0.25rem 0;
}}
.carte-legende {{
  display: flex;
  gap: 1rem;
  flex-wrap: wrap;
  font-size: 0.76rem;
  color: #3A3A3A;
  padding-top: 0.45rem;
  border-top: 1px solid #E5E7EB;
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
  animation: defilement-flux 1.4s linear infinite;
}}
@keyframes defilement-flux {{
  from {{ stroke-dashoffset: 36; }}
  to {{ stroke-dashoffset: 0; }}
}}
.halo-pulsant {{
  animation: pulsation 2.4s ease-in-out infinite;
  transform-box: fill-box;
  transform-origin: center;
}}
@keyframes pulsation {{
  0%, 100% {{ opacity: 0.28; }}
  50% {{ opacity: 0.75; }}
}}
.synthese-panel {{
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  justify-content: space-between;
}}
.global-box {{
  border: 1px solid #DDDDDD;
  border-left: 4px solid #000091;
  background: #F5F5FE;
  padding: 0.8rem 0.95rem;
}}
.global-box__title {{
  font-size: 0.76rem;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.03em;
  color: #000091;
  margin: 0 0 0.45rem 0;
}}
.global-kpis {{
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.5rem;
}}
.global-kpi-val {{
  font-size: 1.05rem;
  font-weight: 800;
  color: #161616;
  font-variant-numeric: tabular-nums;
}}
.global-kpi-lbl {{
  font-size: 0.7rem;
  color: #666666;
  font-weight: 600;
}}
.reg-list {{
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
  max-height: 365px;
  overflow-y: auto;
  padding-right: 4px;
}}
.reg-row {{
  border: 1px solid #DDDDDD;
  background: #FFFFFF;
  padding: 0.7rem 0.85rem;
}}
.reg-row__head {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  margin-bottom: 0.4rem;
}}
.reg-row__name {{
  font-size: 0.9rem;
  font-weight: 700;
  color: #161616;
}}
.reg-badge {{
  font-size: 0.68rem;
  font-weight: 700;
  text-transform: uppercase;
  padding: 0.14rem 0.45rem;
  border-radius: 2px;
}}
.badge-exp {{
  background: #B8FEC9;
  color: #18753C;
}}
.badge-imp {{
  background: #FFE9E6;
  color: #B34000;
}}
.reg-row__metrics {{
  display: flex;
  gap: 0.85rem;
  flex-wrap: wrap;
  font-size: 0.78rem;
  color: #3A3A3A;
  font-variant-numeric: tabular-nums;
}}
.note-flux {{
  font-size: 0.73rem;
  color: #666666;
  line-height: 1.4;
  margin: 0;
}}
</style>
</head>
<body>
<div class="carte-layout">
  <div class="carte-panel">
    <p class="carte-titre">Flux électriques nets entre régions ({periode_glob})</p>
    <svg viewBox="0 0 560 540" width="100%" height="445"
         xmlns="http://www.w3.org/2000/svg" role="img"
         aria-label="Carte animée des flux électriques régionaux">
      <defs>
        <marker id="fleche-principale" viewBox="0 0 10 10" refX="8" refY="5"
                markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="#000091" />
        </marker>
        <marker id="fleche-reseau" viewBox="0 0 10 10" refX="8" refY="5"
                markerWidth="5" markerHeight="5" orient="auto-start-reverse">
          <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="#4E68B2" />
        </marker>
        {"".join(defs_chemins)}
      </defs>
      <polygon points="{poly_hexagone}" fill="#EEF2FF" stroke="#94A3B8"
               stroke-width="1.6" stroke-linejoin="round" />
      <polygon points="{poly_corse}" fill="#EEF2FF" stroke="#94A3B8"
               stroke-width="1.5" stroke-linejoin="round" />
      {"".join(points_fond)}
      {"".join(couches_flux)}
      {"".join(noeuds_actifs)}
    </svg>
    <div class="carte-legende">
      <span class="leg-item">
        <span class="leg-dot" style="background:#18753C;"></span>Exportateur net (&lt; 0)
      </span>
      <span class="leg-item">
        <span class="leg-dot" style="background:#B34000;"></span>Importateur net (&gt; 0)
      </span>
      <span class="leg-item">
        <span class="leg-dot" style="background:#000091;"></span>Flux schématique animé
      </span>
    </div>
  </div>
  <div class="synthese-panel">
    <div class="global-box">
      <p class="global-box__title">Synthèse du périmètre actif</p>
      <div class="global-kpis">
        <div>
          <div class="global-kpi-val">{conso_glob}</div>
          <div class="global-kpi-lbl">Consommation</div>
        </div>
        <div>
          <div class="global-kpi-val">{enr_glob}</div>
          <div class="global-kpi-lbl">Couverture EnR</div>
        </div>
        <div>
          <div class="global-kpi-val">{solde_glob}</div>
          <div class="global-kpi-lbl">Solde échanges</div>
        </div>
      </div>
    </div>
    <div class="reg-list">
      {"".join(cartes_droite)}
    </div>
    <p class="note-flux">
      Flux schématiques tracés à partir des soldes physiques nets (RTE éCO2mix) ;
      la source publique ne publie pas les échanges bilatéraux région à région.
    </p>
  </div>
</div>
</body>
</html>"""


def afficher_carte_flux_france(
    recap_df: pd.DataFrame,
    regions_choisies: list[str],
    resume_global: dict[str, str],
) -> None:
    """Intègre la carte animée des flux dans le tableau de bord Streamlit."""
    html_carte = generer_html_carte_flux(recap_df, regions_choisies, resume_global)
    st.iframe(html_carte, width="stretch", height=575)
