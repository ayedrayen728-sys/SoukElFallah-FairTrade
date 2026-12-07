
import json
from pathlib import Path

import folium
import plotly.express as px
import streamlit as st
from streamlit_folium import st_folium

from data.telemetry import generate_telemetry_data
from data.dialogue import get_dialogue_traces
from data.blockchain import get_blockchain_dashboard_data


st.set_page_config(
    page_title="SoukElFallah - FairTrade",
    layout="wide"
)

st.title("SoukElFallah - FairTrade")
st.subheader("Agricultural Monitoring and Transparency Platform")

st.sidebar.title("Navigation")
st.sidebar.write("Week 4 - Dashboard")
st.sidebar.info("Welcome to the monitoring dashboard.")


@st.cache_data
def load_telemetry():
    return generate_telemetry_data()


data = load_telemetry()
dialogue_traces = get_dialogue_traces()

st.header("General Overview")

col1, col2, col3, col4 = st.columns(4)

col1.metric("Governorates", "24")
col2.metric("Products Monitored", str(data["product"].nunique()))
col3.metric("Alerts", "0")
col4.metric("Blockchain Transactions", "5")

st.divider()

tab1, tab2, tab3, tab4 = st.tabs([
    "Governorate Map",
    "Telemetry",
    "Dialogue Trace",
    "Blockchain and ZK"
])

with tab1:
    st.header("Tunisian Governorates Map")

    geojson_path = Path(__file__).parent / "data" / "tunisia-governorates.geojson"

    with open(geojson_path, "r", encoding="utf-8") as file:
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
            aliases=["Governorate:", "Region:"],
            sticky=True
        )
    ).add_to(tunisia_map)

    folium.LayerControl().add_to(tunisia_map)

    st_folium(
        tunisia_map,
        width=None,
        height=550
    )

with tab2:
    st.header("Live Telemetry")

    selected_product = st.selectbox(
        "Select a product",
        data["product"].unique()
    )

    product_data = data[data["product"] == selected_product]

    daily_data = (
        product_data.groupby("date", as_index=False)
        .agg(
            price=("price", "mean"),
            quantity=("quantity", "sum")
        )
        .sort_values("date")
    )

    daily_data["previous_price"] = daily_data["price"].shift(1)
    daily_data["price_change"] = (
        (daily_data["price"] - daily_data["previous_price"])
        / daily_data["previous_price"] * 100
    )

    anomalies = daily_data[daily_data["price_change"] > 25]

    st.subheader("Price Evolution")

    price_chart = px.line(
        daily_data,
        x="date",
        y="price",
        markers=True,
        title=f"Price Evolution - {selected_product}",
        labels={
            "date": "Date",
            "price": "Average Price"
        }
    )

    st.plotly_chart(price_chart, use_container_width=True)

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Average Price by Product")

        average_prices = (
            data.groupby("product", as_index=False)["price"]
            .mean()
        )

        price_bar = px.bar(
            average_prices,
            x="product",
            y="price",
            title="Average Price Comparison",
            labels={
                "product": "Product",
                "price": "Average Price"
            }
        )

        st.plotly_chart(price_bar, use_container_width=True)

    with col2:
        st.subheader("Available Quantities")

        quantity_chart = px.line(
            daily_data,
            x="date",
            y="quantity",
            markers=True,
            title="Available Quantity",
            labels={
                "date": "Date",
                "quantity": "Quantity"
            }
        )

        st.plotly_chart(quantity_chart, use_container_width=True)

    st.subheader("Price Anomaly Detection")

    if not anomalies.empty:
        st.warning(f"{len(anomalies)} price increase(s) above 25% detected.")

        st.dataframe(
            anomalies[["date", "price", "previous_price", "price_change"]],
            use_container_width=True
        )
    else:
        st.success("No price increase above 25% detected.")

with tab3:
    st.header("Interactive Dialogue Trace Inspector")

    trace_options = {
        trace["trace_id"]: trace
        for trace in dialogue_traces
    }

    selected_trace_id = st.selectbox(
        "Select a conversation",
        list(trace_options.keys())
    )

    selected_trace = trace_options[selected_trace_id]

    st.subheader("Conversation Details")

    st.write("Trace ID:", selected_trace["trace_id"])
    st.write("Timestamp:", selected_trace["timestamp"])
    st.write("Status:", selected_trace["status"])

    st.subheader("User Question")
    st.info(selected_trace["question"])

    st.subheader("AI Response")
    st.success(selected_trace["answer"])

    st.subheader("LangGraph Execution Steps")

    for step in selected_trace["steps"]:
        with st.expander(
            f"Step {step['step']} - {step['name']}"
        ):
            st.write("Status:", step["status"])
            st.write("Details:", step["details"])

with tab4:
    st.header("Blockchain and ZK Verification")

    blockchain_data = get_blockchain_dashboard_data()

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Stored Receipts",
        blockchain_data["total_receipts"]
    )

    connection = blockchain_data["connection"]

    if connection and connection["connected"]:
        col2.metric("Blockchain Status", "Connected")
        col3.metric("Chain ID", connection["chain_id"])

        st.success("Connection to Anvil established.")

        st.write("Contract Address:", connection["contract_address"])
        st.write("Owner:", connection["owner"])

    else:
        col2.metric("Blockchain Status", "Disconnected")
        col3.metric("Chain ID", "Unavailable")

        st.error(blockchain_data["connection_error"])

    st.divider()

    st.subheader("Stored Blockchain Receipts")

    receipts = blockchain_data["receipts"]

    if receipts:
        st.dataframe(
            receipts,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No blockchain receipts found.")
