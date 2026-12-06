
import sys
from pathlib import Path

from langchain_mcp_adapters.client import MultiServerMCPClient


# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]


# MCP server configuration
mcp_client = MultiServerMCPClient(
    {
        "souk_trace": {
            "transport": "stdio",
            "command": sys.executable,
            "args": [
                "-m",
                "mcp_server.souk_trace_mcp",
            ],
            "cwd": str(PROJECT_ROOT),
        }
    }
)


async def get_souk_trace_tools():
    """
    Connects to SoukTraceMCP and retrieves its tools.
    """
    tools = await mcp_client.get_tools()
    return tools

async def get_souk_trace_resources():
    """
    Retrieves market prices and warehouse lots
    from the SoukTraceMCP server.
    """

    resources = await mcp_client.get_resources(
        server_name="souk_trace",
        uris=[
            "market://prices",
            "warehouse://lots",
        ],
    )

    return {
        resource.metadata["uri"]: resource.as_string()
        for resource in resources
    }
