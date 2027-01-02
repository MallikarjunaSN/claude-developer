# Prompt Caching

Prompt caching lets the Claude API reuse the start of a prompt it has recently processed instead of processing it again. This cuts processing time and costs for repetitive tasks or prompts with consistent elements.

There are two ways to enable prompt caching:

- **Automatic caching**: Add a single cache_control field at the top level of your request. The system automatically applies the cache breakpoint to the last cacheable block and moves it forward as conversations grow. Best for multi-turn conversations where the growing message history should be cached automatically.
- **Explicit cache breakpoints**: Place cache_control directly on individual content blocks for fine-grained control over exactly what gets cached.


## Automatic caching

Automatic caching enables prompt caching with one field. Add a single cache_control field at the top level of your request body. The system automatically applies the cache breakpoint to the last cacheable block.

```Python
client = anthropic.Anthropic()

response = client.messages.create(
    model="claude-opus-5-6",
    max_tokens=1024,
    cache_control={"type": "ephemeral"},
    system="You are a helpful assistant that remembers our conversation.",
    messages=[
        {"role": "user", "content": "My name is Alex. I work on machine learning."},
        {
            "role": "assistant",
            "content": "Nice to meet you, Alex! How can I help with your ML work today?",
        },
        {"role": "user", "content": "What did I say I work on?"},
    ],
)
print(response.usage.model_dump_json())
```

### How automatic caching works in multi-turn conversations
With automatic caching, the cache point moves forward automatically as conversations grow. Each new request caches everything up to the last cacheable block, and previous content is read from cache.

![alt text](image.png)

### TTL support

By default, automatic caching uses a 5-minute TTL. You can specify a 1-hour TTL at 2x the base input token price:

```Python
{ "cache_control": { "type": "ephemeral", "ttl": "1h" } }
```

## Explicit cache breakpoints

For more control over caching, you can place cache_control directly on individual content blocks. This is useful when you need to cache different sections that change at different frequencies, or need fine-grained control over exactly what gets cached.

```Python
import anthropic

client = anthropic.Anthropic()

response = client.messages.create(
    model="claude-sonnet-5-6",
    max_tokens=1024,
    system=[
        {
            "type": "text",
            "text": "You are a legal assistant. <long instructions>",
            "cache_control": {"type": "ephemeral"},  # Breakpoint 1
        }
    ],
    messages=[
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": "<50-page contract>",
                    "cache_control": {"type": "ephemeral"},  # Breakpoint 2
                },
                {
                    "type": "text",
                    "text": "Who are the parties?",  # Changes each time, not marked
                },
            ],
        }
    ],
)

print(response.usage)
```