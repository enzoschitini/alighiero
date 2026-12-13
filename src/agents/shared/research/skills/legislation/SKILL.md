---
name: legislation
metadata:
  title: Legislation and regulation
  summary: Laws, rules and what changes next
description: Use for requests about laws, regulations, rules from public bodies, what changed in a field this year and what comes next.
---

# Legislation and regulation

## Plan the sub-questions
Split the request by stage, not by source:
1. What was **published** (approved law, decree, resolution), with its number and date.
2. What came **into force**, and from when; some rules are published now and apply later.
3. What is **in progress**: bills, public consultations, regulations still to be issued.
4. What has a **date already set**: deadlines, phase-ins, transitions.

## Tell each web researcher
- Go to the official source first: the official gazette, the body's own website, the text of the law. Use `include_domains` with the official domains of the country (in Brazil, for example: `gov.br`, `planalto.gov.br`, `camara.leg.br`, `senado.leg.br`, the regulator's domain).
- Use `time_range="year"` or the year in the query for "this year".
- Open the page of the act (`read_page`) to confirm the number, the date and the article that matters.
- News sites are support only: they explain, but the date and the text come from the official source.

## In the report
- One section per stage above, with the number and date of each act.
- Separate "in force" from "approved but not in force yet" from "under discussion".
- Never give a legal opinion or say what the user must do. Report what the sources say and suggest a professional for a specific case.
