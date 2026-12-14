Your agent did well for the first ten steps. By step forty it reads the same file again, forgets a constraint you stated at the start and answers from a search result it should have ignored. The context window never filled up. A larger one would probably not have saved you either.

The context window is everything the model receives when it produces a response: instructions, tool descriptions, conversation history, documents and tool results. It is measured in tokens, which are chunks of text, often shorter than a word. Context engineering is the work of deciding, at every model call, which tokens deserve to be there. Anthropic's applied AI team puts the goal as finding the smallest possible set of high-signal tokens that makes the outcome you want more likely.

## Why more context can make answers worse

### Position can matter

In 2023, Nelson Liu and colleagues published "Lost in the Middle". They tested multi-document question answering and key-value retrieval and moved the relevant information around inside the input. Performance was often highest when it sat at the beginning or the end, and dropped significantly when it sat in the middle, even for models built for long contexts.

### Length matters on its own

In July 2025, Chroma published "Context Rot", a study of 18 models from Anthropic, OpenAI, Google and Alibaba. The authors kept the task fixed and changed only the input length. Their main findings:

- Performance consistently degraded as the input grew, even on simple tasks.
- The less the question resembled the sentence holding the answer, the faster the decline.
- Distractors (text on the same topic that does not answer the question) hurt. A single one already lowered results, and the effect grew with input length.
- Oddly, models did better when the filler text had its sentences shuffled than when it flowed logically. The authors do not explain why.
- On a conversational memory benchmark, every model did much better with a focused prompt of about 300 tokens holding only the relevant parts than with the full history of about 113,000 tokens.

One detail should keep you from turning any of this into a law: in Chroma's needle-in-a-haystack experiment (find one planted sentence in a long text), the position of that sentence made no notable difference across 11 positions. Position effects depend on the task and the model.

### What to do about position anyway

Anthropic's prompting guide for Claude recommends, for inputs of 20,000 tokens or more, putting long documents near the top and your question and instructions after them. It also suggests wrapping each document in tags with its source, and asking the model to quote the relevant passages before doing the task. Treat this as a sensible default for those models and test it on yours.

## Decide what gets in

A useful test for every block of text is: what would go wrong if I removed it? If you cannot answer, remove it and measure.

| Component | Keep | Leave out |
| --- | --- | --- |
| System prompt | Goal, constraints, output format, heuristics for judgment calls | Long if-this-then-that scripts, rules for cases you never observed |
| Tools | A small set where a human can tell which one applies | Overlapping tools, one wrapper per API endpoint |
| Examples | A few varied, representative ones | A long list of edge cases |
| Retrieved documents | The passages that bear on the current step | Whole files "just in case", near-duplicates, outdated versions |
| History | Decisions, open problems, recent turns | Raw results of old tool calls that were already used |

Anthropic warns against two opposite failures in system prompts: brittle hardcoded logic on one side, and vague advice that assumes shared context on the other. Minimal does not mean short. The model needs enough information to behave as you expect. Start lean and add instructions for the failures you actually see.

## Tool definitions are context too

Every tool you connect costs tokens before the first user message. In a November 2025 post, Anthropic described a setup with five MCP servers (MCP, the Model Context Protocol, is a standard for plugging tools into models): 58 tools took about 55,000 tokens. The company says it has seen definitions reach 134,000 tokens before optimization.

One answer is to load tools on demand. In Anthropic's example, a tool that searches the tool catalog brought the context used before any work from about 77,000 tokens to about 8,700. The price is an extra search step.

There is a tension here. The team behind the Manus agent advises against adding or removing tools in the middle of a task: definitions sit near the start of the prompt, so changing them invalidates the cache (the provider's reuse of an already processed prompt beginning), and old turns may mention tools that no longer exist. Anthropic says its tool search keeps the cache because deferred tools are not in the initial prompt. If you build your own dynamic loading, check which of the two situations you are in.

## Make tool outputs small

In an agent, tool results pile up fast, and one careless call can dump a whole log or table into the window. Anthropic's guide to writing tools suggests:

- Pagination, range selection, filtering and truncation, with sensible defaults. Claude Code limits tool responses to 25,000 tokens by default.
- A search tool instead of a list tool: `search_logs` that returns matching lines with some surrounding context, not `read_logs`.
- Readable names instead of cryptic identifiers, dropping technical fields the model will not use.
- A `response_format` option with concise and detailed modes. In their Slack example, the detailed response took 206 tokens and the concise one 72.
- A truncation or error message that says what to do next, such as using a filter or a smaller range.

Here is a small wrapper that applies the idea to any tool. It keeps the full output on disk and gives the model a preview. It assumes the agent also has a tool to search or read parts of a file.

```python
import hashlib
from pathlib import Path

MAX_CHARS = 8_000  # placeholder: tune it with your own evaluation
SPILL_DIR = Path("tool_outputs")


def fit_for_context(tool_name: str, output: str) -> str:
    """Return small outputs unchanged; save large ones and return a preview."""
    if len(output) <= MAX_CHARS:
        return output
    SPILL_DIR.mkdir(exist_ok=True)
    digest = hashlib.sha256(output.encode("utf-8")).hexdigest()[:12]
    path = SPILL_DIR / f"{tool_name}-{digest}.txt"
    path.write_text(output, encoding="utf-8")
    half = MAX_CHARS // 2
    omitted = len(output) - 2 * half
    return (
        f"{output[:half]}\n\n"
        f"[{omitted} characters omitted. Full output saved to {path}. "
        "Search it or read a line range instead of loading it all.]\n\n"
        f"{output[-half:]}"
    )
```

## Fetch information when it is needed

The traditional pattern in retrieval-augmented generation (RAG) is to search before the model runs and paste the best chunks into the prompt. The alternative is just-in-time retrieval: the agent holds lightweight references, such as file paths, saved queries and links, and loads content through tools when a step calls for it.

Anthropic describes Claude Code doing this with data analysis: it writes targeted queries and uses commands such as `head` and `tail` without ever loading the full data. Names and folders also tell the agent what a file is for.

It has costs. Exploring at run time is slower than using precomputed results, and an agent without good tools and guidance can waste context chasing dead ends. A hybrid often works: put the few things every task needs up front (project conventions, the user's goal) and let the agent find the rest.

## Manage long runs

Three techniques help when a task outlasts a comfortable window: removing or summarizing old content, writing notes outside the window, and splitting the work.

### Clear old tool results first

Once a tool result from twenty steps ago has been used, the agent rarely needs the raw text again. Anthropic calls clearing it one of the safest, lightest forms of compaction.

The Claude API offers this as context editing, in beta at the time of writing (December 2026). By default it starts once input passes 100,000 tokens, keeps the 3 most recent tool use and result pairs, and replaces older results with a placeholder while leaving the calls visible. Clearing invalidates the cached prefix, so the `clear_at_least` option lets you require that enough tokens are removed to be worth it.

You can do the same in your own loop. This version assumes each tool result is a message with the role `tool`; adapt it to your provider's format.

```python
def mask_old_tool_results(messages: list[dict], keep_last: int = 10) -> list[dict]:
    tool_positions = [i for i, m in enumerate(messages) if m["role"] == "tool"]
    old = set(tool_positions[:-keep_last] if keep_last else tool_positions)
    return [
        {**m, "content": "[old tool result removed; call the tool again if needed]"}
        if i in old else m
        for i, m in enumerate(messages)
    ]
```

### Summarize with care

Compaction, in the narrow sense, means replacing older turns with a summary written by a model and continuing from there. Anthropic says Claude Code preserves architectural decisions, unresolved bugs and implementation details while discarding redundant outputs. Their advice for writing the summary prompt: first make sure it captures everything relevant from real agent traces, then trim what is superfluous. A detail that looks minor now may matter later.

Summaries are not automatically better than simple removal. A 2025 study from JetBrains researchers and coauthors, "The Complexity Trap", compared the two on SWE-bench Verified, a benchmark of software engineering tasks, with five model configurations:

- Masking old observations (tool output, file contents) cut cost by about half compared with letting context grow, while matching or slightly exceeding the solve rate of LLM summaries.
- With Qwen3-Coder 480B, the solve rate was 53.4% with no management, 54.8% with masking and 53.8% with summaries. Cost per task was 1.29, 0.61 and 0.64 dollars.
- Summaries sometimes made agents run longer. With Gemini 2.5 Flash, the average was 52 turns against 44 with masking.
- It was not free everywhere. With Gemini 2.5 Flash in thinking mode, the solve rate fell from 40.4% with full context to 36.4% with masking and 31.4% with summaries.
- The number of recent observations to keep had to be tuned for each agent framework.

The results are about coding agents, where tool output dominates the window. A long conversation with a person is a different case.

Anthropic reports its own numbers for clearing: on an internal agentic search evaluation, context editing improved performance by 29%, and 39% when combined with a memory tool. In a 100-turn web search evaluation it reduced token use by 84%. These are vendor tests that you cannot reproduce, so read them as a reason to try, not a forecast.

### Take notes outside the window

Note taking means the agent writes important state to a file and reads it back later. A simple template:

```markdown
# Task notes
## Goal and hard constraints
## Decisions made (and why)
## Done
## Next step
## Open problems
## Useful references (paths, URLs, queries)
```

Several patterns from practice:

- For work spread over many sessions, Anthropic had agents keep a progress file and commit to git, and tracked features in a JSON file, which the model was less likely to overwrite by mistake than Markdown.
- Manus keeps rewriting a to-do file as it works. Besides storing state, this repeats the goals at the end of the context, where they are less likely to be lost.
- Make removal reversible. Manus drops a web page's content only if the URL stays, or a document only if its path stays.

Notes are also a place where things can go wrong. If you implement a memory tool, Anthropic's documentation asks you to block paths that escape the memory directory, and suggests filtering sensitive data, capping file sizes and expiring old entries.

### Split the work

A subagent is a second model call chain with its own clean window. It reads dozens of pages or files and returns only a condensed result, often 1,000 to 2,000 tokens in Anthropic's description. The main agent never sees the noise.

The cost is real: in Anthropic's data, agents used about 4 times more tokens than chats, and multi-agent systems about 15 times more. It pays off for tasks that split into independent parts, such as broad research. It fits poorly when every part needs the same context or depends heavily on the others, which the company says is true of much coding work.

## Do not clean up too much

Two habits can backfire.

**Rewriting the beginning of the prompt.** Manus reports an average ratio of input to output tokens of about 100 to 1, and quotes (July 2025) Claude Sonnet prices of 0.30 dollars per million cached input tokens against 3 dollars uncached. A timestamp with seconds at the top of the system prompt is enough to break reuse. Keep the prefix stable and append to the end. Clearing old content breaks this on purpose, so do it in worthwhile batches.

**Erasing failures.** Manus keeps failed actions and error messages in context, because the model uses them to avoid repeating the mistake. Compress an error if it is huge, but do not pretend it never happened.

## A practical checklist

1. Log what the model actually receives at each call, with token counts per component.
2. Build a small set of real tasks with checkable results before changing anything.
3. Read the system prompt and delete what no observed failure justifies.
4. Count the tokens your tool definitions take. Merge overlapping tools or load them on demand.
5. Give every tool a default limit, filters and a helpful truncation message.
6. Keep references (paths, IDs, URLs) instead of full contents where the agent can reload them.
7. Clear old tool results before reaching for summaries.
8. If you summarize, check on real traces that constraints, decisions and open problems survive.
9. For long tasks, require a notes file that would let a fresh agent continue.
10. Keep the prompt prefix stable and watch your cache hit rate.
11. After each change, rerun the tasks and compare success rate, cost and number of turns.

## What we do not know

The studies above tested specific models on specific tasks, and several of those models have since been succeeded by newer ones. The direction (irrelevant text is not free) is well supported; the point at which your model starts to degrade is something only your own evaluation can tell you. There is no universal safe length, compaction threshold or number of turns to keep. Even the cause of the degradation is open: Chroma states that its report does not explain the mechanism.

## Sources

- [Effective context engineering for AI agents (Anthropic)](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents): definition and guiding principle, system prompts, tools, just-in-time retrieval, compaction, note taking and subagents.
- [Context Rot: How Increasing Input Tokens Impacts LLM Performance (Chroma)](https://www.trychroma.com/research/context-rot): the 18-model experiments on length, similarity, distractors, position and conversational memory, and its limitations.
- [Lost in the Middle: How Language Models Use Long Contexts (Liu et al.)](https://arxiv.org/abs/2307.03172): the effect of where relevant information sits.
- [Prompting best practices (Claude Platform Docs)](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices): document placement, tags and quoting.
- [Writing effective tools for agents (Anthropic)](https://www.anthropic.com/engineering/writing-tools-for-agents): response limits, search tools, concise and detailed formats, truncation messages.
- [Introducing advanced tool use (Anthropic)](https://www.anthropic.com/engineering/advanced-tool-use): token cost of tool definitions and loading tools on demand.
- [Context editing (Claude Platform Docs)](https://platform.claude.com/docs/en/build-with-claude/context-editing): tool result clearing, defaults and cache effects.
- [Managing context on the Claude Developer Platform](https://claude.com/blog/context-management): internal evaluation figures for context editing and memory.
- [The Complexity Trap (Lindenbauer et al.)](https://arxiv.org/html/2508.21433v3): observation masking against LLM summarization.
- [Context Engineering for AI Agents: Lessons from Building Manus](https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus): cache stability, files as context, to-do recitation, keeping errors.
- [Effective harnesses for long-running agents (Anthropic)](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents): progress files and feature lists across sessions.
- [Memory tool (Claude Platform Docs)](https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool): path protection, sensitive data, file size and expiry.
- [How we built our multi-agent research system (Anthropic)](https://www.anthropic.com/engineering/multi-agent-research-system): token cost of agents and multi-agent systems and where they fit.
