
from typing import Any
from uuid import uuid4

from langgraph.types import Command

from core.agent.graph import build_agent_graph
from core.agent.checkpointer import postgres_checkpointer


def run_agent(
    user_request: str,
    thread_id: str | None = None,
    **inputs: Any,
) -> dict[str, Any]:
    """
    Starts the SoukElFallah LangGraph agent
    with PostgreSQL checkpoint persistence.
    """

    if not user_request or not user_request.strip():
        raise ValueError("User request cannot be empty.")

    # Create a unique execution identifier
    current_thread_id = thread_id or str(uuid4())

    # Prepare initial agent state
    initial_state = {
        **inputs,
        "user_request": user_request.strip(),
    }

    # Configure checkpoint thread
    config = {
        "configurable": {
            "thread_id": current_thread_id,
        }
    }

    # Connect PostgreSQL checkpointing
    with postgres_checkpointer() as checkpointer:

        graph = build_agent_graph(
            checkpointer=checkpointer
        )

        # Start agent execution
        result = graph.invoke(
            initial_state,
            config=config,
        )

    return {
        "thread_id": current_thread_id,
        "final_state": result,
    }


def resume_agent(
    thread_id: str,
    approved: bool,
    reviewer: str = "human_reviewer",
    comment: str = "",
) -> dict[str, Any]:
    """
    Resumes an interrupted workflow after human review.
    """

    if not thread_id:
        raise ValueError("A thread_id is required.")

    if not isinstance(approved, bool):
        raise ValueError("approved must be a boolean.")

    config = {
        "configurable": {
            "thread_id": thread_id,
        }
    }

    decision = {
        "approved": approved,
        "reviewer": reviewer,
        "comment": comment,
    }

    with postgres_checkpointer() as checkpointer:

        graph = build_agent_graph(
            checkpointer=checkpointer
        )

        result = graph.invoke(
            Command(resume=decision),
            config=config,
        )

    return {
        "thread_id": thread_id,
        "final_state": result,
    }
