You give two agents the same model and the same task. One finishes. The other reads the same file six times, forgets a rule you stated at the start, runs a command you did not expect and then announces success. It is tempting to blame the model. Often the difference is in the code around it.

That code is the **agent harness**: the program that sends text to the model, runs what the model asks for, decides what it gets to see next and when the whole thing ends. A language model on its own only produces output. It works in **tokens**, the small chunks of text it reads and writes, and everything it can consider in one call has to fit in its **context window**. The harness turns that into something that can act.

This article takes the harness apart, piece by piece, so you can build one, choose one or work out why yours misbehaves.

## The loop

Anthropic describes agents as typically "just LLMs using tools based on environmental feedback in a loop". A **tool** is a function you describe to the model: a name, a description and a schema for its arguments. The model never runs it. It emits a structured request, your code (or the provider's server) runs the operation, and the result goes back into the conversation.

In the Claude API the signal is the `stop_reason` field. While it says `tool_use`, you execute the calls, append the results and call the model again. OpenAI's description of the Codex agent loop has the same shape: inference, then either a final answer or a tool call whose output is appended to the prompt, repeated until the model stops asking for tools.

In simplified pseudocode:

```python
def run_agent(task, model, tools, policy, limits, trace):
    messages = [task]
    turns, cost = 0, 0.0

    while True:
        # the harness, not the model, enforces the budget
        if turns >= limits.max_turns or cost >= limits.max_cost_usd:
            return stopped("limit", messages)

        reply = model.call(build_context(messages), tools.schemas())
        turns += 1
        cost += reply.cost_usd
        trace.record("model", reply)
        messages.append(reply)

        if reply.stop_reason != "tool_use":
            return finish(reply, messages)  # not every other reason is success

        results = []
        for call in reply.tool_calls:
            if policy.decide(call) == "allow":  # may ask a person first
                result = tools.execute(call, timeout=limits.tool_timeout)
            else:
                result = error(call, "Denied by policy")
            trace.record("tool", call, result)
            results.append(result)
        messages.append(results)
```

Every line that is not `model.call` is a decision somebody made. The rest of this article goes through them.

## Tools: what the model can see and touch

The set of tools defines what the agent can do. It also occupies context, because each definition is text the model reads.

Practical criteria, mostly from Anthropic's guidance on writing tools:

- **Fewer, clearer tools.** More tools do not always lead to better results. Avoid wrapping every API endpoint one to one; a tool can combine steps that are usually chained. If a human engineer cannot say which of two tools applies, do not expect the agent to.
- **Bounded output.** Use pagination, filters or truncation with sensible defaults, and when you truncate, say how to get the rest. Anthropic reports that Claude Code limits tool responses to 25,000 tokens by default.
- **Errors the model can act on.** "Invalid departure date: must be in the future" lets the model correct itself. An opaque code does not. The Model Context Protocol (MCP), an open standard for connecting tools to AI applications, says clients should pass tool execution errors to the model for this reason.

The harness also decides **how** calls run. The Claude Agent SDK documentation says read-only tools can run concurrently, tools that modify state run one at a time, and custom tools are sequential unless you mark them as read-only.

Order matters for cost too. **Prompt caching** lets a provider reuse the computation for a prompt whose beginning is identical to an earlier one. OpenAI recounts a bug in which Codex listed MCP tools in an inconsistent order and caused cache misses. The current MCP specification (dated 2026-07-28) asks servers to return tools in a deterministic order.

## Planning

"Planning" can mean the model reasoning before it acts, which happens inside the model call. It can also mean an explicit artifact the harness gives it: a to-do tool, a plan file, a mode where it may explore but not change anything.

The second kind is a design choice, and defaults differ. Codex ships an `update_plan` tool. LangChain's Deep Agents has a `write_todos` tool that became opt-in in version 0.7; its documentation suggests it for long multi-step tasks, for less capable models and for interfaces that show progress.

For long work, a to-do list in the conversation is not enough. In a November 2025 engineering post, Anthropic describes agents working across many context windows that failed in two ways: trying to build everything at once, or looking at partial progress and declaring the job done. Their fix lived in the harness and its prompts: a first session that writes a list of features in JSON, all marked as failing; later sessions that pick one feature, test it, commit it to git and update a progress file.

The lesson is transferable: write "done" down as something checkable, outside the model's head.

## Context: what the model reads on each call

A basic loop resends a growing history: system prompt, tool definitions, project instructions, your messages, every tool call and every result. Anthropic's context engineering post warns of **context rot**: as the number of tokens grows, the model's ability to recall information from them drops. A bigger window does not remove the need to choose.

The harness has several levers:

| Technique | What the harness does | Main risk |
| --- | --- | --- |
| Clearing old tool results | Drops raw outputs deep in the history | The model needs one again |
| Compaction | Summarizes the history and continues from the summary | A subtle detail is lost |
| Just-in-time retrieval | Keeps paths, links or queries and loads content on demand | Slower; the agent can chase dead ends |
| Subagents | Runs a subtask in a separate context and keeps only the report | The report omits something |

A **subagent** is a second agent started by the first, with its own context. Anthropic notes that it may use tens of thousands of tokens and return a summary that is often 1,000 to 2,000.

Compaction deserves attention. The Claude Agent SDK compacts automatically near the limit, and its documentation warns that specific instructions from early in the conversation may not survive. Persistent rules belong in the project instructions file (`CLAUDE.md`), which is re-injected on every request. Codex also compacts automatically past a token threshold.

## Memory: what survives

Context is what the model reads now. **Memory** is what is still there after this conversation ends, or after a compaction. The model does not remember between calls; if something persists, the harness stored it and put it back.

Common forms:

- **Instruction files** loaded at the start, such as `AGENTS.md` or `CLAUDE.md`. Codex caps the project documents it gathers at 32 KiB by default.
- **Notes the agent writes** and reads later, such as a `NOTES.md` or a progress file.
- **Skills**: packaged instructions of which only a short description is loaded up front, with the full text read when a task calls for it.
- **Saved sessions** that can be resumed or forked.

Three questions settle most memory designs: who can write to it, when is it loaded, and how does wrong information get removed? A note the agent wrote on a bad day will be read as fact on a good one.

## Permissions

This is where the split between model and harness matters most. The Claude Code documentation is explicit: permission rules are enforced by Claude Code, not by the model. Instructions in the prompt shape what the model tries to do; they do not change what it is allowed to do.

In Claude Code, rules are checked in the order deny, then ask, then allow, and the first match wins. Deep Agents uses a different convention for its filesystem rules: they are evaluated in declaration order, first match wins, and **if nothing matches, the operation is allowed**. To confine an agent to a folder there, you need a final deny rule. The same documentation says those rules do not apply to sandbox backends that can execute arbitrary commands. Read the defaults of whatever you use.

A **sandbox** is enforcement by the operating system or an isolated environment, which limits what a command can reach even if it passed the rules. Check its coverage as well: OpenAI's post states that the Codex sandbox described there applies to its own shell tool, and that MCP tools must enforce their own guardrails.

Then there is **prompt injection**: text from a web page, email or document that carries instructions the model may follow. Simon Willison calls the dangerous combination the "lethal trifecta": access to private data, exposure to untrusted content and the ability to communicate externally. His point is that an agent with all three can be tricked into sending your data out, and that a warning in the prompt is not a reliable defense. Removing one of the three is something the harness can do.

MCP adds two related rules: tool annotations (such as a claim that a tool is read-only) must be treated as untrusted unless the server is trusted, and there should be a human able to deny tool calls.

## Limits and stopping

The model can stop asking for tools. It can also keep going. Anthropic recommends stopping conditions such as a maximum number of iterations.

Do not assume they are on. In the Claude Agent SDK, `max_turns` and `max_budget_usd` have **no limit** by default. The budget is checked after a response arrives, so spending can pass the cap by the cost of that response, plus whatever running subagents spend before they stop. Leave headroom. LangGraph, the runtime under Deep Agents, has a `recursion_limit` and raises `GRAPH_RECURSION_LIMIT` when it is reached.

"The loop ended" is not the same as "the task succeeded". The Claude API can stop for reasons a harness has to treat differently:

| `stop_reason` | What the harness should do |
| --- | --- |
| `end_turn` | Use the answer, then verify it if the task allows |
| `tool_use` | Run the tools and continue |
| `max_tokens` | Treat as truncated; a half-written tool call needs a retry with a higher limit |
| `pause_turn` | Send the response back to continue (the server tool loop paused, by default after 10 iterations) |
| `refusal` | Surface it, or follow a defined fallback |
| `model_context_window_exceeded` | Treat as truncated and reduce context |

The Agent SDK does the same at a higher level: its final message says `success`, `error_max_turns`, `error_max_budget_usd` or another error, and the result text exists only on success. Your code should check that before showing anything as done.

## Tracing

A **trace** is the record of a run: each model call, each tool call, arguments, results, tokens, time and why it stopped. Without it, you debug an agent by guessing.

OpenTelemetry, the common open standard for application telemetry, has conventions for generative AI with operations such as `invoke_agent`, `plan` and `execute_tool`, and attributes for input, output and cached tokens. As of 14 December 2026 they are still marked **Development**, so expect names to change. Capturing prompts, tool arguments and results is opt-in there, and for good reason: that content can be large and sensitive.

At minimum, record what you would need to answer: what did the model see, what did it ask for, what was allowed, what came back, what did it cost, why did it end?

## What the harness decides and the model does not

| Question | Model | Harness |
| --- | --- | --- |
| Which tool to request, with what arguments | Proposes | Offers the menu, validates |
| Whether the call runs | No | Permissions, hooks, sandbox, approval |
| What the result looks like | No | Formats, truncates, reports errors |
| What is in the next prompt | No | History, compaction, memory |
| What persists | Can ask to write | Stores, loads, expires |
| How many turns and how much money | No | Limits |
| Which model and reasoning effort | No | Configuration |
| Whether the run succeeded | Claims it | Checks stop reason and verification |
| What you can inspect later | No | Tracing |

## How to audit a harness

Before trusting an agent with real work, answer these. If you cannot, read the documentation or the code.

1. List the tools it has. Can it read private data, read untrusted content and send data out at once?
2. Try an action it should not be able to take. Is it blocked by code, or only discouraged by the prompt?
3. What is the default when no permission rule matches?
4. What are the maximum turns, cost and time per tool? Are they set or merely available?
5. Force a long task. After compaction, does it still obey your early constraints?
6. What happens when a tool fails, times out or returns 100,000 lines?
7. How is success verified: a test, a check, a person?
8. Open a trace of a failed run. Can you say why it failed?

Then compare changes on the same set of tasks. A harness change can alter results just as a model change can, and you will only know by measuring.

## Common mistakes

- Writing a security rule in the system prompt and calling it a permission.
- Adding tools every time something fails, until the model cannot choose between them.
- Treating any final text as success.
- Changing tools or models mid-conversation without accounting for the lost cache.
- Adding subagents and planning layers before a simple loop has been shown to fall short. Anthropic's advice is to add complexity only when it demonstrably improves outcomes.

## What is not settled

There is no single best harness. Anthropic states that it is still unclear whether one general agent or several specialized ones does better on long coding work. Some scaffolding that helps a weaker model may be unnecessary for a stronger one. The defaults and version details above are what the documentation said on 14 December 2026, and they move quickly. The durable part is the set of questions: what can it see, what can it do, who says no, when does it stop, and how would you know.

## Sources

- [Building effective agents](https://www.anthropic.com/research/building-effective-agents): definition of agents, stopping conditions, simplicity, advice on adding complexity.
- [How tool use works](https://platform.claude.com/docs/en/agents-and-tools/tool-use/how-tool-use-works): the tool contract and the client-side loop.
- [Stop reasons and fallback](https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons): stop reason values, truncated tool calls, the 10-iteration default for server tools.
- [How the agent loop works](https://code.claude.com/docs/en/agent-sdk/agent-loop): parallel execution, turn and budget limits, compaction, result subtypes.
- [Configure permissions](https://code.claude.com/docs/en/permissions): rule order and enforcement outside the model.
- [Unrolling the Codex agent loop](https://openai.com/index/unrolling-the-codex-agent-loop/): the Codex loop, plan tool, sandbox scope, 32 KiB limit, caching bug, compaction.
- [Effective context engineering for AI agents](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents): context rot, compaction, just-in-time retrieval, notes, subagents.
- [Effective harnesses for long-running agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents): failure modes across sessions and the feature list approach.
- [Writing effective tools for agents](https://www.anthropic.com/research/writing-tools-for-agents): tool selection, response limits, error messages.
- [Deep Agents overview](https://docs.langchain.com/oss/python/deepagents/overview): planning opt-in, skills, filesystem permission semantics.
- [GRAPH_RECURSION_LIMIT](https://docs.langchain.com/oss/python/langgraph/errors/GRAPH_RECURSION_LIMIT): the LangGraph step limit.
- [MCP specification: Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools): deterministic ordering, execution errors, untrusted annotations, human in the loop.
- [The lethal trifecta for AI agents](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/): prompt injection and the dangerous combination of capabilities.
- [Semantic conventions for GenAI agent spans](https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/gen-ai-agent-spans.md): agent and planning spans, Development status.
- [Semantic conventions for GenAI client spans](https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/gen-ai-spans.md): tool execution, token attributes, opt-in content capture.
