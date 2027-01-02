from dotenv import load_dotenv
import os
import asyncio
from claude_agent_sdk import query, ClaudeAgentOptions, AssistantMessage, ResultMessage

load_dotenv()

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

async def main():
    # Agentic loop: streams messages as Claude works
    async for message in query(
        prompt="""Using MS Learn mcp server, explain different ways to authenticate to Azure? 
        The purpose is automation and using bash scripts in linux environment.
        Create code snippet for each authentication and save the file in current working directory.""",
        options=ClaudeAgentOptions(
            mcp_servers = {
                "MS-learn-docs": {
                    "type": "http",
                    "url": "https://learn.microsoft.com/api/mcp",
                },
            },
            allowed_tools=["Read", "Write", "Glob","mcp__MS-learn-docs__*","WebFetch", "WebSearch"],  # Auto-approve these tools
            permission_mode="acceptEdits",  # Auto-approve file edits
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