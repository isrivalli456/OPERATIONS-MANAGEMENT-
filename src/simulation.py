import math
import simpy
import numpy as np
import pandas as pd


def simulate_charging(
    forecast,
    chargers=10,
    service_minutes=30,
    seed=42,
    random_arrivals=False
):
    """
    Discrete-event simulation of a charging station.

    random_arrivals=False: hourly arrivals = rounded forecast (same
    rounding as allocation.py).
    random_arrivals=True: hourly arrivals are Poisson-sampled around
    the forecast, which matches the M/M/c assumptions.
    """

    if not isinstance(chargers, int):
        raise ValueError("Number of chargers must be an integer.")

    if chargers <= 0 or service_minutes <= 0:
        raise ValueError("Chargers and service time must be positive.")

    rng = np.random.default_rng(seed)
    env = simpy.Environment()
    charging_station = simpy.Resource(env, capacity=chargers)

    results = []

    def vehicle(vehicle_id, arrival_time):

        yield env.timeout(arrival_time - env.now)
        arrival = env.now

        with charging_station.request() as request:
            yield request

            charging_start = env.now
            waiting_time = charging_start - arrival

            charging_duration = rng.exponential(service_minutes)
            yield env.timeout(charging_duration)

            results.append({
                "vehicle_id": vehicle_id,
                "arrival_time": arrival,
                "charging_start": charging_start,
                "waiting_time": waiting_time,
                "charging_duration": charging_duration,
                "departure_time": env.now
            })

    forecast = forecast.copy()
    forecast["date"] = pd.to_datetime(forecast["date"])
    first_date = forecast["date"].min()

    vehicle_id = 0

    for _, row in forecast.iterrows():

        predicted = float(row["predicted_arrivals"])

        if random_arrivals:
            hourly_demand = int(rng.poisson(max(0.0, predicted)))
        else:
            hourly_demand = max(0, math.floor(predicted + 0.5))

        # Day offset keeps multi-day forecasts from overlapping
        day_offset = (row["date"] - first_date).days
        hour_start = (day_offset * 24 + int(row["hour"])) * 60

        arrival_times = sorted(
            rng.uniform(hour_start, hour_start + 60, hourly_demand)
        )

        for arrival_time in arrival_times:
            env.process(vehicle(vehicle_id, float(arrival_time)))
            vehicle_id += 1

    # Let all arrivals and charging sessions finish
    env.run()

    return pd.DataFrame(results)


if __name__ == "__main__":

    from src.data_generator import generate_ev_data
    from src.forecasting import forecast_demand

    historical_data = generate_ev_data()
    forecast = forecast_demand(historical_data)

    results = simulate_charging(forecast)

    print("EV CHARGING SIMULATION")

    if results.empty:
        print("No vehicles were simulated.")
    else:
        print(
            results.sort_values("arrival_time")
            .head(10)
            .to_string(index=False)
        )

        print("\nTotal vehicles simulated:", len(results))
        print(
            "Average waiting time:",
            round(results["waiting_time"].mean(), 2),
            "minutes"
        )
        print(
            "Maximum waiting time:",
            round(results["waiting_time"].max(), 2),
            "minutes"
        )