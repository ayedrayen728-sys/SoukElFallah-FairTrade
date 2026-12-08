
import json
from pathlib import Path

import folium
import pandas as pd
import plotly.express as px
import streamlit as st
from streamlit_folium import st_folium

from data.telemetry import generate_telemetry_data
from data.dialogue import get_dialogue_traces
from data.blockchain import get_blockchain_dashboard_data


# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="SoukElFallah - FairTrade",
    page_icon="🌿",
    layout="wide"
)

st.title("🌿 SoukElFallah - FairTrade")
st.subheader("Agricultural Monitoring and Transparency Platform")

st.sidebar.title("Navigation")
st.sidebar.write("Week 4 - Dashboard")
st.sidebar.info(
    "Agricultural monitoring based on Django and PostgreSQL."
)


# ============================================================
# 2. DATA LOADING
# ============================================================

EMPTY_COLUMNS = [
    "date",
    "product",
    "governorate",
    "price",
    "quantity",
]


@st.cache_data(ttl=60)
def load_telemetry():
    """
    Load real agricultural telemetry from PostgreSQL
    through Django ORM.
    """
    return generate_telemetry_data()


try:
    data = load_telemetry()

    telemetry_error = None

except Exception as error:
    data = pd.DataFrame(columns=EMPTY_COLUMNS)
    telemetry_error = str(error)


# Dialogue traces are currently demonstration data.
try:
    dialogue_traces = get_dialogue_traces()
    dialogue_error = None

except Exception as error:
    dialogue_traces = []
    dialogue_error = str(error)


# Blockchain receipts are retrieved from PostgreSQL.
try:
    blockchain_data = get_blockchain_dashboard_data()
    blockchain_error = None

except Exception as error:
    blockchain_data = {
        "receipts": [],
        "total_receipts": 0,
        "connection": None,
        "connection_error": str(error),
    }

    blockchain_error = str(error)


# ============================================================
# 3. DATA VALIDATION
# ============================================================

if not isinstance(data, pd.DataFrame):
    data = pd.DataFrame(columns=EMPTY_COLUMNS)

if not all(column in data.columns for column in EMPTY_COLUMNS):
    st.error("Telemetry dataset has an invalid structure.")
    data = pd.DataFrame(columns=EMPTY_COLUMNS)

else:
    data = data.copy()

    if not data.empty:
        data["date"] = pd.to_datetime(
            data["date"],
            errors="coerce"
        )

        data["price"] = pd.to_numeric(
            data["price"],
            errors="coerce"
        )

        data["quantity"] = pd.to_numeric(
            data["quantity"],
            errors="coerce"
        )

        data = data.dropna(
            subset=[
                "date",
                "product",
                "governorate",
                "price",
                "quantity",
            ]
        )


# ============================================================
# 4. PRICE ANOMALY DETECTION
# ============================================================

def calculate_price_anomalies(dataset):
    """
    Detect daily average price increases greater than 25%.

    Prices are compared for the same product
    and governorate.
    """

    if dataset.empty:
        return pd.DataFrame()

    daily_prices = (
        dataset.groupby(
            ["product", "governorate", "date"],
            as_index=False
        )
        .agg(
            price=("price", "mean")
        )
        .sort_values("date")
    )

    daily_prices["previous_price"] = (
        daily_prices
        .groupby(
            ["product", "governorate"]
        )["price"]
        .shift(1)
    )

    valid_previous_prices = (
        daily_prices["previous_price"] > 0
    )

    daily_prices["price_change"] = (
        (
            daily_prices["price"]
            - daily_prices["previous_price"]
        )
        / daily_prices["previous_price"]
        * 100
    )

    anomalies = daily_prices[
        valid_previous_prices
        & (daily_prices["price_change"] > 25)
    ].copy()

    return anomalies


price_anomalies = calculate_price_anomalies(data)


# ============================================================
# 5. GENERAL OVERVIEW
# ============================================================

st.header("General Overview")

total_governorates = (
    data["governorate"].nunique()
    if not data.empty else 0
)

total_products = (
    data["product"].nunique()
    if not data.empty else 0
)

total_alerts = len(price_anomalies)

total_receipts = blockchain_data.get(
    "total_receipts",
    len(blockchain_data.get("receipts", []))
)

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Governorates Monitored",
    total_governorates
)

col2.metric(
    "Products Monitored",
    total_products
)

col3.metric(
    "Price Alerts (>25%)",
    total_alerts
)

col4.metric(
    "Blockchain Receipts",
    total_receipts
)

if telemetry_error:
    st.error(
        "Unable to retrieve telemetry from PostgreSQL."
    )
    st.caption(telemetry_error)

elif data.empty:
    st.warning(
        "No real telemetry measurements are available yet. "
        "The dashboard is displaying empty indicators."
    )

st.divider()


# ============================================================
# 6. DASHBOARD TABS
# ============================================================

tab1, tab2, tab3, tab4 = st.tabs([
    "Governorate Map",
    "Telemetry",
    "Dialogue Trace",
    "Blockchain and ZK"
])


# ============================================================
# TAB 1 - GOVERNORATE MAP
# ============================================================

with tab1:

    st.header("Tunisian Governorates Map")

    geojson_path = (
        Path(__file__).parent
        / "data"
        / "tunisia-governorates.geojson"
    )

    if geojson_path.exists():

        try:
            with open(
                geojson_path,
                "r",
                encoding="utf-8"
            ) as file:

                geojson_data = json.load(file)

            tunisia_map = folium.Map(
                location=[34.0, 9.0],
                zoom_start=6,
                tiles="CartoDB positron"
            )

            folium.GeoJson(
                geojson_data,
                name="Governorates",

                style_function=lambda feature: {
                    "fillColor": "#4A90A4",
                    "color": "#24445C",
                    "weight": 1.5,
                    "fillOpacity": 0.35
                },

                highlight_function=lambda feature: {
                    "weight": 3,
                    "fillOpacity": 0.65
                },

                tooltip=folium.GeoJsonTooltip(
                    fields=["name_fr", "region"],
                    aliases=[
                        "Governorate:",
                        "Region:"
                    ],
                    sticky=True
                )

            ).add_to(tunisia_map)

            folium.LayerControl().add_to(tunisia_map)

            st_folium(
                tunisia_map,
                width=None,
                height=550
            )

            st.caption(
                "Map showing Tunisian governorate boundaries. "
                "Actual monitoring statistics are available "
                "in the dashboard indicators."
            )

        except Exception as error:
            st.error(
                f"Unable to display governorate map: {error}"
            )

    else:
        st.warning("Governorate GeoJSON file not found.")


# ============================================================
# TAB 2 - REAL TELEMETRY
# ============================================================

with tab2:

    st.header("Live Telemetry")

    if data.empty:

        st.warning(
            "No real telemetry data is available. "
            "Please register agricultural measurements "
            "in PostgreSQL."
        )

    else:

        products = sorted(
            data["product"].dropna().unique().tolist()
        )

        if products:

            selected_product = st.selectbox(
                "Select a product",
                products
            )

            product_data = data[
                data["product"] == selected_product
            ].copy()

            # Daily price and registered lot quantity
            daily_data = (
                product_data.groupby(
                    "date",
                    as_index=False
                )
                .agg(
                    price=("price", "mean"),
                    quantity=("quantity", "sum")
                )
                .sort_values("date")
            )

            st.subheader(
                f"Price Evolution - {selected_product}"
            )

            if not daily_data.empty:

                price_chart = px.line(
                    daily_data,
                    x="date",
                    y="price",
                    markers=True,
                    title=(
                        f"Price Evolution - "
                        f"{selected_product}"
                    ),
                    labels={
                        "date": "Date",
                        "price": "Average Price (TND/kg)"
                    }
                )

                price_chart.update_layout(
                    template="plotly_white",
                    hovermode="x unified"
                )

                st.plotly_chart(
                    price_chart,
                    use_container_width=True
                )

            else:
                st.info("No price history available.")

            st.caption(
                "Quantities represent the registered lot quantities "
                "associated with available price measurements. "
                "They are not independent historical stock measurements."
            )

            col1, col2 = st.columns(2)

            # Average price by product
            with col1:

                st.subheader(
                    "Average Price by Product"
                )

                average_prices = (
                    data.groupby(
                        "product",
                        as_index=False
                    )
                    .agg(
                        price=("price", "mean")
                    )
                )

                price_bar = px.bar(
                    average_prices,
                    x="product",
                    y="price",
                    title="Average Price Comparison",
                    labels={
                        "product": "Product",
                        "price": "Average Price (TND/kg)"
                    },
                    color="product"
                )

                price_bar.update_layout(
                    template="plotly_white",
                    showlegend=False
                )

                st.plotly_chart(
                    price_bar,
                    use_container_width=True
                )

            # Registered lot quantities
            with col2:

                st.subheader(
                    "Registered Lot Quantities"
                )

                quantity_chart = px.bar(
                    daily_data,
                    x="date",
                    y="quantity",
                    title="Registered Quantities by Date",
                    labels={
                        "date": "Date",
                        "quantity": "Quantity (kg)"
                    }
                )

                quantity_chart.update_layout(
                    template="plotly_white"
                )

                st.plotly_chart(
                    quantity_chart,
                    use_container_width=True
                )

            # Price anomalies
            st.divider()

            st.subheader(
                "Price Anomaly Detection"
            )

            selected_anomalies = price_anomalies[
                price_anomalies["product"]
                == selected_product
            ].copy()

            if not selected_anomalies.empty:

                st.warning(
                    f"{len(selected_anomalies)} "
                    "price increase(s) above 25% detected."
                )

                st.dataframe(
                    selected_anomalies[
                        [
                            "date",
                            "governorate",
                            "price",
                            "previous_price",
                            "price_change",
                        ]
                    ],
                    use_container_width=True,
                    hide_index=True
                )

            else:

                st.success(
                    "No price increase above 25% detected "
                    "for this product."
                )

        else:

            st.info("No products available.")


# ============================================================
# TAB 3 - DIALOGUE TRACE
# ============================================================

with tab3:

    st.header("Interactive Dialogue Trace Inspector")

    if dialogue_error:

        st.error(
            f"Unable to load dialogue traces: {dialogue_error}"
        )

    elif not dialogue_traces:

        st.info("No dialogue traces available.")

    else:

        st.warning(
            "These conversation traces are currently simulated "
            "demonstration data. Real LangGraph trace integration "
            "is still pending."
        )

        trace_options = {
            trace["trace_id"]: trace
            for trace in dialogue_traces
        }

        selected_trace_id = st.selectbox(
            "Select a conversation",
            list(trace_options.keys())
        )

        selected_trace = trace_options[
            selected_trace_id
        ]

        st.subheader("Conversation Details")

        st.write(
            "Trace ID:",
            selected_trace["trace_id"]
        )

        st.write(
            "Timestamp:",
            selected_trace["timestamp"]
        )

        st.write(
            "Status:",
            selected_trace["status"]
        )

        st.subheader("User Question")

        st.info(
            selected_trace["question"]
        )

        st.subheader("AI Response")

        st.success(
            selected_trace["answer"]
        )

        st.subheader("LangGraph Execution Steps")

        for step in selected_trace["steps"]:

            with st.expander(
                f"Step {step['step']} - {step['name']}"
            ):

                st.write(
                    "Status:",
                    step["status"]
                )

                st.write(
                    "Details:",
                    step["details"]
                )


# ============================================================
# TAB 4 - BLOCKCHAIN AND ZERO-KNOWLEDGE
# ============================================================

with tab4:

    st.header("Blockchain and ZK Verification")

    if blockchain_error:

        st.error(
            f"Unable to load blockchain data: {blockchain_error}"
        )

    else:

        col1, col2, col3 = st.columns(3)

        receipts = blockchain_data.get(
            "receipts",
            []
        )

        connection = blockchain_data.get(
            "connection"
        )

        connection_error = blockchain_data.get(
            "connection_error"
        )

        col1.metric(
            "Stored Receipts",
            blockchain_data.get(
                "total_receipts",
                len(receipts)
            )
        )

        if connection and connection.get("connected"):

            col2.metric(
                "Blockchain Status",
                "Connected"
            )

            col3.metric(
                "Chain ID",
                connection.get("chain_id", "Unavailable")
            )

            st.success(
                "Connection to Anvil established."
            )

            st.write(
                "Contract Address:",
                connection.get(
                    "contract_address",
                    "Unavailable"
                )
            )

            st.write(
                "Owner:",
                connection.get(
                    "owner",
                    "Unavailable"
                )
            )

        else:

            col2.metric(
                "Blockchain Status",
                "Disconnected"
            )

            col3.metric(
                "Chain ID",
                "Unavailable"
            )

            st.error(
                connection_error
                or "Blockchain connection is unavailable."
            )

        st.divider()

        st.subheader(
            "Stored Blockchain Receipts"
        )

        if receipts:

            receipts_df = pd.DataFrame(receipts)

            st.dataframe(
                receipts_df,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info(
                "No blockchain receipts found in PostgreSQL."
            )


# ============================================================
# 7. FOOTER
# ============================================================

st.divider()

st.caption(
    "SoukElFallah-FairTrade | "
    "Agricultural Intelligence and Transparency Platform"
)
