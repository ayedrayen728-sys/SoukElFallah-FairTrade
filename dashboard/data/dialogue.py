
from datetime import datetime


def get_dialogue_traces():
    return [
        {
            "trace_id": "TRACE-001",
            "timestamp": datetime.now(),
            "question": "What is the current olive oil price in Sfax?",
            "answer": "The average olive oil price is 12.5 TND per liter.",
            "status": "Completed",
            "steps": [
                {
                    "step": 1,
                    "name": "User Input",
                    "status": "Completed",
                    "details": "Question received successfully."
                },
                {
                    "step": 2,
                    "name": "Intent Analysis",
                    "status": "Completed",
                    "details": "The system identified a price inquiry."
                },
                {
                    "step": 3,
                    "name": "Data Retrieval",
                    "status": "Completed",
                    "details": "Price data retrieved for Sfax."
                },
                {
                    "step": 4,
                    "name": "AI Response",
                    "status": "Completed",
                    "details": "Response generated successfully."
                }
            ]
        },
        {
            "trace_id": "TRACE-002",
            "timestamp": datetime.now(),
            "question": "Are there any agricultural price anomalies?",
            "answer": "A price increase above 25% was detected for tomatoes.",
            "status": "Completed",
            "steps": [
                {
                    "step": 1,
                    "name": "User Input",
                    "status": "Completed",
                    "details": "Question received successfully."
                },
                {
                    "step": 2,
                    "name": "Intent Analysis",
                    "status": "Completed",
                    "details": "The system identified an anomaly inquiry."
                },
                {
                    "step": 3,
                    "name": "Anomaly Detection",
                    "status": "Completed",
                    "details": "A price increase above 25% was found."
                },
                {
                    "step": 4,
                    "name": "AI Response",
                    "status": "Completed",
                    "details": "Anomaly information generated."
                }
            ]
        }
    ]
