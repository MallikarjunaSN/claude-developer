# Tool-use

Tool use (also called function calling) lets Claude call functions that you define or that Anthropic provides. Claude determines when to call a tool based on the user’s request and the tool’s description. It then returns a structured call that your application runs (client tools) or that Anthropic runs (server tools).

## Types of tools

1. **Client tools** run in your application, on your infrastructure. These include tools you define yourself and some Anthropic-defined tools, such as bash and text_editor.
2. **Server tools** run on Anthropic's infrastructure, so you get the results without running anything yourself. Examples are web_search, web_fetch, code_execution and tool_search.

## How the tool-use loop works

The most common misconception about tool-use is that Claude runs the tools. Instead, Claude reads your tool definitions, decides which one fits the situation, and tells your application what to call it along with the required inputs. Your application executes the tool, gets the result, and sends it back; then Claude uses that result to continue.

Tool use is a contract between your application and the model. This contract makes the model behave less like a text generator and more like a function you call. 

## Tool-use sequence

1. **Define schema**  You define a schema with a name, a description, and an input schema. Claude reads this to decide whether and when to call the tool.
2. **Send message**  Your code sends a message to Claude including the tool definitions and the user's input.
3. **tool_use block** Claude issues a tool-use block containing the tool name, a unique ID, and the input arguments it wants to pass. The API response comes back with stop_reason: tool_use.
4. **Execute tool** Your code executes the tool using those arguments. Note that the assistant turn has already ended (Claude is not holding a connection open or waiting on your server). The model is stateless between calls. To continue, your code makes a fresh API request containing the prior messages plus the tool result.
5. **Return result** You return the result in a tool-result block that references the original tool-use ID.
6. **Claude continues** Claude continues using the tool result as context for its next response, either another tool-use block or a final end turn.

## Where tools run

The primary axis along which tools differ is where the code runs. Every tool falls into one of three buckets, and the bucket determines what your application is responsible for.
User-defined tools (client-executed)

**User-defined tools (client-executed)** 
You write the schema, run the code, and return the results. This is the most common case: the vast majority of tool-use traffic is user-defined tools calling into application-specific logic.

When Claude calls one of your tools, the API response contains a tool_use block with the tool name and a JSON object of arguments. Your application extracts those arguments, runs the operation (a database query, an HTTP call, a file write, whatever the tool does), and sends the output back in a tool_result block on the next request. Claude never receives your implementation; it only receives the schema you provided and the result you returned.
Anthropic-schema tools (client-executed)

**Anthropic-schema tools (client-executed)**
For a handful of common operations (managing scratchpad memory, running shell commands, editing files, controlling a desktop or a browser), Anthropic publishes the tool schema and your application handles execution. The tools in this category are memory, bash, text_editor, computer, and browser.

The execution model is identical to user-defined tools: the response contains a tool_use block, your code runs the operation, and you send back a tool_result. The reason to use an Anthropic-schema tool instead of defining your own equivalent is that these schemas are trained-in. Claude has been optimized on thousands of successful trajectories that use these exact tool signatures, so it calls them more reliably and recovers from errors more gracefully than it would with a custom tool that does the same thing. The schema is the interface the model already expects.
Server-executed tools

**Server-executed tools**
For web_search, web_fetch, code_execution, and tool_search, Anthropic runs the code. You enable the tool in your request and the server handles everything else. You never construct a tool_result block for these tools. When a turn calls only server tools, the server-side loop runs the operation and feeds the output back to the model before the response reaches you, unless the loop stops before it completes, most often because it pauses.

The response you receive contains server_tool_use blocks showing what ran and what came back. In the common case, execution is already complete by the time you see them, and your application’s job is to enable the tool and read the final answer rather than to participate in the execution loop; the main exceptions are a paused loop (pause_turn) and a turn that also calls a client tool.

![alt text](image.png)


