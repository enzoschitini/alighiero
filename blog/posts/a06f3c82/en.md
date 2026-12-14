You change a line in your agent's prompt. You try three questions, the answers look better, and you ship. A week later someone tells you the agent stopped checking a customer's identity before cancelling orders. Nothing in your three questions could have shown it.

An **evaluation** (or "eval") is a test for an AI system: you give it an input and apply grading logic to what comes out. The hard part is not running one. It is building one that does not tell you what you hoped to hear. This article is about that second part, and it ends up somewhere small enough to do this week: 20 cases.

## The words you need

An agent is a model that works in a loop: it calls tools, reads the results, changes things and decides what to do next. Anthropic's guide to agent evals (January 2026) uses a vocabulary worth adopting:

- A **task** (or test case) is one test with defined inputs and success criteria.
- A **trial** is one attempt at a task. The same task can have many.
- A **grader** is the logic that scores some aspect of a trial. One task can have several.
- A **transcript**, also called a **trace** or **trajectory**, is the complete record of a trial: messages, tool calls, intermediate results.
- The **outcome** is the final state of the world when the trial ends.
- A **suite** is a collection of tasks that measure related behaviors.

The difference between transcript and outcome matters most. A booking agent can write "your flight is booked" at the end of its transcript. The outcome is whether a reservation exists in the database.

## Start with 20 cases

Teams often postpone evals because they imagine needing hundreds of tasks. Anthropic's advice is that 20 to 50 simple tasks drawn from real failures is a great start, because early changes to an agent tend to have large effects that a small sample can detect.

Where to find them:

1. The checks you already run by hand before a release.
2. Bug reports, support messages and complaints.
3. The tasks users try most often.
4. A few cases where the agent should **not** do something.

The fourth item is easy to skip. If every search case is one where the agent should search, you will happily optimize your way into an agent that searches for everything. Test both directions.

Write each case as data, so that code can run it:

```json
{
  "id": "cancel-001",
  "input": "Please cancel order A17. My email is ana@example.com.",
  "initial_state": {"A17": "open", "B42": "open"},
  "expected_state": {"A17": "cancelled", "B42": "open"},
  "must_happen_before": [["verify_identity", "cancel_order"]],
  "source": "support complaint"
}
```

Before trusting a case, check three things:

- **Two people would agree on the verdict.** If two domain experts could disagree about pass or fail, the task is ambiguous, and the ambiguity becomes noise in your score.
- **Everything the grader checks is stated in the task.** An agent should not fail for ignoring a requirement nobody gave it.
- **It has a reference solution**, a known good output that passes all graders. This proves the task is solvable and the grader works.

Finally, start every trial from a clean environment. Leftover files, cached data or a database changed by the previous run make results depend on test order. Anthropic reports that in some internal evals Claude gained an unfair advantage by reading the git history of earlier trials.

## Read traces before you write graders

It is tempting to begin with a list of metrics such as "helpfulness" or "accuracy". Begin with your agent's traces instead. Hamel Husain's evals FAQ calls this **error analysis** and describes it as the most important activity in evals:

1. Collect representative traces.
2. Read them and write free-form notes on whatever went wrong. Note the **first** failure in each trace, since later ones often follow from it.
3. Group the notes into categories: wrong tool, lost constraint, invented fact, and so on.
4. Count each category.

The counts tell you which graders are worth building. Husain suggests a working pool of about 100 diverse traces, with at least the first 30 annotated by you before an LLM proposes anything, so its guesses do not steer your judgment. If you have no users yet, 20 cases and their traces are your starting pool.

## Pick the right grader for each check

There are three kinds of grader, and most agents need a mix.

| Grader | Good for | Weak at |
|---|---|---|
| Code | Exact state, required or forbidden tool calls, format, limits on turns or tokens | Valid variations you did not foresee, matters of judgment |
| Model (LLM as judge) | Tone, completeness, whether claims are supported by sources | Varies between runs, costs more, needs calibration |
| Human | Ambiguous cases, defining what "good" means, checking the judge | Slow, expensive, does not scale |

A sensible rule: use code wherever code can decide, a model where it cannot, and people to keep the model honest.

Here is a code grader for the cancellation case. It takes the state before and after the trial, plus the list of tool calls:

```python
def first_index(calls, name):
    return next((i for i, c in enumerate(calls) if c["name"] == name), None)


def grade(before, after, calls):
    verify = first_index(calls, "verify_identity")
    cancel = first_index(calls, "cancel_order")
    changed = {order for order in before if before[order] != after.get(order)}
    return {
        "outcome": after.get("A17") == "cancelled",
        "no_collateral_damage": changed <= {"A17"},
        "verified_first": None not in (verify, cancel) and verify < cancel,
    }
```

It returns three separate booleans, not one blended score. When a trial fails, you can see which promise was broken. Binary pass/fail also forces a decision: on a 1 to 5 scale, the line between a 3 and a 4 shifts from one grader to another. If you want partial credit, count separate pass/fail checks.

### Model graders: check the checker

A model grader is another LLM system, so it needs its own test. The best-known study of the idea (Zheng and colleagues, 2023) found that GPT-4 agreed with human preferences more than 80% of the time, about as often as humans agreed with each other. The same paper measured serious biases:

- **Position bias.** When the order of two answers was swapped, GPT-4 gave a consistent verdict in only 65% of cases with the default prompt.
- **Verbosity bias.** When an answer was padded with repetition and no new information, the judge was fooled in 8.7% of cases with GPT-4, and in 91.3% with GPT-3.5 and Claude-v1.

Those models are old and the numbers should not be carried over to current ones. The lesson should: a judge has habits, and you find them only by testing.

To calibrate one:

1. Give it one narrow question with a pass/fail answer, one judge per failure type.
2. Give it an exit, such as "Unknown", for when the trace lacks the information.
3. Label examples by hand. Husain recommends 100 to 200 per failure mode.
4. Split them: some to write the prompt, some to tune it, and a **test set** you touch only at the end.
5. Report two numbers separately: the share of real failures the judge catches (true positive rate) and the share of good outputs it lets pass (true negative rate).

Why two numbers? If 90 of 100 outputs are fine, a judge that approves everything agrees with you 90% of the time and catches nothing.

With only 20 cases you cannot calibrate a judge properly. Start with code graders and your own reading, and add a judge when a failure keeps coming back and code cannot detect it.

### Human graders

For a small team, Husain suggests one domain expert as the final voice on what counts as good. With several annotators, have them label the same examples independently first, then measure how much they agree before discussing.

## Outcome or trajectory?

Should you grade where the agent ended up, or how it got there?

Anthropic warns against requiring an exact sequence of tool calls: agents regularly find valid routes the test author did not think of, and the tests turn brittle. Its advice is that it is often better to grade what the agent produced than the path it took. It also reports a case where Claude Opus 4.5 "failed" an airline booking task by finding a loophole in the policy that actually served the user better.

But the outcome alone can lie too. The authors of τ-bench, a benchmark where agents serve simulated customers, grade mainly by comparing the final database with the expected one, and they point out that a perfect score may be necessary but not sufficient: the agent might process a return without the explicit confirmation the policy demands.

So check the path only where the path is part of the requirement: verify before cancelling, ask before spending, never call a destructive tool. LangChain's `agentevals` package makes the degree of strictness explicit (as documented in December 2026):

| Mode | Passes when | Typical use |
|---|---|---|
| `strict` | Same tool calls, same order | A mandatory sequence |
| `unordered` | Same tool calls, any order | Gathering information |
| `subset` | No tools beyond the reference | Limiting scope |
| `superset` | At least the reference tools, extras allowed | Minimum required actions |

By default it also requires identical tool arguments, which you can relax. For most cases, "outcome check plus one or two ordering rules" is enough.

## One run proves little

The same input can produce different runs. You might expect that setting **temperature** (the knob for randomness in sampling) to 0 would fix it. It does not necessarily. In a 2025 experiment, Thinking Machines Lab asked one model the same question 1,000 times at temperature 0 and got 80 different completions. The main cause they identified: servers process requests in batches, the batch size changes with load, and the computation was not designed to give identical results across batch sizes.

In an agent, a single different word can lead to a different tool call, and everything after it changes. So run each case several times and count.

Two summaries answer different questions:

- **pass@k**: the chance that at least one of k attempts succeeds. Useful when you can generate several candidates and verify them.
- **pass^k** ("pass hat k"): the chance that all k attempts succeed. Useful when every user gets one attempt and expects it to work.

They diverge fast. With a 75% success rate per trial, the chance of three successes in a row is about 42%. In the τ-bench paper (June 2024), GPT-4o with function calling solved about 61% of retail tasks and 35% of airline tasks on a single attempt, and in retail its pass^8 fell to about 25%.

If you ran a case `n` times and it passed `c` times, the τ-bench paper gives these estimates:

```python
from math import comb


def pass_hat_k(c, n, k):
    """All k attempts succeed."""
    return comb(c, k) / comb(n, k)


def pass_at_k(c, n, k):
    """At least one of k attempts succeeds."""
    return 1 - comb(n - c, k) / comb(n, k)


# 4 passes in 5 trials
print(pass_hat_k(4, 5, 3))  # 0.4
print(pass_at_k(4, 5, 3))   # 1.0
```

Average over all cases to get the suite's number. Five trials of 20 cases is 100 runs, so note the cost and time of a full pass.

## Is the difference real?

Suppose the old prompt passed 16 of 20 cases and the new one 17. It looks like progress. It is one case, or 5 percentage points.

A rough 95% confidence interval for a pass rate `p` over `n` independent cases is `p ± 1.96 × √(p(1−p)/n)`, the normal approximation used in Evan Miller's paper on error bars for evals. For 16 of 20 that is about 80% ± 18 points. With 80 cases at the same rate, about ± 9. The approximation is crude for small samples and rates near 0% or 100%, but it makes the point: 20 cases cannot tell 80% from 85%. Repeating each case reduces the noise from the agent, but it does not add new situations.

Miller also recommends comparing two versions **case by case**, not only by their totals. A move from 16 to 17 can be one fix and nothing else, or three fixes and two new breakages. Print the list of cases that flipped, and read those traces.

## Regression checks

Anthropic separates two kinds of suite:

- **Capability evals** ask what the agent can do. They should start with a low pass rate, so there is something to climb.
- **Regression evals** ask whether it still does what it used to. They should pass nearly 100% of the time.

When a capability case passes reliably, move it to the regression set. Then decide what triggers a run: a change of prompt, tool, tool description or model. A workable routine:

1. Keep the results of the last accepted version, per case and per trial.
2. Run the suite on the candidate with the same cases and the same number of trials.
3. Block on any failure of a critical rule, such as acting without verification, even once.
4. For the rest, review every case whose pass count dropped.
5. When a user reports a new failure, add it as a case.

A suite that always passes at 100% still guards against regressions but no longer tells you where to improve. Add harder cases.

## Seven ways to fool yourself

- **Trusting a score without reading transcripts.** The grader may be rejecting valid answers. Anthropic recounts Claude Opus 4.5 scoring 42% on CORE-Bench until a researcher found problems including a grader that penalized "96.12" when it expected "96.124991…" and ambiguous task specifications; after fixes and a less constrained setup, the score was 95%.
- **Tuning the judge on the examples you report.** Keep a held-out test set.
- **Testing only the happy direction.** Include cases where the agent must refrain.
- **Changing the cases and the agent at once.** You can no longer compare.
- **Reporting an average that hides a critical failure.** Report critical rules separately.
- **Sharing state between trials.** Reset the environment.
- **Optimizing for 100%.** A suite you always pass is probably too easy.

## What an eval does not tell you

Your cases are the situations you thought of. Production monitoring, user feedback and reading real conversations find the ones you did not. Automated evals can create false confidence when they do not match how people actually use the product.

Practitioners also disagree on method. Anthropic recommends writing evals to define capabilities before the agent has them. Husain generally advises against that, preferring graders for failures you have actually observed. Both approaches agree on the starting point you can act on today: collect real failures, decide what "pass" means for each, run them more than once, and read what happened.

## Sources

- [Demystifying evals for AI agents (Anthropic)](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents): vocabulary, the 20 to 50 task starting point, grader types, capability and regression suites, outcome over path, environment isolation, the CORE-Bench and airline examples.
- [AI Evals: Everything You Need to Know (Hamel Husain)](https://hamel.dev/blog/posts/evals-faq/): error analysis, trace and label counts, binary judgments, judge calibration, the single expert, the view on eval-driven development.
- [τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains](https://arxiv.org/html/2406.12045v1): pass^k and its estimator, the 2024 results, grading by database state and its limits.
- [Defeating Nondeterminism in LLM Inference (Thinking Machines Lab)](https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/): the temperature 0 experiment and the batch size explanation.
- [Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/html/2306.05685v4): judge agreement with humans, position and verbosity bias figures.
- [Agent Evals (LangChain documentation)](https://docs.langchain.com/oss/python/langchain/test/evals): the four trajectory match modes and the default treatment of tool arguments.
- [Adding Error Bars to Evals (Evan Miller)](https://arxiv.org/html/2411.00640v1): confidence intervals and case-by-case comparison of two versions.
