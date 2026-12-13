import numpy as np
import pandas as pd


def generate_ev_data(days=30, seed=42, start_date="2026-01-01"):
    """Generate synthetic hourly EV arrivals (Poisson) with weekend uplift."""

    if not isinstance(days, int) or days <= 0:
        raise ValueError("Days must be a positive integer.")

    rng = np.random.default_rng(seed)
    records = []

    for day in range(days):
        date = pd.Timestamp(start_date) + pd.Timedelta(days=day)
        weekend_factor = 1.15 if date.dayofweek >= 5 else 1.0

        for hour in range(24):
            if 7 <= hour <= 9:
                average_arrivals = 8
            elif 10 <= hour <= 16:
                average_arrivals = 12
            elif 17 <= hour <= 21:
                average_arrivals = 18
            elif hour >= 22 or hour <= 5:
                average_arrivals = 2
            else:  # hour 6
                average_arrivals = 5

            arrivals = rng.poisson(average_arrivals * weekend_factor)

            records.append({
                "date": date.date(),
                "hour": hour,
                "day": date.day_name(),
                "arrivals": int(arrivals)
            })

    return pd.DataFrame(records)


if __name__ == "__main__":
    data = generate_ev_data()
    print(data.head(10))
    print("\nTotal vehicles:", data["arrivals"].sum())
