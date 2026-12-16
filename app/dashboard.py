"""Tableau de bord Streamlit du mix électrique régional (L3 / TB-01 à TB-08).

Lancement depuis la racine du projet :
    streamlit run app/dashboard.py
"""
# pyright: reportMissingTypeStubs=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportUnknownVariableType=false

import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

RACINE = Path(__file__).resolve().parent.parent
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from app.carte_france import afficher_carte_flux_france, vers_float
from app.dsfr_theme import (
    COULEURS_FILIERES,
    ORDRE_FILIERES,
    ROUGE_MARIANNE,
    TEXTE_TITRE,
    afficher_bandeau_perimetre,
    afficher_callout_dsfr,
    afficher_entete_dsfr,
    afficher_faq_dsfr,
    afficher_fiches_regions_dsfr,
    afficher_kpis_dsfr,
    afficher_pied_de_page_dsfr,
    configurer_altair_dsfr,
    couleurs_pour_regions,
    injecter_css_dsfr,
)
from src.indicators import (
    COLONNES_ENR,
    COLONNES_PRODUCTION,
    compute_enr_share,
    compute_peak_power,
    compute_total_consumption,
    compute_trade_balance,
)
from src.population import get_or_create_insee_population

CHEMIN_PARQUET = (
    RACINE / "data" / "processed" / "eco2mix-regional-cons-def_clean.parquet"
)
COLONNES_UTILES = [
    "Code INSEE région",
    "Région",
    "Nature",
    "Date",
    "Heure",
    "Date - Heure",
    "Consommation (MW)",
    "Ech. physiques (MW)",
    *COLONNES_PRODUCTION,
]
REGIONS_PAR_DEFAUT = ["Île-de-France", "Auvergne-Rhône-Alpes", "Occitanie"]
SOURCE_CHART = "Source : RTE (éCO2mix) & INSEE (RP 2021) — Licence Ouverte Etalab 2.0"

st.set_page_config(
    page_title="AREC Île-de-France — Diagnostic du mix électrique (2021–2026)",
    layout="wide",
    initial_sidebar_state="expanded",
)
injecter_css_dsfr()


@st.cache_data
def charger_donnees() -> pd.DataFrame:
    """Charge uniquement les colonnes utiles du Parquet nettoyé."""
    df = pd.read_parquet(CHEMIN_PARQUET, columns=COLONNES_UTILES)
    df["Code INSEE région"] = df["Code INSEE région"].astype(str).str.strip()
    return df


@st.cache_data
def charger_populations() -> pd.DataFrame:
    """Charge le référentiel des populations régionales INSEE."""
    return get_or_create_insee_population()


def formater(nombre: float, decimales: int = 2) -> str:
    """Formate un nombre avec séparateur de milliers et virgule décimale."""
    texte = f"{nombre:,.{decimales}f}"
    return texte.replace(",", " ").replace(".", ",")


def preparer_serie_mensuelle(df_sel: pd.DataFrame) -> pd.DataFrame:
    """Agrège mensuellement consommation, EnR et taux de couverture par région."""
    travail = df_sel.copy()
    travail["Mois"] = travail["Date"].dt.to_period("M").dt.to_timestamp()
    travail["Conso (MWh)"] = travail["Consommation (MW)"] * 0.5
    travail["Prod EnR (MWh)"] = travail[COLONNES_ENR].sum(axis=1) * 0.5
    travail["Solde (MWh)"] = travail["Ech. physiques (MW)"] * 0.5

    mensuel = pd.DataFrame(
        travail.groupby(["Mois", "Région"], observed=True, as_index=False)[
            ["Conso (MWh)", "Prod EnR (MWh)", "Solde (MWh)"]
        ].sum()
    )
    mensuel["Région"] = mensuel["Région"].astype(str)
    mensuel["Taux couverture EnR (%)"] = (
        mensuel["Prod EnR (MWh)"] / mensuel["Conso (MWh)"] * 100
    ).where(mensuel["Conso (MWh)"] > 0, 0.0)
    return mensuel


def preparer_recapitulatif_regional(
    df_sel: pd.DataFrame,
    pop_df: pd.DataFrame,
    nb_jours: int,
) -> pd.DataFrame:
    """Calcule les indicateurs détaillés par région et filière (TB-07)."""
    lignes = []
    facteur_annuel = 365.25 / max(nb_jours, 1)
    pop_map = pop_df.set_index("Région")["Population"].to_dict()

    for reg, grp in df_sel.groupby("Région", observed=True):
        if grp.empty:
            continue
        conso_twh = compute_total_consumption(grp) / 1_000_000
        taux_enr = compute_enr_share(grp, sur_consommation=True)
        ech = compute_trade_balance(grp)
        pointe = compute_peak_power(grp)
        pop = vers_float(pop_map.get(reg, 0))
        conso_hab_an = (
            (compute_total_consumption(grp) * facteur_annuel / pop)
            if pop > 0
            else 0.0
        )
        ligne: dict[str, object] = {
            "Région": str(reg),
            "Population INSEE": int(pop),
            "Conso (TWh)": round(conso_twh, 2),
            "Conso (MWh/hab/an)": round(conso_hab_an, 2),
            "Taux EnR (%)": round(taux_enr, 2),
            "Solde échanges (TWh)": round(ech["solde_mwh"] / 1_000_000, 2),
            "Pointe max (MW)": round(vers_float(pointe["puissance_max_mw"]), 0),
        }
        for col in COLONNES_PRODUCTION:
            nom_court = col.replace(" (MW)", " (TWh)")
            ligne[nom_court] = round(
                vers_float((grp[col] * 0.5).sum()) / 1_000_000,
                2,
            )
        lignes.append(ligne)

    return pd.DataFrame(lignes)


def construire_profil_horaire(df_sel: pd.DataFrame) -> pd.DataFrame:
    """Calcule le solde moyen horaire des échanges physiques (Hiver vs Été)."""
    saisons = {
        12: "Hiver (Déc-Fév)",
        1: "Hiver (Déc-Fév)",
        2: "Hiver (Déc-Fév)",
        6: "Été (Juin-Août)",
        7: "Été (Juin-Août)",
        8: "Été (Juin-Août)",
    }
    travail = pd.DataFrame(
        df_sel.loc[:, ["Région", "Date", "Heure", "Ech. physiques (MW)"]]
    ).copy()
    travail["Saison"] = pd.to_datetime(travail["Date"]).dt.month.map(saisons)
    travail = pd.DataFrame(travail.dropna(subset=["Saison"]))
    if travail.empty:
        return pd.DataFrame()

    profil = pd.DataFrame(
        travail.groupby(
            ["Heure", "Région", "Saison"],
            observed=True,
            as_index=False,
        )["Ech. physiques (MW)"].mean()
    ).rename(columns={"Ech. physiques (MW)": "Solde moyen (MW)"})
    profil["Région"] = profil["Région"].astype(str)
    profil["Heure_num"] = (
        profil["Heure"].str.slice(0, 2).astype(int)
        + profil["Heure"].str.slice(3, 5).astype(int) / 60.0
    )
    return profil


# --- En-tête institutionnel DSFR ---
afficher_entete_dsfr(
    titre=(
        "Diagnostic du mix électrique francilien face à "
        "Auvergne-Rhône-Alpes et l'Occitanie (2021–2026)"
    ),
    sous_titre=(
        "Restitution pour l'AREC Île-de-France · Couverture EnR, pointes de "
        "consommation et échanges électriques (RTE éCO2mix & INSEE)"
    ),
    periode_label="Données officielles · 2021–2026",
)

if not CHEMIN_PARQUET.exists():
    _ = st.error("Données introuvables. Lancez d'abord : python src/cleaning.py")
    st.stop()

df = charger_donnees()
pop_df = charger_populations()
date_max_reelle = df["Date"].max()

# --- Barre latérale : filtres globaux (TB-02 & TB-08) ---
_ = st.sidebar.markdown(
    '<div class="fr-sidebar-header">'
    + '<p class="fr-sidebar-eyebrow">Paramètres</p>'
    + '<p class="fr-sidebar-title">Filtres d\'analyse</p>'
    + "</div>",
    unsafe_allow_html=True,
)

valeurs_reg: list[object] = list(df["Région"].dropna().unique().tolist())
regions_dispo: list[str] = sorted(str(r) for r in valeurs_reg)
regions_init = [r for r in REGIONS_PAR_DEFAUT if r in regions_dispo]
if not regions_init:
    regions_init = regions_dispo[:3]

regions_choisies: list[str] = [
    str(r)
    for r in st.sidebar.multiselect(
        "Régions",
        options=regions_dispo,
        default=regions_init,
        help="Sélectionnez une ou plusieurs régions à comparer sur toutes les vues.",
    )
]
if not regions_choisies:
    _ = st.warning("Veuillez sélectionner au moins une région dans la barre latérale.")
    st.stop()

date_min = df["Date"].min().date()
date_max = df["Date"].max().date()
periode = st.sidebar.date_input(
    "Période",
    value=(date_min, date_max),
    min_value=date_min,
    max_value=date_max,
)
if len(periode) != 2:
    _ = st.info("Choisissez une date de fin pour afficher l'analyse.")
    st.stop()

debut, fin = periode
if debut > fin:
    _ = st.error("La date de début doit être antérieure ou égale à la date de fin.")
    st.stop()

masque = (
    df["Région"].isin(regions_choisies)
    & (df["Date"] >= pd.Timestamp(debut))
    & (df["Date"] <= pd.Timestamp(fin))
)
selection = pd.DataFrame(df.loc[masque])

if selection.empty:
    _ = st.warning("Aucune donnée disponible pour cette sélection.")
    st.stop()

nb_jours = (fin - debut).days + 1
mensuel_df = preparer_serie_mensuelle(selection)
recap_df = preparer_recapitulatif_regional(selection, pop_df, nb_jours)

csv_export = mensuel_df.to_csv(sep=";", index=False).encode("utf-8-sig")
_ = st.sidebar.markdown('<hr class="fr-sidebar-sep" />', unsafe_allow_html=True)
_ = st.sidebar.download_button(
    label="⬇ Exporter les données (CSV)",
    data=csv_export,
    file_name=f"eco2mix_selection_{debut:%Y%m%d}_{fin:%Y%m%d}.csv",
    mime="text/csv",
    use_container_width=True,
)
_ = st.sidebar.markdown('<hr class="fr-sidebar-sep" />', unsafe_allow_html=True)
_ = st.sidebar.markdown(
    "".join(
        [
            '<div class="fr-sidebar-note">',
            '<p class="fr-sidebar-note__title">Référentiels mobilisés</p>',
            '<div class="fr-sidebar-ref">',
            '<span class="fr-sidebar-ref__tag">RTE</span>',
            (
                "<span>éCO2mix régional (pas 30 min · "
                f"{debut:%m/%Y}–{fin:%m/%Y})</span>"
            ),
            "</div>",
            '<div class="fr-sidebar-ref">',
            '<span class="fr-sidebar-ref__tag">INSEE</span>',
            "<span>Populations légales RP 2021</span>",
            "</div>",
            '<div class="fr-sidebar-ref">',
            '<span class="fr-sidebar-ref__tag">Cadre</span>',
            "<span>Licence Ouverte Etalab 2.0</span>",
            "</div>",
            "</div>",
        ]
    ),
    unsafe_allow_html=True,
)

# --- KPIs en tête via src/indicators.py et src/population.py (TB-01 & QC-03) ---
conso_mwh = compute_total_consumption(selection)
conso_twh = conso_mwh / 1_000_000
taux_enr = compute_enr_share(selection, sur_consommation=True)
echanges = compute_trade_balance(selection)
solde_twh = echanges["solde_mwh"] / 1_000_000
sens_solde = "↙ Importateur" if solde_twh > 0 else "↗ Exportateur"
pointe = compute_peak_power(selection)

pop_totale = vers_float(
    pop_df.loc[pop_df["Région"].isin(regions_choisies), "Population"].sum()
)
conso_hab_an = (
    conso_mwh * (365.25 / max(nb_jours, 1)) / pop_totale
    if pop_totale > 0
    else 0.0
)

afficher_bandeau_perimetre(
    regions_choisies,
    f"{debut:%d/%m/%Y}",
    f"{fin:%d/%m/%Y}",
    len(selection),
)

recap_par_region = recap_df.set_index("Région")
filieres_twh = [c.replace(" (MW)", " (TWh)") for c in COLONNES_PRODUCTION]
enr_twh = [c.replace(" (MW)", " (TWh)") for c in COLONNES_ENR]
fiches_regions: list[dict[str, str]] = []
for reg in regions_choisies:
    if reg not in recap_par_region.index:
        continue
    ligne = recap_par_region.loc[reg]
    solde_reg = float(ligne["Solde échanges (TWh)"])
    serie_filieres = ligne[filieres_twh].astype(float)
    conso_reg = float(ligne["Conso (TWh)"])
    prod_tot = float(serie_filieres.sum())
    prod_enr = float(ligne[enr_twh].astype(float).sum())
    part_enr_prod = (prod_enr / prod_tot * 100.0) if prod_tot > 0 else 0.0
    part_nuc_prod = (
        float(ligne["Nucléaire (TWh)"]) / prod_tot * 100.0
        if prod_tot > 0
        else 0.0
    )
    part_therm_prod = (
        float(ligne["Thermique (TWh)"]) / prod_tot * 100.0
        if prod_tot > 0
        else 0.0
    )
    blocs_prod = sorted(
        [
            (part_nuc_prod, "Nucléaire"),
            (part_enr_prod, "Renouvelables"),
            (part_therm_prod, "Thermique (gaz)"),
        ],
        key=lambda item: item[0],
        reverse=True,
    )
    segments = [
        f"{formater(pct, 0)} % {libelle}"
        for pct, libelle in blocs_prod
        if pct >= 5.0
    ]
    taux_prod_conso = (prod_tot / conso_reg * 100.0) if conso_reg > 0 else 0.0
    if taux_prod_conso < 20.0:
        entete_prod = (
            f"Production locale ({formater(prod_tot, 1)} TWh, "
            f"{formater(taux_prod_conso, 0)} % conso) : "
        )
    else:
        entete_prod = f"Production locale ({formater(prod_tot, 1)} TWh) : "
    resume_prod = entete_prod + (" · ".join(segments) if segments else "aucune")

    fiches_regions.append(
        {
            "nom": str(reg),
            "population": f"{int(ligne['Population INSEE']):,}".replace(",", " "),
            "conso": f"{formater(conso_reg)} TWh",
            "conso_hab": (
                f"{formater(float(ligne['Conso (MWh/hab/an)']))} MWh/hab"
            ),
            "taux_enr": f"{formater(float(ligne['Taux EnR (%)']), 1)} %",
            "solde": f"{formater(solde_reg)} TWh",
            "sens_solde": (
                "↙ Importateur" if solde_reg > 0 else "↗ Exportateur"
            ),
            "variante_solde": "warning" if solde_reg > 0 else "success",
            "pointe": f"{formater(float(ligne['Pointe max (MW)']), 0)} MW",
            "resume_prod": resume_prod,
        }
    )
if fiches_regions:
    afficher_fiches_regions_dsfr(fiches_regions)

afficher_kpis_dsfr(
    [
        {
            "label": "Consommation totale",
            "valeur": f"{formater(conso_twh)} TWh",
            "badge": "Cumul 0,5 h",
            "variante": "info",
            "aide": "Énergie consommée cumulée (Puissance MW × 0,5 h).",
        },
        {
            "label": "Couverture EnR locale",
            "valeur": f"{formater(taux_enr, 1)} %",
            "badge": "4 filières EnR",
            "variante": "info",
            "aide": (
                "Part de la consommation couverte par l'éolien, le solaire, "
                "l'hydraulique et les bioénergies."
            ),
        },
        {
            "label": "Solde des échanges",
            "valeur": f"{formater(solde_twh)} TWh",
            "badge": sens_solde,
            "variante": "warning" if solde_twh > 0 else "success",
            "aide": "Positif (> 0) : importateur net. Négatif (< 0) : exportateur net.",
        },
        {
            "label": "Pointe maximale",
            "valeur": f"{formater(vers_float(pointe['puissance_max_mw']), 0)} MW",
            "badge": f"{pointe['region']} ({str(pointe['date_heure'])[:10]})",
            "variante": "info",
            "aide": "Puissance maximale appelée sur un pas demi-heure.",
        },
        {
            "label": "Intensité / habitant",
            "valeur": f"{formater(conso_hab_an)} MWh/hab",
            "badge": "Annualisé / an",
            "variante": "info",
            "aide": (
                "Consommation annualisée (MWh/hab/an) rapportée à la "
                "population INSEE 2021."
            ),
        },
    ],
    legende="Synthèse cumulée des régions et de la période sélectionnées",
)

domaine_reg, palette_reg = couleurs_pour_regions(regions_choisies)

onglet_carte, onglet_enr, onglet_mix, onglet_profil, onglet_details = st.tabs(
    [
        "1. Carte des flux",
        "2. Couverture EnR",
        "3. Comparaison & Mix",
        "4. Profil horaire (Hiver / Été)",
        "5. Données & Limites",
    ]
)

with onglet_carte:
    afficher_carte_flux_france(
        recap_df,
        regions_choisies,
        f"{debut:%d/%m/%Y} → {fin:%d/%m/%Y}",
    )

# --- Vue 2 : Évolution temporelle mensuelle (TB-03 & TB-04) ---
with onglet_enr:
    abrev_regions = {
        "Île-de-France": "IDF",
        "Auvergne-Rhône-Alpes": "AURA",
        "Occitanie": "Occitanie",
    }
    moyennes_enr: list[str] = []
    for reg_nom in regions_choisies:
        if reg_nom in recap_par_region.index:
            taux_m = vers_float(recap_par_region.loc[reg_nom, "Taux EnR (%)"])
            moyennes_enr.append(
                f"{abrev_regions.get(reg_nom, reg_nom)} ~{formater(taux_m, 1)} %"
            )
    sous_titre_enr = (
        f"Moyennes période : {' · '.join(moyennes_enr)} · {SOURCE_CHART}"
        if moyennes_enr
        else SOURCE_CHART
    )

    chart_mensuel = (
        alt.Chart(mensuel_df)
        .mark_line(point=True)
        .encode(
            x=alt.X("Mois:T", title="Mois"),
            y=alt.Y(
                "Taux couverture EnR (%):Q",
                title="Taux de couverture EnR (%)",
                scale=alt.Scale(zero=True),
            ),
            color=alt.Color(
                "Région:N",
                scale=alt.Scale(domain=domaine_reg, range=palette_reg),
                legend=alt.Legend(orient="bottom", title="Région"),
            ),
            strokeDash=alt.StrokeDash(
                "Région:N",
                legend=alt.Legend(orient="bottom", title="Région"),
            ),
            strokeWidth=alt.condition(
                "datum['Région'] === 'Île-de-France'",
                alt.value(3.0),
                alt.value(2.2),
            ),
            tooltip=[
                alt.Tooltip("Mois:T", title="Mois", format="%Y-%m"),
                alt.Tooltip("Région:N", title="Région"),
                alt.Tooltip(
                    "Taux couverture EnR (%):Q",
                    title="Couverture EnR (%)",
                    format=".1f",
                ),
                alt.Tooltip("Conso (MWh):Q", title="Conso (MWh)", format=",.0f"),
                alt.Tooltip(
                    "Prod EnR (MWh):Q", title="Prod EnR (MWh)", format=",.0f"
                ),
            ],
        )
        .properties(
            height=390,
            title=alt.Title(
                "Forte saisonnalité renouvelable en AURA et Occitanie "
                + "face au plateau francilien (~3 %)",
                subtitle=sous_titre_enr,
            ),
        )
    )
    _ = st.altair_chart(configurer_altair_dsfr(chart_mensuel), width="stretch")
    _ = st.caption(
        "Constat : les creux hivernaux traduisent la hausse du chauffage "
        + "électrique et la baisse saisonnière du solaire."
    )

# --- Vue 3 : Comparaison inter-régionale (TB-03 & TB-04) ---
with onglet_mix:
    lignes_3a: list[dict[str, object]] = []
    bilans_3a: list[str] = []
    rows_3b: list[dict[str, object]] = []
    mapping_col_filiere = {
        "Nucléaire": "Nucléaire (TWh)",
        "Hydraulique": "Hydraulique (TWh)",
        "Éolien": "Eolien (TWh)",
        "Solaire": "Solaire (TWh)",
        "Bioénergies": "Bioénergies (TWh)",
        "Thermique": "Thermique (TWh)",
    }

    for reg_nom in regions_choisies:
        if reg_nom not in recap_par_region.index:
            continue
        ligne_r = recap_par_region.loc[reg_nom]
        prod_loc = sum(vers_float(ligne_r[c]) for c in filieres_twh)
        conso_tot = vers_float(ligne_r["Conso (TWh)"])
        solde_r = vers_float(ligne_r["Solde échanges (TWh)"])
        lignes_3a.extend(
            [
                {
                    "Région": reg_nom,
                    "Type": "Production locale (TWh)",
                    "Énergie (TWh)": round(prod_loc, 1),
                    "Étiquette": f"{formater(prod_loc, 0)} TWh",
                },
                {
                    "Région": reg_nom,
                    "Type": "Consommation totale (TWh)",
                    "Énergie (TWh)": round(conso_tot, 1),
                    "Étiquette": f"{formater(conso_tot, 0)} TWh",
                },
            ]
        )
        verbe_bilan = "exportés" if solde_r < 0 else "importés"
        signe_bilan = "+" if solde_r < 0 else "-"
        bilans_3a.append(
            f"{abrev_regions.get(reg_nom, reg_nom)} : "
            + f"{signe_bilan}{formater(abs(solde_r), 0)} TWh {verbe_bilan}"
        )

        cumul_pct = 0.0
        for filiere_nom in ORDRE_FILIERES:
            col_twh = mapping_col_filiere[filiere_nom]
            val_twh = vers_float(ligne_r[col_twh])
            pct = (val_twh / prod_loc * 100.0) if prod_loc > 0 else 0.0
            debut_pct = cumul_pct
            fin_pct = cumul_pct + pct
            cumul_pct = fin_pct
            rows_3b.append(
                {
                    "Région": reg_nom,
                    "Filière": filiere_nom,
                    "Production (TWh)": round(val_twh, 2),
                    "Part (%)": round(pct, 1),
                    "debut_pct": debut_pct,
                    "fin_pct": fin_pct,
                    "milieu_pct": (debut_pct + fin_pct) / 2.0,
                    "Étiquette": f"{formater(pct, 0)} %" if pct >= 7.0 else "",
                }
            )

    df_3a = pd.DataFrame(lignes_3a)
    types_3a = ["Production locale (TWh)", "Consommation totale (TWh)"]
    couleurs_3a = ["#0072B2", "#D55E00"]
    max_3a = max((vers_float(v) for v in df_3a["Énergie (TWh)"]), default=100.0)
    barres_3a = (
        alt.Chart(df_3a)
        .mark_bar()
        .encode(
            x=alt.X(
                "Région:N",
                sort=regions_choisies,
                title=None,
                axis=alt.Axis(labelAngle=0, labelLimit=200),
            ),
            xOffset=alt.XOffset("Type:N", sort=types_3a),
            y=alt.Y(
                "Énergie (TWh):Q",
                title="Énergie cumulée (TWh)",
                scale=alt.Scale(zero=True, domainMax=max_3a * 1.15),
            ),
            color=alt.Color(
                "Type:N",
                scale=alt.Scale(domain=types_3a, range=couleurs_3a),
                legend=alt.Legend(orient="bottom", title=None),
            ),
            tooltip=[
                alt.Tooltip("Région:N", title="Région"),
                alt.Tooltip("Type:N", title="Indicateur"),
                alt.Tooltip("Énergie (TWh):Q", title="Énergie (TWh)", format=".1f"),
            ],
        )
    )
    textes_3a = (
        alt.Chart(df_3a)
        .mark_text(dy=-7, fontSize=11, fontWeight="bold", color=TEXTE_TITRE)
        .encode(
            x=alt.X("Région:N", sort=regions_choisies),
            xOffset=alt.XOffset("Type:N", sort=types_3a),
            y=alt.Y("Énergie (TWh):Q"),
            text=alt.Text("Étiquette:N"),
        )
    )
    sous_titre_3a = (
        f"Bilan : {' · '.join(bilans_3a)} · {SOURCE_CHART}"
        if bilans_3a
        else SOURCE_CHART
    )
    chart_3a = (barres_3a + textes_3a).properties(
        height=340,
        title=alt.Title(
            "L'Île-de-France ne produit que 5 % de sa consommation, "
            + "à l'inverse d'Auvergne-Rhône-Alpes",
            subtitle=sous_titre_3a,
        ),
    )
    _ = st.altair_chart(configurer_altair_dsfr(chart_3a), width="stretch")

    df_3b = pd.DataFrame(rows_3b)
    barres_3b = (
        alt.Chart(df_3b)
        .mark_bar(size=32)
        .encode(
            x=alt.X(
                "debut_pct:Q",
                title="Part dans la production locale (%)",
                scale=alt.Scale(domain=[0, 100], zero=True),
            ),
            x2="fin_pct:Q",
            y=alt.Y(
                "Région:N",
                sort=regions_choisies,
                title=None,
                scale=alt.Scale(paddingInner=0.35),
                axis=alt.Axis(
                    labelLimit=220,
                    labelFontSize=13,
                    labelFontWeight="bold",
                ),
            ),
            color=alt.Color(
                "Filière:N",
                scale=alt.Scale(
                    domain=ORDRE_FILIERES,
                    range=[COULEURS_FILIERES[f] for f in ORDRE_FILIERES],
                ),
                legend=alt.Legend(orient="bottom", columns=6, title="Filière"),
            ),
            tooltip=[
                alt.Tooltip("Région:N", title="Région"),
                alt.Tooltip("Filière:N", title="Filière"),
                alt.Tooltip(
                    "Production (TWh):Q",
                    title="Production (TWh)",
                    format=".2f",
                ),
                alt.Tooltip("Part (%):Q", title="Part (%)", format=".1f"),
            ],
        )
    )
    textes_3b = (
        alt.Chart(df_3b)
        .mark_text(fontSize=12, fontWeight="bold")
        .encode(
            x=alt.X("milieu_pct:Q"),
            y=alt.Y(
                "Région:N",
                sort=regions_choisies,
                scale=alt.Scale(paddingInner=0.35),
            ),
            text=alt.Text("Étiquette:N"),
            color=alt.condition(
                "datum['Filière'] === 'Solaire'",
                alt.value("#161616"),
                alt.value("#FFFFFF"),
            ),
        )
    )
    chart_3b = (barres_3b + textes_3b).properties(
        height=alt.Step(54),
        title=alt.Title(
            "Des mix opposés : nucléaire dominant en AURA, EnR majoritaires en "
            + "Occitanie, production marginale thermique et bioénergies en IDF",
            subtitle=SOURCE_CHART,
        ),
    )
    _ = st.altair_chart(configurer_altair_dsfr(chart_3b), width="stretch")

    recap_hab = recap_df.copy()
    recap_hab["hab_label"] = [
        f"{formater(vers_float(v), 2)} MWh/hab/an"
        for v in recap_hab["Conso (MWh/hab/an)"].tolist()
    ]
    max_hab = max(
        (vers_float(v) for v in recap_hab["Conso (MWh/hab/an)"]),
        default=10.0,
    )
    barres_3c = (
        alt.Chart(recap_hab)
        .mark_bar(height=26)
        .encode(
            x=alt.X(
                "Conso (MWh/hab/an):Q",
                title="Consommation annualisée (MWh/hab/an)",
                scale=alt.Scale(zero=True, domainMax=max_hab * 1.22),
            ),
            y=alt.Y(
                "Région:N",
                sort="-x",
                title=None,
                axis=alt.Axis(labelLimit=200),
            ),
            color=alt.Color(
                "Région:N",
                scale=alt.Scale(domain=domaine_reg, range=palette_reg),
                legend=None,
            ),
            tooltip=[
                alt.Tooltip("Région:N", title="Région"),
                alt.Tooltip(
                    "Conso (MWh/hab/an):Q",
                    title="MWh / hab / an",
                    format=".2f",
                ),
                alt.Tooltip("Population INSEE:Q", title="Population", format=",.0f"),
            ],
        )
    )
    textes_3c = (
        alt.Chart(recap_hab)
        .mark_text(
            align="left",
            dx=6,
            fontSize=11,
            fontWeight="bold",
            color=TEXTE_TITRE,
        )
        .encode(
            x=alt.X("Conso (MWh/hab/an):Q"),
            y=alt.Y("Région:N", sort="-x"),
            text=alt.Text("hab_label:N"),
        )
    )
    chart_3c = (barres_3c + textes_3c).properties(
        height=230,
        title=alt.Title(
            "Intensité par habitant plus élevée hors Île-de-France (INSEE RP 2021)",
            subtitle=SOURCE_CHART,
        ),
    )
    _ = st.altair_chart(configurer_altair_dsfr(chart_3c), width="stretch")

# --- Vue 4 : Profil horaire de dépendance Hiver vs Été (TB-03 & TB-04) ---
with onglet_profil:
    profil_df = construire_profil_horaire(selection)
    if profil_df.empty:
        _ = st.info(
            "La période filtrée ne couvre ni les mois d'hiver (Déc–Fév) ni les mois "
            + "d'été (Juin–Août) pour tracer le profil horaire saisonnier."
        )
    else:
        saisons_ordre = ["Hiver (Déc-Fév)", "Été (Juin-Août)"]
        courbes = (
            alt.Chart(profil_df)
            .mark_line()
            .encode(
                x=alt.X(
                    "Heure_num:Q",
                    title="Heure de la journée (h)",
                    scale=alt.Scale(domain=[0, 23.5]),
                ),
                y=alt.Y(
                    "Solde moyen (MW):Q",
                    title="Solde moyen (MW) — >0 Import / <0 Export",
                ),
                color=alt.Color(
                    "Région:N",
                    scale=alt.Scale(domain=domaine_reg, range=palette_reg),
                    legend=alt.Legend(orient="bottom", title="Région"),
                ),
                strokeDash=alt.StrokeDash(
                    "Saison:N",
                    scale=alt.Scale(domain=saisons_ordre, range=[[1, 0], [6, 4]]),
                    legend=alt.Legend(orient="bottom", title="Saison"),
                ),
                strokeWidth=alt.StrokeWidth(
                    "Saison:N",
                    scale=alt.Scale(domain=saisons_ordre, range=[3.0, 2.2]),
                    legend=None,
                ),
                tooltip=[
                    alt.Tooltip("Heure:N", title="Heure"),
                    alt.Tooltip("Région:N", title="Région"),
                    alt.Tooltip("Saison:N", title="Saison"),
                    alt.Tooltip(
                        "Solde moyen (MW):Q",
                        title="Solde moyen (MW)",
                        format=",.0f",
                    ),
                ],
            )
        )
        ligne_zero = (
            alt.Chart(profil_df)
            .mark_rule(color=TEXTE_TITRE, strokeDash=[4, 4], strokeWidth=1.5)
            .encode(y=alt.datum(0))
        )
        repere_import = (
            alt.Chart(
                pd.DataFrame([{"x": 0.4, "y": 0, "texte": "▲ Importateur net"}])
            )
            .mark_text(
                align="left",
                dy=-10,
                fontSize=10,
                fontWeight="bold",
                color="#C94A00",
            )
            .encode(x="x:Q", y="y:Q", text="texte:N")
        )
        repere_export = (
            alt.Chart(
                pd.DataFrame([{"x": 0.4, "y": 0, "texte": "▼ Exportateur net"}])
            )
            .mark_text(
                align="left",
                dy=14,
                fontSize=10,
                fontWeight="bold",
                color="#00897B",
            )
            .encode(x="x:Q", y="y:Q", text="texte:N")
        )
        ligne_pointe_19h = (
            alt.Chart(profil_df)
            .mark_rule(color=ROUGE_MARIANNE, strokeDash=[3, 3], strokeWidth=1.5)
            .encode(x=alt.datum(19))
        )
        chart_profil = (
            courbes + ligne_zero + repere_import + repere_export + ligne_pointe_19h
        ).properties(
            height=410,
            title=alt.Title(
                "Pointe de dépendance hivernale à 19h en Île-de-France",
                subtitle=SOURCE_CHART,
            ),
        )
        _ = st.altair_chart(configurer_altair_dsfr(chart_profil), width="stretch")
        _ = st.caption(
            "Constat : solde > 0 = importateur net, solde < 0 = exportateur "
            + "net ; pic hivernal à 19 h en Île-de-France."
        )

# --- Vue 5 : Tableaux détaillés, FAQ & Limites (TB-05 & TB-07) ---
with onglet_details:
    _ = st.markdown("#### 1. Bilan consommation, renouvelables et échanges")
    bilan_df = pd.DataFrame(
        recap_df.loc[
            :,
            [
                "Région",
                "Population INSEE",
                "Conso (TWh)",
                "Conso (MWh/hab/an)",
                "Taux EnR (%)",
                "Solde échanges (TWh)",
                "Pointe max (MW)",
            ],
        ]
    ).rename(
        columns={
            "Population INSEE": "Population",
            "Conso (TWh)": "Consommation (TWh)",
            "Conso (MWh/hab/an)": "Conso / hab (MWh/an)",
            "Taux EnR (%)": "Conso couverte en EnR (%)",
        }
    )
    _ = st.dataframe(
        bilan_df,
        width="stretch",
        hide_index=True,
        column_config={
            "Région": st.column_config.TextColumn(
                "Région", pinned=True, width="medium"
            ),
            "Population": st.column_config.NumberColumn(
                "Population", format="localized"
            ),
            "Consommation (TWh)": st.column_config.NumberColumn(
                "Consommation (TWh)", format="%.2f"
            ),
            "Conso / hab (MWh/an)": st.column_config.NumberColumn(
                "Conso / hab (MWh/an)", format="%.2f"
            ),
            "Conso couverte en EnR (%)": st.column_config.NumberColumn(
                "Conso couverte en EnR (%)", format="%.1f %%"
            ),
            "Solde échanges (TWh)": st.column_config.NumberColumn(
                "Solde échanges (TWh)", format="%.2f"
            ),
            "Pointe max (MW)": st.column_config.NumberColumn(
                "Pointe max (MW)", format="%.0f"
            ),
        },
    )

    _ = st.markdown("#### 2. Détail de la production locale par énergie (TWh)")
    prod_df = pd.DataFrame({"Région": recap_df["Région"]})
    prod_df["Production totale (TWh)"] = recap_df[filieres_twh].sum(axis=1).round(2)
    prod_df["Total EnR (TWh)"] = recap_df[enr_twh].sum(axis=1).round(2)
    prod_df["Hydraulique (EnR)"] = recap_df["Hydraulique (TWh)"]
    prod_df["Solaire (EnR)"] = recap_df["Solaire (TWh)"]
    prod_df["Éolien (EnR)"] = recap_df["Eolien (TWh)"]
    prod_df["Bioénergies (EnR)"] = recap_df["Bioénergies (TWh)"]
    prod_df["Nucléaire"] = recap_df["Nucléaire (TWh)"]
    prod_df["Thermique (fossile)"] = recap_df["Thermique (TWh)"]
    cols_prod_num: list[str] = [
        "Production totale (TWh)",
        "Total EnR (TWh)",
        "Hydraulique (EnR)",
        "Solaire (EnR)",
        "Éolien (EnR)",
        "Bioénergies (EnR)",
        "Nucléaire",
        "Thermique (fossile)",
    ]
    _ = st.dataframe(
        prod_df,
        width="stretch",
        hide_index=True,
        column_config={
            "Région": st.column_config.TextColumn(
                "Région", pinned=True, width="medium"
            ),
            **{
                col: st.column_config.NumberColumn(col, format="%.2f")
                for col in cols_prod_num
            },
        },
    )

    afficher_faq_dsfr(
        "Mini-FAQ — Comprendre les énergies et les chiffres",
        [
            (
                (
                    "C'est quoi une EnR ? (différence solaire, éolien, "
                    "hydraulique, bioénergies vs nucléaire et thermique)"
                ),
                (
                    "Une <strong>énergie renouvelable (EnR)</strong> provient "
                    "d'une source naturelle inépuisable : "
                    "<strong>Hydraulique</strong> (barrages), "
                    "<strong>Solaire</strong> (photovoltaïque), "
                    "<strong>Éolien</strong> (vent) et "
                    "<strong>Bioénergies</strong> (bois, biogaz, incinération "
                    "de déchets organiques). À l'inverse, le "
                    "<strong>Nucléaire</strong> est bas-carbone mais non "
                    "renouvelable (uranium), et le <strong>Thermique</strong> "
                    "désigne les centrales brûlant des combustibles fossiles "
                    "(principalement du gaz)."
                ),
            ),
            (
                (
                    "Quelle différence entre « Conso couverte en EnR » et "
                    "« Part EnR dans la production » ?"
                ),
                (
                    "En <strong>Île-de-France</strong>, la production locale "
                    "est très faible (19,5 TWh sur 372,4 TWh consommés). "
                    "<strong>56 %</strong> de cette petite production "
                    "provient des EnR (surtout bioénergies), mais cela ne "
                    "couvre que <strong>2,9 %</strong> de la consommation "
                    "totale de la région."
                ),
            ),
            (
                "Comment lire le solde des échanges et l'unité MWh / TWh ?",
                (
                    "Un solde <strong>positif (&gt; 0)</strong> indique une "
                    "région <strong>importatrice nette</strong> ; un solde "
                    "<strong>négatif (&lt; 0)</strong> une région "
                    "<strong>exportatrice nette</strong>. RTE mesure une "
                    "puissance en <strong>MW</strong> toutes les 30 min : "
                    "multiplier par <code>0,5 h</code> donne l'énergie en "
                    "<strong>MWh</strong> (puis 1 TWh = 1 000 000 MWh)."
                ),
            ),
        ],
    )

    limites_html = (
        "<ul>"
        "<li><strong>Statut de consolidation :</strong> Les données 2021–2024 "
        "sont <code>Données définitives</code> alors que 2025–2026 restent "
        "<code>Données consolidées</code> (susceptibles d'ajustements mineurs "
        "par RTE).</li>"
        "<li><strong>Anomalie ponctuelle documentée :</strong> En "
        "Île-de-France, le créneau consolidé du <strong>23/08/2026 à "
        "18h00</strong> présente une valeur aberrante "
        "(<code>Consommation = 0 MW</code>, "
        "<code>Ech. physiques = -6 722 MW</code>), expliquant un taux "
        "d'importation net réel de <strong>99,998 %</strong> sur la "
        "période.</li>"
        "<li><strong>Référentiel démographique INSEE :</strong> Les "
        "populations municipales légales du recensement <strong>2021</strong> "
        "sont appliquées uniformément à toute la période 2021–2026.</li>"
        "<li><strong>Filières structurellement absentes :</strong> L'absence "
        "de réacteurs nucléaires en Île-de-France génère des <code>NaN</code> "
        "légitimes sur les taux de charge (non assimilés à des pannes).</li>"
        "<li><strong>Facteur de confusion météorologique :</strong> La "
        "corrélation négative entre production solaire et consommation "
        "s'explique par la thermosensibilité hivernale (~2 400 MW/°C en "
        "France), sans lien causal direct.</li>"
        "<li><strong>Périmètre strictement descriptif :</strong> Aucun "
        "modèle prédictif ni d'apprentissage automatique n'est utilisé.</li>"
        "</ul>"
    )
    afficher_callout_dsfr(
        "Limites des données et précautions méthodologiques",
        limites_html,
    )

# --- Pied de page réglementaire DSFR (TB-04 & Section 13) ---
afficher_pied_de_page_dsfr(f"{date_max_reelle:%d/%m/%Y}")
