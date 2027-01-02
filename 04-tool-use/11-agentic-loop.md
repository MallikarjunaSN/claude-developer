## The agentic loop (client tools)

Client-executed tools (both user-defined and Anthropic-schema) require your application to drive a loop. The model can’t run your code, so every tool call is a round trip: the model asks, you execute, you report back, the model continues.

The canonical shape is a while loop keyed on stop_reason:

1. Send a request with your tools array and the user message.
2. Claude responds with stop_reason: "tool_use" and one or more tool_use blocks.
3. Run each tool. Format the outputs as tool_result blocks.
4. Send a new request containing the original messages, the assistant’s response, and a user message with the tool_result blocks.
5. Repeat from step 2 while stop_reason is "tool_use".

In practice, this reads as: while stop_reason == "tool_use", run the tools and continue the conversation. The loop exits on any other stop reason, such as "end_turn", "max_tokens", "stop_sequence", or "refusal". At that point, Claude has either produced a final answer or stopped for another reason that your application should handle.

## The server-side loop

Server-executed tools run their own loop inside Anthropic’s infrastructure. A single request from your application might trigger several web searches or code executions before a response comes back. The model searches, reads results, determines whether to search again, and iterates until it has what it needs, all without your application participating.

This internal loop has an iteration limit. If the model is still iterating when it hits the cap, the response comes back with stop_reason: "pause_turn" instead of "end_turn". A paused turn means the work isn’t complete; re-send the conversation (including the paused response) to let the model continue where it left off.

The loop also hands control back to you before a server tool runs if Claude calls that server tool and a client tool in the same group of parallel tool calls. The response then comes back with stop_reason: "tool_use" and a server_tool_use block that has no result block yet; the API runs it after you return the client tool results. 