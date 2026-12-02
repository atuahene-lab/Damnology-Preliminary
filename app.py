# =============================================================================
# POWER, WATER, LAND, CAPITAL & TIME
# Comparative Hydropower, Gas & Solar Investment Dashboard
#
# PURPOSE
# This application provides an interactive framework for comparing historical
# hydropower infrastructure and evaluating alternative electricity investments.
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
# SECTION 3: LOAD THE DATASET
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

@st.cache_data(ttl=300)
def load_csv(file_path):
    return pd.read_csv(file_path)

try:
    df = load_csv(DATA_FILE)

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

# Indicator 1: Reservoir surface area per installed MW.
df["land_footprint_km2_per_mw"] = (
    df["reservoir_surface_area_km2"] / valid_capacity
)

# Indicator 2: Estimated historically inundated land per installed MW.
df["net_inundation_km2_per_mw"] = (
    df["net_inundated_land_km2"] / valid_capacity
)

# Indicator 3: Reservoir storage volume per installed MW.
df["volumetric_m3_per_mw"] = (
    df["reservoir_volume_million_m3"] * 1_000_000
) / valid_capacity

# Indicator 4: Inflation-adjusted capital expenditure per installed MW.
df["capex_usd_per_mw"] = (
    df["inflation_adjusted_capex_usd_millions"] * 1_000_000
) / valid_capacity

# Indicator 5: Capital expenditure relative to annual electricity generation.
df["gen_capex_usd_per_gwh"] = (
    df["inflation_adjusted_capex_usd_millions"] * 1_000_000
) / valid_generation

# Indicator 6: Construction months per installed MW.
df["schedule_months_per_mw"] = (
    df["construction_duration_months"] / valid_capacity
)

# Indicator 7: Historical LCOE.
df["historic_lcoe_usd_per_mwh"] = pd.to_numeric(
    df["historic_lcoe_usd_per_mwh"],
    errors="coerce"
)


# =============================================================================
# SECTION 5: DASHBOARD HEADER AND EXECUTIVE OVERVIEW
# =============================================================================

st.title(
    "Power, Water, Land, Capital & Time: Comparative Hydropower, Gas & Solar Investment Dashboard"
)

st.markdown(
    """
    ### Executive Overview

    This dashboard examines how electricity infrastructure converts
    capital investment, land, water, and construction time into firm energy supply.

    The historical analysis compares eleven major hydropower projects
    across different regions, focusing on installed capacity, electricity
    generation, reservoir footprints, inundated land, construction costs,
    and development timelines.

    The investment simulator extends the analysis to four pathways:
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

    if filtered_df.empty:

        st.warning(
            "No hydropower projects match the current filters. "
            "Select at least one region and one project in the sidebar."
        )

    else:

        avg_capacity = filtered_df["installed_capacity_mw"].mean()
        avg_generation = filtered_df["annual_generation_gwh"].mean()
        avg_land_footprint = filtered_df["land_footprint_km2_per_mw"].mean()
        avg_capex = filtered_df["capex_usd_per_mw"].mean()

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
            margin=dict(l=30, r=40, t=100, b=50),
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
    Model financial, land, water, schedule, and normalized LCOE metrics
    across the four comparative investment pathways for a target firm capacity.
    """
    safe_firm_mw = max(float(firm_mw), 1.0)
    hours_per_year = 8760.0

    # PATHWAY 1: NEW OR EXPANDED HYDROPOWER
    hydro_cf = 0.55
    hydro_installed_mw = safe_firm_mw / hydro_cf
    hydro_annual_mwh = safe_firm_mw * hours_per_year
    hydro_fin_capex_m = (hydro_installed_mw * 1000.0 * h_capex_kw) / 1e6

    effective_hydro_km2_mw = (
        avg_land_km2_per_mw if pd.notna(avg_land_km2_per_mw) and avg_land_km2_per_mw > 0
        else 0.50
    )
    hydro_land_km2 = hydro_installed_mw * effective_hydro_km2_mw
    hydro_land_ha = hydro_land_km2 * 100.0
    hydro_socio_cost_m = (hydro_land_ha * land_cost_ha) / 1e6
    hydro_water_impact_mm3 = -1.50 * hydro_land_km2

    hydro_crf = capital_recovery_factor(disc_rate_pct, 60)
    hydro_annualized_m = (hydro_fin_capex_m + hydro_socio_cost_m) * (hydro_crf + 0.02)
    hydro_lcoe = (hydro_annualized_m * 1e6) / max(hydro_annual_mwh, 1.0)

    # PATHWAY 2: COMBINED CYCLE GAS POWER (CCGT)
    ccgt_cf = 0.85
    ccgt_installed_mw = safe_firm_mw / ccgt_cf
    ccgt_annual_mwh = safe_firm_mw * hours_per_year
    ccgt_fin_capex_m = (ccgt_installed_mw * 1000.0 * g_capex_kw)
