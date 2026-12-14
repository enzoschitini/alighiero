A new model ships, a chart shows it on top, and someone asks whether you should switch. Or you are starting from scratch, with a dozen names, prices that differ by a factor of 80, and no obvious way to tell which difference will matter to your users. Public rankings will not answer that. Your own requirements and a small test set of your own mostly will.

This article gives you an order of work: rule models out with hard requirements, compare the survivors on price, latency and context length, treat benchmarks as hints, and settle the question with an evaluation you build yourself. An **evaluation**, or **eval**, is simply a repeatable test: inputs, a rule for judging outputs, and a score.

Model names, prices and policies below were read on the vendors' own pages on **December 14, 2026**. They change quickly, so check the links before you decide.

## Start with what rules a model out

Before comparing quality, write down the conditions a model must meet. Each one removes candidates for free.

- **Data**: may this text leave your infrastructure at all? If it may, how long can a vendor keep it, and in which region?
- **Inputs**: text only, or images, audio, very long documents?
- **Latency**: is a person waiting on screen, or does the job run overnight?
- **Features**: tool calling (the model asks your code to run a function), structured output, the language your users write in.
- **Budget**: the most you can spend per completed task, not per token.

Then define quality as something you can measure. Anthropic's guide on success criteria asks for criteria that are specific, measurable, achievable and relevant: "classifies 95% of refund requests correctly, with no refund promised outside policy" works, "answers well" does not.

## Price: read the whole bill

APIs charge per **token**, a chunk of text smaller than a word on average. Input tokens (what you send) and output tokens (what the model writes) have separate prices, and output is usually several times more expensive.

List prices per million tokens in US dollars, standard tier, on December 14, 2026:

| Model | Input | Output |
| --- | --- | --- |
| Claude Fable 5.2 | 8.00 | 40.00 |
| Claude Opus 5.5 | 4.00 | 20.00 |
| Claude Sonnet 5.5 | 2.00 | 10.00 |
| Claude Haiku 5.5 (prompts up to 100,000 tokens) | 0.10 | 0.50 |
| GPT-6.3 Astra | 8.00 | 40.00 |
| GPT-6.2 Sol | 2.00 | 10.00 |
| GPT-6.1 Terra | 1.00 | 5.00 |
| GPT-6 Luna | 0.10 | 0.50 |
| Gemini 4 Carbon | 4.00 | 20.00 |
| Gemini 4 Neon | 3.00 | 15.00 |
| Gemini 4 Hydrogen | 1.50 | 7.50 |
| Gemini 3.8 Flash (until December 31, 2026) | 0.75 | 3.75 |

Gemini 3.8 Flash doubles to 1.50 and 7.50 on January 1, 2027.

Turn the table into a monthly figure for your own workload. Suppose 100,000 requests a month, each with 3,000 input tokens and 500 output tokens: 300 million input tokens and 50 million output tokens. Without discounts, that is about 55 dollars on Haiku 5.5 or GPT-6 Luna, 1,100 on Sonnet 5.5 or GPT-6.2 Sol, and 4,400 on Fable 5.2 or GPT-6.3 Astra.

Four things distort that estimate:

1. **Token counts differ between models.** Anthropic says Claude 4.7 and later produce roughly 30% more tokens than earlier Claude models for the same text. Count on your own data, from the usage field the API returns.
2. **Reasoning costs output.** Many models "think" before answering. Google states that Gemini output prices include thinking tokens. A verbose model with a low price can cost more per task than a terse one with a higher price.
3. **Discounts.** Anthropic, OpenAI and Google all offer batch processing at 50% off for work that can wait. Prompt caching, which reuses a repeated prefix such as a long system prompt, lowers input cost further, with rules that differ by vendor.
4. **Surcharges.** Faster service tiers and regional processing cost extra: OpenAI's Fast mode is twice the standard rate, and its data residency adds 10% on recent models.

The number to compare is **cost per successful task**: total spend, retries included, divided by the tasks that passed.

## Latency: measure what the user feels

Two measures matter most. **Time to first token** (TTFT) is how long until something appears. **Total time** is how long until the answer is complete, and it grows with output length.

Anthropic labels Haiku 5.5 "fastest", Sonnet 5.5 "fast", and Opus 5.5 and Fable 5.2 "moderate". These are relative labels, not milliseconds. Measure from your own region, with your own prompts, and look at the slow tail as well as the middle: the median (p50) describes a typical request, the 95th percentile (p95) the one that makes people give up.

Before switching models, try the cheaper levers:

- **Stream** the response, so text appears as it is generated.
- **Shorten** the prompt and ask for shorter answers.
- **Lower the effort level.** Many current models expose a setting that trades reasoning depth for speed and cost. Anthropic notes that tuning it is often a better lever than changing models.
- **Pay for a faster tier** only where seconds are worth money. Claude's Fast mode promises up to 2.5 times higher output speed, on some models only.

## Context length: capacity is not comprehension

The **context window** is how much text a model can consider in one request. The current Claude models in the table above offer 1 million tokens with up to 128,000 of output. OpenAI's four GPT-6 flagship models list 1.05 million, and Google describes a 1 million window for Gemini 4 Neon and Hydrogen.

Similar windows can carry different bills. Claude Sonnet, Opus and Fable charge the same per-token rate across the whole window, while Haiku 5.5 moves to 0.50 and 2.50 above 100,000 prompt tokens. For GPT-6.2 Sol, a request with more than 272,000 input tokens pays double on input and 1.5 times on output, for the entire request.

A big window says the request will be accepted, not that the model will find the one clause that matters on page 300. If your use depends on long documents, put long documents in your eval, with the answer placed at the start, middle and end. Often it is cheaper and more accurate to retrieve only the relevant passages and send those.

## Privacy: read the terms for your exact tier

"We do not train on your data" and "we do not keep your data" are different promises. As of December 14, 2026:

- **OpenAI API**: data is not used for training unless you opt in. Abuse monitoring logs are kept for up to 30 days by default, and some features store data until you delete it. Zero data retention requires prior approval.
- **Claude API**: Anthropic's privacy center says inputs and outputs are deleted within 30 days, with exceptions such as features that store files, usage policy violations and legal duties. Zero data retention is arranged with sales. The Fable and Mythos models require 30-day retention, so the older zero-retention arrangement does not cover them unless Anthropic expressly authorizes it.
- **Gemini API**: on unpaid use, Google uses your content to improve its products and human reviewers may read it; its terms tell you not to submit sensitive data. On paid use it is not used for that, though prompts are logged for a limited period to detect abuse. In the European Economic Area, Switzerland and the United Kingdom, the paid data terms also apply to the free quota.

If you buy the same model through a cloud provider, its terms may apply instead of the model maker's.

## Open-weight or hosted

A **hosted** model is reached through someone's API. An **open-weight** model is one whose trained parameters you can download and run yourself. That does not imply the training data is public, and licenses vary, so read the one for the exact model.

Some examples under the permissive Apache 2.0 license:

- **gpt-oss-120b and gpt-oss-20b** (OpenAI): the model card says the larger fits on a single 80 GB GPU and the smaller runs within 16 GB of memory.
- **Gemma 4** (Google, April 2026): launched in four sizes, from phone-scale to 31B, with context windows of 128K to 256K.
- **Qwen4-35B-A3B** (Alibaba, December 2026): 35B parameters with 3B active per token, plus auxiliary components, and a native 1 million token window.

Choose open weights when data must stay on your machines, when you need to fine-tune or freeze an exact version, or when you have steady high volume. Choose hosted when volume is small or spiky, when you want the strongest models, or when nobody on the team wants to run GPUs.

Self-hosting is not free. Compare honestly:

```text
self-hosted cost per million tokens =
    hourly cost of the machine / (tokens served per hour / 1,000,000)
```

"Tokens served per hour" means your real traffic, not the peak in a vendor's demo. An idle GPU still costs money. Add the time of whoever maintains it. And if you use an open model through a third-party host, your data goes to that host: the privacy benefit of self-hosting is gone.

## Read benchmarks as hints

A **benchmark** is a public eval used to compare models. It helps build a shortlist. It is weak evidence for a final choice, for documented reasons.

- **Contamination.** In February 2026, OpenAI stopped reporting SWE-bench Verified, a popular coding benchmark: every frontier model it tested had seen some of the problems or solutions in training, and at least 59.4% of an audited subset had flawed tests.
- **Broken tasks.** In July 2026, OpenAI estimated that about 30% of SWE-Bench Pro, the replacement it had recommended, was broken too, and withdrew the recommendation.
- **Setup noise.** Anthropic found that the computing resources given to an agent moved scores on Terminal-Bench 2.0 by 6 percentage points, and advised skepticism about leads under 3 points when configurations are not documented and matched.
- **Gaming the ranking.** "The Leaderboard Illusion" (2025) reported that private testing let some providers pick their best variant for Chatbot Arena, a ranking built on user votes, including 27 private variants tested by Meta before Llama 4.

So ask: does the task resemble mine? Who ran it, with what settings? Is the gap larger than the noise? Is there an error bar at all?

## Build a small eval of your own

You need less than you think. For agents, Anthropic says 20 to 50 tasks drawn from real failures is a great start.

1. **Collect real cases**: support tickets, bug reports, the checks you already do by hand. Remove personal data you do not need.
2. **Include the negatives.** Cases where the model must refuse, say it does not know, or not call a tool.
3. **Define pass or fail** so that two knowledgeable people would agree.
4. **Grade with code** whenever possible: exact match, a required field, a test that runs. Use a model as judge only for what code cannot check, with a clear rubric, and compare it with your own grades first.
5. **Keep a reference answer** that passes, to prove the task and grader work.
6. **Run each case several times**, since answers vary between runs.
7. **Read the failures.** Some will be the grader's fault.

This script does the bookkeeping. Plug your API client into `call`:

```python
import json
import math
import statistics
import time

# USD per million tokens (input, output), read on December 14, 2026.
PRICES = {
    "claude-haiku-5-5": (0.10, 0.50),  # prompts up to 100,000 tokens
    "claude-sonnet-5-5": (2.00, 10.00),
    "gpt-6-luna": (0.10, 0.50),
    "gpt-6.2-sol": (2.00, 10.00),
}


def call(model: str, prompt: str) -> tuple[str, int, int]:
    """Return (text, input_tokens, output_tokens). Use your own client here."""
    raise NotImplementedError


def passed(case: dict, text: str) -> bool:
    text = text.lower()
    required = all(s.lower() in text for s in case.get("must_include", []))
    forbidden = any(s.lower() in text for s in case.get("must_not_include", []))
    return required and not forbidden


def run(model: str, cases: list[dict], trials: int = 3) -> None:
    price_in, price_out = PRICES[model]
    times, cost, wins, stable = [], 0.0, 0, 0
    for case in cases:
        results = []
        for _ in range(trials):
            start = time.perf_counter()
            text, tokens_in, tokens_out = call(model, case["prompt"])
            times.append(time.perf_counter() - start)
            cost += (tokens_in * price_in + tokens_out * price_out) / 1_000_000
            results.append(passed(case, text))
        wins += sum(results)
        stable += all(results)

    rate = wins / (len(cases) * trials)
    # Margin based on the number of cases: repeated trials are not new cases.
    margin = 1.96 * math.sqrt(rate * (1 - rate) / len(cases))
    p95 = statistics.quantiles(times, n=20, method="inclusive")[-1]
    per_success = cost / wins if wins else float("inf")
    print(f"{model}: pass {rate:.0%} (+/- {margin:.0%}), "
          f"all trials passed {stable}/{len(cases)}, "
          f"p50 {statistics.median(times):.1f}s, p95 {p95:.1f}s, "
          f"${per_success:.5f} per success")


if __name__ == "__main__":
    with open("cases.jsonl", encoding="utf-8") as f:
        cases = [json.loads(line) for line in f if line.strip()]
    for name in PRICES:
        run(name, cases)
```

Each line of `cases.jsonl` is one case:

```json
{"prompt": "Can I return an opened item after 40 days?", "must_include": ["30 days"], "must_not_include": ["refund approved"]}
```

The string check is deliberately crude. Replace `passed` with whatever truly judges your task.

### Do not over-read a small sample

The margin in the script is the usual approximation for a proportion. At an 80% pass rate it is about 11 points with 50 cases, 5.5 with 200 and 2.5 with 1,000. It is rough for small samples or rates near 0% or 100%, where it can even print zero.

So 50 cases can tell a model that passes 60% from one that passes 90%, but not 82% from 85%. When two models run on the same cases, look at the cases where they disagree and read them. Evan Miller's "Adding Error Bars to Evals" covers the statistics properly.

The share of cases that pass every trial matters too. An assistant that is right 75% of the time passes three attempts in a row only about 42% of the time, if the attempts are independent.

## Decide, then keep deciding

1. Filter by the hard requirements.
2. Pick three candidates: a small, a middle and a large one. Add an open-weight model if it is realistic for you.
3. Run the eval with your real prompts, adjusting each prompt fairly: one tuned for model A handicaps model B.
4. Choose the **cheapest model that clears your threshold** on quality and latency.
5. If only the hard cases fail, consider routing: a small model handles most requests and escalates the rest. Test the router too.

Then plan for change. Pin exact model IDs, keep the eval in your repository and rerun it on every change. Google's pricing page shows why: Gemini 4 Argon is deprecated, and from December 15, 2026 requests to it are routed to Gemini 4 Carbon.

Common mistakes to avoid: choosing by leaderboard position, comparing price per token instead of per success, testing only easy inputs, trusting an LLM judge nobody checked, and never reading the outputs.

One limit of this article: I compared published information, not the models themselves. Which one is best for your task is something only your cases can show.

## Sources

- [Claude Platform Docs: Pricing](https://platform.claude.com/docs/en/about-claude/pricing): Claude prices, batch discount, long-context rules, tokenizer note, Fast mode.
- [Claude Platform Docs: Models overview](https://platform.claude.com/docs/en/models/overview): context windows, output limits, latency labels.
- [Claude Platform Docs: Choosing the right model](https://platform.claude.com/docs/en/about-claude/models/choosing-a-model): effort as a lever, testing with your own prompts.
- [Claude Platform Docs: Reducing latency](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-latency): time to first token, streaming, prompt length.
- [Claude Platform Docs: Define success criteria and build evaluations](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests): measurable criteria and grading methods.
- [OpenAI API: Pricing](https://developers.openai.com/api/docs/pricing): GPT prices, batch, Fast mode, regional surcharge.
- [OpenAI API: Models](https://developers.openai.com/api/docs/models): context windows of the flagship models.
- [OpenAI API: GPT-6.2 Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol): surcharge above 272,000 input tokens.
- [OpenAI API: Data controls](https://developers.openai.com/api/docs/guides/your-data): training, retention, zero data retention.
- [Gemini API: Pricing](https://ai.google.dev/gemini-api/docs/pricing): Gemini prices, thinking tokens, batch, Argon deprecation.
- [Gemini API: Additional Terms of Service](https://ai.google.dev/gemini-api/terms): data use on unpaid and paid services.
- [Claude API and data retention](https://platform.claude.com/docs/en/manage-claude/api-and-data-retention): zero data retention and the 30-day requirement for some models.
- [Anthropic Privacy Center: retention for organizations](https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data): standard API deletion period and exceptions.
- [gpt-oss-120b model card](https://huggingface.co/openai/gpt-oss-120b): license, sizes and memory.
- [Google: Gemma 4](https://blog.google/innovation-and-ai/technology/developers-tools/gemma-4/): sizes, context, license.
- [Qwen4-35B-A3B model card](https://huggingface.co/Qwen/Qwen4-35B-A3B): parameters, context, license.
- [OpenAI: Why we no longer evaluate SWE-bench Verified](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/): contamination and flawed tests.
- [OpenAI: Separating signal from noise in coding evaluations](https://openai.com/index/separating-signal-from-noise-coding-evaluations/): the audit of SWE-Bench Pro.
- [Anthropic: Infrastructure noise in agentic coding evals](https://www.anthropic.com/engineering/infrastructure-noise): effect of resources on scores.
- [The Leaderboard Illusion](https://arxiv.org/abs/2504.20879): distortions in Chatbot Arena.
- [Anthropic: Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents): number of tasks, graders, trials, reading transcripts.
- [Adding Error Bars to Evals](https://arxiv.org/abs/2411.00640): statistical treatment of eval results (abstract).
