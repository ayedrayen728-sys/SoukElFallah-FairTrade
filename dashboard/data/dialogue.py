
import os
import sys
from pathlib import Path


# Django project configuration
PROJECT_ROOT = Path(__file__).resolve().parents[2]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "config.settings"
)


def setup_django():
    """Initialize Django before accessing its models."""

    import django
    from django.apps import apps

    if not apps.ready:
        django.setup()


def summarize_step(value):
    """Create a short description of real checkpoint data."""

    if isinstance(value, dict):

        if "decision" in value:
            return f"Policy decision: {value['decision']}"

        if "anomalies_detected" in value:
            return (
                "Anomalies detected: "
                f"{value['anomalies_detected']}"
            )

        if "mcp_status" in value:
            return f"MCP status: {value['mcp_status']}"

        if "error" in value:
            return f"Error: {value['error']}"

        return (
            "Recorded fields: "
            + ", ".join(str(key) for key in value.keys())
        )

    if isinstance(value, list):
        return f"{len(value)} items recorded."

    return str(value)[:300]


def build_steps(state):
    """
    Extract available workflow results from the
    actual LangGraph checkpoint state.
    """

    stages = [
        ("user_request", "User Input"),
        ("llm_analysis", "LLM Analysis"),
        ("context", "MCP Context"),
        ("ml_result", "ML Verification"),
        ("policy_result", "Policy Gate"),
        ("human_review", "Human Review"),
        ("zk_result", "ZK Verification"),
        ("blockchain_result", "Blockchain Execution"),
    ]

    steps = []

    for key, name in stages:

        value = state.get(key)

        if value is None or value == {} or value == []:
            continue

        steps.append({
            "step": len(steps) + 1,
            "name": name,
            "status": "Available",
            "details": summarize_step(value),
        })

    return steps


def get_dialogue_traces(limit=30):
    """
    Retrieve real AgentExecution records from PostgreSQL
    and enrich them with LangGraph checkpoint information.
    """

    setup_django()

    from core.models import AgentExecution
    from core.agent.graph import build_agent_graph
    from core.agent.checkpointer import postgres_checkpointer

    executions = list(
        AgentExecution.objects
        .order_by("-created_at")[:limit]
    )

    if not executions:
        return []

    # Initialize checkpoint access once
    graph = None
    checkpoint_error = None

    try:
        with postgres_checkpointer() as checkpointer:

            graph = build_agent_graph(
                checkpointer=checkpointer
            )

            traces = []

            for execution in executions:

                state = {}
                checkpoint_available = False
                execution_error = None

                try:
                    config = {
                        "configurable": {
                            "thread_id": execution.thread_id
                        }
                    }

                    snapshot = graph.get_state(config)

                    if snapshot and snapshot.values:
                        state = snapshot.values
                        checkpoint_available = True

                except Exception as error:
                    execution_error = str(error)

                steps = build_steps(state)

                # Fallback based only on the real database record
                if not steps:
                    steps = [{
                        "step": 1,
                        "name": "AgentExecution",
                        "status": execution.get_status_display(),
                        "details": (
                            "Execution metadata retrieved from PostgreSQL. "
                            "No workflow checkpoint data is available."
                        ),
                    }]

                traces.append({
                    "trace_id": execution.thread_id,
                    "timestamp": execution.created_at,

                    "lot_code": execution.lot_code,
                    "governorate": execution.governorate,

                    "question": state.get(
                        "user_request",
                        "Request not available in checkpoint."
                    ),

                    "answer": (
                        state.get("response")
                        or state.get("error")
                        or "No response available."
                    ),

                    "status": execution.get_status_display(),

                    "review_approved": execution.review_approved,
                    "review_comment": execution.review_comment,

                    "checkpoint_available": checkpoint_available,
                    "checkpoint_error": execution_error,

                    "steps": steps,
                })

            return traces

    except Exception as error:

        # If checkpoint access fails, keep the real
        # AgentExecution information available.
        checkpoint_error = str(error)

        return [
            {
                "trace_id": execution.thread_id,
                "timestamp": execution.created_at,
                "lot_code": execution.lot_code,
                "governorate": execution.governorate,
                "question": "Checkpoint unavailable.",
                "answer": "Execution information is available in PostgreSQL.",
                "status": execution.get_status_display(),
                "review_approved": execution.review_approved,
                "review_comment": execution.review_comment,
                "checkpoint_available": False,
                "checkpoint_error": checkpoint_error,
                "steps": [{
                    "step": 1,
                    "name": "AgentExecution",
                    "status": execution.get_status_display(),
                    "details": "Real execution record retrieved from PostgreSQL.",
                }],
            }
            for execution in executions
        ]
