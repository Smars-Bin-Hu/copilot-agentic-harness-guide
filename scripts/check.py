#!/usr/bin/env python3
"""The checks every page of the Harness Guide must pass, and the scan for private words over the whole repository.
Python 3 standard library only; reads the harness clone (see guidelib.harness_repo) with `git show`, never changes it.

  python3 scripts/check.py [page names...]     exit 1 when a check fails; build.py runs the same page checks

sources:    every cited path and line range exists in the harness at the page's harness_tag; a citation is a link that spells the place it cites
            and names the page's own tag; no `{src:` left (run `python3 scripts/make.py links`) and no remains of a broken one; a link to a harness doc on main names a file that exists
self-contained: every "##" heading names the page's subject, so a passage found on its own still says what it is about; every section of an
            `overview` or `concept` page that says how the harness works cites code
pictures:   every picture exists and has a caption of at least 5 words, because an agent reads the caption and not the picture
words:      no footnotes (a footnote is cut away from its claim), no press-release words
made files: INDEX.md and .github/copilot-instructions.md are what `python3 scripts/make.py` would write
version:    VERSION is a commit of the harness, and the pages' tags point at it (a page pinned elsewhere is a note, not a failure)
private:    the scan: nothing in the repository names a private place (PRIVATE below, and scripts/deny.local.txt, which is not in git)
"""
import os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import guidelib as g
import make

MIN_CAPTION_WORDS = 5
MAX_FILES, MAX_PAGES = 50, 800  # how many PDFs, and how many PDF pages in all, the place they are loaded into takes (build.py counts them)
BANNED = ['seamless', 'seamlessly', 'powerful', 'revolutionary', 'game-changer', 'cutting-edge', 'unlock', 'supercharge', 'leverage',
          'effortless', 'effortlessly', 'magic', 'magical', 'state-of-the-art', 'best-in-class', 'next-generation', 'empower',
          'transformative', 'incredible', 'amazing', 'world-class', 'ai-powered', '10x', 'simply', 'just works', 'under the hood']
# Written with a character class so that this file does not contain the words it looks for.
PRIVATE = [r'One[D]rive', r'AI[ ]Exploration', r'3[ ]Courses', r'\bM3[6]5\b', r'Microsoft[ ]365', r'Share[P]oint',
           r'/Users/[A-Za-z]', r'C:\\Users\\[A-Za-z]', r'[\w.+-]+@[\w-]+\.[\w.]+']
NOT_SCANNED = {os.path.join('scripts', 'deny.local.txt'), os.path.join('scripts', 'harness.local.txt')}


def page_problems(name, meta, body, layout=None):
    """Problems of one page. `layout` is what the PDF build saw ({'broken': [pictures not loaded]}), or None when no PDF was built."""
    p = []
    for k in ('title', 'subject', 'layer', 'file', 'harness_tag'):
        if not meta.get(k):
            p.append(f'front matter: "{k}:" is missing')
    if meta.get('layer') and meta['layer'] not in g.LAYERS:
        p.append(f'front matter: layer must be one of {", ".join(g.LAYERS)}')
    if 'course' in meta:
        p.append('front matter: no "course:" lines in this repository')
    tag, subject = meta.get('harness_tag', ''), meta.get('subject', '').lower()
    if tag and g.commit_of(tag) is None:
        p.append(f'harness_tag "{tag}" is not a tag or commit of the harness')
        tag = ''
    if g.MARKER.search(body):
        p.append('a {src:...} citation is still in the short form: run `python3 scripts/make.py links`')
    for m in re.finditer(r'\{cite\(|::n=\d', g.CITE.sub('', body)):  # what is left of a citation that did not become a link
        p.append(f'broken citation: …{g.CITE.sub("", body)[max(0, m.start() - 40):m.end() + 20]!r}…')
    for ref, ctag, ok in g.citations(body):
        if not ok:
            p.append(f'citation "{ref}": the link does not spell the cited place (a space is %20)')
        if ctag != meta.get('harness_tag'):
            p.append(f'citation "{ref}" is pinned to {ctag}, the page to {meta.get("harness_tag")}')
        if not tag:
            continue
        path, _, rng = ref.partition('#')
        total = g.file_lines(tag, path)
        if total is None:
            p.append(f'{path} does not exist at {tag}')
        elif rng:
            m = re.fullmatch(r'L(\d+)(?:-L(\d+))?', rng)
            if not m:
                p.append(f'bad line range "{rng}" (use #L10 or #L10-L40)')
            elif m.group(2) and int(m.group(2)) < int(m.group(1)):
                p.append(f'{path}: line range {rng} runs backwards')
            elif int(m.group(2) or m.group(1)) > total:
                p.append(f'{path} has only {total} lines, cited {rng}')
    cites = {m.span() for m in g.CITE.finditer(body)}
    for m in g.HARNESS_LINK.finditer(body):  # a link into the harness that is not a citation: a doc on main
        if any(a <= m.start() < b for a, b in cites):
            continue
        if m.group('tag') != 'main':
            p.append(f'link to the harness at {m.group("tag")} that is not a citation: {m.group("uref")}')
        else:
            path = m.group('uref').split('#')[0]
            if g.file_lines(g.read_version(), path) is None:
                p.append(f'the harness doc {path} does not exist at {g.read_version()}')
    cited_sections = lambda text: bool(g.CITE.search(text))
    for head, text in g.sections(body):
        if head is None:
            continue
        if subject and subject not in head.lower():
            p.append(f'section "{head}": the heading must name the subject "{meta["subject"]}"')
        if meta.get('layer') in ('overview', 'concept') and not cited_sections(text) and not head.lower().endswith(('questions', 'terms')):
            p.append(f'section "{head}": no code location (every section on how the harness works cites code)')
    for alt, src in re.findall(r'!\[([^\]]*)\]\(([^)\s]+)', body):
        if not os.path.exists(os.path.join(g.PAGES, src)):
            p.append(f'picture {src} does not exist')
        if len(alt.split()) < MIN_CAPTION_WORDS:
            p.append(f'picture {src}: the caption must say what it shows (at least {MIN_CAPTION_WORDS} words)')
    if layout and layout.get('broken'):
        p.append(f'pictures not loaded: {", ".join(layout["broken"])}')
    if re.search(r'\[\^[^\]]+\]', body):
        p.append('footnotes are not allowed: put the code location next to the claim')
    low = ' ' + re.sub(r'\s+', ' ', re.sub(r'\(\[[^\]]*\]\([^)]*\)\)|`[^`]*`', ' ', body).lower()) + ' '
    for b in BANNED:
        if re.search(r'(?<![a-z0-9-])' + re.escape(b) + r'(?![a-z0-9-])', low):
            p.append(f'banned word "{b}"')
    return p


def totals(files, pages):
    p = []
    if files > MAX_FILES:
        p.append(f'{files} PDF files (max {MAX_FILES})')
    if pages is not None and pages > MAX_PAGES:
        p.append(f'{pages} PDF pages in all (max {MAX_PAGES})')
    return p


def made_files_problems():
    p = []
    for rel, render in make.GENERATED.items():
        path = os.path.join(g.ROOT, rel)
        if not os.path.exists(path) or open(path, encoding='utf-8').read() != render():
            p.append(f'{rel} is out of date: run `python3 scripts/make.py`')
    return p


def version_problems():
    """(problems, notes)"""
    p, notes = [], []
    version = g.read_version()
    commit = g.commit_of(version)
    if commit is None:
        return [f'VERSION "{version}" is not a commit of the harness'], notes
    pages = {n: g.parse(g.page_path(n))[0].get('harness_tag', '') for n in g.page_names()}
    for n, tag in pages.items():
        c = g.commit_of(tag)
        if c and c != commit:
            notes.append(f'{n} is pinned to {tag} ({c[:8]}), not to VERSION ({commit[:8]})' + ('' if g.on_origin(c) else
                         f': that commit is not on the harness remote, so its links do not open on GitHub until it is pushed'))
    first = os.path.join(g.PAGES, '00-at-a-glance.md')
    if os.path.exists(first) and version not in open(first, encoding='utf-8').read():
        p.append(f'pages/00-at-a-glance.md does not name the version {version} (edit its version sentence after a release)')
    if not g.on_origin(commit):
        p.append(f'VERSION {version}: the commit is not on the harness remote, so the links do not open on GitHub')
    return p, notes


def scan():
    """Private words in any file git would put in the repository (tracked, or untracked and not ignored)."""
    deny = list(PRIVATE)
    local = os.path.join(g.ROOT, 'scripts', 'deny.local.txt')
    if os.path.exists(local):
        deny += [l.strip() for l in open(local, encoding='utf-8') if l.strip() and not l.startswith('#')]
    files = subprocess.run(['git', '-C', g.ROOT, 'ls-files', '-co', '--exclude-standard'], capture_output=True, text=True, check=True).stdout.split('\n')
    found = []
    for rel in filter(None, files):
        if rel in NOT_SCANNED or not os.path.isfile(os.path.join(g.ROOT, rel)):
            continue
        try:
            text = open(os.path.join(g.ROOT, rel), encoding='utf-8').read()
        except UnicodeDecodeError:
            continue  # a picture
        for pat in deny:
            for m in re.finditer(pat, text, re.I):
                found.append(f'{rel}: private word /{pat}/: …{text[max(0, m.start() - 40):m.end() + 40]!r}…')
    return found


def main(names):
    problems, notes = [], []
    all_names = g.page_names()
    for n in names or all_names:
        if n not in all_names:
            sys.exit(f'no such page: {n}')
        meta, body = g.parse(g.page_path(n))
        problems += [f'{n}: {x}' for x in page_problems(n, meta, body)]
    if not names:
        problems += made_files_problems()
        vp, notes = version_problems()
        problems += vp
        problems += scan()
        files = len(all_names)
        problems += totals(files, None)
    for x in notes:
        print('note:', x)
    if problems:
        print(f'FAIL: {len(problems)} problem(s)')
        for x in problems[:80]:
            print('  -', x)
        if len(problems) > 80:
            print(f'  ... and {len(problems) - 80} more')
        sys.exit(1)
    print(f'All checks passed: {len(names or all_names)} page(s)' + ('' if names else ', the made files, the version and the private-word scan') + '.')


if __name__ == '__main__':
    main(sys.argv[1:])
