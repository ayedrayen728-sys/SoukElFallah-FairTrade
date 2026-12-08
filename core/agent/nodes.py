
import pandas as pd

from core.agent.state import AgentState
from core.ml.data_generator import generate_agricultural_data
from core.ml.isolation_forest import detect_anomalies
from core.ml.rolling_zscore import detect_anomalies_zscore


def intake_node(state: AgentState) -> dict:
    """
    Receives and validates the user's initial request.
    """

    user_request = (state.get("user_request") or "").strip()

    if not user_request:
        return {
            "status": "rejected",
            "error": "The user request is empty.",
            "response": "Please provide an agricultural request.",
        }

    return {
        "status": "intake_completed",
        "error": "",
        "response": "Request received successfully.",
    }




def ml_verification_node(state: AgentState) -> dict:
    """
    Runs Isolation Forest and Rolling Z-Score
    using provided or database agricultural telemetry.
    """

    import pandas as pd

    from core.ml.data_generator import generate_agricultural_data
    from core.ml.isolation_forest import detect_anomalies
    from core.ml.rolling_zscore import detect_anomalies_zscore

    try:
        features = [
            "weight_kg",
            "acidity",
            "humidity",
            "wholesale_price",
        ]

        telemetry_data = state.get("telemetry_data")
        lot_code = state.get("lot_code")

        # SOURCE 1: Data provided by the API
        if telemetry_data:
            df = pd.DataFrame(telemetry_data)
            data_source = state.get(
                "telemetry_source",
                "provided_data",
            )

        # SOURCE 2: Real telemetry from PostgreSQL
        elif lot_code:
            from core.models import TelemetryReading

            readings = list(
                TelemetryReading.objects
                .filter(
                    lot__lot_code=lot_code,
                    metric_type__in=[
                        "WEIGHT",
                        "ACIDITY",
                        "HUMIDITY",
                        "PRICE",
                    ],
                )
                .order_by("timestamp", "id")
                .values(
                    "timestamp",
                    "metric_type",
                    "value",
                )
            )

            if readings:
                raw_df = pd.DataFrame(readings)

                raw_df["timestamp"] = pd.to_datetime(
                    raw_df["timestamp"],
                    utc=True,
                )

                # IMPORTANT:
                # Keep individual timestamps.
                # Do not group all readings by hour.
                df = raw_df.pivot_table(
                    index="timestamp",
                    columns="metric_type",
                    values="value",
                    aggfunc="mean",
                ).rename(
                    columns={
                        "WEIGHT": "weight_kg",
                        "ACIDITY": "acidity",
                        "HUMIDITY": "humidity",
                        "PRICE": "wholesale_price",
                    }
                ).reset_index()

                df = df.sort_values("timestamp")

                data_source = f"database_telemetry:{lot_code}"

            else:
                df = generate_agricultural_data()
                data_source = "synthetic_demo_no_database_readings"

        # SOURCE 3: Synthetic demonstration data
        else:
            df = generate_agricultural_data()
            data_source = "synthetic_demo"

        # Validate dataset
        if df.empty:
            raise ValueError(
                "The telemetry dataset is empty."
            )

        missing_features = [
            feature
            for feature in features
            if feature not in df.columns
        ]

        if missing_features:
            raise ValueError(
                f"Missing telemetry features: {missing_features}"
            )

        # Convert features to numeric values
        for feature in features:
            df[feature] = pd.to_numeric(
                df[feature],
                errors="coerce",
            )

        # Keep only complete observations
        df = df.dropna(
            subset=features
        ).copy()

        if len(df) < 2:
            raise ValueError(
                "At least two complete telemetry observations "
                "are required for Isolation Forest."
            )

        # Run Isolation Forest
        isolation_results = detect_anomalies(df)

        # Run Rolling Z-Score
        # A minimum of six ordered observations is needed
        # for the first score with window=24 and min_periods=5.
        zscore_results = detect_anomalies_zscore(df)

        isolation_count = int(
            isolation_results[
                "predicted_anomaly"
            ].sum()
        )

        zscore_count = int(
            zscore_results[
                "zscore_anomaly"
            ].sum()
        )

        # Combine anomaly predictions
        combined_mask = (
            (isolation_results["predicted_anomaly"] == 1)
            | (zscore_results["zscore_anomaly"] == 1)
        )

        anomaly_samples = df.loc[
            combined_mask,
            features,
        ].copy()

        anomaly_samples["isolation_forest"] = (
            isolation_results.loc[
                combined_mask,
                "predicted_anomaly",
            ].astype(int)
        )

        anomaly_samples["rolling_zscore"] = (
            zscore_results.loc[
                combined_mask,
                "zscore_anomaly",
            ].astype(int)
        )

        anomaly_records = (
            anomaly_samples.head(20)
            .to_dict(orient="records")
        )

        any_anomaly = bool(combined_mask.any())

        # Save ML results in AgentState
        ml_result = {
            "data_source": data_source,
            "total_observations": int(len(df)),

            "isolation_forest": {
                "anomaly_count": isolation_count,
            },

            "rolling_zscore": {
                "anomaly_count": zscore_count,
                "ready": len(df) >= 6,
            },

            "anomalies_detected": any_anomaly,
            "anomaly_samples": anomaly_records,
        }

        return {
            "ml_result": ml_result,
            "telemetry_source": data_source,

            "status": (
                "ml_anomaly_detected"
                if any_anomaly
                else "ml_completed"
            ),

            "error": "",

            "response": (
                "Machine Learning verification completed."
            ),
        }

    except Exception as exc:

        return {
            "ml_result": {
                "anomalies_detected": False,
                "error": str(exc),
            },

            "status": "ml_failed",
            "error": str(exc),

            "response": (
                "Machine Learning verification failed."
            ),
        }


def zk_prover_node(state: AgentState) -> dict:
    """
    Checks authorization and verifies an existing Groth16 proof.
    """

    import hashlib

    from core.services.zk_service import verify_zk_proof
    from core.services.web3_service import report_id_to_field

    # 1. Check Policy Gate authorization
    policy_result = state.get("policy_result") or {}
    decision = policy_result.get("decision")

    # 2. Check Human Review decision
    human_review = state.get("human_review") or {}

    authorized = (
        decision == "APPROVED"
        or (
            decision == "REVIEW"
            and human_review.get("approved") is True
        )
    )

    if not authorized:
        return {
            "zk_result": {
                "status": "SKIPPED_POLICY",
                "proof_verified": False,
            },
            "status": "zk_skipped",
            "response": "ZK verification not authorized.",
        }

    # 3. Retrieve lot identifier
    lot_code = state.get("lot_code")

    if not lot_code:
        return {
            "zk_result": {
                "status": "INVALID_DATA",
                "proof_verified": False,
                "error": "Lot code is missing.",
            },
            "status": "zk_invalid",
            "response": "Lot code is required.",
        }

    # 4. Generate a deterministic report ID
    report_id = "0x" + hashlib.sha256(
        lot_code.encode("utf-8")
    ).hexdigest()

    try:
        # Convert report ID to the circuit field representation
        expected_report_id = report_id_to_field(report_id)

        # 5. Verify the existing Groth16 proof
        result = verify_zk_proof(
            expected_report_id=expected_report_id
        )

        if not result.get("verified"):
            raise ValueError("Groth16 proof verification failed.")

        # 6. Store verification result
        return {
            "zk_result": {
                "status": "VERIFIED",
                "proof_verified": True,
                "report_id": report_id,
                "commitment": result["commitment"],
                "proof_digest": result["proof_digest"],
                "message": "Groth16 proof verified successfully.",
            },
            "status": "zk_verified",
            "error": "",
            "response": "ZK proof verified successfully.",
        }

    except Exception as exc:
        return {
            "zk_result": {
                "status": "FAILED",
                "proof_verified": False,
                "error": str(exc),
            },
            "status": "zk_failed",
            "error": str(exc),
            "response": "ZK proof verification failed.",
        }




def blockchain_execution_node(state: AgentState) -> dict:
    """
    Anchors a verified ZK receipt on the blockchain
    and stores its transaction information.
    """

    from core.services.web3_service import anchor_receipt

    # 1. Retrieve ZK verification result
    zk_result = state.get("zk_result") or {}

    if (
        zk_result.get("status") != "VERIFIED"
        or zk_result.get("proof_verified") is not True
    ):
        return {
            "blockchain_result": {
                "success": False,
                "message": "A verified ZK proof is required.",
            },
            "status": "blockchain_skipped",
            "response": "Blockchain execution skipped.",
        }

    # 2. Retrieve cryptographic information
    report_id = zk_result.get("report_id")
    commitment = zk_result.get("commitment")
    proof_digest = zk_result.get("proof_digest")

    if not all([report_id, commitment, proof_digest]):
        return {
            "blockchain_result": {
                "success": False,
                "message": "Missing ZK verification information.",
            },
            "status": "blockchain_failed",
            "response": "Blockchain information is incomplete.",
        }

    try:
        # 3. Anchor the verified receipt using the existing Web3 service
        result = anchor_receipt(
            report_id=report_id,
            commitment=commitment,
            salt="",
            proof_digest=proof_digest,
        )

        # 4. Store blockchain transaction information
        blockchain_result = {
            "success": result["success"],
            "transaction_hash": result["tx_hash"],
            "block_number": result["block_number"],
            "contract_address": result["contract_address"],
            "database_id": result["database_id"],
            "report_id": report_id,
        }

        return {
            "blockchain_result": blockchain_result,
            "status": "blockchain_completed",
            "error": "",
            "response": "ZK receipt successfully anchored on blockchain.",
        }

    except Exception as exc:
        return {
            "blockchain_result": {
                "success": False,
                "report_id": report_id,
                "error": str(exc),
            },
            "status": "blockchain_failed",
            "error": str(exc),
            "response": "Blockchain execution failed.",
        }




def mcp_context_node(state: AgentState) -> dict:
    """
    Retrieves MCP tools and resources and enriches
    the shared AgentState with warehouse lot information.
    """

    import asyncio
    import json
    from datetime import date

    from core.agent.mcp_client import (
        get_souk_trace_tools,
        get_souk_trace_resources,
    )

    product = state.get("product")
    lot_code = state.get("lot_code")
    margin_percent = state.get("margin_percent", 5.0)

    if not product:
        return {
            "context": {
                "mcp_status": "NEEDS_DATA",
                "message": "Product information is required.",
            },
            "status": "mcp_needs_data",
        }

    def parse_result(result):
        """Convert MCP responses into Python objects."""

        if isinstance(result, list):
            texts = []

            for item in result:
                if isinstance(item, dict):
                    texts.append(item.get("text", ""))
                elif hasattr(item, "text"):
                    texts.append(item.text)

            result = "\n".join(texts)

        if isinstance(result, str):
            try:
                return json.loads(result)
            except (ValueError, TypeError):
                return {"raw_result": result}

        return result

    async def collect_data():

        tools = await get_souk_trace_tools()

        available_tools = {
            tool.name: tool for tool in tools
        }

        required_tools = [
            "detect_hoarding",
            "calculate_fair_price",
        ]

        missing = [
            name for name in required_tools
            if name not in available_tools
        ]

        if missing:
            raise RuntimeError(
                f"Missing MCP tools: {missing}"
            )

        anomalies = await available_tools[
            "detect_hoarding"
        ].ainvoke({
            "product": product,
        })

        fair_price = await available_tools[
            "calculate_fair_price"
        ].ainvoke({
            "product": product,
            "margin_percent": margin_percent,
        })

        resources = await get_souk_trace_resources()

        return {
            "anomalies": parse_result(anomalies),
            "fair_price": parse_result(fair_price),
            "market_prices": parse_result(
                resources.get("market://prices", "[]")
            ),
            "warehouse_lots": parse_result(
                resources.get("warehouse://lots", "[]")
            ),
        }

    try:
        mcp_data = asyncio.run(collect_data())

        # Detect errors returned by MCP
        errors = [
            value
            for value in mcp_data.values()
            if isinstance(value, dict) and "error" in value
        ]

        mcp_data["mcp_status"] = (
            "PARTIAL_ERROR" if errors else "COMPLETED"
        )

        # Retrieve the exact requested warehouse lot
        warehouse_lots = mcp_data["warehouse_lots"]

        if not isinstance(warehouse_lots, list):
            warehouse_lots = []

        selected_lot = next(
            (
                lot for lot in warehouse_lots
                if isinstance(lot, dict)
                and lot.get("lot_code") == lot_code
            ),
            None,
        )

        # Prepare updates without overwriting user-provided values
        updates = {}

        if selected_lot:

            mcp_data["selected_lot"] = selected_lot

            # Producer price
            if state.get("producer_price") is None:
                updates["producer_price"] = float(
                    selected_lot["farm_gate_price"]
                )

            # Cooperative
            if state.get("cooperative") is None:
                updates["cooperative"] = selected_lot.get(
                    "cooperative"
                )

            # Governorate as available origin information
            if state.get("origin") is None:
                updates["origin"] = selected_lot.get(
                    "governorate"
                )

            # Calculate retention duration from harvest date
            if (
                state.get("retention_days") is None
                and selected_lot.get("harvest_date")
            ):
                harvest_date = date.fromisoformat(
                    str(selected_lot["harvest_date"])
                )

                updates["retention_days"] = (
                    date.today() - harvest_date
                ).days

            mcp_data["lot_found"] = True

        else:
            mcp_data["lot_found"] = False
            mcp_data["lot_message"] = (
                "The requested lot was not found in MCP resources."
            )

        # Save MCP results in shared context
        previous_context = state.get("context") or {}

        updates["context"] = {
            **previous_context,
            "mcp": mcp_data,
        }

        updates["status"] = (
            "mcp_partial_error"
            if errors
            else "mcp_completed"
        )

        updates["error"] = ""

        updates["response"] = (
            "MCP agricultural context retrieved successfully."
        )

        return updates

    except Exception as exc:

        return {
            "context": {
                **(state.get("context") or {}),
                "mcp": {
                    "mcp_status": "ERROR",
                    "error": str(exc),
                },
            },
            "status": "mcp_failed",
            "error": str(exc),
            "response": "MCP context retrieval failed.",
        }


    def parse_result(result):
        """Convert MCP text responses into Python data."""

        if isinstance(result, list):
            text = "\n".join(
                item.get("text", "")
                for item in result
                if isinstance(item, dict)
            )
        elif isinstance(result, str):
            text = result
        else:
            return result

        if text.startswith("Error executing tool"):
            return {"error": text}

        try:
            return json.loads(text)
        except (ValueError, TypeError):
            return {"raw_result": text}

    async def collect_mcp_data():

        # Retrieve available MCP tools
        tools = await get_souk_trace_tools()

        tools_by_name = {
            tool.name: tool for tool in tools
        }

        # Call anomaly detection
        anomalies = await tools_by_name[
            "detect_hoarding"
        ].ainvoke({
            "product": product
        })

        # Calculate fair price
        fair_price = await tools_by_name[
            "calculate_fair_price"
        ].ainvoke({
            "product": product,
            "margin_percent": margin_percent
        })

        # Retrieve MCP resources
        resources = await get_souk_trace_resources()

        market_prices = resources.get(
            "market://prices", "[]"
        )

        warehouse_lots = resources.get(
            "warehouse://lots", "[]"
        )

        return {
            "anomalies": parse_result(anomalies),
            "fair_price": parse_result(fair_price),
            "market_prices": parse_result(market_prices),
            "warehouse_lots": parse_result(warehouse_lots),
        }

    try:
        mcp_data = asyncio.run(collect_mcp_data())

        previous_context = state.get("context") or {}

        return {
            "context": {
                **previous_context,
                "mcp": mcp_data,
            },
            "status": "mcp_completed",
            "error": "",
            "response": "Agricultural MCP context retrieved.",
        }

    except Exception as exc:
        return {
            "context": {
                **(state.get("context") or {}),
                "mcp": {
                    "mcp_status": "ERROR",
                    "error": str(exc),
                },
            },
            "status": "mcp_failed",
            "error": str(exc),
            "response": "MCP context retrieval failed.",
        }

    def parse_tool_result(result):
        """Converts MCP text results into Python data."""
        if isinstance(result, list):
            text = "\n".join(
                item.get("text", "")
                for item in result
                if isinstance(item, dict)
            )
        elif isinstance(result, str):
            text = result
        else:
            return result

        if text.startswith("Error executing tool"):
            return {"error": text}

        try:
            return json.loads(text)
        except (ValueError, TypeError):
            return {"raw_result": text}

    async def retrieve_context():
        tools = await get_souk_trace_tools()

        available_tools = {
            tool.name: tool for tool in tools
        }

        required_tools = [
            "detect_hoarding",
            "calculate_fair_price",
        ]

        missing_tools = [
            name for name in required_tools
            if name not in available_tools
        ]

        if missing_tools:
            raise RuntimeError(
                f"MCP tools unavailable: {missing_tools}"
            )

        # Retrieve agricultural anomalies
        anomaly_result = await available_tools[
            "detect_hoarding"
        ].ainvoke({
            "product": product,
        })

        # Calculate the indicative fair price
        fair_price_result = await available_tools[
            "calculate_fair_price"
        ].ainvoke({
            "product": product,
            "margin_percent": margin_percent,
        })

        return {
            "anomalies": parse_tool_result(anomaly_result),
            "fair_price": parse_tool_result(fair_price_result),
        }

    try:
        mcp_data = asyncio.run(retrieve_context())

        tool_errors = [
            value
            for value in mcp_data.values()
            if isinstance(value, dict) and "error" in value
        ]

        mcp_data["mcp_status"] = (
            "PARTIAL_ERROR" if tool_errors else "COMPLETED"
        )

        previous_context = state.get("context") or {}

        return {
            "context": {
                **previous_context,
                "mcp": mcp_data,
            },
            "status": (
                "mcp_partial_error"
                if tool_errors
                else "mcp_completed"
            ),
            "response": "MCP context retrieved.",
        }

    except Exception as exc:
        return {
            "context": {
                "mcp_status": "ERROR",
                "error": str(exc),
            },
            "status": "mcp_failed",
            "error": str(exc),
            "response": "MCP context retrieval failed.",
        }

def llm_analysis_node(state: AgentState) -> dict:
    """
    Uses Qwen2.5 to understand the agricultural request
    and extract the product and lot code.
    """

    import json

    from core.agent.llm import get_llm

    user_request = state.get("user_request", "")

    prompt = f"""
You are an agricultural assistant for SoukElFallah.

Analyze the following user request.

Extract:
1. product: one of OLIVE_OIL, DATES, CEREALS, or null.
2. lot_code: the exact lot code if explicitly mentioned, otherwise null.
3. intent: a short description of the user's request.

Rules:
- Never invent missing information.
- Do not invent prices, measurements or stock information.
- Return only a valid JSON object.
- Use exactly the supported product codes.

Example:
{{"product": "OLIVE_OIL", "lot_code": "OLIVE-2026-001", "intent": "Analyze an olive oil lot"}}

User request:
{user_request}
"""

    try:
        llm = get_llm()
        result = llm.invoke(prompt)

        content = result.content

        if not isinstance(content, str):
            raise ValueError("Invalid LLM response format.")

        # Extract JSON from the response
        start = content.find("{")
        end = content.rfind("}") + 1

        if start == -1 or end <= start:
            raise ValueError("Qwen did not return a valid JSON object.")

        extracted = json.loads(content[start:end])

        # Normalize the product
        product_aliases = {
            "OLIVE_OIL": "OLIVE_OIL",
            "OLIVE OIL": "OLIVE_OIL",
            "HUILE D'OLIVE": "OLIVE_OIL",
            "DATES": "DATES",
            "DATE": "DATES",
            "DATTES": "DATES",
            "CEREALS": "CEREALS",
            "CEREAL": "CEREALS",
            "CEREALES": "CEREALS",
            "CÉRÉALES": "CEREALS",
        }

        extracted_product = extracted.get("product")

        if extracted_product is not None:
            normalized = str(extracted_product).strip().upper()
            extracted_product = product_aliases.get(normalized)

        # Preserve values already supplied by the user
        final_product = state.get("product") or extracted_product

        final_lot_code = (
            state.get("lot_code")
            or extracted.get("lot_code")
        )

        llm_analysis = {
            "intent": extracted.get("intent", ""),
            "extracted_product": final_product,
            "extracted_lot_code": final_lot_code,
        }

        if not final_product:
            return {
                "llm_analysis": llm_analysis,
                "status": "llm_needs_clarification",
                "response": "Please specify OLIVE_OIL, DATES or CEREALS.",
            }

        return {
            "product": final_product,
            "lot_code": final_lot_code,
            "llm_analysis": llm_analysis,
            "status": "llm_completed",
            "error": "",
            "response": "Agricultural request understood successfully.",
        }

    except Exception as exc:
        return {
            "llm_analysis": {"error": str(exc)},
            "status": "llm_failed",
            "error": str(exc),
            "response": "Unable to analyze the agricultural request.",
        }


def human_review_node(state: AgentState) -> dict:
    """
    Pauses the workflow and requests human approval
    when the Policy Gate returns REVIEW.
    """

    from langgraph.types import interrupt

    policy_result = state.get("policy_result") or {}

    # Prepare the information for the reviewer
    review_request = {
        "type": "agricultural_policy_review",
        "message": "Human approval is required.",
        "policy_result": policy_result,
        "choices": ["approve", "reject"],
    }

    # Pause execution and wait for a human decision
    decision = interrupt(review_request)

    # Interpret the reviewer's response
    if isinstance(decision, dict):
        approved = decision.get("approved") is True
        reviewer = decision.get("reviewer", "human_reviewer")
        comment = decision.get("comment", "")
    else:
        approved = (
            decision is True
            or str(decision).strip().lower()
            in ("approve", "approved", "yes")
        )
        reviewer = "human_reviewer"
        comment = ""

    # Save the human decision
    human_review = {
        "approved": approved,
        "reviewer": reviewer,
        "comment": comment,
        "policy_decision": policy_result.get("decision"),
    }

    if approved:
        return {
            "human_review": human_review,
            "status": "human_approved",
            "response": "Agricultural operation approved by human reviewer.",
        }

    return {
        "human_review": human_review,
        "status": "human_rejected",
        "response": "Agricultural operation rejected by human reviewer.",
    }


def policy_gate_node(state: AgentState) -> dict:
    """
    Combines real Django agricultural data,
    MCP anomalies, ML results and business rules.
    """

    from django.utils import timezone
    from core.models import WarehouseLot, TelemetryReading

    MAX_NORMAL_MARGIN = 35.0
    PRICE_SPIKE_THRESHOLD = 25.0
    MAX_RETENTION_DAYS = 45

    reasons = []
    missing_data = []

    # 1. Retrieve MCP context
    context = state.get("context") or {}
    mcp = context.get("mcp") or {}

    mcp_status = mcp.get("mcp_status", "NOT_AVAILABLE")

    raw_anomalies = mcp.get("anomalies", [])

    if isinstance(raw_anomalies, dict):
        raw_anomalies = raw_anomalies.get("anomalies", [])

    if not isinstance(raw_anomalies, list):
        raw_anomalies = []

    mcp_anomalies = [
        item for item in raw_anomalies
        if isinstance(item, dict)
    ]

    mcp_anomalies_detected = bool(mcp_anomalies)

    # 2. Retrieve ML results
    ml_result = state.get("ml_result") or {}

    ml_anomalies_detected = bool(
        ml_result.get("anomalies_detected", False)
    )

    ml_data_source = ml_result.get("data_source", "")

    if not ml_result or ml_result.get("error"):
        missing_data.append("valid_ml_result")

    if str(ml_data_source).startswith("synthetic_demo"):
        missing_data.append("real_telemetry")

    # 3. Retrieve provided business information
    lot_code = state.get("lot_code")

    producer_price = state.get("producer_price")
    wholesale_price = state.get("wholesale_price")

    current_price = state.get("current_price")
    previous_price = state.get("previous_price")

    retention_days = state.get("retention_days")
    shortage_detected = state.get("shortage_detected")

    # 4. Complete missing values using PostgreSQL
    if lot_code:
        lot = (
            WarehouseLot.objects
            .select_related("coop")
            .filter(lot_code=lot_code)
            .first()
        )

        if lot:

            if producer_price is None:
                producer_price = lot.farm_gate_price

            if retention_days is None:
                retention_days = max(
                    0,
                    (timezone.localdate() - lot.harvest_date).days
                )

            price_readings = list(
                TelemetryReading.objects
                .filter(
                    lot=lot,
                    metric_type=(
                        TelemetryReading.MetricType.WHOLESALE_PRICE
                    )
                )
                .order_by("-timestamp", "-id")
                .values_list("value", flat=True)[:2]
            )

            if price_readings:

                latest_price = float(price_readings[0])

                if wholesale_price is None:
                    wholesale_price = latest_price

                if current_price is None:
                    current_price = latest_price

            if len(price_readings) >= 2 and previous_price is None:
                previous_price = float(price_readings[1])

    # Use MCP shortage information only when explicitly provided
    if shortage_detected is None:
        mcp_shortage = mcp.get("shortage_detected")

        if isinstance(mcp_shortage, bool):
            shortage_detected = mcp_shortage

    # 5. Validate required business information
    if producer_price is None:
        missing_data.append("producer_price")

    if wholesale_price is None:
        missing_data.append("wholesale_price")

    if current_price is None:
        missing_data.append("current_price")

    if previous_price is None:
        missing_data.append("previous_price")

    if retention_days is None:
        missing_data.append("retention_days")

    if not isinstance(shortage_detected, bool):
        missing_data.append("shortage_detected")

    # 6. Calculate producer-to-wholesale margin
    margin_percentage = None
    margin_exceeded = False

    if producer_price is not None and wholesale_price is not None:
        try:
            producer_price = float(producer_price)
            wholesale_price = float(wholesale_price)

            if producer_price <= 0 or wholesale_price <= 0:
                reasons.append("Invalid agricultural price values.")
            else:
                margin_percentage = (
                    (wholesale_price - producer_price)
                    / producer_price
                ) * 100

                margin_exceeded = (
                    margin_percentage >= MAX_NORMAL_MARGIN
                )

                if margin_exceeded:
                    reasons.append(
                        "Wholesale margin exceeds 35%."
                    )

        except (ValueError, TypeError):
            reasons.append("Invalid margin input values.")

    # 7. Calculate price increase
    price_increase_percentage = None

    if current_price is not None and previous_price is not None:
        try:
            current_price = float(current_price)
            previous_price = float(previous_price)

            if previous_price <= 0 or current_price < 0:
                reasons.append("Invalid price variation values.")
            else:
                price_increase_percentage = (
                    (current_price - previous_price)
                    / previous_price
                ) * 100

        except (ValueError, TypeError):
            reasons.append("Invalid price variation inputs.")

    # 8. Check critical hoarding condition
    critical_hoarding = (
        shortage_detected is True
        and retention_days is not None
        and retention_days > MAX_RETENTION_DAYS
        and price_increase_percentage is not None
        and price_increase_percentage > PRICE_SPIKE_THRESHOLD
    )

    if critical_hoarding:
        reasons.append(
            "Critical hoarding during shortage with price increase."
        )

    # 9. Include MCP and ML anomalies
    if mcp_anomalies_detected:
        reasons.append(
            f"MCP reported {len(mcp_anomalies)} anomalies."
        )

    if ml_anomalies_detected:
        reasons.append(
            "Machine Learning detected suspicious agricultural data."
        )

    # 10. Check MCP availability
    if mcp_status != "COMPLETED":
        missing_data.append("complete_mcp_context")
        reasons.append("MCP context is incomplete.")

    # 11. Determine policy decision
    invalid_data = any(
        "Invalid" in reason
        for reason in reasons
    )

    if critical_hoarding:
        decision = "BLOCKED"

    elif invalid_data:
        decision = "REJECTED"

    elif (
        margin_exceeded
        or mcp_anomalies_detected
        or ml_anomalies_detected
    ):
        decision = "REVIEW"

    elif missing_data:
        decision = "NEEDS_DATA"

    else:
        decision = "APPROVED"

    # 12. Build policy report
    policy_result = {
        "decision": decision,

        "margin_percentage": (
            round(margin_percentage, 2)
            if margin_percentage is not None
            else None
        ),

        "price_increase_percentage": (
            round(price_increase_percentage, 2)
            if price_increase_percentage is not None
            else None
        ),

        "critical_hoarding": critical_hoarding,

        "mcp_status": mcp_status,
        "mcp_anomalies_detected": mcp_anomalies_detected,
        "ml_anomalies_detected": ml_anomalies_detected,

        "ml_data_source": ml_data_source,
        "fair_price_reference": mcp.get("fair_price"),

        "missing_data": list(dict.fromkeys(missing_data)),
        "reasons": reasons,

        "thresholds": {
            "max_normal_margin": MAX_NORMAL_MARGIN,
            "price_spike": PRICE_SPIKE_THRESHOLD,
            "max_retention_days": MAX_RETENTION_DAYS,
        },
    }

    return {
        "policy_result": policy_result,
        "status": f"policy_{decision.lower()}",
        "response": f"Policy Gate decision: {decision}",
    }
