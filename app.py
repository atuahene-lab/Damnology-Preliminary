# =============================================================================
# POWER, WATER, LAND, CAPITAL & TIME
# Comparative Hydropower, Gas & Solar Investment Dashboard
#
# PURPOSE
# This application provides an interactive framework for comparing historical
# hydropower infrastructure and evaluating alternative electricity investments.
#
# STEP 2 IMPLEMENTATION ONLY
# 1. Import required Python libraries.
# 2. Configure the Streamlit page and dashboard header.
# 3. Auto-reload data.csv every 10 minutes OR immediately when modified.
# 4. Create global sidebar filters and investment-simulator controls.
# 5. Create three dashboard tabs and fully implement Tab 1.
#
# DATA DEPENDENCY
# Reads data.csv from the same folder as this script.
# =============================================================================


# =============================================================================
# SECTION 1: IMPORT LIBRARIES
# =============================================================================

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path


# =============================================================================
# SECTION 2: PAGE CONFIGURATION
# =============================================================================

st.set_page_config(
    page_title="Power, Land, Water, Capital & Time",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =============================================================================
# SECTION 3: LOAD THE DATASET (10-MIN AUTO-REFRESH + INSTANT FILE-CHANGE RELOAD)
# =============================================================================

DATA_FILE = Path(__file__).parent / "data.csv"

REQUIRED_COLUMNS = [
    "dam_name",
    "country",
    "region",
    "construction_start_year",
    "commissioning_year",
    "installed_capacity_mw",
    "annual_generation_gwh",
    "reservoir_surface_area_km2",
    "net_inundated_land_km2",
    "reservoir_volume_million_m3",
    "inflation_adjusted_capex_usd_millions",
    "construction_duration_months",
    "historic_lcoe_usd_per_mwh"
]

@st.cache_data(ttl=600)  # Auto-reloads every 10 minutes (600 seconds)
def load_csv(file_path: Path, last_modified_time: float) -> pd.DataFrame:
    """
    Loads data.csv. Passing `last_modified_time` ensures Streamlit
    immediately invalidates the cache and reloads whenever data.csv is updated.
    """
    return pd.read_csv(file_path)

try:
    # Track file modification timestamp so any edit triggers an instant reload
    file_mtime = DATA_FILE.stat().st_mtime
    df = load_csv(DATA_FILE, file_mtime)

    missing_columns = [
        column for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        st.error(
            "The dataset is missing required columns: "
            + ", ".join(missing_columns)
        )
        st.stop()

except FileNotFoundError:
    st.error(
        "data.csv was not found. Place data.csv in the same folder as app.py."
    )
    st.stop()

except Exception as error:
    st.error(f"Unable to load data.csv: {error}")
    st.stop()

# Convert numerical fields to numeric values safely
NUMERIC_COLUMNS = [
    "construction_start_year",
    "commissioning_year",
    "installed_capacity_mw",
    "annual_generation_gwh",
    "reservoir_surface_area_km2",
    "net_inundated_land_km2",
    "reservoir_volume_million_m3",
    "inflation_adjusted_capex_usd_millions",
    "construction_duration_months",
    "historic_lcoe_usd_per_mwh"
]

for column in NUMERIC_COLUMNS:
    df[column] = pd.to_numeric(df[column], errors="coerce")

if df[NUMERIC_COLUMNS].isnull().any().any():
    st.warning(
        "Some numerical observations are missing or invalid. "
        "Affected calculations may be excluded from averages."
    )


# =============================================================================
# SECTION 4: CALCULATE HISTORICAL PERFORMANCE INDICATORS
# =============================================================================

df = df.copy()

valid_capacity = df["installed_capacity_mw"].replace(0, np.nan)
valid_generation = df["annual_generation_gwh"].replace(0, np.nan)

# Indicator 1: Reservoir surface area per installed MW (km²/MW)
df["land_footprint_km2_per_mw"] = (
    df["reservoir_surface_area_km2"] / valid_capacity
)

# Indicator 2: Estimated historically inundated land per installed MW (km²/MW)
df["net_inundation_km2_per_mw"] = (
    df["net_inundated_land_km2"] / valid_capacity
)

# Indicator 3: Reservoir storage volume per installed MW (m³/MW)
df["volumetric_m3_per_mw"] = (
    df["reservoir_volume_million_m3"] * 1_000_000
) / valid_capacity

# Indicator 4: Inflation-adjusted capital expenditure per installed MW ($/MW)
df["capex_usd_per_mw"] = (
    df["inflation_adjusted_capex_usd_millions"] * 1_000_000
) / valid_capacity

# Indicator 5: Capital expenditure relative to annual electricity generation ($/GWh)
df["gen_capex_usd_per_gwh"] = (
    df["inflation_adjusted_capex_usd_millions"] * 1_000_000
) / valid_generation

# Indicator 6: Construction months per installed MW (months/MW)
df["schedule_months_per_mw"] = (
    df["construction_duration_months"] / valid_capacity
)

# Indicator 7: Historical LCOE ($/MWh)
df["historic_lcoe_usd_per_mwh"] = pd.to_numeric(
    df["historic_lcoe_usd_per_mwh"],
    errors="coerce"
)


# =============================================================================
# SECTION 5: DASHBOARD HEADER AND EXECUTIVE OVERVIEW
# =============================================================================

st.title(
    "Power, Water, Land, Capital & Time: A Comparative Hydropower, Gas & Solar Investment Dashboard"
)

st.markdown("**Author:** Sampson Atuahene") #st.caption("**Author:** Sampson Atuahene")

st.markdown("""
    ### Executive Overview

    This dashboard examines how electricity infrastructure converts
    capital investment, land, water, and construction time into energy supply.

    The historical analysis compares eleven major hydropower projects
    across different regions, focusing on installed capacity, electricity
    generation, reservoir footprints, inundated land, construction costs,
    and development timelines.

    The investment simulator will extend the analysis to four pathways:
    new hydropower, combined-cycle gas generation, ground-mounted solar
    with battery storage, and floating solar integrated with existing
    hydropower reservoirs.
    """
)

st.caption(
    "Research framework: Historical infrastructure performance, "
    "capital efficiency, and comparative electricity investment."
)

st.divider()


# =============================================================================
# SECTION 6: GLOBAL SIDEBAR CONTROLS
# =============================================================================

st.sidebar.title("Dashboard Controls")

st.sidebar.markdown(
    "Use these controls to filter the historical dataset and configure "
    "the investment scenarios developed in subsequent tabs."
)


# -----------------------------------------------------------------------------
# 6A. HISTORICAL DATA FILTERS
# -----------------------------------------------------------------------------

st.sidebar.subheader("Historical Dam Filters")

available_regions = sorted(df["region"].dropna().unique().tolist())
available_dams = sorted(df["dam_name"].dropna().unique().tolist())

selected_regions = st.sidebar.multiselect(
    "Select Region",
    options=available_regions,
    default=available_regions,
    key="selected_regions"
)

selected_dams = st.sidebar.multiselect(
    "Select Hydropower Projects",
    options=available_dams,
    default=available_dams,
    key="selected_dams"
)


# -----------------------------------------------------------------------------
# 6B. APPLY GLOBAL FILTERS
# -----------------------------------------------------------------------------

filtered_df = df[
    (df["region"].isin(selected_regions)) &
    (df["dam_name"].isin(selected_dams))
].copy()

st.sidebar.caption(
    f"{len(filtered_df)} of {len(df)} projects selected."
)


# -----------------------------------------------------------------------------
# 6C. GENERAL INVESTMENT ASSUMPTIONS
# -----------------------------------------------------------------------------

st.sidebar.divider()
st.sidebar.subheader("General Investment Assumptions")

target_mw = st.sidebar.slider(
    "Target Firm Capacity Expansion (MW)",
    min_value=100,
    max_value=20000,
    value=500,
    step=100,
    key="target_mw",
    help=(
        "Default planning target: 500 MW. For dam-specific comparisons, "
        "the 70% benchmark is calculated as 70% of the selected dam's "
        "installed capacity."
    )
)

fpv_coverage_pct = st.sidebar.slider(
    "Floating Solar Reservoir Coverage Limit (%)",
    min_value=1,
    max_value=25,
    value=5,
    step=1,
    key="fpv_coverage_pct"
)

discount_rate = st.sidebar.slider(
    "Discount Rate (%)",
    min_value=3.0,
    max_value=12.0,
    value=7.0,
    step=0.5,
    key="discount_rate"
)

land_cost_per_ha = st.sidebar.number_input(
    "Land & Socio-Ecological Opportunity Cost ($/ha)",
    min_value=0,
    max_value=1000000,
    value=5000,
    step=500,
    key="land_cost_per_ha"
)


# -----------------------------------------------------------------------------
# 6D. PATHWAY 1: NEW OR EXPANDED HYDROPOWER
# -----------------------------------------------------------------------------

st.sidebar.divider()
st.sidebar.subheader("Pathway 1: New Hydropower")

hydro_capex_kw = st.sidebar.number_input(
    "Hydropower CAPEX ($/kW)",
    min_value=100,
    max_value=15000,
    value=2800,
    step=100,
    key="hydro_capex_kw"
)

hydro_build_months = st.sidebar.number_input(
    "Hydropower Construction Duration (Months)",
    min_value=6,
    max_value=240,
    value=84,
    step=6,
    key="hydro_build_months"
)


# -----------------------------------------------------------------------------
# 6E. PATHWAY 2: COMBINED-CYCLE GAS TURBINE
# -----------------------------------------------------------------------------

st.sidebar.divider()
st.sidebar.subheader("Pathway 2: Combined-Cycle Gas")

ccgt_capex_kw = st.sidebar.number_input(
    "CCGT CAPEX ($/kW)",
    min_value=100,
    max_value=10000,
    value=1100,
    step=50,
    key="ccgt_capex_kw"
)

gas_fuel_mmbtu = st.sidebar.number_input(
    "Natural Gas Price ($/MMBtu)",
    min_value=0.0,
    max_value=50.0,
    value=4.50,
    step=0.25,
    key="gas_fuel_mmbtu"
)

ccgt_build_months = st.sidebar.number_input(
    "CCGT Construction Duration (Months)",
    min_value=6,
    max_value=120,
    value=30,
    step=3,
    key="ccgt_build_months"
)


# -----------------------------------------------------------------------------
# 6F. PATHWAY 3: GROUND-MOUNTED SOLAR + BATTERY STORAGE
# -----------------------------------------------------------------------------

st.sidebar.divider()
st.sidebar.subheader("Pathway 3: Ground Solar + Battery")

ground_solar_capex_kw = st.sidebar.number_input(
    "Ground Solar CAPEX ($/kW)",
    min_value=100,
    max_value=5000,
    value=850,
    step=50,
    key="ground_solar_capex_kw"
)

battery_capex_kwh = st.sidebar.number_input(
    "Battery Storage CAPEX ($/kWh)",
    min_value=50,
    max_value=2000,
    value=250,
    step=25,
    key="battery_capex_kwh"
)

solar_build_months = st.sidebar.number_input(
    "Solar + Battery Construction Duration (Months)",
    min_value=3,
    max_value=72,
    value=18,
    step=3,
    key="solar_build_months"
)


# -----------------------------------------------------------------------------
# 6G. PATHWAY 4: FLOATING SOLAR + EXISTING HYDROPOWER
# -----------------------------------------------------------------------------

st.sidebar.divider()
st.sidebar.subheader("Pathway 4: Floating Solar + Hydropower")

fpv_capex_kw = st.sidebar.number_input(
    "Floating Solar CAPEX ($/kW)",
    min_value=100,
    max_value=6000,
    value=1050,
    step=50,
    key="fpv_capex_kw"
)

fpv_build_months = st.sidebar.number_input(
    "Floating Solar Construction Duration (Months)",
    min_value=3,
    max_value=72,
    value=14,
    step=2,
    key="fpv_build_months"
)


# =============================================================================
# SECTION 7: CREATE DASHBOARD TABS
# =============================================================================

tab1, tab2, tab3 = st.tabs([
    "Historical Dam Performance",
    "Four-Pathway Investment Simulator",
    "Capacity & Cost Tipping Points"
])


# =============================================================================
# SECTION 8: TAB 1 - HISTORICAL DAM PERFORMANCE
# =============================================================================

with tab1:

    st.header("Historical Hydropower Dam Performance")

    st.markdown(
        """
        This section compares the eleven hydropower projects using
        financial, energy, land-use, and construction indicators.
        The results are recalculated dynamically using the selected
        projects and regions.
        """
    )

    st.divider()

    # -------------------------------------------------------------------------
    # 8A. CHECK FILTER RESULTS
    # -------------------------------------------------------------------------

    if filtered_df.empty:

        st.warning(
            "No hydropower projects match the current filters. "
            "Select at least one region and one project in the sidebar."
        )

    else:

        # ---------------------------------------------------------------------
        # 8B. CALCULATE KPI SUMMARY VALUES
        # ---------------------------------------------------------------------

        avg_capacity = filtered_df["installed_capacity_mw"].mean()
        avg_generation = filtered_df["annual_generation_gwh"].mean()
        avg_land_footprint = filtered_df["land_footprint_km2_per_mw"].mean()
        avg_capex = filtered_df["capex_usd_per_mw"].mean()

        # ---------------------------------------------------------------------
        # 8C. DISPLAY FOUR KPI CARDS
        # ---------------------------------------------------------------------

        st.subheader("Selected Project Summary")

        kpi1, kpi2, kpi3, kpi4 = st.columns(4)

        with kpi1:
            st.metric(
                label="Average Installed Capacity",
                value=f"{avg_capacity:,.0f} MW"
            )

        with kpi2:
            st.metric(
                label="Average Annual Generation",
                value=f"{avg_generation:,.0f} GWh"
            )

        with kpi3:
            st.metric(
                label="Average Reservoir Area per MW",
                value=f"{avg_land_footprint:.4f} km²/MW"
            )

        with kpi4:
            st.metric(
                label="Average CAPEX per MW",
                value=f"${avg_capex:,.0f}"
            )

        st.caption(
            "KPI values represent arithmetic averages across the selected "
            "projects. They are not weighted by generating capacity."
        )

        st.divider()

        # ---------------------------------------------------------------------
        # 8D. INTERACTIVE RANKED INDICATOR BAR CHART
        # ---------------------------------------------------------------------

        st.subheader("Comparative Performance Indicators")

        st.markdown(
            "Select an indicator to rank the hydropower projects."
        )

        indicator_options = {
            "land_footprint_km2_per_mw": "Reservoir Surface Area per MW (km²/MW)",
            "net_inundation_km2_per_mw": "Net Inundated Land per MW (km²/MW)",
            "volumetric_m3_per_mw": "Reservoir Storage Volume per MW (m³/MW)",
            "capex_usd_per_mw": "CAPEX per Installed MW ($/MW)",
            "gen_capex_usd_per_gwh": "CAPEX per Annual GWh ($/GWh)",
            "schedule_months_per_mw": "Construction Duration per MW (months/MW)",
            "historic_lcoe_usd_per_mwh": "Historic LCOE / Model Estimate ($/MWh)"
        }

        bar_fig = go.Figure()

        indicator_keys = list(indicator_options.keys())
        initial_indicator = indicator_keys[0]

        initial_data = filtered_df[
            ["dam_name", initial_indicator]
        ].dropna().sort_values(
            by=initial_indicator,
            ascending=False
        )

        bar_fig.add_trace(
            go.Bar(
                x=initial_data[initial_indicator],
                y=initial_data["dam_name"],
                orientation="h",
                marker=dict(
                    color=initial_data[initial_indicator],
                    colorscale="Blues",
                    showscale=False
                ),
                text=initial_data[initial_indicator].map(
                    lambda value: f"{value:,.2f}"
                ),
                textposition="outside",
                cliponaxis=False,
                name=indicator_options[initial_indicator]
            )
        )

        dropdown_buttons = []

        for indicator in indicator_keys:

            indicator_data = filtered_df[
                ["dam_name", indicator]
            ].dropna().sort_values(
                by=indicator,
                ascending=False
            )

            dropdown_buttons.append(
                dict(
                    label=indicator_options[indicator],
                    method="update",
                    args=[
                        {
                            "x": [indicator_data[indicator].tolist()],
                            "y": [indicator_data["dam_name"].tolist()],
                            "text": [
                                indicator_data[indicator].map(
                                    lambda value: f"{value:,.2f}"
                                ).tolist()
                            ]
                        },
                        {
                            "title": {
                                "text": indicator_options[indicator]
                            },
                            "xaxis": {
                                "title": indicator_options[indicator]
                            }
                        }
                    ]
                )
            )

        bar_fig.update_layout(
            title=indicator_options[initial_indicator],
            xaxis_title=indicator_options[initial_indicator],
            yaxis_title="Hydropower Project",
            height=650,
            template="plotly_white",
            margin=dict(l=30, r=60, t=100, b=50),
            updatemenus=[
                dict(
                    buttons=dropdown_buttons,
                    direction="down",
                    showactive=True,
                    x=0.0,
                    xanchor="left",
                    y=1.16,
                    yanchor="top"
                )
            ]
        )

        bar_fig.update_yaxes(autorange="reversed")

        st.plotly_chart(bar_fig, use_container_width=True)

        st.caption(
            "The dropdown allows comparison across all seven indicators. "
            "For cost and land-use indicators, lower values generally "
            "represent lower resource intensity."
        )

        st.divider()

        # ---------------------------------------------------------------------
        # 8E. CONSTRUCTION EFFICIENCY BUBBLE CHART
        # ---------------------------------------------------------------------

        st.subheader("Construction Efficiency Across Eras")

        st.markdown(
            """
            This chart compares project construction start year and capital
            expenditure per installed MW. Bubble size represents estimated
            historical inundated land per MW, while colour distinguishes
            geographical regions.
            """
        )

        bubble_df = filtered_df.dropna(
            subset=[
                "construction_start_year",
                "commissioning_year",
                "capex_usd_per_mw",
                "net_inundation_km2_per_mw",
                "region"
            ]
        ).copy()

        if not bubble_df.empty:

            bubble_df["bubble_size"] = (
                bubble_df["net_inundation_km2_per_mw"].clip(lower=0.001)
            )

            bubble_fig = px.scatter(
                bubble_df,
                x="construction_start_year",
                y="capex_usd_per_mw",
                size="bubble_size",
                color="region",
                hover_name="dam_name",
                hover_data={
                    "country": True,
                    "construction_start_year": True,
                    "commissioning_year": True,
                    "installed_capacity_mw": ":,.0f",
                    "annual_generation_gwh": ":,.0f",
                    "net_inundation_km2_per_mw": ":.4f",
                    "capex_usd_per_mw": ":,.0f",
                    "bubble_size": False
                },
                size_max=55,
                labels={
                    "construction_start_year": "Construction Start Year",
                    "commissioning_year": "Commissioning Year",
                    "capex_usd_per_mw": "CAPEX per MW ($/MW)",
                    "region": "Geographical Region"
                },
                title="Capital Intensity, Construction Start Era and Land Inundation"
            )

            bubble_fig.update_layout(
                height=650,
                template="plotly_white",
                legend_title="Region",
                xaxis=dict(
                    title="Construction Start Year",
                    dtick=10
                ),
                yaxis=dict(
                    title="Inflation-Adjusted CAPEX per MW ($/MW)",
                    tickformat=",.0f"
                )
            )

            st.plotly_chart(bubble_fig, use_container_width=True)

        else:

            st.info(
                "Insufficient valid observations are available to display "
                "the construction efficiency bubble chart."
            )

        st.caption(
            "Bubble size represents net inundated land per MW. In the "
            "current dataset, this field is model-estimated and should "
            "not be interpreted as a measured historical land-loss value."
        )

        st.divider()

        # ---------------------------------------------------------------------
        # 8F. HISTORICAL DAM DATA TABLE
        # ---------------------------------------------------------------------

        st.subheader("Historical Hydropower Project Database")

        st.markdown(
            """
            The table below contains the original dataset fields and the
            seven dynamically calculated performance indicators.
            """
        )

        display_columns = [
            "dam_name",
            "country",
            "region",
            "construction_start_year",
            "commissioning_year",
            "installed_capacity_mw",
            "annual_generation_gwh",
            "reservoir_surface_area_km2",
            "net_inundated_land_km2",
            "reservoir_volume_million_m3",
            "inflation_adjusted_capex_usd_millions",
            "construction_duration_months",
            "land_footprint_km2_per_mw",
            "net_inundation_km2_per_mw",
            "volumetric_m3_per_mw",
            "capex_usd_per_mw",
            "gen_capex_usd_per_gwh",
            "schedule_months_per_mw",
            "historic_lcoe_usd_per_mwh"
        ]

        display_columns = [
            column for column in display_columns
            if column in filtered_df.columns
        ]

        table_df = filtered_df[display_columns].copy()

        formatted_table = table_df.style.format(
            {
                "construction_start_year": "{:.0f}",
                "commissioning_year": "{:.0f}",
                "installed_capacity_mw": "{:,.1f}",
                "annual_generation_gwh": "{:,.1f}",
                "reservoir_surface_area_km2": "{:,.2f}",
                "net_inundated_land_km2": "{:,.2f}",
                "reservoir_volume_million_m3": "{:,.2f}",
                "inflation_adjusted_capex_usd_millions": "{:,.2f}",
                "construction_duration_months": "{:,.0f}",
                "land_footprint_km2_per_mw": "{:,.4f}",
                "net_inundation_km2_per_mw": "{:,.4f}",
                "volumetric_m3_per_mw": "{:,.0f}",
                "capex_usd_per_mw": "${:,.0f}",
                "gen_capex_usd_per_gwh": "${:,.0f}",
                "schedule_months_per_mw": "{:,.4f}",
                "historic_lcoe_usd_per_mwh": "${:,.2f}"
            },
            na_rep="Not available"
        )

        st.dataframe(
            formatted_table,
            use_container_width=True,
            hide_index=True,
            height=500
        )

        # ---------------------------------------------------------------------
        # 8G. DOWNLOAD FILTERED DATA AS CSV
        # ---------------------------------------------------------------------

        st.markdown("#### Export Historical Performance Data")

        csv_export = table_df.to_csv(index=False).encode("utf-8")

        st.download_button(
            label="Download Historical Dam Data (CSV)",
            data=csv_export,
            file_name="historical_hydropower_performance.csv",
            mime="text/csv",
            key="download_historical_data"
        )

        st.caption(
            "The export contains the selected projects and all seven "
            "calculated indicators. Original input values are retained."
        )

        st.divider()

        # ---------------------------------------------------------------------
        # 8H. DATA INTERPRETATION AND CAUTIONS
        # ---------------------------------------------------------------------

        with st.expander(
            "Data definitions, assumptions and interpretation cautions"
        ):

            st.markdown(
                """
                **1. Reservoir area and historical inundation**

                Reservoir surface area and historically inundated land area
                are separate measures. The supplied inundated-land values
                are model estimates where direct historical measurements
                are unavailable.

                **2. Capital expenditure**

                Inflation-adjusted CAPEX values are provisional. Differences
                in project boundaries, cost accounting, and historical
                inflation adjustments can affect comparisons.

                **3. CAPEX per GWh**

                This indicator divides total capital expenditure by one
                year's electricity generation. It is a capital-to-annual-
                generation ratio, not a lifetime cost of electricity.

                **4. Construction duration per MW**

                The schedule indicator divides construction months by
                installed MW. It is a descriptive ratio and does not fully
                measure construction productivity or project complexity.

                **5. Historic LCOE**

                LCOE values in the supplied dataset are standardized model
                estimates, not verified historical electricity prices.
                Their interpretation depends on the financial assumptions.

                **6. Cross-project comparisons**

                Projects differ in commissioning era, geography, hydrology,
                engineering design, multipurpose functions, and subsequent
                capacity expansions. These differences should be considered
                when interpreting rankings.
                """
            )


# =============================================================================
# END OF STEP 2
# =============================================================================




# =============================================================================
# STEP 3 IMPLEMENTATION
# 1. Shared Four-Pathway Financial, Land, Water & LCOE Modeling Engine.
# 2. Tab 2: Four-Pathway Investment Simulator (including 70% Dam Benchmark).
# 3. Tab 3: Investment & Policy Analysis (Tipping-Point Finder & Era Context).
# =============================================================================


# =============================================================================
# SECTION 9: SHARED INVESTMENT PATHWAY MODELING ENGINE
# =============================================================================

def capital_recovery_factor(rate_pct: float, lifetime_years: int) -> float:
    """Compute annual Capital Recovery Factor (CRF) safely."""
    r = max(rate_pct / 100.0, 1e-6)
    n = max(int(lifetime_years), 1)
    return (r * (1 + r) ** n) / (((1 + r) ** n) - 1)


def simulate_four_pathways(
    firm_mw: float,
    fpv_cov_pct: float,
    disc_rate_pct: float,
    land_cost_ha: float,
    h_capex_kw: float,
    h_months: int,
    g_capex_kw: float,
    g_fuel_mmbtu: float,
    g_months: int,
    gs_capex_kw: float,
    bat_capex_kwh: float,
    s_months: int,
    f_capex_kw: float,
    f_months: int,
    avail_reservoir_km2: float,
    avg_land_km2_per_mw: float
) -> pd.DataFrame:
    """
    Model financial CAPEX, socio-ecological land cost, net water balance,
    construction schedule, and normalized LCOE across the four pathways.
    """
    safe_firm_mw = max(float(firm_mw), 1.0)
    hours_per_year = 8760.0

    # -------------------------------------------------------------------------
    # PATHWAY 1: NEW OR EXPANDED HYDROPOWER
    # -------------------------------------------------------------------------
    hydro_cf = 0.55
    hydro_installed_mw = safe_firm_mw / hydro_cf
    hydro_annual_mwh = safe_firm_mw * hours_per_year
    hydro_fin_capex_m = (hydro_installed_mw * 1000.0 * h_capex_kw) / 1e6

    effective_hydro_km2_mw = (
        avg_land_km2_per_mw
        if pd.notna(avg_land_km2_per_mw) and avg_land_km2_per_mw > 0
        else 0.50
    )
    hydro_land_km2 = hydro_installed_mw * effective_hydro_km2_mw
    hydro_socio_cost_m = (hydro_land_km2 * 100.0 * land_cost_ha) / 1e6
    hydro_water_impact_mm3 = -1.50 * hydro_land_km2

    hydro_crf = capital_recovery_factor(disc_rate_pct, 60)
    hydro_annualized_m = (hydro_fin_capex_m + hydro_socio_cost_m) * (hydro_crf + 0.02)
    hydro_lcoe = (hydro_annualized_m * 1e6) / max(hydro_annual_mwh, 1.0)

    # -------------------------------------------------------------------------
    # PATHWAY 2: COMBINED-CYCLE GAS TURBINE (CCGT)
    # -------------------------------------------------------------------------
    ccgt_cf = 0.85
    ccgt_installed_mw = safe_firm_mw / ccgt_cf
    ccgt_annual_mwh = safe_firm_mw * hours_per_year
    ccgt_fin_capex_m = (ccgt_installed_mw * 1000.0 * g_capex_kw) / 1e6

    ccgt_land_km2 = ccgt_installed_mw * 0.0015
    ccgt_socio_cost_m = (ccgt_land_km2 * 100.0 * land_cost_ha) / 1e6
    ccgt_water_impact_mm3 = -0.0012 * (ccgt_annual_mwh / 1000.0)

    ccgt_crf = capital_recovery_factor(disc_rate_pct, 30)
    ccgt_fixed_annual_m = (ccgt_fin_capex_m + ccgt_socio_cost_m) * (ccgt_crf + 0.03)
    ccgt_fuel_cost_mwh = 6.6 * g_fuel_mmbtu
    ccgt_lcoe = ((ccgt_fixed_annual_m * 1e6) / max(ccgt_annual_mwh, 1.0)) + ccgt_fuel_cost_mwh

    # -------------------------------------------------------------------------
    # PATHWAY 3: GROUND-MOUNTED SOLAR PV + BATTERY STORAGE
    # -------------------------------------------------------------------------
    gs_cf = 0.24
    gs_installed_mw = safe_firm_mw * 3.2
    battery_mwh = safe_firm_mw * 10.0
    gs_annual_mwh = safe_firm_mw * hours_per_year

    gs_fin_capex_m = (
        (gs_installed_mw * 1000.0 * gs_capex_kw) +
        (battery_mwh * 1000.0 * bat_capex_kwh)
    ) / 1e6

    gs_land_km2 = gs_installed_mw * 0.018
    gs_socio_cost_m = (gs_land_km2 * 100.0 * land_cost_ha) / 1e6
    gs_water_impact_mm3 = -0.00005 * (gs_annual_mwh / 1000.0)

    gs_crf = capital_recovery_factor(disc_rate_pct, 25)
    gs_annualized_m = (gs_fin_capex_m + gs_socio_cost_m) * (gs_crf + 0.025)
    gs_lcoe = (gs_annualized_m * 1e6) / max(gs_annual_mwh, 1.0)

    # -------------------------------------------------------------------------
    # PATHWAY 4: FLOATING SOLAR INTEGRATED WITH EXISTING HYDROPOWER
    # -------------------------------------------------------------------------
    fpv_cf = 0.255
    fpv_installed_mw = safe_firm_mw * 2.6
    fpv_required_water_km2 = fpv_installed_mw * 0.012
    safe_avail_res = avail_reservoir_km2 if avail_reservoir_km2 > 0 else 5000.0
    max_usable_water_km2 = max(safe_avail_res * (fpv_cov_pct / 100.0), 0.01)

    spillover_ratio = max(
        0.0,
        (fpv_required_water_km2 - max_usable_water_km2) / fpv_required_water_km2
    )
    spillover_battery_m = (
        spillover_ratio * safe_firm_mw * 8.0 * 1000.0 * bat_capex_kwh
    ) / 1e6
    fpv_fin_capex_m = ((fpv_installed_mw * 1000.0 * f_capex_kw) / 1e6) + spillover_battery_m

    fpv_new_land_km2 = 0.0
    shaded_km2 = min(fpv_required_water_km2, max_usable_water_km2)
    fpv_socio_cost_m = (shaded_km2 * 100.0 * (land_cost_ha * 0.10)) / 1e6
    fpv_water_impact_mm3 = +0.90 * shaded_km2

    fpv_annual_mwh = safe_firm_mw * hours_per_year
    fpv_crf = capital_recovery_factor(disc_rate_pct, 25)
    fpv_annualized_m = (fpv_fin_capex_m + fpv_socio_cost_m) * (fpv_crf + 0.022)
    fpv_lcoe = (fpv_annualized_m * 1e6) / max(fpv_annual_mwh, 1.0)

    return pd.DataFrame([
        {
            "Pathway": "1. New / Expanded Hydropower",
            "Short Name": "New Hydro",
            "Financial CAPEX ($M)": hydro_fin_capex_m,
            "Socio-Ecological Cost ($M)": hydro_socio_cost_m,
            "Total Economic Cost ($M)": hydro_fin_capex_m + hydro_socio_cost_m,
            "Build Time (Months)": float(h_months),
            "New Land Footprint (km²)": hydro_land_km2,
            "Net Water Impact (Mm³/yr)": hydro_water_impact_mm3,
            "Firm Capacity Factor (%)": hydro_cf * 100.0,
            "Normalized LCOE ($/MWh)": hydro_lcoe,
            "Reservoir Utilization (%)": 0.0
        },
        {
            "Pathway": "2. Combined Cycle Gas (CCGT)",
            "Short Name": "CCGT Gas",
            "Financial CAPEX ($M)": ccgt_fin_capex_m,
            "Socio-Ecological Cost ($M)": ccgt_socio_cost_m,
            "Total Economic Cost ($M)": ccgt_fin_capex_m + ccgt_socio_cost_m,
            "Build Time (Months)": float(g_months),
            "New Land Footprint (km²)": ccgt_land_km2,
            "Net Water Impact (Mm³/yr)": ccgt_water_impact_mm3,
            "Firm Capacity Factor (%)": ccgt_cf * 100.0,
            "Normalized LCOE ($/MWh)": ccgt_lcoe,
            "Reservoir Utilization (%)": 0.0
        },
        {
            "Pathway": "3. Ground Solar + Battery Storage",
            "Short Name": "Ground Solar+Bat",
            "Financial CAPEX ($M)": gs_fin_capex_m,
            "Socio-Ecological Cost ($M)": gs_socio_cost_m,
            "Total Economic Cost ($M)": gs_fin_capex_m + gs_socio_cost_m,
            "Build Time (Months)": float(s_months),
            "New Land Footprint (km²)": gs_land_km2,
            "Net Water Impact (Mm³/yr)": gs_water_impact_mm3,
            "Firm Capacity Factor (%)": gs_cf * 100.0,
            "Normalized LCOE ($/MWh)": gs_lcoe,
            "Reservoir Utilization (%)": 0.0
        },
        {
            "Pathway": "4. Floating Solar + Existing Hydro",
            "Short Name": "Floating Solar+Hydro",
            "Financial CAPEX ($M)": fpv_fin_capex_m,
            "Socio-Ecological Cost ($M)": fpv_socio_cost_m,
            "Total Economic Cost ($M)": fpv_fin_capex_m + fpv_socio_cost_m,
            "Build Time (Months)": float(f_months),
            "New Land Footprint (km²)": fpv_new_land_km2,
            "Net Water Impact (Mm³/yr)": fpv_water_impact_mm3,
            "Firm Capacity Factor (%)": fpv_cf * 100.0,
            "Normalized LCOE ($/MWh)": fpv_lcoe,
            "Reservoir Utilization (%)": min(
                (fpv_required_water_km2 / max_usable_water_km2) * 100.0,
                100.0
            )
        }
    ])


# =============================================================================
# SECTION 10: TAB 2 - FOUR-PATHWAY INVESTMENT SIMULATOR
# =============================================================================

with tab2:

    st.header("Four-Pathway Comparative Investment Simulator")

    st.markdown(
        """
        Evaluate four firm-capacity expansion pathways using either the global
        sidebar target or a **70% capacity benchmark** anchored to a specific
        historical dam in your filtered selection.
        """
    )

    # -------------------------------------------------------------------------
    # 10A. BENCHMARK MODE SELECTOR (SIDEBAR TARGET VS. 70% DAM BENCHMARK)
    # -------------------------------------------------------------------------

    bench_col1, bench_col2 = st.columns([1.2, 1.8])

    with bench_col1:
        benchmark_mode = st.radio(
            "Capacity Sizing Mode:",
            options=[
                "Sidebar Target Capacity (MW)",
                "70% Benchmark of Selected Dam"
            ],
            key="sim_benchmark_mode"
        )

    with bench_col2:
        if (
            benchmark_mode == "70% Benchmark of Selected Dam"
            and not filtered_df.empty
        ):
            anchor_dam_name = st.selectbox(
                "Select Reference Hydropower Dam (for 70% Benchmark & Reservoir Area):",
                options=filtered_df["dam_name"].tolist(),
                key="sim_anchor_dam"
            )
            anchor_row = filtered_df[filtered_df["dam_name"] == anchor_dam_name].iloc[0]
            active_firm_mw = float(anchor_row["installed_capacity_mw"]) * 0.70
            active_reservoir_km2 = float(anchor_row["reservoir_surface_area_km2"])
            st.info(
                f"**{anchor_dam_name}** ({anchor_row['country']}, started "
                f"{int(anchor_row['construction_start_year'])}, commissioned "
                f"{int(anchor_row['commissioning_year'])}): Installed capacity = "
                f"**{anchor_row['installed_capacity_mw']:,.1f} MW** → **70% Benchmark = "
                f"{active_firm_mw:,.1f} MW** | Reservoir surface = "
                f"**{active_reservoir_km2:,.1f} km²**."
            )
        else:
            active_firm_mw = float(target_mw)
            active_reservoir_km2 = (
                float(filtered_df["reservoir_surface_area_km2"].sum())
                if not filtered_df.empty and filtered_df["reservoir_surface_area_km2"].sum() > 0
                else 5000.0
            )
            st.info(
                f"Using sidebar target capacity of **{active_firm_mw:,.0f} MW** across "
                f"**{active_reservoir_km2:,.1f} km²** of combined selected reservoir area."
            )

    mean_land_intensity = (
        float(filtered_df["land_footprint_km2_per_mw"].mean())
        if not filtered_df.empty else 0.50
    )

    sim_df = simulate_four_pathways(
        firm_mw=active_firm_mw,
        fpv_cov_pct=fpv_coverage_pct,
        disc_rate_pct=discount_rate,
        land_cost_ha=land_cost_per_ha,
        h_capex_kw=hydro_capex_kw,
        h_months=hydro_build_months,
        g_capex_kw=ccgt_capex_kw,
        g_fuel_mmbtu=gas_fuel_mmbtu,
        g_months=ccgt_build_months,
        gs_capex_kw=ground_solar_capex_kw,
        bat_capex_kwh=battery_capex_kwh,
        s_months=solar_build_months,
        f_capex_kw=fpv_capex_kw,
        f_months=fpv_build_months,
        avail_reservoir_km2=active_reservoir_km2,
        avg_land_km2_per_mw=mean_land_intensity
    )

    # -------------------------------------------------------------------------
    # 10B. EXECUTIVE KPI SUMMARY CARDS
    # -------------------------------------------------------------------------

    best_lcoe_row = sim_df.loc[sim_df["Normalized LCOE ($/MWh)"].idxmin()]
    fastest_row = sim_df.loc[sim_df["Build Time (Months)"].idxmin()]
    fpv_row = sim_df.iloc[3]

    s_kpi1, s_kpi2, s_kpi3, s_kpi4 = st.columns(4)

    with s_kpi1:
        st.metric(
            label="Lowest Normalized LCOE",
            value=f"${best_lcoe_row['Normalized LCOE ($/MWh)']:,.2f}/MWh",
            delta=best_lcoe_row["Short Name"],
            delta_color="off"
        )

    with s_kpi2:
        st.metric(
            label="Fastest Deployment",
            value=f"{fastest_row['Build Time (Months)']:.0f} Months",
            delta=fastest_row["Short Name"],
            delta_color="off"
        )

    with s_kpi3:
        st.metric(
            label="Usable Reservoir Surface",
            value=f"{active_reservoir_km2 * (fpv_coverage_pct / 100.0):,.1f} km²",
            delta=f"{fpv_coverage_pct}% of {active_reservoir_km2:,.0f} km²",
            delta_color="off"
        )

    with s_kpi4:
        st.metric(
            label="FPV Water Savings",
            value=f"+{fpv_row['Net Water Impact (Mm³/yr)']:,.2f} Mm³/yr",
            delta="Evaporation reduced"
        )

    if fpv_row["Reservoir Utilization (%)"] >= 99.9:
        st.warning(
            f"At {active_firm_mw:,.0f} MW firm capacity and a {fpv_coverage_pct}% reservoir "
            "coverage cap, floating solar saturates available surface area and requires "
            "supplemental battery firming, increasing its LCOE."
        )

    st.divider()

    # -------------------------------------------------------------------------
    # 10C. FOUR COMPARATIVE PATHWAY CHARTS
    # -------------------------------------------------------------------------

    pathway_colors = {
        "New Hydro": "#1B4F72",
        "CCGT Gas": "#7F8C8D",
        "Ground Solar+Bat": "#D68910",
        "Floating Solar+Hydro": "#1E8449"
    }

    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("1. Normalized Lifecycle Cost Efficiency")
        lcoe_fig = px.bar(
            sim_df,
            x="Short Name",
            y="Normalized LCOE ($/MWh)",
            color="Short Name",
            color_discrete_map=pathway_colors,
            text=sim_df["Normalized LCOE ($/MWh)"].map(lambda v: f"${v:,.1f}"),
            labels={
                "Short Name": "Investment Pathway",
                "Normalized LCOE ($/MWh)": "LCOE ($/MWh)"
            },
            title="Levelized Cost of Firm Electricity ($/MWh)"
        )
        lcoe_fig.update_traces(textposition="outside", cliponaxis=False)
        lcoe_fig.update_layout(
            showlegend=False,
            template="plotly_white",
            height=420,
            yaxis=dict(range=[0, sim_df["Normalized LCOE ($/MWh)"].max() * 1.2])
        )
        st.plotly_chart(lcoe_fig, use_container_width=True)

    with col_right:
        st.subheader("2. New Terrestrial Land Footprint")
        land_fig = px.bar(
            sim_df,
            x="Short Name",
            y="New Land Footprint (km²)",
            color="Short Name",
            color_discrete_map=pathway_colors,
            text=sim_df["New Land Footprint (km²)"].map(lambda v: f"{v:,.1f} km²"),
            labels={
                "Short Name": "Investment Pathway",
                "New Land Footprint (km²)": "New Land Required (km²)"
            },
            title="New Land Inundated or Occupied (km²)"
        )
        land_fig.update_traces(textposition="outside", cliponaxis=False)
        land_fig.update_layout(
            showlegend=False,
            template="plotly_white",
            height=420,
            yaxis=dict(
                range=[0, max(sim_df["New Land Footprint (km²)"].max() * 1.2, 1.0)]
            )
        )
        st.plotly_chart(land_fig, use_container_width=True)

    col_left2, col_right2 = st.columns(2)

    with col_left2:
        st.subheader("3. Net Annual Water Impact")
        water_fig = px.bar(
            sim_df,
            x="Short Name",
            y="Net Water Impact (Mm³/yr)",
            color="Short Name",
            color_discrete_map=pathway_colors,
            text=sim_df["Net Water Impact (Mm³/yr)"].map(lambda v: f"{v:+,.2f}"),
            labels={
                "Short Name": "Investment Pathway",
                "Net Water Impact (Mm³/yr)": "Net Water Balance (Million m³/yr)"
            },
            title="Water Saved (+) vs. Evaporated / Consumed (-)"
        )
        water_fig.add_hline(y=0, line_dash="dash", line_color="black")
        water_fig.update_traces(textposition="outside", cliponaxis=False)
        w_min = min(sim_df["Net Water Impact (Mm³/yr)"].min() * 1.3, -1.0)
        w_max = max(sim_df["Net Water Impact (Mm³/yr)"].max() * 1.3, 1.0)
        water_fig.update_layout(
            showlegend=False,
            template="plotly_white",
            height=420,
            yaxis=dict(range=[w_min, w_max])
        )
        st.plotly_chart(water_fig, use_container_width=True)

    with col_right2:
        st.subheader("4. Build Schedule & Capacity Factor")
        time_rel_fig = go.Figure()
        time_rel_fig.add_trace(
            go.Bar(
                name="Build Time (Months)",
                x=sim_df["Short Name"],
                y=sim_df["Build Time (Months)"],
                marker_color="#2E86C1",
                text=sim_df["Build Time (Months)"].map(lambda v: f"{v:.0f} mo"),
                textposition="auto",
                yaxis="y"
            )
        )
        time_rel_fig.add_trace(
            go.Scatter(
                name="Technology Capacity Factor (%)",
                x=sim_df["Short Name"],
                y=sim_df["Firm Capacity Factor (%)"],
                mode="lines+markers+text",
                marker=dict(size=11, color="#C0392B"),
                line=dict(width=3, color="#C0392B"),
                text=sim_df["Firm Capacity Factor (%)"].map(lambda v: f"{v:.0f}%"),
                textposition="top center",
                yaxis="y2"
            )
        )
        time_rel_fig.update_layout(
            title="Construction Lead Time vs. Standalone Capacity Factor",
            template="plotly_white",
            height=420,
            yaxis=dict(
                title="Construction Duration (Months)",
                range=[0, sim_df["Build Time (Months)"].max() * 1.25]
            ),
            yaxis2=dict(
                title="Capacity Factor (%)",
                overlaying="y",
                side="right",
                range=[0, 115]
            ),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            )
        )
        st.plotly_chart(time_rel_fig, use_container_width=True)

    st.divider()

    # -------------------------------------------------------------------------
    # 10D. EXECUTIVE PATHWAY COMPARISON MATRIX & CSV EXPORT
    # -------------------------------------------------------------------------

    st.subheader("Executive Pathway Comparison Matrix")

    exec_cols = [
        "Pathway",
        "Financial CAPEX ($M)",
        "Socio-Ecological Cost ($M)",
        "Total Economic Cost ($M)",
        "Build Time (Months)",
        "New Land Footprint (km²)",
        "Net Water Impact (Mm³/yr)",
        "Firm Capacity Factor (%)",
        "Normalized LCOE ($/MWh)"
    ]

    formatted_sim = sim_df[exec_cols].style.format({
        "Financial CAPEX ($M)": "${:,.1f}",
        "Socio-Ecological Cost ($M)": "${:,.1f}",
        "Total Economic Cost ($M)": "${:,.1f}",
        "Build Time (Months)": "{:.0f}",
        "New Land Footprint (km²)": "{:,.2f}",
        "Net Water Impact (Mm³/yr)": "{:+,.2f}",
        "Firm Capacity Factor (%)": "{:.1f}%",
        "Normalized LCOE ($/MWh)": "${:,.2f}"
    })

    st.dataframe(formatted_sim, use_container_width=True, hide_index=True)

    sim_csv = sim_df[exec_cols].to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Download Four-Pathway Simulation Results (CSV)",
        data=sim_csv,
        file_name="four_pathway_investment_simulation.csv",
        mime="text/csv",
        key="download_simulation_data"
    )


# =============================================================================
# SECTION 11: TAB 3 - INVESTMENT & POLICY ANALYSIS (TIPPING-POINT FINDER)
# =============================================================================

with tab3:

    st.header("Investment & Policy Analysis: Tipping-Point Finder")

    st.markdown(
        """
        Identify exact capacity, battery storage cost, natural gas price, and
        land opportunity cost thresholds where the lowest-cost investment pathway
        shifts, alongside historical construction lead-time context.
        """
    )

    # -------------------------------------------------------------------------
    # 11A. SENSITIVITY PARAMETER SELECTOR (4 POLICY & COST AXES)
    # -------------------------------------------------------------------------

    sweep_choice = st.radio(
        "Select Sensitivity Parameter (X-Axis):",
        options=[
            "Option A: Target Firm Capacity Threshold (100 MW to 2,000 MW)",
            "Option B: Battery Storage CAPEX ($100/kWh to $500/kWh)",
            "Option C: Natural Gas Fuel Price ($2.00/MMBtu to $12.00/MMBtu)",
            "Option D: Land & Socio-Ecological Opportunity Cost ($0/ha to $50,000/ha)"
        ],
        horizontal=False,
        key="tipping_point_axis"
    )

    if sweep_choice.startswith("Option A"):
        x_values = np.linspace(100, 2000, 40)
        x_label = "Target Firm Capacity Expansion (MW)"
        x_unit = "MW"
    elif sweep_choice.startswith("Option B"):
        x_values = np.linspace(100, 500, 40)
        x_label = "Battery Storage CAPEX ($/kWh)"
        x_unit = "$/kWh"
    elif sweep_choice.startswith("Option C"):
        x_values = np.linspace(2.0, 12.0, 40)
        x_label = "Natural Gas Fuel Price ($/MMBtu)"
        x_unit = "$/MMBtu"
    else:
        x_values = np.linspace(0, 50000, 40)
        x_label = "Land & Socio-Ecological Opportunity Cost ($/ha)"
        x_unit = "$/ha"

    total_avail_reservoir_km2 = (
        float(filtered_df["reservoir_surface_area_km2"].sum())
        if not filtered_df.empty and filtered_df["reservoir_surface_area_km2"].sum() > 0
        else 5000.0
    )
    mean_land_intensity = (
        float(filtered_df["land_footprint_km2_per_mw"].mean())
        if not filtered_df.empty else 0.50
    )

    sweep_records = []

    for val in x_values:
        curr_mw = val if sweep_choice.startswith("Option A") else target_mw
        curr_bat = val if sweep_choice.startswith("Option B") else battery_capex_kwh
        curr_gas = val if sweep_choice.startswith("Option C") else gas_fuel_mmbtu
        curr_land = val if sweep_choice.startswith("Option D") else land_cost_per_ha

        step_df = simulate_four_pathways(
            firm_mw=curr_mw,
            fpv_cov_pct=fpv_coverage_pct,
            disc_rate_pct=discount_rate,
            land_cost_ha=curr_land,
            h_capex_kw=hydro_capex_kw,
            h_months=hydro_build_months,
            g_capex_kw=ccgt_capex_kw,
            g_fuel_mmbtu=curr_gas,
            g_months=ccgt_build_months,
            gs_capex_kw=ground_solar_capex_kw,
            bat_capex_kwh=curr_bat,
            s_months=solar_build_months,
            f_capex_kw=fpv_capex_kw,
            f_months=fpv_build_months,
            avail_reservoir_km2=total_avail_reservoir_km2,
            avg_land_km2_per_mw=mean_land_intensity
        )

        row_dict = {"x_val": val}
        for _, r in step_df.iterrows():
            row_dict[r["Short Name"]] = r["Normalized LCOE ($/MWh)"]
        sweep_records.append(row_dict)

    sweep_df = pd.DataFrame(sweep_records)
    pathway_names = [
        "New Hydro",
        "CCGT Gas",
        "Ground Solar+Bat",
        "Floating Solar+Hydro"
    ]

    sweep_df["Winner"] = sweep_df[pathway_names].idxmin(axis=1)
    tipping_points = []
    for idx in range(1, len(sweep_df)):
        prev_win = sweep_df.loc[idx - 1, "Winner"]
        curr_win = sweep_df.loc[idx, "Winner"]
        if prev_win != curr_win:
            tp_x = sweep_df.loc[idx, "x_val"]
            tp_y = sweep_df.loc[idx, curr_win]
            tipping_points.append((tp_x, tp_y, prev_win, curr_win))

    tp_fig = go.Figure()

    line_styles = {
        "New Hydro": dict(color="#1B4F72", width=3, dash="solid"),
        "CCGT Gas": dict(color="#7F8C8D", width=3, dash="dash"),
        "Ground Solar+Bat": dict(color="#D68910", width=3, dash="dot"),
        "Floating Solar+Hydro": dict(color="#1E8449", width=4, dash="solid")
    }

    for p_name in pathway_names:
        tp_fig.add_trace(
            go.Scatter(
                x=sweep_df["x_val"],
                y=sweep_df[p_name],
                mode="lines",
                name=p_name,
                line=line_styles[p_name]
            )
        )

    for tp_x, tp_y, prev_win, curr_win in tipping_points:
        tp_fig.add_vline(
            x=tp_x,
            line_width=2,
            line_dash="dashdot",
            line_color="#C0392B"
        )
        tp_fig.add_annotation(
            x=tp_x,
            y=tp_y,
            text=f"Tipping Point ({tp_x:,.1f} {x_unit}):<br>{prev_win} → {curr_win}",
            showarrow=True,
            arrowhead=2,
            ax=45,
            ay=-45,
            bgcolor="#FDEDEC",
            bordercolor="#C0392B",
            font=dict(size=11, color="#78281F")
        )

    tp_fig.update_layout(
        title=f"Normalized LCOE Sensitivity Across {x_label}",
        xaxis_title=x_label,
        yaxis_title="Normalized LCOE ($/MWh)",
        template="plotly_white",
        height=520,
        hovermode="x unified",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        )
    )

    st.plotly_chart(tp_fig, use_container_width=True)

    if tipping_points:
        st.subheader("Detected Investment Tipping Points")
        for tp_x, tp_y, prev_win, curr_win in tipping_points:
            st.info(
                f"**At {tp_x:,.1f} {x_unit}** (LCOE ≈ **${tp_y:,.2f}/MWh**): "
                f"The lowest-cost pathway shifts from **{prev_win}** to **{curr_win}**."
            )
    else:
        dominant_winner = sweep_df["Winner"].iloc[0]
        st.success(
            f"**No crossover detected across this range:** **{dominant_winner}** remains "
            f"the lowest-LCOE option across the entire {x_label} spectrum under current assumptions."
        )

    st.divider()

    # -------------------------------------------------------------------------
    # 11B. HISTORICAL CONSTRUCTION TIMELINE CONTEXT (USING NEW START-YEAR FIELD)
    # -------------------------------------------------------------------------

    st.subheader("Historical Construction Timelines vs. Modern Deployment Pathways")

    st.markdown(
        """
        Compares the actual historical construction spans (`construction_start_year`
        to `commissioning_year`) of your selected hydropower dams against the
        deployment durations configured for the four investment pathways.
        """
    )

    if not filtered_df.empty:
        timeline_df = filtered_df.dropna(
            subset=["dam_name", "construction_start_year", "commissioning_year", "construction_duration_months"]
        ).sort_values(by="construction_start_year", ascending=True).copy()

        timeline_df["span_label"] = (
            timeline_df["construction_start_year"].astype(int).astype(str)
            + "–"
            + timeline_df["commissioning_year"].astype(int).astype(str)
        )

        hist_dur_fig = px.bar(
            timeline_df,
            x="construction_duration_months",
            y="dam_name",
            orientation="h",
            color="region",
            text=timeline_df.apply(
                lambda r: f"{int(r['construction_duration_months'])} mo ({r['span_label']})",
                axis=1
            ),
            labels={
                "construction_duration_months": "Historical Construction Duration (Months)",
                "dam_name": "Hydropower Project",
                "region": "Region"
            },
            title="Historical Hydropower Construction Durations (Start Year to Commissioning)"
        )
        hist_dur_fig.update_traces(textposition="outside", cliponaxis=False)

        # Add vertical reference lines for modern pathway build times
        hist_dur_fig.add_vline(
            x=fpv_build_months,
            line_dash="dot",
            line_color="#1E8449",
            annotation_text=f"FPV ({fpv_build_months} mo)",
            annotation_position="top right"
        )
        hist_dur_fig.add_vline(
            x=solar_build_months,
            line_dash="dash",
            line_color="#D68910",
            annotation_text=f"Solar+Bat ({solar_build_months} mo)",
            annotation_position="bottom right"
        )
        hist_dur_fig.add_vline(
            x=ccgt_build_months,
            line_dash="dashdot",
            line_color="#7F8C8D",
            annotation_text=f"CCGT ({ccgt_build_months} mo)",
            annotation_position="top left"
        )

        hist_dur_fig.update_layout(
            template="plotly_white",
            height=520,
            xaxis=dict(range=[0, max(timeline_df["construction_duration_months"].max() * 1.25, 160)]),
            yaxis=dict(autorange="reversed")
        )
        st.plotly_chart(hist_dur_fig, use_container_width=True)
