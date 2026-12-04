
import numpy as np
import pandas as pd


def generate_agricultural_data(n_samples=1000, random_state=42):
    """
    Generate simulated Tunisian agricultural telemetry.
    Includes daily patterns, seasonal variations and
    reproducible synthetic anomalies.
    """

    rng = np.random.default_rng(random_state)

    # Generate hourly timestamps
    timestamps = pd.date_range(
        start="2026-01-01",
        periods=n_samples,
        freq="h"
    )

    hours = timestamps.hour.to_numpy()
    time_steps = np.arange(n_samples)

    # Daily and monthly seasonal patterns
    daily_cycle = np.sin(2 * np.pi * (hours - 6) / 24)
    seasonal_cycle = np.sin(
        2 * np.pi * time_steps / (24 * 30)
    )

    # Generate agricultural telemetry
    df = pd.DataFrame({
        "weight_kg": (
            500
            - 10 * daily_cycle
            + 20 * seasonal_cycle
            + rng.normal(0, 15, n_samples)
        ),
        "acidity": (
            0.8
            + 0.03 * seasonal_cycle
            + rng.normal(0, 0.04, n_samples)
        ),
        "humidity": (
            12
            + 1.5 * daily_cycle
            + 0.6 * seasonal_cycle
            + rng.normal(0, 0.7, n_samples)
        ),
        "wholesale_price": (
            3.5
            + 0.15 * seasonal_cycle
            + 0.08 * np.sin(
                2 * np.pi * time_steps / (24 * 7)
            )
            + rng.normal(0, 0.12, n_samples)
        )
    })

    # Label normal observations
    df["is_anomaly"] = 0

    # Reproducibly inject 5% anomalies
    n_anomalies = int(n_samples * 0.05)

    anomaly_indices = rng.choice(
        df.index,
        size=n_anomalies,
        replace=False
    )

    # Apply different anomaly types
    for index in anomaly_indices:
        anomaly_type = rng.integers(0, 4)

        if anomaly_type == 0:
            df.loc[index, "weight_kg"] *= 1.8

        elif anomaly_type == 1:
            df.loc[index, "acidity"] += 0.5

        elif anomaly_type == 2:
            df.loc[index, "humidity"] += 7

        else:
            df.loc[index, "wholesale_price"] *= 1.7

    df.loc[anomaly_indices, "is_anomaly"] = 1

    # Add timestamps
    df["timestamp"] = timestamps

    return df


if __name__ == "__main__":
    df = generate_agricultural_data()

    print("Agricultural telemetry preview:")
    print(df.head())

    print("\nDataset shape:", df.shape)

    print("\nAnomaly distribution:")
    print(df["is_anomaly"].value_counts())

    # Verify reproducibility
    df_again = generate_agricultural_data()

    print(
        "\nReproducibility:",
        df.equals(df_again)
    )
