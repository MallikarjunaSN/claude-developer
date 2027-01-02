import asyncio
from dotenv import load_dotenv
import os
from claude_agent_sdk import query, ClaudeAgentOptions, AssistantMessage, ResultMessage

load_dotenv()

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

async def main():
    # Agentic loop: streams messages as Claude works
    async for message in query(
        prompt="""Create a python file in the current working directory to calculate the factorial of 10 and execute the python script
        Also, save the python file in the current directory.""",
        options=ClaudeAgentOptions(
            allowed_tools=["Read","Write","Edit","Glob","Bash"],  # Auto-approve these tools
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