import streamlit as st
import pandas as pd
import plotly.express as px

from src.data_generator import generate_ev_data
from src.forecasting import forecast_demand
from src.queueing import analyze_hourly_queues
from src.allocation import allocate_chargers
from src.simulation import simulate_charging


# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="EV Charging Management System",
    page_icon="⚡",
    layout="wide"
)

st.title("⚡ EV Charging Station Management System")

st.caption(
    "Demand Forecasting | Queue Management | "
    "Charger Allocation | Discrete-Event Simulation"
)

st.divider()


# ==================================================
# 2. SIDEBAR SETTINGS
# ==================================================

st.sidebar.header("Station Configuration")

chargers = st.sidebar.slider(
    "Number of Chargers",
    min_value=2,
    max_value=30,
    value=10
)

service_minutes = st.sidebar.slider(
    "Average Charging Time (minutes)",
    min_value=10,
    max_value=120,
    value=30
)

booking_share = st.sidebar.slider(
    "Booking Capacity Share",
    min_value=0.0,
    max_value=1.0,
    value=0.70,
    step=0.05
)

base_price = st.sidebar.number_input(
    "Base Charging Price (₹)",
    min_value=1,
    max_value=500,
    value=20
)

st.sidebar.divider()

st.sidebar.info(
    "Adjust the station settings to study how "
    "capacity, charging time and booking policies "
    "affect station performance."
)


# ==================================================
# 3. HISTORICAL DATA AND FORECASTING
# ==================================================

@st.cache_data
def load_historical_data():
    return generate_ev_data(days=30)


@st.cache_data
def load_forecast(data):
    return forecast_demand(data)


historical_data = load_historical_data()
forecast = load_forecast(historical_data)

# Day being forecast (used for labelling)
forecast_date = forecast["date"].iloc[0]


# ==================================================
# 4. CHARGER ALLOCATION
# ==================================================

allocation = allocate_chargers(
    forecast,
    chargers=chargers,
    service_minutes=service_minutes,
    booking_share=booking_share,
    base_price=float(base_price)
)

# Same rounded demand values as allocation
total_demand = int(allocation["demand"].sum())

total_allocated = int(
    allocation["booking_allocation"].sum()
    + allocation["walkin_allocation"].sum()
)

total_unallocated = int(allocation["unallocated"].sum())


# ==================================================
# 5. QUEUEING THEORY
# ==================================================

queue_data = analyze_hourly_queues(
    forecast,
    service_minutes=service_minutes,
    chargers=chargers
).rename(columns={"utilization": "load_ratio"})

queue_data = queue_data[
    [
        "hour",
        "arrival_rate",
        "load_ratio",
        "probability_wait",
        "average_wait_minutes",
        "average_queue_length",
        "average_time_in_system_minutes",
        "status"
    ]
]

stable_hours = queue_data[queue_data["status"] == "Stable"]
unstable_hours = queue_data[queue_data["status"] == "Unstable"]

average_wait = (
    stable_hours["average_wait_minutes"].astype(float).mean()
    if not stable_hours.empty
    else None
)

average_load = queue_data["load_ratio"].mean()
peak_load = queue_data["load_ratio"].max()


# ==================================================
# 6. STATION PERFORMANCE OVERVIEW
# ==================================================

st.subheader("Station Performance Overview")

col1, col2, col3, col4 = st.columns(4)

col1.metric("Forecast Demand (1 day)", f"{total_demand} vehicles")

col2.metric("Available Chargers", chargers)

col3.metric(
    "Avg Queue Wait (stable hours)",
    f"{average_wait:.2f} min"
    if average_wait is not None
    else "N/A (all hours unstable)"
)

col4.metric("Peak Charger Load Ratio", f"{peak_load * 100:.1f}%")

st.caption(
    f"Forecast for {forecast_date:%A, %d %b %Y} | "
    f"Average hourly load ratio: {average_load * 100:.1f}%"
)

if not unstable_hours.empty:

    st.warning(
        f"{len(unstable_hours)} forecast hours have demand "
        "equal to or greater than theoretical charging capacity. "
        "Steady-state M/M/c waiting-time estimates are undefined "
        "for these hours."
    )

else:

    st.success("All forecast hours are within the stable M/M/c range.")

st.divider()


# ==================================================
# 7. EV DEMAND FORECAST
# ==================================================

st.subheader("1. EV Demand Forecast")

fig_forecast = px.line(
    forecast,
    x="hour",
    y="predicted_arrivals",
    markers=True,
    title="Predicted Vehicle Arrivals by Hour",
    labels={
        "hour": "Hour of Day",
        "predicted_arrivals": "Predicted Vehicles"
    }
)

fig_forecast.update_layout(
    xaxis=dict(dtick=1, range=[-0.5, 23.5]),
    yaxis_title="Predicted Vehicles",
    hovermode="x unified"
)

st.plotly_chart(fig_forecast, width="stretch")

st.divider()


# ==================================================
# 8. BOOKING AND WALK-IN ALLOCATION
# ==================================================

st.subheader("2. Booking and Walk-in Allocation")

fig_allocation = px.bar(
    allocation,
    x="hour",
    y=["booking_allocation", "walkin_allocation"],
    title="Hourly Charger Allocation",
    labels={
        "hour": "Hour of Day",
        "value": "Vehicles",
        "variable": "Allocation Type"
    },
    barmode="stack"
)

fig_allocation.update_layout(yaxis_title="Vehicles")
fig_allocation.update_xaxes(dtick=1, range=[-0.5, 23.5])

# Friendly legend names
legend_names = {
    "booking_allocation": "Booking",
    "walkin_allocation": "Walk-in"
}
fig_allocation.for_each_trace(
    lambda t: t.update(name=legend_names.get(t.name, t.name))
)

st.plotly_chart(fig_allocation, width="stretch")

st.write("Hourly Allocation Details")

st.dataframe(
    allocation[
        [
            "hour",
            "demand",
            "booking_demand",
            "walkin_demand",
            "capacity",
            "booking_allocation",
            "walkin_allocation",
            "unallocated"
        ]
    ],
    width="stretch",
    hide_index=True
)

a, b, c = st.columns(3)

a.metric("Total Demand", total_demand)
b.metric("Total Allocated", total_allocated)
c.metric("Unallocated Demand", total_unallocated)

st.divider()


# ==================================================
# 9. QUEUEING THEORY ANALYSIS
# ==================================================

st.subheader("3. Queueing Theory Analysis (M/M/c)")

st.caption(
    "Load ratio (ρ) measures incoming demand relative "
    "to theoretical service capacity. Values at or above "
    "100% indicate an unstable system."
)

col1, col2 = st.columns(2)

with col1:

    if stable_hours.empty:
        st.info("No stable hours to chart.")
    else:
        fig_wait = px.bar(
            stable_hours,
            x="hour",
            y="average_wait_minutes",
            title="Expected Average Waiting Time",
            labels={
                "hour": "Hour of Day",
                "average_wait_minutes": "Waiting Time (minutes)"
            }
        )

        fig_wait.update_layout(
            xaxis=dict(dtick=2),
            yaxis_title="Waiting Time (minutes)"
        )

        st.plotly_chart(fig_wait, width="stretch")

with col2:

    fig_load = px.line(
        queue_data,
        x="hour",
        y="load_ratio",
        markers=True,
        title="Hourly Charger Load Ratio (ρ)",
        labels={
            "hour": "Hour of Day",
            "load_ratio": "Load Ratio (ρ)"
        }
    )

    fig_load.add_hline(
        y=1.0,
        line_dash="dash",
        annotation_text="100% Capacity Threshold"
    )

    fig_load.update_layout(
        xaxis=dict(dtick=2, range=[-0.5, 23.5]),
        yaxis=dict(tickformat=".0%"),
        yaxis_title="Load Ratio"
    )

    st.plotly_chart(fig_load, width="stretch")

if not unstable_hours.empty:

    st.warning(
        "Unstable hours are excluded from the waiting-time chart "
        "because steady-state waiting times are undefined "
        "when the load ratio is 100% or higher."
    )

st.write("Detailed Queue Performance")

st.dataframe(queue_data.round(4), width="stretch", hide_index=True)

st.divider()


# ==================================================
# 10. DEMAND-BASED PRICING
# ==================================================

st.subheader("4. Demand-Based Charging Prices")

fig_price = px.bar(
    allocation,
    x="hour",
    y="price",
    title="Suggested Charging Price by Hour",
    labels={
        "hour": "Hour of Day",
        "price": "Charging Price (₹)"
    }
)

fig_price.update_layout(
    xaxis=dict(dtick=1),
    yaxis_title="Price (₹)"
)

st.plotly_chart(fig_price, width="stretch")

st.caption("Prices are generated using a rule-based demand pricing model.")

st.divider()


# ==================================================
# 11. DISCRETE-EVENT SIMULATION
# ==================================================

st.subheader("5. Discrete-Event Simulation (SimPy)")

st.write(
    "Simulate individual vehicle arrivals, charger requests, "
    "waiting times and charging durations."
)

st.caption(
    "The simulation treats all vehicles as one queue; the "
    "booking/walk-in split is not modelled here."
)

random_arrivals = st.checkbox(
    "Random (Poisson) arrivals around the forecast",
    value=False,
    help="Off: exact rounded forecast per hour. "
         "On: hourly arrivals are randomly sampled."
)

if st.button("Run Charging Simulation", type="primary"):

    with st.spinner("Simulating EV charging operations..."):

        simulation_results = simulate_charging(
            forecast,
            chargers=chargers,
            service_minutes=service_minutes,
            random_arrivals=random_arrivals
        )

    if not simulation_results.empty:

        st.success("Simulation completed successfully!")

        sim_col1, sim_col2, sim_col3 = st.columns(3)

        sim_col1.metric("Vehicles Simulated", len(simulation_results))

        sim_col2.metric(
            "Average Waiting Time",
            f"{simulation_results['waiting_time'].mean():.2f} min"
        )

        sim_col3.metric(
            "Maximum Waiting Time",
            f"{simulation_results['waiting_time'].max():.2f} min"
        )

        fig_simulation = px.histogram(
            simulation_results,
            x="waiting_time",
            nbins=20,
            title="Distribution of Vehicle Waiting Times",
            labels={"waiting_time": "Waiting Time (minutes)"}
        )

        st.plotly_chart(fig_simulation, width="stretch")

        st.write("Individual Vehicle Simulation Results")

        st.dataframe(
            simulation_results.sort_values("arrival_time").round(2),
            width="stretch",
            hide_index=True
        )

        simulation_csv = (
            simulation_results.to_csv(index=False).encode("utf-8")
        )

        st.download_button(
            "Download Simulation Results",
            data=simulation_csv,
            file_name="ev_simulation_results.csv",
            mime="text/csv"
        )

    else:

        st.warning("No vehicles were generated for simulation.")

st.divider()


# ==================================================
# 12. HISTORICAL DATA
# ==================================================

with st.expander("View Historical EV Arrival Data"):

    st.dataframe(historical_data, width="stretch", hide_index=True)

    historical_csv = historical_data.to_csv(index=False).encode("utf-8")

    st.download_button(
        "Download Historical Data",
        data=historical_csv,
        file_name="ev_historical_data.csv",
        mime="text/csv"
    )


# ==================================================
# 13. FOOTER
# ==================================================

st.divider()

st.caption(
    "EV Charging Station Queue and Slot Allocation "
    "Management System | Operations Management Project"
)

st.caption(
    "Developed using Python, Streamlit, Pandas, Plotly, "
    "M/M/c Queueing Theory and SimPy."
)