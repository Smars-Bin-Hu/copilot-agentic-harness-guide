#!/usr/bin/env python3
"""Make the pages agents read from the Guide's source. Python 3 standard library only.

  python3 scripts/build.py [--no-check]

Reads source/pages/, source/fig/, source/img/ and writes pages/, fig/, img/, INDEX.md, VERSION and
.github/copilot-instructions.md. Those files are made by this script: change the source, then run it again.

On the way:
  - the checks of scripts/check.py run on every page (--no-check skips them, for a computer without the harness repository);
  - {src:path#La-Lb} becomes a link to that file and those lines in the public harness repository, at the page's harness_tag;
  - a scan: anything that names a private place (PRIVATE, and scripts/deny.local.txt, which is not in git) stops the run
    before a file is written. Run it before every commit: the source is public too.
"""
import os, re, shutil, sys

import check

HERE = check.ROOT
SOURCE = check.SOURCE
HARNESS = "https://github.com/Smars-Bin-Hu/copilot-agentic-harness"
PRIVATE = [r"OneDrive", r"AI Exploration", r"3 Courses", r"\bM365\b", r"Microsoft 365", r"SharePoint", r"/Users/[A-Za-z]", r"C:\\Users\\[A-Za-z]", r"[\w.+-]+@[\w-]+\.[\w.]+"]


def links(text, tag):
    def src(m):
        ref = m.group(1)
        path, _, lines = ref.partition("#")
        url = f"{HARNESS}/blob/{tag}/{path}" + (f"#{lines}" if lines else "")
        return f"([{ref}]({url}))"
    return re.sub(r"\{src:([^}]+)\}", src, text)


def deny_list():
    deny = list(PRIVATE)
    local = os.path.join(HERE, "scripts", "deny.local.txt")
    if os.path.exists(local):
        deny += [line.strip() for line in open(local, encoding="utf-8") if line.strip() and not line.startswith("#")]
    else:
        print("note: scripts/deny.local.txt is missing; only the built-in private words are scanned")
    return deny


def scan(texts):
    found = []
    for pattern in deny_list():
        for name, text in texts.items():
            for m in re.finditer(pattern, text, re.I):
                found.append(f"{name}: {pattern}: …{text[max(0, m.start() - 60):m.end() + 60]!r}…")
    return found


def main(args):
    raw, pages, bad = {}, {}, []
    for path in check.page_paths([]):
        stem = os.path.splitext(os.path.basename(path))[0]
        raw[stem] = open(path, encoding="utf-8").read()
        meta, body = check.parse(path)
        if "--no-check" not in args:
            bad += [f"{stem}: {p}" for p in check.run(meta, body)]
        pages[stem] = links(raw[stem], meta["harness_tag"])
    if bad:
        print("\n".join(bad))
        sys.exit(f"stopped: {len(bad)} check problem(s); nothing written")
    others = {os.path.relpath(p, HERE): open(p, encoding="utf-8").read()
              for p in [os.path.join(SOURCE, "RULES.md"), os.path.join(HERE, "AGENTS.md"), os.path.join(HERE, "README.md")] if os.path.exists(p)}
    found = scan({**raw, **others})
    if found:
        print("\n".join(found[:60]))
        sys.exit(f"stopped: {len(found)} private words; nothing written")
    tags = sorted({check.parse(p)[0]["harness_tag"] for p in check.page_paths([])})
    if len(tags) != 1:
        sys.exit(f"stopped: the pages name more than one harness version: {tags}")
    for folder in ("pages", "fig", "img"):
        shutil.rmtree(os.path.join(HERE, folder), ignore_errors=True)
        os.makedirs(os.path.join(HERE, folder))
    for stem, text in pages.items():
        for pic in re.findall(r"\]\(((?:fig|img)/[^)]+)\)", text):
            shutil.copyfile(os.path.join(SOURCE, pic), os.path.join(HERE, pic))
        # pictures are referenced from pages/, so ../
        text = re.sub(r"\]\(((?:fig|img)/)", r"](../\1", text)
        open(os.path.join(HERE, "pages", stem + ".md"), "w", encoding="utf-8").write(text)
    rows = []
    for stem in sorted(pages):
        meta, body = check.parse(os.path.join(SOURCE, "pages", stem + ".md"))
        heads = [h.split(":", 1)[-1].strip() for h in re.findall(r"^## (.+)$", body, re.M)]
        rows.append(f"| [{stem}](pages/{stem}.md) | {meta.get('layer', '')} | {meta.get('title', '')} | {'; '.join(heads)} |")
    index = ["# Index of the Harness Guide", "", f"Harness version: `{tags[0]}` ({HARNESS}/tree/{tags[0]}). Read this table first, then open at most three pages.",
             "", "Layers: `overview` (what it is), `concept` (one part: what, how, limits), `reference` (code and test maps), `history` (release notes, lessons), `idea` (the ideas behind it).", "",
             "| Page | Layer | Title | Sections (what it answers) |", "| --- | --- | --- | --- |", *rows, ""]
    open(os.path.join(HERE, "INDEX.md"), "w", encoding="utf-8").write("\n".join(index))
    open(os.path.join(HERE, "VERSION"), "w").write(tags[0] + "\n")
    agents = open(os.path.join(HERE, "AGENTS.md"), encoding="utf-8").read()
    os.makedirs(os.path.join(HERE, ".github"), exist_ok=True)
    open(os.path.join(HERE, ".github", "copilot-instructions.md"), "w", encoding="utf-8").write(
        "<!-- Made by scripts/build.py from AGENTS.md (Copilot Chat on github.com reads only this file). Do not edit: edit AGENTS.md. -->\n\n" + agents)
    print(f"ok: {len(pages)} pages, harness {tags[0]}")


if __name__ == "__main__":
    main(sys.argv[1:])
