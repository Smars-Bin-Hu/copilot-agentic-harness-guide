# Harness Guide

**Ask an agent about the [copilot-agentic-harness](https://github.com/Smars-Bin-Hu/copilot-agentic-harness), instead of reading its docs.**

This repository holds 25 pages on the harness: what each part does, how it is built, where in the code, what it guarantees and what it does not, and why it was built this way. Every fact links to the code behind it. The pages are written for an agent to read; you ask the questions.

Your own agent does the reading, on your own plan. Nothing runs on a server of ours.

## Ask it

1. **In the browser.** Open this repository on GitHub and open Copilot Chat from the Copilot icon at the top of the page. Make sure this repository is attached to the chat, then ask. Copilot Chat on github.com reads [.github/copilot-instructions.md](.github/copilot-instructions.md). It needs a GitHub account with Copilot (the free plan has a monthly chat limit).
2. **In your editor.** Clone it and open the folder in your agent:
   ```bash
   git clone https://github.com/Smars-Bin-Hu/copilot-agentic-harness-guide
   ```
   | Agent | Start it in the folder | Reads |
   | --- | --- | --- |
   | GitHub Copilot in VS Code | `code copilot-agentic-harness-guide`, then the Chat view in Agent mode | `AGENTS.md` and `.github/copilot-instructions.md` |
   | Claude Code | `cd copilot-agentic-harness-guide && claude` | `CLAUDE.md`, which imports `AGENTS.md` |
   | Codex | `cd copilot-agentic-harness-guide && codex` | `AGENTS.md` |
3. **Already installed the harness?** Press **?** on its board, or type `/harness-help` in Copilot Chat. That one answers from your own copy.

Questions to start with:

- *What is this harness, and what problem does it solve?*
- *Is it a sandbox? What does it protect against, and what not?*
- *What does the gate refuse, and where is that in the code?*
- *Why does a write-back go to a new branch?*
- *How does a task move from one stage to the next: a skill or code?*
- *What can the agent do without me in autorun?*

## What is here

| Path | What it is |
| --- | --- |
| [INDEX.md](INDEX.md) | Every page and the questions its sections answer. Agents start here |
| [pages/](pages/) | The pages, and the only source of the knowledge: `00` at a glance, `11`–`25` one feature each, `31`–`36` how it is built, the maps, the limits and the design decisions, `37` why a harness on top of Copilot, Claude Code or Codex, `41` the ideas behind it, `90` release notes, `91` lessons and solutions |
| [AGENTS.md](AGENTS.md) | How an agent should answer from these pages. `CLAUDE.md` and `.github/copilot-instructions.md` lead to the same rules |
| [VERSION](VERSION) | The commit of the harness the pages describe. Code links point at that version |
| [RULES.md](RULES.md) | How a page is written and checked |
| [scripts/](scripts/) | `check.py` (every code link, the made files, the scan for private words), `build.py` (PDFs), `make.py` (INDEX and Copilot instructions), `repin.py` and `generate.py` (after a harness release) |

## Version

The pages describe harness **1.9.8** (commit `ff923b8e`). Code links point at that version; `37-why-a-harness.md` is pinned to the commit that adds the feature ledger it cites, and says so. For what changed in later versions, see the harness [release notes](https://github.com/Smars-Bin-Hu/copilot-agentic-harness/blob/main/docs/07-release-notes.md).

## After a harness release

The pages here are the source; the harness is the source of the facts. To bring the pages to a new harness version (`<new>` is its tag; the scripts read a clone of the harness, see [AGENTS.md](AGENTS.md)):

```bash
python3 scripts/generate.py --tag <new>                 # code map, test map and release notes, from the harness itself
python3 scripts/repin.py --from <old> --to <new> --report dist/repin/report.md   # every other page: new tag, new line numbers; sets VERSION
# fix by hand what the report lists, and the text the release made untrue; then
python3 scripts/make.py && python3 scripts/check.py     # INDEX.md and Copilot instructions; every link, the version, the scan
python3 scripts/build.py                                # one PDF per page into dist/pdf/ (needs pandoc, Google Chrome, playwright-core)
```

The PDFs are not kept in git: they are published as a zip in a GitHub Release. After the pages are committed and pushed, `python3 scripts/release.py` previews the Release (`harness-<version>`, one file `harness-guide-pdf-<version>.zip`) and `python3 scripts/release.py --apply` publishes it.

## License

Text and figures: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The scripts: MIT. See [LICENSE](LICENSE).
