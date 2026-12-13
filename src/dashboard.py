
import streamlit as st
import pandas as pd
import plotly.express as px
from database import get_connection
from data_quality import calculate_data_quality


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="AtmoSync Dashboard",
    page_icon="🌾",
    layout="wide"
)


# --------------------------------------------------
# DASHBOARD HEADER
# --------------------------------------------------

st.title("🌾 AtmoSync - Smart Cargo Monitoring")
st.markdown("### Environmental Sensor Monitoring & Analytics")


# --------------------------------------------------
# FETCH DATA FROM POSTGRESQL
# --------------------------------------------------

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


# --------------------------------------------------
# SENSOR STATUS CLASSIFICATION
# --------------------------------------------------

def classify_sensor_status(row):

    temperature = row["temperature_c"]
    humidity = row["humidity_pct"]
    vibration = row["vibration_g"]

    if (
        pd.isna(temperature)
        or pd.isna(humidity)
        or pd.isna(vibration)
    ):
        return "UNKNOWN"

    if (
        temperature >= 35
        or humidity >= 80
        or vibration >= 4
    ):
        return "CRITICAL"

    elif (
        temperature >= 30
        or humidity >= 70
        or vibration >= 3
    ):
        return "WARNING"

    return "NORMAL"


# --------------------------------------------------
# SIDEBAR CONTROLS
# --------------------------------------------------

st.sidebar.header("Dashboard Controls")

if st.sidebar.button("🔄 Refresh Data"):
    st.cache_data.clear()
    st.rerun()


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

df = load_data()

if not df.empty:

    # Convert date and time
    df["reading_time"] = pd.to_datetime(
        df["reading_time"],
        errors="coerce"
    )

    # Preserve original database status
    df["database_status"] = (
        df["status"]
        .fillna("UNKNOWN")
        .astype(str)
        .str.upper()
    )

    # Convert sensor columns into numeric values
    sensor_columns = [
        "temperature_c",
        "humidity_pct",
        "vibration_g"
    ]

    for column in sensor_columns:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    # --------------------------------------------------
    # CALCULATE DATA QUALITY BEFORE FILTERING
    # --------------------------------------------------

    quality_report = calculate_data_quality(df)

    # Recalculate dashboard status
    df["status"] = df.apply(
        classify_sensor_status,
        axis=1
    )

    # --------------------------------------------------
    # ANOMALY DETECTION
    # --------------------------------------------------

    df["high_temperature"] = df["temperature_c"] > 35
    df["high_humidity"] = df["humidity_pct"] > 80
    df["high_vibration"] = df["vibration_g"] > 3.5

    df["anomaly"] = (
        df["high_temperature"]
        | df["high_humidity"]
        | df["high_vibration"]
    )

    # --------------------------------------------------
    # DATE RANGE FILTER
    # --------------------------------------------------

    st.sidebar.subheader("📅 Date Range Filter")

    valid_dates = df["reading_time"].dropna()

    if valid_dates.empty:
        st.warning("No valid reading timestamps available.")
        st.stop()

    min_date = valid_dates.min().date()
    max_date = valid_dates.max().date()

    selected_dates = st.sidebar.date_input(
        "Select Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )

    if isinstance(selected_dates, (tuple, list)):

        if len(selected_dates) == 2:

            start_date, end_date = selected_dates

            df = df[
                (df["reading_time"].dt.date >= start_date)
                & (df["reading_time"].dt.date <= end_date)
            ].copy()

    if df.empty:
        st.warning(
            "No sensor readings found for the selected date range."
        )
        st.stop()

    # --------------------------------------------------
    # STATUS FILTER
    # --------------------------------------------------

    st.sidebar.subheader("🚦 Status Filter")

    available_status = sorted(
        df["status"].dropna().unique().tolist()
    )

    selected_status = st.sidebar.multiselect(
        "Filter by Sensor Status",
        options=available_status,
        default=available_status
    )

    filtered_df = df[
        df["status"].isin(selected_status)
    ].copy()

    # --------------------------------------------------
    # COMMODITY FILTER
    # --------------------------------------------------

    st.sidebar.subheader("🌾 Commodity Filter")

    available_commodities = sorted(
        filtered_df["commodity"].dropna().unique().tolist()
    )

    selected_commodities = st.sidebar.multiselect(
        "Select Commodity",
        options=available_commodities,
        default=available_commodities
    )

    filtered_df = filtered_df[
        filtered_df["commodity"].isin(selected_commodities)
    ].copy()

    # --------------------------------------------------
    # TEMPERATURE FILTER
    # --------------------------------------------------

    st.sidebar.subheader("🌡️ Temperature Filter")

    temperature_values = filtered_df[
        "temperature_c"
    ].dropna()

    if not temperature_values.empty:

        temp_min = float(temperature_values.min())
        temp_max = float(temperature_values.max())

        if temp_min < temp_max:

            selected_temperature = st.sidebar.slider(
                "Temperature Range (°C)",
                min_value=temp_min,
                max_value=temp_max,
                value=(temp_min, temp_max)
            )

            filtered_df = filtered_df[
                filtered_df["temperature_c"].between(
                    selected_temperature[0],
                    selected_temperature[1]
                )
            ].copy()

        else:
            st.sidebar.caption(
                f"Temperature: {temp_min:.2f} °C"
            )

    # --------------------------------------------------
    # HUMIDITY FILTER
    # --------------------------------------------------

    st.sidebar.subheader("💧 Humidity Filter")

    humidity_values = filtered_df[
        "humidity_pct"
    ].dropna()

    if not humidity_values.empty:

        humidity_min = float(humidity_values.min())
        humidity_max = float(humidity_values.max())

        if humidity_min < humidity_max:

            selected_humidity = st.sidebar.slider(
                "Humidity Range (%)",
                min_value=humidity_min,
                max_value=humidity_max,
                value=(humidity_min, humidity_max)
            )

            filtered_df = filtered_df[
                filtered_df["humidity_pct"].between(
                    selected_humidity[0],
                    selected_humidity[1]
                )
            ].copy()

        else:
            st.sidebar.caption(
                f"Humidity: {humidity_min:.2f} %"
            )

    # --------------------------------------------------
    # VIBRATION FILTER
    # --------------------------------------------------

    st.sidebar.subheader("📳 Vibration Filter")

    vibration_values = filtered_df[
        "vibration_g"
    ].dropna()

    if not vibration_values.empty:

        vibration_min = float(vibration_values.min())
        vibration_max = float(vibration_values.max())

        if vibration_min < vibration_max:

            selected_vibration = st.sidebar.slider(
                "Vibration Range (g)",
                min_value=vibration_min,
                max_value=vibration_max,
                value=(vibration_min, vibration_max)
            )

            filtered_df = filtered_df[
                filtered_df["vibration_g"].between(
                    selected_vibration[0],
                    selected_vibration[1]
                )
            ].copy()

        else:
            st.sidebar.caption(
                f"Vibration: {vibration_min:.2f} g"
            )

    # --------------------------------------------------
    # CHECK FILTERED DATA
    # --------------------------------------------------

    if filtered_df.empty:
        st.warning(
            "No sensor readings found for the selected filters."
        )
        st.stop()

    # --------------------------------------------------
    # KEY PERFORMANCE INDICATORS
    # --------------------------------------------------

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

    # --------------------------------------------------
    # ANOMALY DETECTION MONITORING
    # --------------------------------------------------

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

    # --------------------------------------------------
    # SENSOR DATA QUALITY MONITORING
    # --------------------------------------------------

    st.subheader("🛡️ Sensor Data Quality Monitoring")

    st.caption(
        "Data quality is calculated from all loaded database records, "
        "before applying dashboard filters."
    )

    quality_col1, quality_col2, quality_col3, quality_col4 = (
        st.columns(4)
    )

    quality_col1.metric(
        "Total Database Records",
        quality_report["total_records"]
    )

    quality_col2.metric(
        "Valid Records",
        quality_report["valid_records"]
    )

    quality_col3.metric(
        "Duplicate Records",
        quality_report["duplicate_count"]
    )

    quality_col4.metric(
        "Invalid Records",
        quality_report["invalid_count"]
    )

    st.markdown("#### Data Quality Score")

    st.progress(
        quality_report["quality_score"] / 100
    )

    st.metric(
        "Overall Data Quality",
        f"{quality_report['quality_score']:.2f}%"
    )

    if quality_report["quality_score"] >= 90:
        st.success("Data quality is good.")

    elif quality_report["quality_score"] >= 70:
        st.warning("Data quality needs improvement.")

    else:
        st.error("Poor data quality detected. Please review the records.")


    # --------------------------------------------------
    # DATA QUALITY DISTRIBUTION CHART
    # --------------------------------------------------

    st.markdown("#### Data Quality Distribution")

    total_records = quality_report["total_records"]
    valid_records = quality_report["valid_records"]
    review_records = total_records - valid_records

    if total_records > 0:

        quality_distribution = pd.DataFrame({
            "Record Type": [
                "Valid Records",
                "Requires Review"
            ],
            "Count": [
                valid_records,
                review_records
            ]
        })

        quality_fig = px.pie(
            quality_distribution,
            names="Record Type",
            values="Count",
            hole=0.55,
            title="Valid vs Records Requiring Review"
        )

        quality_fig.update_traces(
            textinfo="label+percent",
            hovertemplate=(
                "%{label}<br>"
                "Records: %{value}<br>"
                "Percentage: %{percent}"
                "<extra></extra>"
            )
        )

        quality_fig.update_layout(
            height=400,
            legend_title_text="Record Category"
        )

        st.plotly_chart(
            quality_fig,
            use_container_width=True
        )

    else:
        st.info("No records available for quality distribution.")


    # Missing values summary
    st.markdown("#### Missing Values Summary")

    missing_data = (
        quality_report["missing_counts"]
        .reset_index()
    )

    missing_data.columns = [
        "Column",
        "Missing Values"
    ]

    missing_data = missing_data[
        missing_data["Missing Values"] > 0
    ]

    if not missing_data.empty:

        st.dataframe(
            missing_data,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.success("No missing values detected.")

    # Detailed data quality status
    quality_summary = pd.DataFrame({
        "Quality Check": [
            "Missing Values",
            "Duplicate Records",
            "Invalid Records",
            "Valid Records"
        ],
        "Count": [
            quality_report["missing_total"],
            quality_report["duplicate_count"],
            quality_report["invalid_count"],
            quality_report["valid_records"]
        ]
    })

    st.markdown("#### Data Quality Summary")

    st.dataframe(
        quality_summary,
        use_container_width=True,
        hide_index=True
    )
    # --------------------------------------------------
    # DETAILED DATA QUALITY ISSUE REPORT
    # --------------------------------------------------

    st.markdown("#### Detailed Data Quality Issue Report")

    st.caption(
        "Review individual records containing missing values, "
        "duplicate entries, or invalid sensor readings."
    )

    missing_records = df.loc[
        quality_report["missing_record_mask"]
    ].copy()

    duplicate_records = df.loc[
        quality_report["duplicate_mask"]
    ].copy()

    invalid_records = df.loc[
        quality_report["invalid_mask"]
    ].copy()

    missing_tab, duplicate_tab, invalid_tab = st.tabs([
        "Missing Records",
        "Duplicate Records",
        "Invalid Records"
    ])

    with missing_tab:
        st.metric("Records with Missing Data", len(missing_records))

        if not missing_records.empty:
            st.dataframe(
                missing_records,
                use_container_width=True,
                hide_index=True
            )
        else:
            st.success("No records with missing data found.")

    with duplicate_tab:
        st.metric("Duplicate Record Entries", len(duplicate_records))

        if not duplicate_records.empty:
            st.dataframe(
                duplicate_records,
                use_container_width=True,
                hide_index=True
            )
        else:
            st.success("No duplicate records found.")

    with invalid_tab:
        st.metric("Records with Invalid Readings", len(invalid_records))

        if not invalid_records.empty:
            st.dataframe(
                invalid_records,
                use_container_width=True,
                hide_index=True
            )
        else:
            st.success("No invalid sensor readings found.")



    st.divider()

    # --------------------------------------------------
    # SENSOR STATUS MONITORING
    # --------------------------------------------------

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

    # --------------------------------------------------
    # CRITICAL AND WARNING SENSOR ALERTS
    # --------------------------------------------------

    st.markdown("#### Sensor Health Alerts")

    alert_records = filtered_df[
        filtered_df["status"].isin(["WARNING", "CRITICAL"])
    ].copy()

    if not alert_records.empty:

        alert_records = alert_records.sort_values(
            by="reading_time",
            ascending=False
        )

        st.warning(
            f"{len(alert_records)} sensor readings require attention."
        )

        alert_columns = [
            "container_id",
            "reading_time",
            "commodity",
            "temperature_c",
            "humidity_pct",
            "vibration_g",
            "status"
        ]

        st.dataframe(
            alert_records[alert_columns],
            use_container_width=True,
            hide_index=True
        )

    else:
        st.success("No warning or critical sensor alerts detected.")


    st.divider()

    # --------------------------------------------------
    # COMMODITY DISTRIBUTION
    # --------------------------------------------------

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

    # --------------------------------------------------
    # ENVIRONMENTAL SENSOR ANALYSIS
    # --------------------------------------------------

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

    # --------------------------------------------------
    # SENSOR READINGS TABLE
    # --------------------------------------------------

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


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.caption("AtmoSync | Smart Cargo Monitoring System")
