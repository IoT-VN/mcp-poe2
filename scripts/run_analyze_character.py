import asyncio
from src.mcp_server import PoE2BuildOptimizerMCP


async def main() -> None:
    server = PoE2BuildOptimizerMCP()
    await server.initialize()

    # Hard-coded for quick local analysis; adjust as needed.
    # Note: the internal helper suggests trying the account name without the discriminator.
    args = {
        "account": "colentoioi",
        "character": "FoTV_DMR",
        "league": "Abyss",
    }

    result = await server.handle_call_tool("analyze_character", args)

    # Tool returns a list of TextContent objects; print their text.
    for item in result:
        text = getattr(item, "text", None)
        if text:
            print(text)


if __name__ == "__main__":
    asyncio.run(main())













