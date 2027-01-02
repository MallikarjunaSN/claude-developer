# Prompt Engineering Techniques for Reliable Claude Outputs

## Core Techniques

### 1. Output Constraints

An **output constraint** controls the *form* of the response independently of its content.

- Without an output constraint, Claude may return plausible text that does not match the downstream parser's required format.
- Output constraints act as the final safeguard before Claude's response reaches a parser.
- Specify exactly what you need, including:
  - Field names
  - Data types
  - Length limits
  - Whether a preamble is allowed
  - Required behavior when data is absent
- Use Claude's **structured output features** when the response must be machine-readable.

### 2. System Prompt

A **system prompt** defines rules that apply to every response, regardless of the current user turn.

- It establishes the behavioral contract for the entire session.
- Write it once and treat it as a persistent instruction layer.
- It should define:
  - Claude's role
  - The response format
  - Rules that must remain consistent across conversations
- When a system prompt is underspecified:
  - The role, scope, and format may drift as the conversation continues.
  - The response tone may change.
  - Claude may answer a broader question than requested.

> **Key point:** A clear system prompt keeps the role, scope, tone, and format stable throughout the conversation.

### 3. Few-Shot Examples

**Few-shot examples** demonstrate the desired pattern rather than merely describing it.

- One correct input-output pair can show Claude the exact response shape to match.
- Written instructions may fail to fully specify subtle formatting or reasoning patterns.
- Examples are especially useful for:
  - Exact output formatting
  - Transformation tasks
  - Data extraction
  - Conditional behavior

> **Key point:** Show Claude what a correct result looks like.

### 4. XML Tags

Use **XML tags** when a prompt mixes instructions with separate inputs or contexts.

- XML tags clearly separate content such as code, documentation, and instructions.
- Descriptive tag names work well and do not need to follow official XML naming conventions.

**Example:**

```xml
<my_code>
  <!-- Code to debug -->
</my_code>

<docs>
  <!-- Relevant documentation -->
</docs>
```

This structure removes ambiguity and makes the boundaries between instructions and supporting content clear.

## Additional Technique: Edge-Case Testing

**Edge-case testing** checks whether a prompt works for unusual or unexpected inputs.

A prompt may work for the test inputs but fail for a variant, such as:

- A rare or unusual field
- A missing value
- An unexpected data format
- An input not included in the original tests

To handle edge cases:

- Name the variant in the output constraint, or
- Add an instruction explaining how to handle it, or
- Add an example that demonstrates the desired behavior.

### Example

**Initial prompt:**

```text
Extract the customer's name and phone number from this email.
```

The prompt works on test emails because all of them contain phone numbers. However, it may fail when an email has no phone number:

- Claude might invent a phone number.
- Claude might return an inconsistent or messy output.

**Fix using an instruction:**

```text
If there is no phone number, write 'Not provided'.
```

**Fix using a few-shot example:**

```text
Email: "Hi, this is Priya. Please check my order."
Output: Name: Priya, Phone: Not provided
```

## Exam Takeaway

> Passing the tested examples does **not** guarantee that a prompt handles every possible input.

When an edge case is discovered:

1. Name it in the instructions, or
2. Add a clear example covering that case.