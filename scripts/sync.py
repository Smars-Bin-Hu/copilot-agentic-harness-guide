#!/usr/bin/env python3
"""Make this repository's pages from the source of the Harness Guide. Python 3 standard library only.

  python3 scripts/sync.py <source repository> <ref>        e.g.  python3 scripts/sync.py ~/Developer/ai-exploration 67d6d00

The source keeps the Guide in `source/guide/` (pages/, fig/, img/). This script reads it at <ref> with `git show`
(it never touches the source's working tree) and writes pages/, fig/, img/, INDEX.md, VERSION and
.github/copilot-instructions.md here. Files here are made by this script: change the source, then run it again.

What it changes on the way:
  - {src:path#La-Lb} becomes a link to that file and those lines in the public harness repository, at the page's harness_tag;
  - `course:` lines and the internal paths of the team's slide courses are taken out; a team tutorial named in the text
    becomes a link to the harness doc that covers the same thing;
  - then a scan: anything that names a private place (see PRIVATE and scripts/deny.local.txt, which is not in git) stops
    the run before a file is written.
"""
import os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HARNESS = "https://github.com/Smars-Bin-Hu/copilot-agentic-harness"
NOT_PUBLIC = {"21-start-a-task"}  # a how-to page kept in the source for the team's tutorials
DOCS = {  # a team tutorial -> the public harness doc on the same thing
    "1 A day with the harness": ("Quick start", "docs/01-quickstart.md"),
    "2 A tour of the harness": ("Overview", "docs/00-overview.md"),
    "3 When the agent is stopped": ("Guardrails and the gate", "docs/12-guardrails-and-gate.md"),
    "4 Independent checks": ("Features: independent checks", "docs/02-features.md#independent-checks-reviewn"),
    "5 Outside systems and connections": ("Tool packs and MCP servers", "docs/13-tool-packs-and-mcp.md"),
    "6 Knowledge base": ("Knowledge base", "docs/08-knowledge-base.md"),
}
PRIVATE = [r"OneDrive", r"AI Exploration", r"3 Courses", r"\bM365\b", r"Microsoft 365", r"SharePoint", r"/Users/[A-Za-z]", r"C:\\Users\\[A-Za-z]", r"[\w.+-]+@[\w-]+\.[\w.]+"]


def git(src, *args):
    return subprocess.run(["git", "-C", src, *args], check=True, capture_output=True).stdout


def doc_link(name, tag):
    title, path = DOCS[name]
    return f"[{title}]({HARNESS}/blob/main/{path})"


def public(text, tag):
    text = re.sub(r"^course: .*\n", "", text, flags=re.M)
    text = re.sub(r"^Learn more: .*\n\n?", "", text, flags=re.M)
    text = re.sub(r"; the two Basic courses .*?told with no link\)", "", text)
    text = re.sub(r",? in the OneDrive folder `[^`]*`", "", text)
    text = re.sub(r",? in `?3 Courses/Harness tutorials/`?", "", text)
    text = re.sub(r";? ?they show the board of 1\.7\.45[^.;]*", "", text)
    text = re.sub(r'see the guide "Install the harness"[^.]*', f"see the harness [Quick start]({HARNESS}/blob/main/docs/01-quickstart.md)", text)
    text = re.sub(r'the guide "Install the harness" in `AI Exploration/4 Install the harness/`', f"the harness [Quick start]({HARNESS}/blob/main/docs/01-quickstart.md)", text)
    for name in DOCS:
        text = re.sub(r'(?<!\d)"?' + re.escape(name) + r'"?', doc_link(name, tag), text)
    text = re.sub(r"\bharness tutorials\b", "harness docs", text)
    text = re.sub(r"\bharness tutorial\b", "harness doc", text)
    text = re.sub(r"\btutorials\b", "docs", text)
    text = re.sub(r"\btutorial\b", "doc", text)

    def src(m):
        ref = m.group(1)
        path, _, lines = ref.partition("#")
        url = f"{HARNESS}/blob/{tag}/{path}" + (f"#{lines}" if lines else "")
        return f"([{ref}]({url}))"
    return re.sub(r"\{src:([^}]+)\}", src, text)


def meta(text):
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    out = {}
    for line in (m.group(1).splitlines() if m else []):
        k, _, v = line.partition(":")
        out[k.strip()] = v.strip()
    return out


def main():
    src, ref = sys.argv[1], sys.argv[2]
    names = [n.decode() for n in git(src, "ls-tree", "--name-only", ref, "source/guide/pages/").split()]
    pages = {}
    for name in names:
        stem = os.path.splitext(os.path.basename(name))[0]
        if stem in NOT_PUBLIC or not name.endswith(".md"):
            continue
        raw = git(src, "show", f"{ref}:{name}").decode("utf-8")
        tag = meta(raw)["harness_tag"]
        pages[stem] = public(raw, tag)
    deny = list(PRIVATE)
    local = os.path.join(HERE, "scripts", "deny.local.txt")
    if os.path.exists(local):
        deny += [line.strip() for line in open(local, encoding="utf-8") if line.strip() and not line.startswith("#")]
    found = []
    for stem, text in pages.items():
        for pattern in deny:
            for m in re.finditer(pattern, text, re.I):
                found.append(f"{stem}: {pattern}: …{text[max(0, m.start() - 60):m.end() + 60]!r}…")
    if found:
        print("\n".join(found[:60]))
        sys.exit(f"stopped: {len(found)} private words; nothing written")
    tags = sorted({meta(t)["harness_tag"] for t in pages.values()})
    if len(tags) != 1:
        sys.exit(f"stopped: the pages name more than one harness version: {tags}")
    for folder in ("pages", "fig", "img"):
        shutil.rmtree(os.path.join(HERE, folder), ignore_errors=True)
        os.makedirs(os.path.join(HERE, folder))
    for stem, text in pages.items():
        open(os.path.join(HERE, "pages", stem + ".md"), "w", encoding="utf-8").write(text)
        for pic in re.findall(r"\]\(((?:fig|img)/[^)]+)\)", text):
            data = git(src, "show", f"{ref}:source/guide/{pic}")
            open(os.path.join(HERE, pic), "wb").write(data)
    for stem in list(pages):  # pictures are referenced from pages/, so ../
        path = os.path.join(HERE, "pages", stem + ".md")
        text = open(path, encoding="utf-8").read()
        open(path, "w", encoding="utf-8").write(re.sub(r"\]\(((?:fig|img)/)", r"](../\1", text))
    rows = []
    for stem in sorted(pages):
        m = meta(pages[stem])
        heads = [h.split(":", 1)[-1].strip() for h in re.findall(r"^## (.+)$", pages[stem], re.M)]
        rows.append(f"| [{stem}](pages/{stem}.md) | {m.get('layer', '')} | {m.get('title', '')} | {'; '.join(heads)} |")
    index = ["# Index of the Harness Guide", "", f"Harness version: `{tags[0]}` ({HARNESS}/tree/{tags[0]}). Read this table first, then open at most three pages.",
             "", "Layers: `overview` (what it is), `concept` (one part: what, how, limits), `internals` (code level: functions, fields, defaults, order of checks), `reference` (code, test and version maps).", "",
             "| Page | Layer | Title | Sections (what it answers) |", "| --- | --- | --- | --- |", *rows, ""]
    open(os.path.join(HERE, "INDEX.md"), "w", encoding="utf-8").write("\n".join(index))
    open(os.path.join(HERE, "VERSION"), "w").write(tags[0] + "\n")
    agents = open(os.path.join(HERE, "AGENTS.md"), encoding="utf-8").read()
    os.makedirs(os.path.join(HERE, ".github"), exist_ok=True)
    open(os.path.join(HERE, ".github", "copilot-instructions.md"), "w", encoding="utf-8").write(
        "<!-- Made by scripts/sync.py from AGENTS.md (Copilot Chat on github.com reads only this file). Do not edit: edit AGENTS.md. -->\n\n" + agents)
    print(f"ok: {len(pages)} pages, harness {tags[0]}")


if __name__ == "__main__":
    main()
