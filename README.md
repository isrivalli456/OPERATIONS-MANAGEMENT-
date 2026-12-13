# Operations Management

A group project for our Operations Management course: an **EV Charging Station Queue and Slot Allocation** model with an interactive Streamlit dashboard.

The system forecasts charging demand, analyses waiting times using M/M/c queueing theory, allocates chargers across pre-booked and walk-in users (cars and two-wheelers), and handles charger failures through backup units. A SimPy simulation is used to compare allocation policies and test different scenarios.

## Key Features
- Demand data generation and forecasting
- M/M/c queueing analysis (waiting time, utilisation)
- Slot allocation with a reserved zone for pre-booked users
- Separate chargers for cars and two-wheelers
- Backup charger logic for failures
- SimPy-based simulation and policy comparison
- Streamlit dashboard for visualisation

## Tech Stack
Python, Streamlit, SimPy, NumPy, Pandas

## How to Run
pip install -r requirements.txt
streamlit run app.py

## Team
-Srivalli Inginshetty
-Sanjana S Ingle
-Abhishek Gowda
-Puneeth KC 
