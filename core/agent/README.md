
# SoukElFallah - LangGraph AI Agent

## 1. Overview

The SoukElFallah AI Agent is an intelligent agricultural monitoring
system developed using LangGraph, Qwen2.5, MCP and Machine Learning.

Its main objective is to analyze agricultural requests, retrieve
agricultural information, detect anomalies and apply business rules.

The Agent also supports human approval through a Human-in-the-Loop
mechanism and PostgreSQL-based workflow persistence.

## 2. Technologies Used

- Python
- Django
- LangGraph
- LangChain
- Qwen2.5 7B
- Ollama
- FastMCP
- PostgreSQL
- Scikit-learn
- Pandas
- Docker

## 3. Project Architecture

The Agent is organized into several components:

### LLM Layer

Qwen2.5 is used to understand user requests and extract agricultural
information.

Configuration:
- Model: qwen2.5:7b
- Provider: Ollama
- Local endpoint: http://localhost:11434

### Agent State

AgentState is the shared state of the LangGraph workflow.

It stores:
- User request
- Agricultural lot information
- Quality measurements
- Price information
- MCP context
- ML results
- Policy decisions
- Human review information
- ZK results
- Blockchain results

### Agent Nodes

The workflow contains the following nodes:

| Node | Responsibility |
|---|---|
| Intake Node | Receives and validates requests |
| LLM Analysis Node | Understands requests using Qwen2.5 |
| MCP Context Node | Retrieves agricultural information |
| ML Verification Node | Detects anomalies |
| Policy Gate Node | Applies business rules |
| Human Review Node | Requests human approval |
| ZK Prover Node | Prepares and verifies ZK workflow data |
| Blockchain Execution Node | Anchors verified receipts |

## 4. MCP Integration

The Agent communicates with the SoukTraceMCP server.

### Available Tools

| Tool | Description |
|---|---|
| detect_hoarding | Retrieves recorded storage and price anomalies |
| calculate_fair_price | Calculates an indicative agricultural price |

### Available Resources

| Resource | Description |
|---|---|
| market://prices | Average agricultural prices |
| warehouse://lots | Warehouse lot information |

MCP results are stored in the shared AgentState context.

## 5. Machine Learning Integration

The Agent reuses the models developed during Week 2.

### Isolation Forest

Detects abnormal agricultural observations.

Input features:
- weight_kg
- acidity
- humidity
- wholesale_price

### Rolling Z-Score

Detects unusual variations using rolling statistical values.

The two model outputs are combined to identify suspicious observations.

Synthetic data is reserved for development and demonstration.
Real agricultural decisions require actual telemetry.

## 6. Business Rules - Policy Gate

The Policy Gate combines MCP information, ML results and business rules.

Main thresholds:

| Rule | Threshold |
|---|---|
| Normal wholesale margin | Below 35% |
| Significant price increase | Above 25% |
| Maximum normal retention period | 45 days |

Critical hoarding conditions require:
- Detected shortage
- Storage exceeding 45 days
- Price increase exceeding 25%

The Policy Gate can return:

- APPROVED
- REVIEW
- BLOCKED
- REJECTED
- NEEDS_DATA

## 7. Human-in-the-Loop

When the Policy Gate returns REVIEW, the workflow can pause and
request a human decision.

An authorized regional auditor or national administrator can:

- Approve the operation
- Reject the operation
- Add a review comment

LangGraph uses interrupt and resume mechanisms to manage this process.

## 8. Conditional Routing

The workflow uses conditional transitions.

Main sequence:

START
  |
  v
INTAKE
  |
  v
LLM ANALYSIS
  |
  v
MCP CONTEXT
  |
  v
ML VERIFICATION
  |
  v
POLICY GATE
  |
  +---- APPROVED ------> ZK PROVER
  |
  +---- REVIEW --------> HUMAN REVIEW
  |                          |
  |                          +---- APPROVED --> ZK PROVER
  |                          |
  |                          +---- REJECTED --> END
  |
  +---- OTHER DECISIONS --> END

After successful ZK verification, the workflow can continue to
Blockchain Execution.

## 9. PostgreSQL Checkpointing

PostgreSQL Checkpointing is used to persist LangGraph execution states.

The implementation uses:
- PostgresSaver
- PostgreSQL
- thread_id
- Checkpoint setup and resume mechanisms

Each workflow execution is associated with a thread identifier.

Human review can resume the corresponding workflow using the same
thread identifier.

## 10. Django API Integration

The Agent is exposed through Django REST Framework.

### Available endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | /api/v1/agent/run/ | Starts an Agent execution |
| POST | /api/v1/agent/resume/ | Resumes a human-reviewed execution |
| GET | /api/v1/agent/status/ | Retrieves execution status |

### Security

The API reuses the project's Role-Based Access Control system.

Roles include:
- COOP_MEMBER
- REGIONAL_AUDITOR
- NATIONAL_ADMIN
- AGENT_SERVICE

Human review is restricted to authorized auditors and national
administrators.

## 11. Agent Execution Management

The AgentExecution Django model records:

- thread_id
- owner
- governorate
- lot_code
- status
- reviewer
- review decision
- creation and update timestamps

The execution status provides information about the workflow lifecycle.

## 12. Current Integration Scope

The LangGraph architecture and its main components have been
developed.

The following external integrations still require complete
end-to-end validation:

- PostgreSQL checkpoint persistence and workflow resumption
- Real Groth16 proof generation and verification
- Blockchain transaction execution
- Complete integration between MCP, telemetry, ML and Policy Gate

The ZK circuit currently implements a Poseidon commitment based on
a secret and report ID. It does not independently prove all
agricultural quality or origin claims.

## 13. Conclusion

The SoukElFallah LangGraph Agent provides an orchestration layer
combining local LLM capabilities, MCP data retrieval, Machine
Learning anomaly detection, agricultural business rules and
human supervision.

It is designed to integrate with the project's Zero-Knowledge
and Blockchain services while preserving a clear separation
between AI decision support and cryptographic verification.
