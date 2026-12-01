
import streamlit as st
import pandas as pd
import plotly.express as px
from database import get_connection

# Page Configuration
st.set_page_config(
    page_title="AtmoSync Dashboard",
    page_icon="🌾",
    layout="wide"
)

# Dashboard Header
st.title("🌾 AtmoSync - Smart Cargo Monitoring")
st.markdown("### Environmental Sensor Monitoring & Analytics")


# Fetch Data
@st.cache_data(ttl=10)
def load_data():
    connection = get_connection()

    if connection is None:
        return pd.DataFrame()

    try:
        query = """
            SELECT id, container_id, reading_time,
                   commodity, temperature_c,
                   humidity_pct, vibration_g, status
            FROM sensor_readings
            ORDER BY reading_time DESC
        """

        return pd.read_sql_query(query, connection)

    except Exception as error:
        st.error(f"Database Error: {error}")
        return pd.DataFrame()

    finally:
        connection.close()


# Sensor Status Classification
def classify_sensor_status(row):

    temperature = row["temperature_c"]
    humidity = row["humidity_pct"]
    vibration = row["vibration_g"]

    if pd.isna(temperature) or pd.isna(humidity) or pd.isna(vibration):
        return "UNKNOWN"

    # CRITICAL Conditions
    if (
        temperature >= 35
        or humidity >= 80
        or vibration >= 4
    ):
        return "CRITICAL"

    # WARNING Conditions
    elif (
        temperature >= 30
        or humidity >= 70
        or vibration >= 3
    ):
        return "WARNING"

    return "NORMAL"


# Sidebar Controls
st.sidebar.header("Dashboard Controls")

if st.sidebar.button("🔄 Refresh Data"):
    st.cache_data.clear()
    st.rerun()


# Load Data
df = load_data()

if not df.empty:

    df["reading_time"] = pd.to_datetime(
        df["reading_time"], errors="coerce"
    )

    # Preserve original database status
    df["database_status"] = df["status"].fillna("UNKNOWN").str.upper()

    # Convert sensor columns to numeric
    sensor_columns = [
        "temperature_c",
        "humidity_pct",
        "vibration_g"
    ]

    for column in sensor_columns:
        df[column] = pd.to_numeric(
            df[column], errors="coerce"
        )

    # Recalculate status using project classification rules
    df["status"] = df.apply(
        classify_sensor_status, axis=1
    )

    # Anomaly Detection
    df["high_temperature"] = df["temperature_c"] > 35
    df["high_humidity"] = df["humidity_pct"] > 80
    df["high_vibration"] = df["vibration_g"] > 3.5

    df["anomaly"] = (
        df["high_temperature"]
        | df["high_humidity"]
        | df["high_vibration"]
    )

    # Date Range Filter
    st.sidebar.subheader("📅 Date Range Filter")

    valid_dates = df["reading_time"].dropna()

    if valid_dates.empty:
        st.warning("No valid reading timestamps available.")

    else:
        min_date = valid_dates.min().date()
        max_date = valid_dates.max().date()

        selected_dates = st.sidebar.date_input(
            "Select Date Range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date
        )

        if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:

            start_date, end_date = selected_dates

            df = df[
                (df["reading_time"].dt.date >= start_date)
                & (df["reading_time"].dt.date <= end_date)
            ]

        if df.empty:
            st.warning(
                "No sensor readings found for the selected date range."
            )

        else:

            # Status Filter
            st.sidebar.subheader("🚦 Status Filter")

            available_status = sorted(
                df["status"].dropna().unique()
            )

            selected_status = st.sidebar.multiselect(
                "Filter by Sensor Status",
                options=available_status,
                default=available_status
            )

            filtered_df = df[
                df["status"].isin(selected_status)
            ]

            if filtered_df.empty:
                st.warning(
                    "No sensor readings found for the selected filters."
                )

            else:

                # Main KPIs
                st.subheader("📊 Key Performance Indicators")

                col1, col2, col3, col4 = st.columns(4)

                col1.metric(
                    "Total Readings",
                    len(filtered_df)
                )

                col2.metric(
                    "Avg Temperature",
                    f"{filtered_df['temperature_c'].mean():.2f} °C"
                )

                col3.metric(
                    "Avg Humidity",
                    f"{filtered_df['humidity_pct'].mean():.2f} %"
                )

                col4.metric(
                    "Avg Vibration",
                    f"{filtered_df['vibration_g'].mean():.2f} g"
                )

                st.divider()

                # Anomaly Detection Monitoring
                st.subheader("🚨 Anomaly Detection Monitoring")

                anomaly_df = filtered_df[
                    filtered_df["anomaly"]
                ].copy()

                col1, col2, col3, col4 = st.columns(4)

                col1.metric(
                    "Total Anomalies",
                    len(anomaly_df)
                )

                col2.metric(
                    "High Temperature",
                    int(filtered_df["high_temperature"].sum())
                )

                col3.metric(
                    "High Humidity",
                    int(filtered_df["high_humidity"].sum())
                )

                col4.metric(
                    "High Vibration",
                    int(filtered_df["high_vibration"].sum())
                )

                if not anomaly_df.empty:

                    st.warning(
                        f"{len(anomaly_df)} unusual sensor readings detected."
                    )

                    st.markdown("#### Detected Anomaly Records")

                    st.dataframe(
                        anomaly_df[
                            [
                                "container_id",
                                "reading_time",
                                "temperature_c",
                                "humidity_pct",
                                "vibration_g",
                                "high_temperature",
                                "high_humidity",
                                "high_vibration",
                                "status"
                            ]
                        ],
                        use_container_width=True,
                        hide_index=True
                    )

                else:
                    st.success(
                        "No anomalies detected in the selected data."
                    )

                st.divider()

                # Sensor Status Monitoring
                st.subheader("🚦 Sensor Status Monitoring")

                status_counts = filtered_df["status"].value_counts()

                normal_count = status_counts.get("NORMAL", 0)
                warning_count = status_counts.get("WARNING", 0)
                critical_count = status_counts.get("CRITICAL", 0)

                col1, col2, col3 = st.columns(3)

                col1.metric("🟢 NORMAL", normal_count)
                col2.metric("🟠 WARNING", warning_count)
                col3.metric("🔴 CRITICAL", critical_count)

                status_data = status_counts.reset_index()
                status_data.columns = ["Status", "Count"]

                col1, col2 = st.columns(2)

                with col1:

                    fig = px.pie(
                        status_data,
                        names="Status",
                        values="Count",
                        title="Sensor Status Distribution",
                        hole=0.4,
                        color="Status",
                        color_discrete_map={
                            "NORMAL": "green",
                            "WARNING": "orange",
                            "CRITICAL": "red",
                            "UNKNOWN": "gray"
                        }
                    )

                    st.plotly_chart(
                        fig,
                        use_container_width=True
                    )

                with col2:

                    st.markdown("#### Status Summary")

                    st.dataframe(
                        status_data,
                        use_container_width=True,
                        hide_index=True
                    )

                st.divider()

                # Commodity Distribution
                st.subheader("🌾 Commodity Distribution")

                commodity_data = (
                    filtered_df["commodity"]
                    .value_counts()
                    .reset_index()
                )

                commodity_data.columns = ["Commodity", "Count"]

                col1, col2 = st.columns(2)

                with col1:

                    fig = px.bar(
                        commodity_data,
                        x="Commodity",
                        y="Count",
                        title="Commodity Readings",
                        text="Count"
                    )

                    st.plotly_chart(
                        fig,
                        use_container_width=True
                    )

                with col2:

                    fig = px.pie(
                        commodity_data,
                        names="Commodity",
                        values="Count",
                        title="Commodity Distribution",
                        hole=0.4
                    )

                    st.plotly_chart(
                        fig,
                        use_container_width=True
                    )

                st.divider()

                # Environmental Sensor Analysis
                st.subheader("📈 Environmental Sensor Analysis")

                sorted_df = filtered_df.sort_values(
                    "reading_time"
                )

                col1, col2 = st.columns(2)

                with col1:

                    fig = px.line(
                        sorted_df,
                        x="reading_time",
                        y="temperature_c",
                        color="container_id",
                        title="Temperature Monitoring",
                        markers=True
                    )

                    st.plotly_chart(
                        fig,
                        use_container_width=True
                    )

                with col2:

                    fig = px.line(
                        sorted_df,
                        x="reading_time",
                        y="humidity_pct",
                        color="container_id",
                        title="Humidity Monitoring",
                        markers=True
                    )

                    st.plotly_chart(
                        fig,
                        use_container_width=True
                    )

                fig = px.line(
                    sorted_df,
                    x="reading_time",
                    y="vibration_g",
                    color="container_id",
                    title="Container Vibration Analysis",
                    markers=True
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

                st.divider()

                # Sensor Readings Table
                st.subheader("📋 Sensor Readings")

                st.write(
                    f"Showing {len(filtered_df)} sensor readings"
                )

                st.dataframe(
                    filtered_df,
                    use_container_width=True,
                    hide_index=True
                )

else:
    st.warning(
        "No sensor data available. "
        "Please insert sensor readings into PostgreSQL."
    )

st.caption("AtmoSync | Smart Cargo Monitoring System")
