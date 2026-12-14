You built an agent, it works, and then the invoice arrives. One question from a user turned into ten, twenty or fifty requests to the model, and you cannot say which part of that was expensive. This article explains where the money goes, works through one example with real prices, and lists what you can change, in the order that usually makes sense.

All prices below come from Anthropic's official pages, read on 14 December 2026. They change often, so treat them as inputs to redo, not as constants.

## What you actually pay for

A **token** is a piece of text that a model processes, often a word fragment. Providers bill per million tokens, with one price for **input** (everything you send) and a higher one for **output** (everything the model writes).

An **agent** is a model that works in a loop: it reads the conversation, asks to run a tool (a search, a file read, a database query), your code runs it, the result is added to the conversation, and the model is called again. This repeats until the task is done.

Input is more than the user's question. On each call it includes:

- the system prompt (your standing instructions);
- the definitions of every tool: names, descriptions and parameter schemas;
- all previous messages, tool requests and tool results.

Tools carry a fixed overhead too. Anthropic adds a system prompt that enables tool use, 286 tokens on Claude Sonnet 5.5, Opus 5.5 and Haiku 5.5, before you count your own definitions. Some server-side tools also have their own fee: web search costs $10 per 1,000 searches, plus the tokens of the results.

Token counts also depend on the model. Anthropic says that Claude 4.7 and later use a tokenizer that produces about 30% more tokens for the same text than earlier ones, although the exact figure varies with the content. A comparison of price per token between two model generations is therefore not a comparison of price per task.

## Why loops multiply input cost

The model keeps no memory between calls. Your code sends the history again every time. If each step adds roughly the same amount of text, the prompt grows step by step, and the total you pay for grows roughly with the square of the number of steps.

Take an agent with these assumptions, which are illustrative and not measured:

- 8,000 tokens at the start (system prompt, tools and task);
- each step, the model writes 300 tokens and the tool returns 2,000;
- 10 model calls, the last one writing a 1,000-token answer.

The first call sends 8,000 tokens. The second sends 10,300. The tenth sends 28,700. Added up, the ten calls send **183,500 input tokens** and produce 3,700 output tokens. The final context holds 28,700 tokens, but you paid to send more than six times that.

Double the number of calls to 20 and input goes to 597,000 tokens, 3.25 times as much.

This matches what researchers see. A study of coding agents (arXiv 2604.22750, version of December 2026) found that input tokens account for most of the consumption, that on the same task the most expensive run typically uses twice the tokens of the cheapest, and that spending more tokens does not guarantee better accuracy. Anthropic reported that in its own data agents typically used about 4 times more tokens than chat, and multi-agent systems (one model coordinating several others) about 15 times more.

## The worked example

Claude Sonnet 5.5 prices, per million tokens, on 14 December 2026:

| Item | Price (USD) |
| --- | --- |
| Input | 2.00 |
| Cache write, 5 minutes | 2.50 |
| Cache read | 0.10 |
| Output | 10.00 |

Without any optimization:

- input: 183,500 × $2 / 1,000,000 = $0.367;
- output: 3,700 × $10 / 1,000,000 = $0.037;
- **total: $0.404 per task**.

At 1,000 tasks a day that is $404 a day. Input is 91% of the bill.

## Prompt caching

**Prompt caching** lets the provider reuse the processing of the beginning of a prompt that it has already seen. You pay a bit more to store it and much less to read it back.

On the Claude API, a 5-minute cache write costs 1.25 times the input price and a 1-hour write costs 2 times. A read costs 0.1 times on most models, but 0.05 times on Sonnet 5.5 and Opus 5.5. The simplest way to turn it on is one field at the top of the request:

```python
response = client.messages.create(
    model="claude-sonnet-5-5",
    max_tokens=1024,
    cache_control={"type": "ephemeral"},  # automatic caching
    system=SYSTEM_PROMPT,
    tools=TOOLS,
    messages=messages,
)
```

In the example, the first call writes 8,000 tokens to the cache. Each of the next nine reads what the previous call stored and writes only the 2,300 new tokens. In total: 28,700 tokens written and 154,800 read.

- writes: 28,700 × $2.50 / 1,000,000 = $0.07175;
- reads: 154,800 × $0.10 / 1,000,000 = $0.01548;
- output: $0.037;
- **total: $0.124 per task, 69% less**.

Output is now 30% of the bill, up from 9%. In the study above, output was only 1% to 5% of tokens but, under the OpenHands agent framework, 26% of dollars, and the same Sonnet 5 runs would have cost 5.5 times as much without cache discounts.

### How to break the cache without noticing

The cache matches an exact **prefix**: the request from the start, in the order tools, system prompt, messages. Change one thing early and everything after it is recomputed.

Suppose you put the current time at the top of the system prompt. Every call then writes the whole prompt again and never reads it:

- 183,500 × $2.50 / 1,000,000 + $0.037 = **$0.496 per task**.

That is 23% *more* than not caching at all.

Check these points:

- **Keep variable content at the end.** Timestamps, user names and request IDs go after the stable part.
- **Do not edit tools mid-task.** Changing names, descriptions or parameters invalidates the whole cache.
- **Keep serialization stable.** Some languages reorder JSON keys, which changes the prefix.
- **Mind the clock.** The default lifetime is 5 minutes, counted from the start of the request that wrote or read the entry. Each use refreshes it. If a tool or a human approval takes longer, look at the 1-hour option.
- **Mind the minimum.** Short prompts are not cached: the floor is 512 tokens on Sonnet 5.5 and Haiku 5.5, and 4,096 on Haiku 4.5.
- **Parallel calls.** An entry is only available after the first response starts. Send one request, then fan out.
- **Very long turns.** The lookup walks back at most 20 content blocks from a breakpoint. If one turn adds more than that, set a second breakpoint.

Other providers work differently. OpenAI's documentation, for example, gives a 1,024-token minimum, a default lifetime of at least 30 minutes and a 1.25 times write price for GPT-5.6 and later, with cached input discounted by up to 95% depending on the model. Read the page for the model you use.

## Send less

Caching makes repeated text cheap. Not sending it is cheaper still.

In the example, suppose your tool returns 500 tokens per step instead of 2,000, because it filters rows, returns only the relevant section or paginates. Input drops to 116,000 tokens. The cost goes from $0.404 to $0.269 without cache, and from $0.124 to $0.085 with it.

This is worth checking because tool results can be large. Anthropic's pricing page estimates about 2,500 tokens for an average 10 kB web page and 25,000 for a 100 kB documentation page. One of those, fetched early, travels in every later call.

Practical steps:

- give each tool a result size limit and a way to ask for more;
- drop tools the agent does not use;
- ask for short answers when a short answer is enough, since output is the most expensive token;
- for research with many intermediate documents, consider a subagent that reads them and returns only a summary. Measure it, because subagents consume tokens of their own.

## Route easy requests to a small model

**Routing** means classifying a request first and sending it to the model that fits. Anthropic's guide on agents gives this exact case: easy, common questions to a smaller model, hard or unusual ones to a more capable one.

Claude Haiku 5.5 costs $0.10 per million input tokens and $0.50 per million output tokens for prompts up to 100,000 tokens. Above that, the whole request is billed at $0.50 and $2.50. The same 10-step task on Haiku 5.5, with cache, costs **$0.0070**, against $0.124 on Sonnet 5.5.

Now assume, again only as an illustration, 1,000 tasks a day, 70% sent to Haiku and 30% to Sonnet:

| Scenario | Cost per day (USD) |
| --- | --- |
| Everything on Sonnet 5.5, cached | 124.23 |
| Routed, with a small classifier call | 42.22 |
| Routed, and 10% of Haiku tasks redone on Sonnet | 50.91 |

The classifier is assumed to read 500 tokens and write 20 on Haiku, which costs about $0.06 for 1,000 tasks. The third row matters: a cheap model that fails and has to be redone is paid twice. Here routing still saves 59%, but that depends entirely on your failure rate, which only your own tests can tell you.

The research on this is encouraging but narrower than your case. The RouteLLM paper reports cost reductions of more than 2 times in certain cases without losing response quality, on standard benchmarks rather than tool-using loops. Do not assume the same number for a tool-using loop.

Before routing, build a small set of real tasks with a clear pass or fail, run it on both models and compare **cost per completed task**, not cost per call. Also avoid switching models in the middle of a task without measuring, since you may lose the cache you built.

## Batch what can wait

The **Batch API** processes requests asynchronously at a 50% discount on input and output. Anthropic says most batches finish in under an hour, but a batch can take up to 24 hours and requests that are not processed by then expire.

It fits work nobody is waiting for: nightly classification, bulk summaries, evaluation runs. For instance, 10,000 documents of 3,000 input and 300 output tokens each, on Haiku 5.5, cost $4.50 normally and $2.25 in a batch. On Sonnet 5.5, $90 and $45.

It fits agent loops poorly, because each step needs the previous result. The discount stacks with caching, but cache hits inside batches are best effort: Anthropic reports that users typically see between 30% and 98%.

## Set limits

Loops can run away: a tool that keeps failing, a model that keeps searching. Put limits at several levels.

1. **Per response:** `max_tokens` caps the output of one call.
2. **Per task:** cap model calls and tool calls. Anthropic notes that it is common to include stopping conditions such as a maximum number of iterations. LangChain, for example, ships a middleware for it:

```python
from langchain.agents.middleware import ModelCallLimitMiddleware

ModelCallLimitMiddleware(run_limit=15, exit_behavior="end")
```

3. **Per organization or workspace:** set a monthly spend limit in the console. When your own limit is reached, the Claude API rejects requests, so plan an alert before that point.

Choose the step limit from data. A cap that is too tight stops runs that would have succeeded, and you have paid for them anyway. Start by looking at how many calls your successful tasks use, then set the cap with some margin.

## Measure before and after

Every Claude API response has a `usage` block. With caching, `input_tokens` counts only what was neither read from nor written to the cache, so the total input is the sum of three fields.

```python
# USD per million tokens, Claude Sonnet 5.5, 14 December 2026
PRICE = {"input": 2.00, "write": 2.50, "read": 0.10, "output": 10.00}


def call_cost(usage):
    return (
        usage.input_tokens * PRICE["input"]
        + (usage.cache_creation_input_tokens or 0) * PRICE["write"]
        + (usage.cache_read_input_tokens or 0) * PRICE["read"]
        + usage.output_tokens * PRICE["output"]
    ) / 1_000_000
```

This covers 5-minute writes only, and no batch, region or server-tool fees. Log it per call with a task ID, the model, the step number and whether the task succeeded. Then look at:

- cost per completed task, median and the expensive tail;
- model calls per task;
- share of input read from cache (near zero means something is breaking it);
- which tool returns the most tokens.

To estimate before sending, the token counting endpoint is free, with its own rate limits. It returns an estimate and does not apply caching logic.

## Where to start

1. Log cost per task.
2. Turn on caching and confirm that reads appear.
3. Shrink the largest tool results.
4. Add step and spend limits.
5. Test a smaller model on your own tasks, then route.
6. Move offline work to batch.

The limits of this advice are clear. The example assumes regular steps, a warm cache and no retries, and real runs are irregular: the same task can cost twice as much on a second attempt. Use the arithmetic to see which lever matters, and your logs to know how much it saves.

## Sources

- [Pricing, Claude Platform Docs](https://platform.claude.com/docs/en/about-claude/pricing): model, cache, batch and web search prices, tool overhead, tokenizer note, long-prompt pricing, page size estimates.
- [Prompt caching, Claude Platform Docs](https://platform.claude.com/docs/en/build-with-claude/prompt-caching): automatic caching, lifetime, minimum lengths, invalidation, lookback window, usage fields.
- [Batch processing, Claude Platform Docs](https://platform.claude.com/docs/en/build-with-claude/batch-processing): discount, timing, expiry and cache hit rates in batches.
- [Token counting, Claude Platform Docs](https://platform.claude.com/docs/en/build-with-claude/token-counting): free endpoint, estimates, no caching logic.
- [Rate limits, Claude Platform Docs](https://platform.claude.com/docs/en/api/rate-limits): spend limits for organizations and workspaces.
- [Building effective agents, Anthropic](https://www.anthropic.com/research/building-effective-agents): routing and stopping conditions.
- [How we built our multi-agent research system, Anthropic](https://www.anthropic.com/research/multi-agent-research-system): token use of agents and multi-agent systems compared with chat.
- [How Do AI Agents Spend Your Money?, arXiv 2604.22750](https://arxiv.org/html/2604.22750v4): input dominance, run-to-run variation, output share and the effect of caching.
- [RouteLLM: Learning to Route LLMs with Preference Data, arXiv 2406.18665](https://arxiv.org/abs/2406.18665): cost savings from routing between two models.
- [Prompt caching, OpenAI API](https://developers.openai.com/api/docs/guides/prompt-caching): how another provider prices and keeps cached prompts.
- [Prebuilt middleware, LangChain docs](https://docs.langchain.com/oss/python/langchain/middleware/built-in): model and tool call limits.
