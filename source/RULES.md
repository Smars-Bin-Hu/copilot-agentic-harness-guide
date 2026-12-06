# Writing a Harness Guide page

The Harness Guide is the knowledge agents answer from about the harness. Leaders, architects and curious engineers ask it to understand the harness, in four layers: what it is and what problem it solves; its common features; how it is designed and built, and where in the code; the harness engineering ideas behind it. A "how do I" question gets the steps in order from the pages themselves; no page names a harness tutorial (checked). An agent searches the pages, finds passages, and answers from them with the code locations it finds there. A person who clicks the citation opens the page and reads it.

So every page has two readers. **The agent** sees text only, in passages cut out of the page. **The person** sees the whole page, pictures included. Write for both.

This folder is the only source of the Guide. `scripts/build.py` makes the pages agents read (`pages/`, `INDEX.md`, `VERSION`); other places that publish the Guide build from this folder at a pinned commit and may add their own links at the end of a page. Never edit `pages/` by hand.

## Sources

- Anything in the harness repository at the pinned tag is a source: the code, tests, policies, agent and skill files, `docs/`, the screenshots in `docs/images/`, the git history. Read with `git -C ~/Developer/DE-agentic-harness show <harness_tag>:<path>` (the tag in the page's front matter).
- **How to use** may follow the harness `docs/`. **How it works and whether it is safe** must be checked against the code: the docs are not always exact. Example: `docs/02-features.md` says the agent never fills the confirmation line of `REQ.md`; the code reads that line as text, and the agent's edit tools may write it.
- Older fact-checked notes (for example the Task deep dive, checked against 1.7.41) are leads only: check each against the code at the pinned tag.
- Never invent. What the code does not show, do not say.

## The layers

- `overview`: the whole harness, for broad questions ("what is it", "how do I use it", "is it safe"). Answers them directly, then points to the pages that go deeper.
- `concept`: one thing of the harness (a task, the gate, approvals, the knowledge base…): what it is, how it works, how it differs from its neighbours, its limits.
- `reference`: the code map and the test map, written by `scripts/generate.py`.
- `history`: the release notes (written by `scripts/generate.py`) and the lessons and solutions.
- `idea`: the harness engineering ideas behind it.
- `how-to`: one thing a person does, step by step. There are no how-to pages now: a "how do I" answer comes from the steps the overview and concept pages give.

## Every passage stands alone

The agent finds passages, not pages. A passage it finds must make sense with nothing around it.

- **Every `##` heading names the subject** of the page, then what the section says: `## Task: how it differs from a chat session` (checked). Never "Overview" or "How it works" alone.
- Name things, never "it", "this" or "the above" across sections. Repeat the subject in the first sentence of a section.
- No "see above", no "as said before". To point elsewhere, name the page: "(see the file Gate)".
- **The code location goes right after the claim**, as `{src:path#L10-L40}` (checked: every section of an `overview` or `concept` page cites code, except sections whose heading ends in "questions" or "terms"). It becomes a link to that file and those lines at the page's tag.
- No footnotes (checked).

## Write the way people ask

- Each `concept` and `overview` page has a section `## <Subject>: common questions` with 4–8 questions in the words a leader or an architect would use ("Can the agent approve its own plan?"), each answered in 1–3 sentences with its code location.
- Start each section with the answer, then the detail. A broad question gets the first sentences; a detailed one reads on.
- **Absolute words must hold without exception**: "only", "every", "never", "cannot", "all". Check each against every path: the terminal as well as the edit tools, a session that holds no task, the board as well as the CLI. When one does not hold, scope it ("for the session that holds the task", "the edit tools") and say the exception in the page's limits. Three rounds of fact-checking on the Task topic found mostly this kind of mistake.
- Say what is enforced by **code**, what is asked of the model by **text** (instructions, skills), and what is left to a **person**. That is the question architects ask most.

## Sections of a concept page

1. `## <Subject>: what it is` — two or three sentences a leader can repeat.
2. `## <Subject>: how it works` — the mechanism, with a figure if it helps.
3. `## <Subject>: how it differs from <neighbour>` — when people confuse them.
4. `## <Subject>: what is enforced by code, and what is not`
5. `## <Subject>: common questions`
6. `## <Subject>: limits`
7. `## <Subject>: related files` — the other Guide pages to read next, by name.

## Pictures

- Markdown: `![<caption>](img/name.png)`. The caption is a full sentence that says what the picture shows (checked: at least 5 words), because the agent reads the caption and not the picture.
- Screenshots: `git -C ~/Developer/DE-agentic-harness show <harness_tag>:docs/images/<name>.png > source/img/<name>.png`. Do not use a screenshot whose labels or layout no longer match the code at the tag: compare its button names with `.harness/engine/core/messages.en.json`. List the screenshots you need and do not have in your report.
- Diagrams: SVG in `source/fig/`. Every fact in a diagram must also be in the text.

## Front matter

```
---
title: <Subject as a title, e.g. "Task">
subject: <the word every heading starts with, e.g. "Task">
layer: overview | concept | reference | history | idea
file: <output name with an order number, e.g. "11 Task">
harness_tag: 1.9.8
---
```

No `course:` lines (checked): a place that publishes the Guide adds its own.

## Public

This repository is public, source included. No company name, internal system, internal path, person's name or e-mail address in any page or file. `scripts/build.py` scans the pages, this file, `AGENTS.md` and `README.md` for private words (built-in, and `scripts/deny.local.txt`, which is not in git) and stops before it writes anything.

## Style

Plain, exact English. Short sentences. Name the real thing: the file, the command, the state. No press-release words (checked). No code blocks; a command or a file name in backticks is fine.

## Moving to a new harness version

1. `python3 scripts/repin.py --from <old tag> --to <new tag> --report <path>` moves every `{src:}` citation it can map, and lists the rest.
2. `python3 scripts/generate.py --tag <new tag>` writes the code map, the test map and the release notes again, each shortened until its PDF fits its page budget. The PDF build lives where the PDFs are published (`$GUIDE_PDF_BUILDER`); without it, add `--no-fit` for the fullest text.
3. Read the harness release notes between the two tags and change the pages they touch.

## Done

- `python3 scripts/build.py` passes: the checks, the private-word scan, one harness version for all pages.
- `scripts/pre-commit` runs that build before every commit and stops a commit whose built pages are not staged. Install it once: `ln -s ../../scripts/pre-commit .git/hooks/pre-commit`.
- Read the changed page in `pages/` as the agent would: every section must still make sense on its own.
