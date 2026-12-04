
from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix
)

from core.ml.data_generator import generate_agricultural_data
from core.ml.isolation_forest import detect_anomalies
from core.ml.rolling_zscore import detect_anomalies_zscore


def evaluate_model(y_true, y_pred, model_name):
    """
    Evaluate an anomaly detection model using
    Precision, Recall and F1-score.
    """

    precision = precision_score(y_true, y_pred, zero_division=0)
    recall = recall_score(y_true, y_pred, zero_division=0)
    f1 = f1_score(y_true, y_pred, zero_division=0)

    matrix = confusion_matrix(y_true, y_pred, labels=[0, 1])

    print(f"\n===== {model_name} =====")
    print(f"Precision: {precision:.3f}")
    print(f"Recall:    {recall:.3f}")
    print(f"F1-score:  {f1:.3f}")

    print("\nConfusion Matrix:")
    print(matrix)

    print("\nTN:", matrix[0][0])
    print("FP:", matrix[0][1])
    print("FN:", matrix[1][0])
    print("TP:", matrix[1][1])


if __name__ == "__main__":

    # Generate the dataset with known anomaly labels
    df = generate_agricultural_data()

    # Run Isolation Forest
    isolation_results = detect_anomalies(df)

    # Run Rolling Z-Score
    zscore_results = detect_anomalies_zscore(df)

    # Evaluate both models against the true labels
    y_true = df["is_anomaly"]

    evaluate_model(
        y_true,
        isolation_results["predicted_anomaly"],
        "Isolation Forest"
    )

    evaluate_model(
        y_true,
        zscore_results["zscore_anomaly"],
        "Rolling Z-Score"
    )
