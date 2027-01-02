# Tools hisrtory and thinking history clearing

## Tool result clearing 

Best for agentic workflows with heavy tool use where old tool results are no longer needed

The clear_tool_uses_20250919 strategy clears tool results when conversation context grows beyond your configured threshold. This is particularly useful for agentic workflows with heavy tool use. Older tool results (such as file contents or search results) are no longer needed once Claude has processed them.

When activated, the API automatically clears the oldest tool results in chronological order. The API replaces each cleared result with placeholder text indicating to Claude that it was removed. By default, only tool results are cleared. You can optionally clear both tool results and tool calls (the tool use parameters) by setting clear_tool_inputs to true.

```Python
response = client.beta.messages.create(
    model="claude-opus-5-6",
    max_tokens=4096,
    messages=[{"role": "user", "content": "Search for recent developments in AI"}],
    tools=[{"type": "web_search_20250305", "name": "web_search"}],
    betas=["context-management-2025-06-27"],
    context_management={"edits": [{"type": "clear_tool_uses_20250919"}]},
)
```


## Thinking block clearing:

For managing thinking blocks from earlier turns, with options to preserve recent thinking for context continuity

### What it is?
Thinking blocks hold Claude’s reasoning. This API feature removes the thinking blocks from older turns to save context space. It is in beta.
• Strategy name: clear_thinking_20251015
• Beta header: context-management-2025-06-27
• The API does the clearing before Claude sees the prompt. Your own messages list stays as it is.

```Python
response = client.beta.messages.create(
    model="claude-sonnet-5-6",
    max_tokens=16000,
    messages=messages,
    betas=["context-management-2025-06-27"],
    context_management={
        "edits": [
            {
                "type": "clear_thinking_20251015",
                "keep": {"type": "thinking_turns", "value": 2},
            }
        ]
    },
)
```

### The keep setting

	
- {"type": "thinking_turns", "value": N}	-> Keeps thinking from the last N assistant turns (N must be more than 0)

- "all" ->	Keeps all thinking

- Strategy added, keep left out -> 	Same as N = 1

### If you don’t use the strategy
The default depends on the model:
• Keeps all earlier thinking: Opus 4.5 and later, Sonnet 4.6 and later, Haiku 5.5 and later, and all Fable and Mythos models.
• Keeps thinking only for the turn in progress: older Opus, Sonnet and Haiku models.

### Caching trade-off
• Keeping thinking preserves the prompt cache, which lowers input cost.
• Clearing it saves space but breaks the cache from the point of clearing.

### Using it with tool result clearing
You can use both. List clear_thinking_20251015 first in edits.

### Checking what was cleared
Look at context_management.applied_edits in the response. It shows the number of turns and input tokens cleared.
