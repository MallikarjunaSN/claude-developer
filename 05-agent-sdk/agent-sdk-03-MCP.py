import asyncio
from dotenv import load_dotenv
import os
from claude_agent_sdk import query, ClaudeAgentOptions, AssistantMessage, ResultMessage

load_dotenv()

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")


async def main():
    # Agentic loop: streams messages as Claude works
    async for message in query(
        prompt="Use the docs MCP server to explain what hooks are in Claude Code",
        options=ClaudeAgentOptions(
            mcp_servers = {
                "claude-code-docs": {
                    "type": "http",
                    "url": "https://code.claude.com/docs/mcp",
                }
            },
            allowed_tools=["mcp__claude-code-docs__*"],  # Auto-approve these tools
        ),
    ):
        # Print human-readable output
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if hasattr(block, "text"):
                    print(block.text)  # Claude's reasoning
                elif hasattr(block, "name"):
                    print(f"Tool: {block.name}")  # Tool being called
        elif isinstance(message, ResultMessage):
            print(f"Done: {message.subtype}")  # Final result


asyncio.run(main())