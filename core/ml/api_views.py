
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions

from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix
)

from .data_generator import generate_agricultural_data
from .isolation_forest import detect_anomalies
from .rolling_zscore import detect_anomalies_zscore
from .forecasting import forecast_prices

from ..permissions import IsStakeholder


def evaluate_predictions(y_true, y_pred):
    """Calculate anomaly detection evaluation metrics."""

    precision = precision_score(
        y_true, y_pred, zero_division=0
    )
    recall = recall_score(
        y_true, y_pred, zero_division=0
    )
    f1 = f1_score(
        y_true, y_pred, zero_division=0
    )

    matrix = confusion_matrix(
        y_true, y_pred, labels=[0, 1]
    )

    return {
        "precision": round(float(precision), 3),
        "recall": round(float(recall), 3),
        "f1_score": round(float(f1), 3),
        "TN": int(matrix[0][0]),
        "FP": int(matrix[0][1]),
        "FN": int(matrix[1][0]),
        "TP": int(matrix[1][1])
    }


class MLReportView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsStakeholder]

    def get(self, request):

        # Generate agricultural synthetic data
        df = generate_agricultural_data()

        # Run Isolation Forest
        isolation_results = detect_anomalies(df)

        # Run Rolling Statistical Z-Score
        zscore_results = detect_anomalies_zscore(df)

        # Evaluate both models
        y_true = df["is_anomaly"]

        isolation_metrics = evaluate_predictions(
            y_true,
            isolation_results["predicted_anomaly"]
        )

        zscore_metrics = evaluate_predictions(
            y_true,
            zscore_results["zscore_anomaly"]
        )

        # Forecast normal wholesale prices
        normal_prices = df.loc[
            df["is_anomaly"] == 0,
            "wholesale_price"
        ]

        predictions = forecast_prices(
            normal_prices,
            window=24,
            horizon=5
        )

        return Response({
            "dataset": {
                "total_observations": len(df),
                "normal_observations": int(
                    (df["is_anomaly"] == 0).sum()
                ),
                "known_anomalies": int(
                    df["is_anomaly"].sum()
                )
            },
            "anomaly_detection": {
                "isolation_forest": isolation_metrics,
                "rolling_zscore": zscore_metrics
            },
            "forecasting": {
                "method": "Moving Average",
                "predicted_prices": [
                    round(float(value), 3)
                    for value in predictions
                ]
            }
        })
