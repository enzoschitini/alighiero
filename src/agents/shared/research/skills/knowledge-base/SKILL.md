---
name: knowledge-base
metadata:
  title: Knowledge base
  summary: Real coverage of the user's files
description: Use whenever the research involves the knowledge bases the user selected, from an overview of the base to a question that needs several files.
---

# Knowledge base

## Plan
1. Call `knowledge_base_stats` first to see every file of the selected bases. The plan starts from that list, not from a sample of search results.
2. Group the files by subject or period and give each `base-researcher` one group or one sub-question, naming the files it must check.
3. For a question about one document (a contract, a catalog), one researcher reads that file with `read_document`.

## Tell each knowledge base researcher
- The sub-question, the file names to check and the terms or codes to search.
- To compare documents with each other when they disagree (different cycles, versions, dates).
- To say what the base does not cover.

## In the report
- Say which files were covered. If some were not, say it: an overview is only complete when every file was checked.
- Do not list the file names as sources: the interface shows them. Name a file in the text only when it matters (two files disagree, or the user asked where something is).
- Use the web only if the briefing allows it, and keep what came from the web apart from what came from the base.
