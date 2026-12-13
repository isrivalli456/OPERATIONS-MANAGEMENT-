import pandas as pd


def forecast_demand(data, forecast_days=1):
    """
    Forecast hourly EV arrivals using historical averages.
    Separates weekday and weekend demand patterns and
    supports forecasting several days ahead.
    """

    if not isinstance(forecast_days, int) or forecast_days < 1:
        raise ValueError("forecast_days must be a positive integer.")

    required = {"date", "hour", "arrivals"}
    missing = required - set(data.columns)
    if missing:
        raise ValueError(f"Data is missing columns: {sorted(missing)}")

    data = data.copy()
    data["date"] = pd.to_datetime(data["date"])
    data["is_weekend"] = data["date"].dt.dayofweek >= 5

    # Average arrivals per (day type, hour), plus an overall fallback
    pattern = data.groupby(["is_weekend", "hour"])["arrivals"].mean()
    overall = data.groupby("hour")["arrivals"].mean()

    last_date = data["date"].max()
    rows = []

    for offset in range(1, forecast_days + 1):
        forecast_date = last_date + pd.Timedelta(days=offset)
        is_weekend = forecast_date.dayofweek >= 5

        for hour in range(24):
            key = (is_weekend, hour)
            if key in pattern.index:
                value = pattern.loc[key]
            else:
                value = overall.get(hour, 0.0)

            rows.append({
                "date": forecast_date,
                "hour": hour,
                "predicted_arrivals": float(value)
            })

    return pd.DataFrame(rows)


if __name__ == "__main__":
    from src.data_generator import generate_ev_data

    historical_data = generate_ev_data()
    forecast_data = forecast_demand(historical_data)

    print("EV ARRIVAL FORECAST")
    print(forecast_data.to_string(index=False))

    print(
        "\nExpected total arrivals:",
        round(forecast_data["predicted_arrivals"].sum(), 2)
    )