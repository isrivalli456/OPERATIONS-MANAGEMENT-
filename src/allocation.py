import math
import pandas as pd


def allocate_chargers(
    forecast,
    chargers=10,
    service_minutes=30,
    booking_share=0.70,
    base_price=20,
    allow_spillover=True
):
    """
    Allocate hourly charging capacity between bookings and walk-ins.

    Demand is split into booking demand and walk-in demand using
    booking_share. Each group is served from its own capacity; if
    allow_spillover is True, unused slots of one group can serve the
    other group's overflow.
    """

    # Validate inputs
    if not isinstance(chargers, int):
        raise ValueError("Number of chargers must be an integer.")

    if chargers <= 0 or service_minutes <= 0:
        raise ValueError("Chargers and service time must be positive.")

    if not 0 <= booking_share <= 1:
        raise ValueError("Booking share must be between 0 and 1.")

    if not math.isfinite(base_price) or base_price <= 0:
        raise ValueError("Base price must be a positive finite number.")

    required_columns = ["date", "hour", "predicted_arrivals"]
    missing_columns = [c for c in required_columns if c not in forecast.columns]
    if missing_columns:
        raise ValueError(f"Forecast is missing columns: {missing_columns}")

    # Capacity per hour, split between bookings and walk-ins
    hourly_capacity = math.floor(chargers * 60 / service_minutes)
    booking_capacity = math.floor(hourly_capacity * booking_share)
    walkin_capacity = hourly_capacity - booking_capacity

    results = []

    for _, row in forecast.iterrows():

        predicted_demand = float(row["predicted_arrivals"])
        if not math.isfinite(predicted_demand):
            raise ValueError("Forecast demand must contain finite numbers.")

        # Round half up to the nearest whole vehicle
        demand = max(0, math.floor(predicted_demand + 0.5))

        # Split demand by booking share
        booking_demand = math.floor(demand * booking_share + 0.5)
        walkin_demand = demand - booking_demand

        # Serve each group from its own capacity
        booking_allocation = min(booking_demand, booking_capacity)
        walkin_allocation = min(walkin_demand, walkin_capacity)

        # Let unused slots serve the other group's overflow
        if allow_spillover:
            spare_booking = booking_capacity - booking_allocation
            spare_walkin = walkin_capacity - walkin_allocation

            walkin_overflow = walkin_demand - walkin_allocation
            booking_overflow = booking_demand - booking_allocation

            walkin_allocation += min(walkin_overflow, spare_booking)
            booking_allocation += min(booking_overflow, spare_walkin)

        unallocated = demand - booking_allocation - walkin_allocation

        # Demand-based pricing
        demand_ratio = demand / hourly_capacity if hourly_capacity > 0 else 0

        if demand_ratio >= 0.85:
            price = base_price * 1.25
        elif demand_ratio <= 0.40:
            price = base_price * 0.90
        else:
            price = base_price

        results.append({
            "date": row["date"],
            "hour": int(row["hour"]),
            "demand": demand,
            "booking_demand": booking_demand,
            "walkin_demand": walkin_demand,
            "capacity": hourly_capacity,
            "booking_allocation": booking_allocation,
            "walkin_allocation": walkin_allocation,
            "unallocated": unallocated,
            "price": round(price, 2)
        })

    return pd.DataFrame(results)


if __name__ == "__main__":

    from src.data_generator import generate_ev_data
    from src.forecasting import forecast_demand

    historical_data = generate_ev_data()
    forecast = forecast_demand(historical_data)

    allocation = allocate_chargers(forecast)

    print("EV CHARGER ALLOCATION")
    print(allocation.to_string(index=False))

    print("\nTotal demand:", allocation["demand"].sum())
    print(
        "Total allocated:",
        allocation["booking_allocation"].sum()
        + allocation["walkin_allocation"].sum()
    )
    print("Total unallocated:", allocation["unallocated"].sum())