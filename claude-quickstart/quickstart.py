import anthropic

client = anthropic.Anthropic()

message = client.messages.create(
    model="claude-opus-5-5",
    max_tokens=1000,
    messages=[
        {
            "role": "user",
            "content": "What is capital of India?",
        }
    ],
)

for block in message.content:
    if block.type == "text":
        print(block.text)
