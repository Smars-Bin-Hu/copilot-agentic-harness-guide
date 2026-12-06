#!/usr/bin/env python3
"""Make the two files that are made from others, and turn short citations into links. Python 3 standard library only.

  python3 scripts/make.py            both of the following
  python3 scripts/make.py links      in every page, {src:path#L10-L40} becomes the link to that place in the harness, at the page's harness_tag
  python3 scripts/make.py index      INDEX.md (from the front matter and the headings of the pages) and
                                     .github/copilot-instructions.md (a copy of AGENTS.md, because Copilot Chat on github.com reads only that file)

The pages are the source: nothing here writes a page except `links`, and `links` only rewrites the citations you typed in the short form.
INDEX.md and .github/copilot-instructions.md are never edited by hand; `scripts/check.py` fails when they are out of date.
"""
import collections, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import guidelib as g

COPILOT_NOTE = ('<!-- Made by scripts/make.py from AGENTS.md (Copilot Chat on github.com reads only this file). '
                'Do not edit it: edit AGENTS.md, then run `python3 scripts/make.py`. -->\n\n')


def render_index():
    pages = {n: g.parse(g.page_path(n)) for n in g.page_names()}
    tags = collections.Counter(meta['harness_tag'] for meta, _ in pages.values())
    main_tag = tags.most_common(1)[0][0]
    rows = []
    for n, (meta, body) in pages.items():
        heads = [h.split(':', 1)[-1].strip() for h, _ in g.sections(body) if h]
        rows.append(f"| [{n}](pages/{n}.md) | {meta.get('layer', '')} | {meta.get('title', '')} | {'; '.join(heads)} |")
    other = {n: m['harness_tag'] for n, (m, _) in pages.items() if m['harness_tag'] != main_tag}
    lines = ['# Index of the Harness Guide', '',
             f'Harness version: `{main_tag}` (commit `{g.read_version()}`, {g.HARNESS_URL}/tree/{main_tag}). Read this table first, then open at most three pages.', '']
    if other:
        lines += ['Pinned to another commit of the harness: ' + '; '.join(f'`{n}` to `{t}`' for n, t in other.items()) + '. The code locations in those pages say which.', '']
    lines += ['Layers: `overview` (what it is), `concept` (one part: what it is, how it works, its limits), `reference` (maps of the code and the tests), '
              '`idea` (the engineering ideas behind the harness), `history` (release notes, lessons and solutions).', '',
              '| Page | Layer | Title | Sections (what it answers) |', '| --- | --- | --- | --- |', *rows, '']
    return '\n'.join(lines)


def render_copilot_instructions():
    return COPILOT_NOTE + open(os.path.join(g.ROOT, 'AGENTS.md'), encoding='utf-8').read()


GENERATED = {'INDEX.md': render_index, os.path.join('.github', 'copilot-instructions.md'): render_copilot_instructions}


def write_generated():
    for rel, render in GENERATED.items():
        path = os.path.join(g.ROOT, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, 'w', encoding='utf-8').write(render())
        print('wrote', rel)


def write_links():
    n = 0
    for name in g.page_names():
        path = g.page_path(name)
        text = open(path, encoding='utf-8').read()
        tag = g.parse(path)[0]['harness_tag']
        new = g.markers_to_links(text, tag)
        if new != text:
            open(path, 'w', encoding='utf-8').write(new)
            k = len(g.MARKER.findall(text))
            n += k
            print(f'{name}: {k} citation(s) written as links')
    print(f'{n} short citation(s) turned into links')


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if what not in ('all', 'links', 'index'):
        sys.exit(__doc__)
    if what in ('all', 'links'):
        write_links()
    if what in ('all', 'index'):
        write_generated()
