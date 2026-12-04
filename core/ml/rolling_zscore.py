
def detect_anomalies_zscore(df, window=24, threshold=3):
    """
    Detect anomalies using a rolling statistical Z-Score.

    window: number of previous observations used for comparison.
    threshold: Z-Score limit for anomaly detection.
    """

    import pandas as pd

    result = df.copy()

    features = [
        "weight_kg",
        "acidity",
        "humidity",
        "wholesale_price"
    ]

    anomaly_flags = []

    for feature in features:
        # Calculate rolling mean and standard deviation
        rolling_mean = result[feature].rolling(
            window=window,
            min_periods=5
        ).mean().shift(1)

        rolling_std = result[feature].rolling(
            window=window,
            min_periods=5
        ).std().shift(1)

        # Calculate Z-Score
        z_score = (
            (result[feature] - rolling_mean)
            / rolling_std.replace(0, 1e-8)
        )

        anomaly_flags.append(z_score.abs() > threshold)

    # An observation is anomalous if at least one feature exceeds the threshold
    result["zscore_anomaly"] = (
        pd.concat(anomaly_flags, axis=1)
        .any(axis=1)
        .astype(int)
    )

    return result


if __name__ == "__main__":
    from core.ml.data_generator import generate_agricultural_data

    df = generate_agricultural_data()

    results = detect_anomalies_zscore(df)

    print("Rolling Z-Score results:")
    print(results[["is_anomaly", "zscore_anomaly"]].head(10))

    print("\nDetected anomaly distribution:")
    print(results["zscore_anomaly"].value_counts())
