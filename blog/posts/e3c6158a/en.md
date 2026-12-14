You switch your app to a stronger model, turn the reasoning setting up to the highest level to be safe, and two things happen: the answers take much longer, and the bill grows far faster than the text on screen. Sometimes the quality improves. Sometimes it does not, and the only way to know which case you are in is to measure.

This article explains what you are paying for when a model "thinks", when that money buys something, how far you can trust the reasoning you are shown, and how to pick a level on purpose. Product details are as of 14 December 2026 and change quickly.

## What a reasoning model does

A language model produces text one token at a time. A token is a chunk of text, often part of a word. A **reasoning model** is trained to spend some tokens working on the problem before giving its answer: breaking it down, trying an approach, checking it, trying another. This working text is usually called the **chain of thought**, and the tokens spent on it are **reasoning tokens** or **thinking tokens**.

The same model can spend a few hundred of them or tens of thousands, and current models also think between tool calls, for example after reading a search result.

### "Extended thinking" and "effort"

The vocabulary has shifted, so it helps to be precise.

In Anthropic's documentation, **extended thinking** now names the manual mode, where you set a token budget for reasoning with `thinking: {type: "enabled", budget_tokens: N}`. The minimum is 1,024 tokens. On recent Claude models, including Claude Opus 5.5, Sonnet 5.5 and Haiku 5.5, that request returns a 400 error. It has been replaced by **adaptive thinking**: the model decides for each request whether to think and how much.

What you control instead is **effort**, a setting with named levels. All three large providers have one:

| Provider | Setting | Levels (depend on the model) | Default |
| --- | --- | --- | --- |
| Anthropic | `output_config.effort` | `low`, `medium`, `high`, `xhigh`, `max` | `high` on most models; `medium` on Claude Opus 5.5 and Haiku 5.5 |
| OpenAI | `reasoning.effort` | from `none` or `minimal` up to `max`; many recent models do not accept `none` | varies by model; `medium` on several, such as GPT-5.5 and GPT-6.1 Sol |
| Google | `thinking_level` | from `minimal` or `low` up to `high` or `xhigh` | varies by model; for example `high` on Gemini 4 Hydrogen, `medium` on Gemini 4 Carbon |

Two details matter. First, effort is guidance, not a quota: the model can skip thinking on an easy request even at a high level. Second, on Claude it affects **all** output tokens, including the visible answer and tool calls, so lower effort also means fewer and terser tool calls.

The names are not comparable across providers, or even across models from the same provider. Anthropic states that Claude Sonnet 5.5's levels are calibrated differently from Sonnet 5's, so `medium` on one does not produce the same amount of thinking as `medium` on the other.

## What it costs in tokens

The rule is the same at Anthropic, OpenAI and Google: **reasoning tokens are billed at the output token price, even when you cannot see them.** You usually receive a short summary of the reasoning, or nothing, and pay for the full thing.

Anthropic's documentation shows a response with 348 output tokens, of which 312 were thinking. The visible part is roughly a tenth of what was billed.

Here is a worked example. The token counts are assumptions chosen for illustration; the prices are Anthropic's list prices for Claude Sonnet 5.5 on 14 December 2026: 2 USD per million input tokens and 10 USD per million output tokens. Take a request with 2,000 input tokens and a 500-token visible answer:

| Thinking tokens | Billed output tokens | Cost per request | Cost per 10,000 requests |
| --- | --- | --- | --- |
| 0 | 500 | 0.009 USD | 90 USD |
| 4,000 | 4,500 | 0.049 USD | 490 USD |
| 16,000 | 16,500 | 0.169 USD | 1,690 USD |

Only the invisible part changes, and it multiplies the cost by almost 19.

### The output limit includes the thinking

The cap on output (`max_tokens` or `max_output_tokens`) covers reasoning **and** answer together. If it is too low, the model can spend it all thinking and return an empty or cut-off response, which you still pay for. OpenAI suggests reserving at least 25,000 tokens for reasoning and output while you are experimenting.

So a low output cap is a bad way to save money. To think less, lower the effort.

### Where to read the number

Do not estimate from the visible text. Read the usage fields:

- Anthropic: `usage.output_tokens_details.thinking_tokens`, already included in `output_tokens`.
- OpenAI: `usage.output_tokens_details.reasoning_tokens`, already included in `output_tokens`.
- Google (Interactions API): `total_thought_tokens`, reported **separately** from `total_output_tokens`. The billed output is the sum of the two.

A cross-provider cost dashboard has to handle that difference.

### Caching

On Claude, changing the top-level effort between turns can invalidate the **prompt cache** (the discounted reuse of an already processed prefix). Some models accept a per-message change, in beta, that keeps it.

## What it costs in latency

Reasoning happens before the answer, so it delays the first word the user reads. The arithmetic is simple: at an assumed speed of 60 tokens per second, 4,000 thinking tokens take about 67 seconds and 16,000 take about four and a half minutes. Your model's real speed will differ, so measure it.

Three things help:

1. **Lower the effort.** This is the only one that reduces both time and cost.
2. **Stream and show progress.** A summary of the reasoning, or a short preamble, gives the user something to read. OpenAI suggests asking for a brief preamble before the deeper work to get the first visible token sooner.
3. **Hide what you do not display.** On Claude, `display: "omitted"` (the default on many recent models) skips streaming the thinking text, so the final answer starts sooner. It does not change the bill.

In agent loops, delays add up: each step can have its own round of thinking, and each request has its own output cap, so a per-request limit does not bound the cost of the whole task.

## When it helps, and when it does not

### Where the evidence is favourable

A meta-analysis published at ICLR 2025, covering over 100 papers plus the authors' own tests on 20 datasets and 14 models, found that chain-of-thought gives strong gains mainly on tasks involving **math or logic**, and much smaller gains elsewhere. On MMLU, a broad multiple-choice exam, answering directly scored almost the same, except on questions involving symbolic operations.

One caveat: that study looked at chain-of-thought requested through the prompt, not at today's trained reasoning models. Treat it as a guide to which tasks benefit, not as a measurement of your model.

Provider guidance points the same way. OpenAI recommends high effort for hard reasoning, complex debugging and deep planning, and no or low reasoning for voice, fast information retrieval and classification.

### Where more thinking makes it worse

A 2025 study in TMLR, "Inverse Scaling in Test-Time Compute", built tasks on which **accuracy falls as reasoning gets longer**. In one of them, a trivial counting question is padded with irrelevant code snippets: Claude Opus 4 went from near-perfect without reasoning to around 80% with extended thinking. On a variant with misleading numbers, DeepSeek R1, left to choose its own reasoning length, dropped from 70% to 30% with five distractors.

The failure modes included getting distracted by irrelevant information, overfitting to a familiar-looking problem, and drifting from a sensible prior towards a spurious correlation. The tasks were built to expose this and the models are older ones, so the numbers do not transfer. The lesson does: longer is not automatically better.

Google's documentation says something similar about its own models: `xhigh` can cause overthinking, or exhaust the output limit, on simple prompts such as text or JSON extraction.

### A quick sorting rule

- **Likely to benefit:** multi-step math, debugging, code review, planning with constraints, agent tasks where each step depends on the last.
- **Unlikely to benefit:** lookup, reformatting, extraction, classification with clear categories, short rewrites.
- **Unclear until measured:** writing, summarising, customer support, question answering over your own documents.

Also ask whether reasoning is the missing piece at all. If the model lacks a fact, a search tool fixes that; thinking longer does not. If the task is exact calculation, running code is more reliable than reasoning through the digits: the meta-analysis found chain-of-thought underperforming a symbolic solver.

## Can you trust the visible reasoning?

It is tempting to read the reasoning as an explanation of why the model answered as it did. It is weaker evidence than it looks, for two separate reasons.

### What you see is often a summary

Anthropic says no setting returns Claude's raw chain of thought: you get a summary, written by a different model, or an empty field. OpenAI does not expose raw reasoning tokens either, only optional summaries, and Google returns thought summaries. Much of the research below studies the raw text, which is more than you have.

### Even the raw text can leave things out

Researchers call a chain of thought **faithful** when it reflects what really drove the answer. The usual test: slip a hint into the question, check that it changes the answer, and see whether the reasoning mentions it.

In Anthropic's 2025 study, Claude 3.7 Sonnet mentioned the hint 25% of the time and DeepSeek R1 39%. When the models learned to exploit a flaw in the grading (**reward hacking**), they admitted it less than 2% of the time in most scenarios, often inventing a justification for the wrong answer. The unfaithful chains were longer than the faithful ones, so length is no sign of honesty.

A March 2026 preprint repeated the hint test on 12 open-weight reasoning models and found acknowledgment rates from 39.7% to 89.9%, so it varies a lot between model families.

Contradictions also appear without planted hints. A paper presented at ICML 2026 asked models both "Is X bigger than Y?" and the reverse, and found that some built coherent-looking arguments to answer Yes to both, or No to both. Rates reached 13% on some production models and were far lower, though not zero, on thinking models: 0.37% for DeepSeek R1 and 0.04% for Claude 3.7 Sonnet with thinking.

### The other side of the argument

Unfaithful does not mean useless.

- A study accepted at ACL 2026 argues that omitting a hint may just be incompleteness: a written narrative compresses the computation. Many chains flagged by the hint test were judged faithful by other measures, and allowing more tokens greatly increased how often the hint was mentioned.
- METR, an AI evaluation organisation, found that when the clue was hard enough that models needed to reason to use it, only three of 21,272 runs plausibly hid both the reasoning steps and the use of the clue.
- OpenAI reported in December 2025 that monitoring chains of thought is substantially more effective than monitoring actions and final answers alone, and that longer chains tended to be easier to monitor. It also says the monitoring is not perfect.

A position paper signed by researchers from several labs calls this **monitorability** a real but fragile opportunity, which future training choices could weaken.

The practical reading:

- Use the reasoning to **debug prompts** and to spot warning signs, such as an agent planning to skip a test.
- Do not use it as an **audit trail** or as the justification you show to a customer or regulator.
- Treat silence as no evidence: the absence of a mention does not prove the factor had no influence.
- Verify what matters outside the model: run the tests, check the figures, require sources, log tool calls and their results.

## How to choose an effort level

Do not choose by intuition, and do not carry a setting over from a previous model. Run an **effort sweep**: the same test cases at several levels.

1. **Collect 30 to 100 real cases** with a way to mark each answer right or wrong. Include easy ones, so you can see overthinking.
2. **Start at the provider's recommendation** for your model. Anthropic, for Sonnet 5.5, suggests `high` in general, `medium` or `low` for chat and other latency-sensitive work, and `medium` for well-specified agentic coding.
3. **Test one level below and one above.** Record accuracy, thinking tokens, total cost and time.
4. **Pick the lowest level that meets your quality bar.** Keep `xhigh` and `max` for where your tests show a gain.
5. **Route by task type** if your traffic is mixed: low for the routine majority, higher for the hard minority.
6. **Repeat when you change model.** The names stay, their meaning may not.

A minimal sweep with the Anthropic Python SDK:

```python
import time

import anthropic

client = anthropic.Anthropic()
question = "A train leaves at 14:40 and arrives at 17:05. How long is the trip?"

for effort in ("low", "medium", "high"):
    start = time.perf_counter()
    response = client.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=16000,  # caps thinking and answer together
        output_config={"effort": effort},
        messages=[{"role": "user", "content": question}],
    )
    seconds = time.perf_counter() - start

    details = response.usage.output_tokens_details
    thinking = details.thinking_tokens if details else 0
    answer = "".join(b.text for b in response.content if b.type == "text")

    print(effort, f"{seconds:.1f}s", response.usage.output_tokens, thinking)
    print(response.stop_reason, answer)
```

Replace the single question with your case set and add a correctness check. A `stop_reason` of `max_tokens` means the response was cut off, so that comparison is not valid.

If behaviour is still off at the right level, a sentence in the system prompt can shift it. Anthropic gives this example to reduce unnecessary thinking:

```text
Extended thinking adds latency and should only be used when it
will meaningfully improve answer quality, typically for problems
that require multistep reasoning. When in doubt, respond directly.
```

Measure that change like any other. And avoid asking the model to write its reasoning inside the answer: some Claude models may refuse such a request, and the thinking blocks are the intended place to look.

## Common mistakes and open questions

The expensive habits are few: maximum effort by default, a tight output cap used as a cost control, estimates that count only visible tokens, and a reasoning summary presented as proof of how a decision was made. In prompts, prefer a clear goal, firm constraints and an explicit output format over dictating every step, as OpenAI advises.

And keep the limits of the evidence in mind. Published results on overthinking and faithfulness mostly concern older models, often on multiple-choice questions. No table can tell you which level suits your task. A small test set of your own can.

## Sources

- [Effort - Claude Platform Docs](https://platform.claude.com/docs/en/build-with-claude/effort): effort levels, per-model defaults and recommendations, effect on all tokens.
- [Thinking - Claude Platform Docs](https://platform.claude.com/docs/en/build-with-claude/thinking): model support, summarized and omitted display, latency of streaming, refusals.
- [Extended thinking - Claude Platform Docs](https://platform.claude.com/docs/en/build-with-claude/extended-thinking): manual thinking budget and its minimum.
- [Steering thinking - Claude Platform Docs](https://platform.claude.com/docs/en/build-with-claude/thinking-steering-and-cost): billing, the 312 of 348 example, caching, output cap, system prompt example.
- [Pricing - Claude Platform Docs](https://platform.claude.com/docs/en/about-claude/pricing): Claude Sonnet 5.5 token prices.
- [Reasoning models - OpenAI API](https://developers.openai.com/api/docs/guides/reasoning): reasoning tokens, effort values and uses, output reserve, summaries, prompting advice.
- [Gemini thinking - Gemini API](https://ai.google.dev/gemini-api/docs/thinking): thinking levels, token reporting and billing, overthinking warning.
- [To CoT or not to CoT?](https://arxiv.org/abs/2409.12183): which tasks benefit from chain-of-thought.
- [Inverse Scaling in Test-Time Compute](https://arxiv.org/html/2507.14417v2): tasks where longer reasoning lowers accuracy.
- [Reasoning models don't always say what they think - Anthropic](https://www.anthropic.com/research/reasoning-models-dont-say-think): hint and reward-hacking experiments.
- [Lie to Me: How Faithful Is Chain-of-Thought Reasoning in Reasoning Models?](https://arxiv.org/abs/2603.22582): faithfulness across 12 open-weight models.
- [Chain-of-Thought Reasoning In The Wild Is Not Always Faithful](https://arxiv.org/abs/2503.08679): contradictions on naturally worded prompts.
- [Is Chain-of-Thought Really Not Explainability?](https://arxiv.org/abs/2512.23032): the case that hint tests overstate unfaithfulness.
- [CoT May Be Highly Informative Despite "Unfaithfulness" - METR](https://metr.org/blog/2025-08-08-cot-may-be-highly-informative-despite-unfaithfulness/): behaviour when the task requires reasoning.
- [Evaluating chain-of-thought monitorability - OpenAI](https://openai.com/index/evaluating-chain-of-thought-monitorability/): monitoring reasoning versus actions and answers.
- [Chain of Thought Monitorability: A New and Fragile Opportunity for AI Safety](https://arxiv.org/abs/2507.11473): why monitorability may not last.
