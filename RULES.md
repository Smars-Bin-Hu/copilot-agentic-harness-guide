# Writing a page of the Harness Guide

The Harness Guide is knowledge for an agent. Engineering leaders, architects and curious engineers ask it to understand the harness, in four layers: what it is and what problem it solves; its common features; how it is designed and built, and where in the code; the engineering ideas behind it. It is not a tutorial: a "how do I" question gets a short answer and a link to the harness doc that shows the steps.

So every page has two readers. **The agent** sees text only, in passages cut out of the page. **The person** sees the whole page, pictures included. Write for both. The pages in `pages/` are the only source: nothing else holds a fact. `INDEX.md` and `.github/copilot-instructions.md` are made by `python3 scripts/make.py`; the PDFs are made by `python3 scripts/build.py` into `dist/pdf/` (not in git).

## Sources

- Anything in the harness repository at the page's `harness_tag` is a source: the code, tests, policies, agent and skill files, `docs/`, the git history. Read it with `git -C <harness clone> show <harness_tag>:<path>`.
- **How to use** may follow the harness `docs/`. **How it works and whether it is safe** must be checked against the code: the docs are not always exact.
- Facts about GitHub Copilot, Claude Code and Codex come only from `docs/16-features-and-pain-points.md` of the harness, cited at the row, and are stated with their check date, because vendor facts age. Add no vendor fact of your own.
- Never invent. What the code does not show, do not say.

## The layers

- `overview`: the whole harness, for broad questions. Answers them directly, then points to the pages that go deeper.
- `concept`: one thing of the harness (a task, the gate, approvals, the knowledge base...): what it is, how it works, how it differs from its neighbours, its limits.
- `reference`: maps (code, tests) with hundreds of locations.
- `idea`: the engineering ideas the harness is built on.
- `history`: release notes, lessons and solutions.

## Every passage stands alone

The agent finds passages, not pages. A passage it finds must make sense with nothing around it.

- **Every `##` heading names the subject** of the page, then what the section says: `## Task: how it differs from a chat session` (checked). Never "Overview" or "How it works" alone.
- Name things, never "it", "this" or "the above" across sections. Repeat the subject in the first sentence of a section.
- No "see above", no "as said before". To point elsewhere, name the page: "(see the file Gate)".
- **The code location goes right after the claim** (checked: every section of an `overview` or `concept` page cites code, except sections whose heading ends in "questions" or "terms"). A citation is a link to the harness at the page's `harness_tag`, whose text is the cited place: `([.harness/engine/core/approval.py#L24-L48](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/1.9.8/.harness/engine/core/approval.py#L24-L48))`. Do not type that: write `{src:.harness/engine/core/approval.py#L24-L48}` and run `python3 scripts/make.py links`. `scripts/check.py` fails while a short form is left, and when a cited file or line does not exist at the tag.
- No footnotes (checked).

## Write the way people ask

- Each `concept` and `overview` page has a section `## <Subject>: common questions` with 4-8 questions in the words a leader or an architect would use ("Can the agent approve its own plan?"), each answered in 1-3 sentences with its code location.
- Start each section with the answer, then the detail. A broad question gets the first sentences; a detailed one reads on.
- **Absolute words must hold without exception**: "only", "every", "never", "cannot", "all". Check each against every path: the terminal as well as the edit tools, a session that holds no task, the board as well as the command line. When one does not hold, scope it ("for the session that holds the task", "the edit tools") and say the exception in the page's limits.
- Say what is enforced by **code**, what is asked of the model by **text** (instructions, skills), and what is left to a **person**. That is the question architects ask most.

## Sections of a `concept` page

1. `## <Subject>: what it is`: two or three sentences a leader can repeat.
2. `## <Subject>: how it works`: the mechanism, with a figure if it helps.
3. `## <Subject>: how it differs from <neighbour>`: when people confuse them.
4. `## <Subject>: what is enforced by code, and what is not`
5. `## <Subject>: common questions`
6. `## <Subject>: limits`
7. `## <Subject>: related files`: the other pages to read next, by name.

The build adds `## <Subject>: code locations` at the end of each PDF, with the full URLs, because an agent that reads the PDF sees the words and not the link behind them.

## Pictures

- Markdown: `![<caption>](../img/name.png)` (pages are in `pages/`, pictures in `img/` and `fig/`). The caption is a full sentence that says what the picture shows (checked: at least 5 words), because the agent reads the caption and not the picture.
- Screenshots: `git -C <harness clone> show <harness_tag>:docs/images/<name>.png > img/<name>.png`. Do not use a screenshot whose labels or layout no longer match the code at the tag.
- Diagrams: SVG in `fig/`. Every fact in a diagram must also be in the text.
- Pictures hold no names of people, employers, internal systems or paths of a computer.

## Front matter

```
---
title: <Subject as a title, e.g. "Task">
subject: <the word every heading starts with, e.g. "Task">
layer: overview | concept | reference | idea | history
file: <name of the PDF, with an order number, e.g. "11 Task">
harness_tag: <a tag of the harness, e.g. 1.9.8>
---
```

A page that needs a commit that has no tag yet may pin itself to that commit; `scripts/check.py` then notes it, and warns while the commit is not on the harness's GitHub.

## Style

Plain, exact English. Short sentences. Name the real thing: the file, the command, the state. No press-release words (checked). No code blocks; a command or a file name in backticks is fine.

## What must not be in this repository

This repository is public. Nothing in it names an employer, a team, an internal system, a person, a path on a computer or a mail address. `python3 scripts/check.py` scans every file for such words (a list in `scripts/check.py`, and a local list in `scripts/deny.local.txt` that is not in git) and fails when it finds one.

## Done

- `python3 scripts/check.py` passes.
- `python3 scripts/build.py <page name>` builds the PDF; open `dist/preview/<page name>/full.png` and look at it.
- Read the text as the agent would: `pdftotext "dist/pdf/<file>.pdf" -` or `pandoc dist/work/<page name>.md -t plain`. Every section must still make sense on its own.
