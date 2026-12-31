# Clearing

## What it is?
Clearing means starting again with an empty conversation. Claude no longer sees any of the earlier messages.

## When to use it
• You’ve finished one task and are starting an unrelated one.
• The old conversation is confusing Claude more than helping.

## How to do it
In Claude Code: run /clear. You can still go back to the old conversation with /resume.
With the API: start a new messages list.

```Python
history = []   # fresh start
history.append({"role": "user", "content": "New task: write tests for the login page."})
```

## What stays and what goes
• Goes: the earlier messages, tool results and anything agreed only in chat.
• Stays: your files. In Claude Code, CLAUDE.md is loaded again in the new conversation.
• With the API: send your system prompt and tool definitions with each request, as before.

## Tip
Before clearing, save anything you’ll need later, such as a decision or a next step, in a file or in your first new message.

## Quick self-check
You fixed a bug and now want to work on an unrelated feature. What should you do? Clear. The bug discussion would only take up space.