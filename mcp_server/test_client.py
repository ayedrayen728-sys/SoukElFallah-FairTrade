
import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():

    # Configuration du serveur MCP
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "mcp_server.souk_trace_mcp"]
    )

    print("Connexion au serveur MCP...")

    async with stdio_client(server_params) as (read, write):

        async with ClientSession(read, write) as session:

            # Initialisation
            await session.initialize()
            print("\nConnexion MCP reussie !")

            # ==================================
            # TEST 1 : Lister les Resources
            # ==================================

            print("\n===== RESOURCES =====")

            resources = await session.list_resources()

            for resource in resources.resources:
                print(resource.uri)

            # ==================================
            # TEST 2 : Lire les prix
            # ==================================

            print("\n===== MARKET PRICES =====")

            prices = await session.read_resource("market://prices")

            for content in prices.contents:
                print(content.text)

            # ==================================
            # TEST 3 : Lire les lots
            # ==================================

            print("\n===== WAREHOUSE LOTS =====")

            lots = await session.read_resource("warehouse://lots")

            for content in lots.contents:
                print(content.text)

            # ==================================
            # TEST 4 : Lister les Tools
            # ==================================

            print("\n===== TOOLS =====")

            tools = await session.list_tools()

            for tool in tools.tools:
                print(tool.name)

            # ==================================
            # TEST 5 : Detecter les anomalies
            # ==================================

            print("\n===== DETECT HOARDING =====")

            anomalies = await session.call_tool(
                "detect_hoarding",
                arguments={}
            )

            for content in anomalies.content:
                if hasattr(content, "text"):
                    print(content.text)

            # ==================================
            # TEST 6 : Calculer le prix equitable
            # ==================================

            print("\n===== CALCULATE FAIR PRICE =====")

            fair_price = await session.call_tool(
                "calculate_fair_price",
                arguments={
                    "product": "OLIVE_OIL",
                    "margin_percent": 5.0
                }
            )

            for content in fair_price.content:
                if hasattr(content, "text"):
                    print(content.text)

            print("\n===== TESTS TERMINES =====")


if __name__ == "__main__":
    asyncio.run(main())
