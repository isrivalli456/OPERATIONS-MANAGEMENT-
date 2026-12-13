import math
import pandas as pd


def calculate_queue_metrics(arrival_rate, service_minutes, chargers):
    """
    M/M/c queue metrics using the Erlang C formula.

    arrival_rate: vehicles per hour
    service_minutes: average charging time per vehicle
    chargers: number of charging stations (integer)
    """

    if not isinstance(chargers, int):
        raise ValueError("Number of chargers must be an integer.")

    if not all(math.isfinite(v) for v in (arrival_rate, service_minutes)):
        raise ValueError("Inputs must be finite numbers.")

    if arrival_rate < 0 or service_minutes <= 0 or chargers <= 0:
        raise ValueError(
            "Arrival rate must be non-negative; "
            "service time and chargers must be positive."
        )

    service_rate = 60 / service_minutes          # vehicles/hour/charger
    total_capacity = chargers * service_rate
    utilization = arrival_rate / total_capacity

    if utilization >= 1:
        return {
            "status": "Unstable",
            "utilization": utilization,
            "probability_wait": None,
            "average_wait_minutes": None,
            "average_queue_length": None,
            "average_time_in_system_minutes": None
        }

    if arrival_rate == 0:
        return {
            "status": "Stable",
            "utilization": 0.0,
            "probability_wait": 0.0,
            "average_wait_minutes": 0.0,
            "average_queue_length": 0.0,
            "average_time_in_system_minutes": float(service_minutes)
        }

    offered_load = arrival_rate / service_rate

    summation = sum(
        (offered_load ** n) / math.factorial(n)
        for n in range(chargers)
    )
    last_term = (
        (offered_load ** chargers)
        / (math.factorial(chargers) * (1 - utilization))
    )
    probability_wait = last_term / (summation + last_term)

    average_queue_length = probability_wait * utilization / (1 - utilization)
    average_wait_minutes = (average_queue_length / arrival_rate) * 60

    return {
        "status": "Stable",
        "utilization": utilization,
        "probability_wait": probability_wait,
        "average_wait_minutes": average_wait_minutes,
        "average_queue_length": average_queue_length,
        "average_time_in_system_minutes": average_wait_minutes + service_minutes
    }


def analyze_hourly_queues(forecast, service_minutes=30, chargers=10):
    """Apply M/M/c metrics to every hour of a forecast."""

    rows = []
    for _, row in forecast.iterrows():
        metrics = calculate_queue_metrics(
            float(row["predicted_arrivals"]), service_minutes, chargers
        )
        rows.append({
            "date": row["date"],
            "hour": int(row["hour"]),
            "arrival_rate": float(row["predicted_arrivals"]),
            **metrics
        })
    return pd.DataFrame(rows)


if __name__ == "__main__":

    results = calculate_queue_metrics(
        arrival_rate=15,
        service_minutes=30,
        chargers=10
    )

    print("M/M/c QUEUEING RESULTS")
    for metric, value in results.items():
        print(f"{metric}: {value}")