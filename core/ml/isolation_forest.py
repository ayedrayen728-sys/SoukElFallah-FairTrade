
import pandas as pd
from sklearn.ensemble import IsolationForest


def detect_anomalies(df, contamination=0.05):
    """
    Detect agricultural anomalies using Isolation Forest.

    contamination: expected proportion of anomalies.
    Returns the dataset with model predictions.
    """

    features = [
        "weight_kg",
        "acidity",
        "humidity",
        "wholesale_price"
    ]

    # Select the input variables
    X = df[features]

    # Create and train the model
    model = IsolationForest(
        contamination=contamination,
        random_state=42
    )

    model.fit(X)

    # Predict anomalies: 1 = normal, -1 = anomaly
    predictions = model.predict(X)

    # Convert predictions to our format: 0 = normal, 1 = anomaly
    result = df.copy()
    result["predicted_anomaly"] = (predictions == -1).astype(int)

    return result


if __name__ == "__main__":
    from core.ml.data_generator import generate_agricultural_data

    # Generate test data
    df = generate_agricultural_data()

    # Detect anomalies
    results = detect_anomalies(df)

    print("Isolation Forest results:")
    print(results[["is_anomaly", "predicted_anomaly"]].head(10))

    print("\nPredicted anomaly distribution:")
    print(results["predicted_anomaly"].value_counts())
