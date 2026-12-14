You ask the assistant, it answers, you paste, it works. An hour later someone asks why you did it that way, and you find that you have the result but not the reason. Nothing broke. That is what makes the feeling hard to place: the work got done, and you are not sure any of it stayed with you.

The worry is reasonable. The headlines around it are often louder than the evidence. Here is what the research I read says as of December 2026, how far each study can be trusted, and what you can do on Monday morning.

## The old habit with a new name

Researchers call it **cognitive offloading**: using a physical action or an external tool to reduce the mental work a task requires. A [2016 review by Evan Risko and Sam Gilbert](https://samgilbert.net/pubs/Risko2016TiCS.pdf) gives examples as ordinary as tilting your head to read a rotated image or setting a phone reminder.

Offloading is not a failure. The same review notes that it gets us past the limits of memory and attention, and that a reminder stored outside your head can be more reliable than one stored inside it.

It also reports something less flattering. How much we offload depends partly on what we *believe* about our own abilities, and those beliefs can be wrong. People with less confidence in their memory set more reminders, even after accounting for how good their memory actually was. In one experiment, people wrote items down when they only had two to remember, and wrongly judged that doing so would help.

So the useful question is not whether to offload. It is **what you are handing over, and whether you still need to be able to do it**.

An AI assistant changes the scale of that question. A calendar holds a date. A chat assistant can hold the date, draft the message, choose the arguments and check its own draft.

## The study everyone quotes

In 2025 an MIT Media Lab team posted [*Your Brain on ChatGPT*](https://arxiv.org/abs/2506.08872). Participants wrote essays in one of three conditions: with a large language model (the technology behind chat assistants), with a search engine, or with no tool. Their brain activity was recorded with EEG, electrodes on the scalp that pick up electrical signals.

The group writing alone showed the strongest and most widely distributed connectivity between brain regions, the search group came in the middle and the assistant group last. Assistant users also struggled to quote from essays they had just written.

That last finding is worth remembering. The way it usually travels, as "ChatGPT damages your brain", is not.

- 54 people took part in the first three sessions, about 18 per group. Only 18 in total completed the fourth, where the conditions were swapped.
- The [authors' own project site](https://www.brainonllm.com/) says the paper had not been peer-reviewed when it was posted, and asks readers to treat the conclusions as preliminary. Peer review means other experts check a study before a journal or conference publishes it.
- They list other limits: participants from a few neighbouring universities, one model, one task.
- A [published commentary by other researchers](https://arxiv.org/abs/2601.00856), itself a preprint, argues that the sample is small for the number of comparisons made, that parts of the analysis are reported too thinly to reproduce, and that lower connectivity does not necessarily mean less engagement.

Read it as an early signal that deserves a larger study, not as a diagnosis.

## What people say happens at work

A [study by Microsoft Research and Carnegie Mellon authors](https://www.microsoft.com/en-us/research/wp-content/uploads/2025/01/lee_2025_ai_critical_thinking_survey.pdf), presented at the CHI 2025 conference on human-computer interaction, surveyed 319 people who used generative AI at work at least weekly. They described 936 real tasks.

Two associations stand out. The more confidence someone had in the AI for a task, the less critical thinking they reported. The more confidence they had in themselves, the more they reported. The effort also moved: from gathering information to verifying it, from solving a problem to integrating the answer, from doing the task to overseeing it.

The limits matter. These are self-reports, not tests. The authors note that some participants seemed to confuse "the tool made this easier" with "I thought less critically". The survey was in English only and the sample leaned young and tech-savvy. And an association does not tell you which way the cause runs.

## When the tool is taken away

The stronger evidence comes from experiments that assign people at random to work with or without AI, then test them alone.

### High school mathematics

Hamsa Bastani and colleagues ran a field experiment with nearly a thousand students at a high school in Turkey, [published in PNAS](https://pmc.ncbi.nlm.nih.gov/articles/PMC12232635/). During practice, some had only books and notes, some had a plain GPT-4 chat, and some had a GPT-4 tutor instructed to give hints instead of answers, with teacher-written solutions in its instructions. Then everyone took an exam with no help.

- In practice, the plain chat raised scores by 48% and the tutor by 127%.
- On the unaided exam, students who had used the plain chat scored **17% worse** than those who never had it.
- Students who had used the tutor did about the same as the control group: the harm largely disappeared, but there was no gain.

The detail I would underline: students with the plain chat did not think they had learned less. Students with the tutor thought they had done better, and they had not. **Your sense of having learned is not a measurement.**

### Developers learning a library

Judy Hanwen Shen and Alex Tamkin asked 52 mostly junior developers to learn a Python library they did not know, with or without an AI assistant, then gave them a quiz. The [current version of the preprint](https://arxiv.org/abs/2601.20245), revised in November 2026 to correct numerical issues, puts the AI group 15.4% lower. The [announcement Anthropic published in January](https://www.anthropic.com/research/AI-assistance-coding-skills) said 17%, so you will see both. The time saved was not statistically significant.

How people used the assistant mattered. Those who delegated the code, or leaned on the assistant to debug, averaged below 40% on the quiz. Those who asked conceptual questions, asked for explanations along with the code, or generated code and then questioned it until they understood it, scored 65% or higher. These patterns were observed, not assigned, in very small groups. Treat them as leads.

Note who ran it: Anthropic sells this kind of tool.

### Fifteen minutes is enough to measure something

[A preprint by Grace Liu and colleagues](https://arxiv.org/html/2604.04721v6) ran three online experiments with fraction problems and reading comprehension. After a short session, the assistant vanished without warning.

In the second experiment, designed to fix a flaw in the first, the AI group solved 71% of the unaided problems against 77% for the control group. In the reading experiment it was 76% against 89%. In the second experiment, those who said they had asked for direct answers did worst, at 65%, while those who had asked for hints were close to the control group. That breakdown is not randomised, so it cannot prove that hints protect you.

The study tested people immediately, after a single session of 10 to 15 minutes. It cannot say whether the effect lasts until the next day, or piles up over months.

## The other half: when AI teaches well

If the story ended there, the advice would be to close the tab. It does not.

In a [randomised trial published in *Scientific Reports*](https://www.nature.com/articles/s41598-025-97652-6), 194 Harvard physics students took one lesson with an AI tutor at home and one in an active-learning class, where students work through problems together with instructors on hand. With the tutor they learned more, with a median time of 49 minutes against a 60-minute lesson.

This tutor was not a blank chat box. Instructors wrote the prompts and step-by-step solutions, and the platform led students through one part at a time. The test came right after the lesson, so it says nothing about what remained weeks later. The authors also warn that structured AI tutoring will not necessarily win everywhere, for instance where the goal is to combine many concepts.

Put it beside the Turkish experiment and a pattern appears: **the design of the help matters as much as the presence of the model.** A tool built to make you produce the next step is a different object from one built to produce it for you.

## How much to trust all of this

| Study | Who and what | Main caution |
| --- | --- | --- |
| Essay writing and EEG | 54 people, 18 in the last session | Preprint, small sample, disputed analysis |
| Knowledge worker survey | 319 people, 936 tasks | Self-report, associations only |
| High school maths | Nearly 1,000 students, randomised by class | Peer-reviewed; one school, one subject, short term |
| Learning a Python library | 52 developers | Preprint; quiz taken minutes later |
| Persistence without AI | Three online experiments | Preprint; one brief session |
| AI tutor in physics | 194 students | Peer-reviewed; one course, immediate test, custom tutor |

Three habits of reading will protect you better than any single result.

**Check the status.** A preprint may be excellent, but nobody has had to sign off on it, and its numbers can change, as the 17% did.

**Publication is not the end.** A widely read 2025 meta-analysis (a study that pools other studies) reporting [positive effects of ChatGPT on student learning](https://www.govtech.com/education/nature-retracts-oft-cited-paper-on-positive-impact-of-chatgpt) was [retracted in April 2026](https://www.nature.com/articles/s41599-026-07310-z) over discrepancies that undermined the editor's confidence in it. The PNAS maths paper also carries a published correction. Comforting findings need the same scrutiny as alarming ones.

**Mind the clock.** Models change quickly. The maths experiment dates from late 2023, and its authors say themselves that models and habits have moved on since.

What I did not find in any of these: evidence that using AI permanently reduces anyone's ability to think. Short-term effects on specific tasks are not the same thing as lasting decline, in either direction.

## Habits you can adopt

These follow from the findings, but none of them has been proven as a long-term remedy. Treat them as sensible bets.

### Decide before you open the chat

Sort the task into one of two piles.

- **Output:** you need the thing done, and you do not need to be able to do it. Converting a file format, a first draft of a routine message. Delegate without guilt.
- **Skill:** you need to get better, or you will have to judge the result. Debugging your own system, reasoning in your field, anything you sign your name to. Here the effort is the point.

The dangerous case is a skill task treated as an output task because there is a deadline.

### Attempt first, then ask

Write your guess, your outline or your failing hypothesis before the model answers. Ten rough lines are enough. You will then read the reply as a comparison rather than a verdict, and you will see where you differ.

### Ask for the next step, not the solution

You can copy the spirit of the tutor from the maths experiment:

> I want to learn this, not just finish it. Do not give me the full solution. Ask what I have tried, give one hint at a time, and tell me where my reasoning fails.

As of early 2026, Anthropic's announcement also pointed to dedicated learning modes, such as Claude Code's Learning and Explanatory styles and ChatGPT Study Mode. A prompt is not a guardrail you cannot climb over: you can always ask for the answer anyway.

### Verify outside the conversation

For anything that matters, check a claim against a source the model did not write: documentation, the original paper, a test you run. Asking the same assistant "are you sure?" is not verification.

### Close the window and reconstruct

Ten minutes after finishing, explain what you did without looking. Why this approach? What would break it? If you cannot answer, you have a draft, not knowledge. This is your replacement for the feeling of having understood, which the experiments show is unreliable.

### Keep a few things fully manual

Choose one or two abilities that define your work and practise them without assistance on a regular schedule. Pilots are a useful comparison: the maths paper recalls that aviation regulators recommended limiting autopilot use so that pilots keep the skills to fly when it fails.

## If you build these tools

The same results read as design requirements.

- Offer a mode that gives hints and asks for an attempt, and make it easy to choose.
- Show sources and uncertainty so that checking costs little.
- Measure what users can do *without* the product, not only what they produce with it. Assisted performance looked excellent in the maths experiment while unaided performance fell.

## What stays yours

Writing things down did not end thinking, and a tool that answers questions will not end it by itself. But the research does point to a plain trade: when the goal is to learn, the struggle you skip may be the part that would have taught you.

So spend the effort where you want to remain capable, and delegate the rest on purpose. The difference between using a tool and being carried by it is often a single minute in which you try first.

## Sources

- [Cognitive Offloading, Risko and Gilbert, Trends in Cognitive Sciences, 2016](https://samgilbert.net/pubs/Risko2016TiCS.pdf): definition, benefits, role of beliefs about one's own abilities.
- [Your Brain on ChatGPT, Kosmyna et al., arXiv](https://arxiv.org/abs/2506.08872): design, sample and findings of the essay study.
- [Your Brain on ChatGPT, project site](https://www.brainonllm.com/): the authors' stated limitations and review status.
- [Comment on Your Brain on ChatGPT, Stanković et al., arXiv](https://arxiv.org/abs/2601.00856): methodological objections.
- [The Impact of Generative AI on Critical Thinking, Lee et al., CHI 2025](https://www.microsoft.com/en-us/research/wp-content/uploads/2025/01/lee_2025_ai_critical_thinking_survey.pdf): survey of knowledge workers and its limits.
- [Generative AI without guardrails can harm learning, Bastani et al., PNAS, 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC12232635/): the high school maths experiment.
- [Correction for Bastani et al., PubMed](https://pubmed.ncbi.nlm.nih.gov/40833419/): existence of a published correction.
- [How AI Impacts Skill Formation, Shen and Tamkin, arXiv](https://arxiv.org/abs/2601.20245): developer experiment, corrected figures.
- [How AI assistance impacts the formation of coding skills, Anthropic](https://www.anthropic.com/research/AI-assistance-coding-skills): original figure, usage patterns, learning modes.
- [AI Assistance Reduces Persistence and Hurts Independent Performance, Liu et al., arXiv](https://arxiv.org/html/2604.04721v6): three online experiments.
- [AI tutoring outperforms in-class active learning, Kestin et al., Scientific Reports, 2025](https://www.nature.com/articles/s41598-025-97652-6): the physics tutor trial.
- [Retraction Note, Humanities and Social Sciences Communications, 2026](https://www.nature.com/articles/s41599-026-07310-z): retraction of the meta-analysis.
- [Science Journal Retracts Oft-Cited Paper on Positive Impact of ChatGPT, GovTech](https://www.govtech.com/education/nature-retracts-oft-cited-paper-on-positive-impact-of-chatgpt): what the retracted meta-analysis had claimed.
