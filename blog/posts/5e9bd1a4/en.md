Your agent has read forty files, run the tests twice and pasted three long logs into its own history. Its answers are getting worse. The obvious fix is to hand parts of the job to helpers. Sometimes that works very well. Sometimes you end up paying several times more for a result in which the pieces do not fit together.

A few terms first. An **agent** is a language model that uses tools in a loop until a task is done. Its **context window** is everything it can see at once: instructions, conversation, tool results. A **token** is the unit that text is measured and billed in. A **subagent** is a second agent that the first one (often called the **orchestrator**) starts for a piece of work, with its own context window, and that usually hands back only a final report. A **multi-agent system** is any design built from several of these.

## The disagreement, and where it stands

In June 2025, two engineering posts appeared a day apart with what looked like opposite advice.

Anthropic described the [multi-agent system behind its Research feature](https://www.anthropic.com/research/multi-agent-research-system): a lead agent plans, then starts several subagents that search in parallel. On Anthropic's internal research evaluation, Claude Opus 4 leading Claude Sonnet 4 subagents beat a single Opus 4 agent by 90.2%.

Cognition, the company behind the coding agent Devin, published [Don't Build Multi-Agents](https://cognition.com/blog/dont-build-multi-agents). Its argument rests on two principles: share context, including full traces of what was done, and remember that actions carry implicit decisions, so that two agents acting separately will make conflicting ones. Its example: ask two subagents to build a Flappy Bird clone, one the background and one the bird, and you can get two visual styles that do not match.

The two positions are closer than the titles suggest. Harrison Chase of LangChain [pointed out](https://www.langchain.com/blog/how-and-when-to-build-multi-agent-systems) that research is mostly reading and coding involves a lot of writing, and that reading parallelizes far better than writing. Anthropic's own post said that domains where all agents need the same context, or with many dependencies between agents, were not a good fit, and named most coding tasks as an example.

In April 2026, Cognition [came back to the subject](https://cognition.com/blog/multi-agents-working). It still considers swarms of parallel writers a bad bet, but reports patterns that work in production, all with one shape: several agents contribute intelligence, while **writes stay single-threaded**. In other words, only one agent changes things.

Then, in October 2026, Anthropic published a post on [folding subagents back into the main loop](https://claude.com/resources/articles/building-agents-when-to-fold-subagents-into-your-main-agent-loop). Across several enterprise deployments, it reports, a single agent with skills (instructions loaded only when needed) frequently beat subagent designs on quality, often with lower cost and latency. These are a vendor's account of its customer work, without the underlying data, but the direction is clear: nobody credible is saying "always split". The question is which split, for which task.

## Where splitting helps

### Keeping noise out of the main context

This is the most dependable reason. Running a test suite, searching a codebase or reading documentation produces a lot of text that you will never look at again. A subagent reads all of it and returns a paragraph.

The [Claude Code documentation](https://code.claude.com/docs/en/sub-agents) puts it as a rule of thumb: use a subagent when a side task would flood your main conversation with material you will not reference again. Anthropic's [guide to multi-agent systems](https://claude.com/resources/articles/building-multi-agent-systems-when-and-how-to-use-them) adds that isolation pays off most when the subtask produces a large volume of mostly irrelevant content (it suggests more than 1,000 tokens) and you can state clearly what should be extracted.

### Covering independent directions at once

If a question breaks into parts that do not depend on each other, parallel subagents can pursue them simultaneously, each with a full window. Anthropic's example was finding all board members of the Information Technology companies in the S&P 500: the multi-agent system divided the list and found the answers, while the single agent failed with slow sequential searches.

Be careful about what you expect to gain. The same team reports that running subagents and tools in parallel, instead of one after another, cut research time by up to 90% on complex queries. But Anthropic's later guide warns that compared with a single agent, multi-agent systems often take longer overall, because they do much more total work. It describes the main benefit as thoroughness, not speed.

### A second pair of eyes with a clean context

A reviewer that did not write the code is not carrying the author's assumptions or hours of accumulated history. Cognition says its review agent finds an average of two bugs per pull request, about 58% of them severe, on code written by Devin, and that it works best when the two agents share no context beforehand. The author still needs to filter the findings using what it knows about the user's instructions, or the two can loop or drift out of scope. These are the company's own numbers about its own product.

Verification has a known weakness: the verifier runs a test or two, sees them pass and declares success. Anthropic calls this the early victory problem, and recommends concrete criteria, such as running the complete suite, and tests of inputs that should fail.

### Separating tools and instructions

A subagent can have fewer tools, restricted permissions, a different model or a system prompt that would conflict with the main one. A read-only researcher that cannot edit files is a real safety property. Before splitting only because you have many tools, though, check whether loading tool definitions on demand solves the problem.

## Where it hurts

### Decisions made in separate rooms

A subagent starts, by default, knowing very little. In Claude Code, a fresh subagent does not see the conversation history or the files the main agent has already read. In LangChain's [Deep Agents](https://docs.langchain.com/oss/python/deepagents/subagents), an isolated subagent sees only the task description. Every choice that was not written into that description gets made again, possibly differently.

Splitting by job title makes this worse: one agent plans, another implements, a third tests. Each handoff loses information. Anthropic calls it a telephone game and reports an experiment with this kind of role split in which the subagents spent more tokens coordinating than working. Its advice is to divide by **context**, not by type of work: the agent that writes a feature should also write its tests.

### Failures that come from the design itself

The paper [Why Do Multi-Agent LLM Systems Fail?](https://arxiv.org/abs/2503.13657) analyzed more than 1,600 execution traces from seven open-source frameworks and defined 14 failure modes in three groups: system design, misalignment between agents, and task verification. Failure rates across those systems ranged from 41% to 86.7%.

Some of the most frequent modes are mundane:

| Failure mode | Share of observed failures |
|---|---|
| Repeating steps already done | 15.7% |
| Reasoning says one thing, action does another | 13.2% |
| Not knowing the task is finished | 12.4% |
| Ignoring the task specification | 11.8% |
| Incorrect verification | 9.1% |
| No or incomplete verification | 8.2% |
| Not asking for clarification | 6.8% |

The systems studied mostly ran on GPT-4 class and Claude 3 models, so do not read the rates as predictions for your setup. The list is still a useful review checklist. Better design helped but did not solve everything: in one case study, clearer role specifications raised success by 9.4%, and the authors say completion rates remained low after their fixes.

### Controlled comparisons

[Towards a Science of Scaling Agent Systems](https://arxiv.org/html/2512.08296v3), by researchers at Google and MIT, compared a single agent with four multi-agent layouts over 260 configurations, using the same prompts and tools. Results depended heavily on the task:

- On a decomposable financial analysis task, the best coordinated design improved performance by 80.8% over a single agent.
- On sequential planning, every multi-agent variant did worse, by 39% to 70%.
- Adding agents tended to stop paying off once the single agent already scored above roughly 45%.
- When agents worked independently with no one checking, errors were amplified 17.2 times; with a central orchestrator reviewing results, 4.4 times.

The 45% figure comes from their benchmarks and their regression model, which explains only part of the variation. Treat it as a warning to measure your single-agent baseline first, not as a constant.

A second study, [by Dat Tran and Douwe Kiela](https://arxiv.org/html/2604.02460v2), asks what happens when both designs get the same reasoning budget. On multi-step factual questions, a single agent matched or beat five multi-agent designs. The multi-agent pipeline pulled ahead when the context given to the model was heavily corrupted. The authors suggest that many reported multi-agent gains come from extra computation. Their tasks did not involve tools or long sessions, so this does not settle the case for research or coding agents.

That objection is worth holding next to Anthropic's own analysis: on the BrowseComp browsing benchmark, token usage alone explained 80% of the variance in performance. Part of what subagents buy is simply permission to spend more.

## What it costs

These figures use different baselines, so do not add or compare them directly.

| Source | Finding | Compared with |
|---|---|---|
| Anthropic, June 2025 | Agents use about 4× the tokens | A chat interaction |
| Anthropic, June 2025 | Multi-agent systems use about 15× | A chat interaction |
| Anthropic's multi-agent guide | 3× to 10× more tokens | A single agent on equivalent tasks |
| Scaling study | 58% to 515% coordination overhead, depending on layout | A single agent |

The overhead comes from repeating context for each agent, from messages between agents and from summarizing results. There are also costs that no table shows: more prompts to maintain, more places to fail, and harder debugging. And subagent reports are not free for the parent: many detailed reports can fill the very context you meant to protect.

So measure **tokens and seconds per successful task**, not per call. A design that costs five times more is fine if the task is worth it and a single agent cannot do it, and wasteful otherwise.

## How to write a delegation brief

The brief is often the only thing the subagent knows. Anthropic's first research prototypes used short instructions such as "research the semiconductor shortage". One subagent looked at the 2021 automotive chip crisis while two others duplicated each other on 2025 supply chains.

A good brief answers these questions:

1. **Goal and purpose.** What should be found or done, and what will the answer be used for?
2. **What is already known.** Facts established, decisions taken, dead ends already tried.
3. **Boundaries.** What is out of scope, what others are covering, what must not be modified.
4. **Tools and sources.** Where to look, and what to trust.
5. **Effort.** A rough budget and a stop condition. Anthropic's research prompts suggest, for example, one agent with 3 to 10 tool calls for simple fact-finding and 2 to 4 subagents with 10 to 15 calls each for direct comparisons.
6. **Output.** Format and length. Deep Agents' examples ask for summaries under 300 or 500 words, without raw data.
7. **Uncertainty.** What to do when something is missing or ambiguous.

An illustrative example:

```text
Goal: find why the export job times out for large accounts.
I will use your answer to decide between changing the query and adding pagination.

Already known:
- The timeout happens only above roughly 10,000 rows.
- The network and the client timeout have been ruled out. Do not recheck them.

Scope: read the export module and the queries it calls. Do not edit any file.
Another agent is reviewing the frontend; ignore it.

Stop when you can point to a cause with evidence, or after 15 tool calls.

Report, in under 300 words:
- the most likely cause, with file and line
- what you verified and what you only infer
- anything you found that contradicts the facts above
If you cannot find a cause, say so. Do not guess.
```

Two details matter. Asking to separate what was verified from what was inferred gives the orchestrator something it can check. And asking for contradictions gives the subagent a way to tell you that your brief is wrong.

Do not overcorrect into a script. Cognition reports that managing agents tended to be overly prescriptive, which backfires when the manager does not know the codebase well, and that they assumed their child agents shared their state. State the goal and the constraints firmly; prescribe steps only where you have verified them.

When the background is too large to summarize, some tools offer a **fork**: a subagent that inherits the whole conversation. Claude Code and Deep Agents (in beta as of December 2026) both support this. You give up the clean context, but you stop losing information at the handoff. A fork is therefore a poor independent reviewer.

## Deciding

Work down this list:

1. **Have you tried one agent with a good prompt and good tools?** If not, start there and record its success rate, cost and latency.
2. **Is there a specific, observed problem?** Context filling with irrelevant output, independent parts that could run in parallel, conflicting instructions, or a need for independent review. If you cannot name it, stay single.
3. **Can the piece be done without the rest of the conversation?** If it needs constant back-and-forth, or planning, implementing and testing share the same knowledge, keep it together.
4. **Does it only read?** Good candidate. If several agents would write to the same thing, redesign so that one writes.
5. **Can the result be checked?** A file and line, a passing test, a source link. A report nobody can verify moves errors up a level.
6. **Is the task worth the extra tokens?**

Common mistakes: giving each team or topic its own subagent, so the architecture mirrors the org chart; delegating a one-step lookup; spawning many agents for a simple question; and forwarding a subagent's claims to the user unchecked.

Then test the change. Anthropic found that about 20 queries representing real usage were enough to see large effects early on, and its later post suggests even 10 good examples as a start. Run each task more than once: in one test described there, merging two agents broke a process in only one run out of two. Compare which tasks flipped, not only the average.

## What nobody knows yet

The evidence ages quickly. Models in the older failure studies are behind current ones, and both Anthropic and Cognition say the boundary moves as models improve. Controlled studies cover a limited set of benchmarks; vendor reports are based on their own products and data. No published rule will tell you the right number of agents for your task.

What you can rely on is narrower and more practical. Split to keep noise out, to cover truly independent ground, or to get a fresh look. Keep decisions and writing in one place. Write the brief as if the reader has seen nothing, because by default it has not. And keep the subagent only if your own evaluation says it earns its cost.

## Sources

- [How we built our multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system): the orchestrator design, the 90.2% result, token multipliers, delegation failures, effort rules and small-sample evaluation.
- [Don't Build Multi-Agents](https://cognition.com/blog/dont-build-multi-agents): the two context principles and the Flappy Bird example.
- [Multi-Agents: What's Actually Working](https://cognition.com/blog/multi-agents-working): single-threaded writes, the review loop figures and the problems with managing agents.
- [How and when to build multi-agent systems](https://www.langchain.com/blog/how-and-when-to-build-multi-agent-systems): the comparison between reading and writing tasks.
- [Building multi-agent systems: When and how to use them](https://claude.com/resources/articles/building-multi-agent-systems-when-and-how-to-use-them): the three situations for splitting, 3 to 10 times token use, context-centric decomposition and verifier pitfalls.
- [Building agents: When to fold subagents into your main agent loop](https://claude.com/resources/articles/building-agents-when-to-fold-subagents-into-your-main-agent-loop): single agent with skills versus subagents, and how to test a merge.
- [Why Do Multi-Agent LLM Systems Fail?](https://arxiv.org/abs/2503.13657): the failure taxonomy, frequencies, failure rates and interventions.
- [Towards a Science of Scaling Agent Systems](https://arxiv.org/html/2512.08296v3): the controlled comparison, task-dependent results, error amplification and overhead.
- [Single-Agent LLMs Outperform Multi-Agent Systems on Multi-Hop Reasoning Under Equal Thinking Token Budgets](https://arxiv.org/html/2604.02460v2): the equal-budget comparison and its limits.
- [Create custom subagents, Claude Code Docs](https://code.claude.com/docs/en/sub-agents): what a subagent receives, when to use one, and forks.
- [Subagents, Deep Agents documentation](https://docs.langchain.com/oss/python/deepagents/subagents): context isolation, fork mode and concise return formats.
