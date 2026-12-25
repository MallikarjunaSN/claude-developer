import anthropic
import json

client = anthropic.Anthropic()

stream = client.messages.create(
    model="claude-opus-5-5",
    max_tokens=1000,
    messages=[
        {
            "role": "user",
            "content": "write a 4 word sentence about me"
        }
    ],
    stream=True
)


for event in stream:
    print(f"\n{'=' * 60}")
    print(f"EVENT TYPE: {event.type}")
    print("=" * 60)

    print(json.dumps(event.model_dump(), indent=2))