
import pandas as pd


def forecast_prices(prices, window=24, horizon=5):
    """
    Forecast future agricultural prices using Moving Average.

    window: number of historical observations used.
    horizon: number of future prices to predict.
    """

    prices = pd.Series(prices).dropna()

    if window <= 0 or horizon <= 0:
        raise ValueError("window and horizon must be positive")

    if len(prices) < window:
        raise ValueError("Not enough historical observations")

    # Calculate the average of the last observations
    average_price = prices.tail(window).mean()

    # Use this average to forecast future prices
    forecasts = [average_price] * horizon

    return pd.Series(
        forecasts,
        index=[f"Future_{i + 1}" for i in range(horizon)]
    )


if __name__ == "__main__":
    from core.ml.data_generator import generate_agricultural_data

    # Generate simulated agricultural data
    df = generate_agricultural_data()

    # For this synthetic test, exclude injected anomalies
    normal_prices = df.loc[
        df["is_anomaly"] == 0,
        "wholesale_price"
    ]

    # Forecast the next 5 prices
    predictions = forecast_prices(
        normal_prices,
        window=24,
        horizon=5
    )

    print("Last historical prices:")
    print(normal_prices.tail(5))

    print("\nForecasted prices:")
    print(predictions.round(2))
