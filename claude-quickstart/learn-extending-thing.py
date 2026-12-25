import anthropic

client = anthropic.Anthropic()

message = client.messages.create(
    model="claude-sonnet-5-5",
    max_tokens=1000,
    #temperature=0.5,
    thinking={"type": "adaptive", "display": "omitted"},
    #thinking={"type": "disabled"},
    messages=[
        {
            "role": "user",
            "content": "Which study material or course is best for passing the Claude developer certification CCDV F exam?",
        }
    ],
)

print(message)

#for block in message.content:
    #print(message.content)
    #if block.type == "text":
        #print(block.text)