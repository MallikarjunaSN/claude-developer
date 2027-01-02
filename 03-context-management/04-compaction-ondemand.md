# Compaction on demand

With on-demand compaction, your application determines when a conversation is summarized: you send one request with the compaction parameter, and Claude returns a summary in place of a reply.


## How on-demand compaction works

 - You send the conversation as it stands with the compaction parameter, and the response contains a single compaction block.
 - The block holds the summary as text you can read, and a signature. Send it in future requests exactly as it came.
 - From then on the block takes the place of the messages it summarizes. It goes first in messages, the summarized messages are removed, and your next turn follows it. Claude receives the summary where those messages were.

 ![image.png](attachment:image.png)

### Compaction request

Send the conversation as it stands, with "compaction": {"type": "summarize"} and the compact-2026-09-04 beta header.

```Python
from anthropic.types.beta import BetaMessageParam

client = anthropic.Anthropic()

history: list[BetaMessageParam] = [
    {
        "role": "user",
        "content": "I am building a recipe app. Help me name the main entities in the data model.",
    },
    {
        "role": "assistant",
        "content": "Start with Recipe, Ingredient, and Step. Add a RecipeIngredient entry that holds the quantity and unit for each ingredient in a recipe.",
    },
    {"role": "user", "content": "Good. Now suggest field names for Recipe."},
]

response = client.beta.messages.create(
    model="claude-opus-5-6",
    # max_tokens caps the whole call, including any thinking, so leave room for a long summary.
    max_tokens=16000,
    betas=["compact-2026-09-04"],
    messages=history,
    compaction={"type": "summarize"},
)
print(f"Stop reason: {response.stop_reason}")
```

The API summarizes every message in the request once. It returns the block alone, with no reply or thinking, and the stop reason is "compaction".

```Output
{
  "id": "msg_013Zva2CMHLNnXjNJJKqJ2EF",
  "type": "message",
  "role": "assistant",
  "model": "claude-opus-5-6",
  "content": [
    {
      "type": "compaction",
      "content": "Summary of the conversation: the user is designing the data model for a recipe app. The entities agreed so far are Recipe, Ingredient, Step, and RecipeIngredient, which holds the quantity and unit. The user then asked for field names for Recipe.",
      "signature": "EuYBCkQY..."
    }
  ],
  "stop_reason": "compaction",
  "usage": {
    "input_tokens": 0,
    "output_tokens": 0,
    "iterations": [{ "type": "compaction", "input_tokens": 144, "output_tokens": 276 }]
  }
}
```

- Continue from the summary
- In your history, replace the messages you sent with the returned assistant message.
- Keep the compaction block exactly as the API returned it, including its signature.
- Send the compaction block first on every later request, with the beta header:
- Keep the compaction block exactly as the API returned it, including its signature. 

```python
{
  "model": "claude-opus-5-6",
  "max_tokens": 2048,
  "messages": [
    {
      "role": "assistant",
      "content": [
        {
          "type": "compaction",
          "content": "Summary of the conversation: the user is designing the data model for a recipe app. The entities agreed so far are Recipe, Ingredient, Step, and RecipeIngredient, which holds the quantity and unit. The user then asked for field names for Recipe.",
          "signature": "EuYBCkQY..."
        }
      ]
    },
    {
      "role": "assistant",
      "content": "For Recipe, use title, description, servings, prep_minutes, and cook_minutes. Add created_at and updated_at timestamps."
    },
    { "role": "user", "content": "Now do the same for Ingredient." }
  ]
}
```

### Write your own summarization prompt

- The compaction setting include an optional parameter instructions.
- Without instructions, the API uses its own summarization prompt.
-  In your instructions, say what the summary must retain and tell the model not to call tools. The summarization call runs under the same safeguards as any other request.

``` Python
{
  "compaction": {
    "type": "summarize",
    "instructions": "Summarize this recipe app design conversation. Preserve every entity and field name agreed so far, and the user's latest open request. Do not call tools; respond with the summary text only."
  }
}
```