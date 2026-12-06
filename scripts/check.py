#!/usr/bin/env python3
# The checks every Harness Guide page must pass. scripts/build.py runs them; run them alone with
#   python3 scripts/check.py [page or file ...]        (no names: every page in source/pages/)
# sources: every cited path and line range exists at the pinned harness tag; every section that states how the harness works cites code
# self-contained: every "##" heading names the page's subject, so a passage found on its own still says what it is about
# pictures: every picture exists and has a caption that says what it shows
# no footnotes (a footnote is cut away from its claim when the text is split)
# words: no press-release words
# no tutorial pointers: no page names a harness tutorial; the Guide gives the steps itself (source/RULES.md)
# no course lines: a place that builds the Guide for its readers adds its own course links; the pages have none
# The harness is read with `git show` in $HARNESS_REPO_DIR (default ~/Developer/DE-agentic-harness); it is never checked out.
import glob, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, 'source')
HARNESS = os.path.expanduser(os.environ.get('HARNESS_REPO_DIR', '~/Developer/DE-agentic-harness'))
MIN_CAPTION_WORDS = 5
BANNED = ['seamless', 'seamlessly', 'powerful', 'revolutionary', 'game-changer', 'cutting-edge', 'unlock', 'supercharge', 'leverage',
          'effortless', 'effortlessly', 'magic', 'magical', 'state-of-the-art', 'best-in-class', 'next-generation', 'empower',
          'transformative', 'incredible', 'amazing', 'world-class', 'ai-powered', '10x', 'simply', 'just works', 'under the hood']
LAYERS = ('overview', 'concept', 'how-to', 'reference', 'idea', 'history')  # history: 90 Release notes, 91 Lessons and solutions
# The removed harness tutorial PDFs (now planned as videos): the word, the folder and the titles that are not also Guide file names.
TUTORIAL = re.compile(r'tutorial|a day with the harness|a tour of the harness|when the agent is stopped', re.I)
_lines = {}


def parse(path):
    """(meta, body) of a page: the front matter as a dict, and the text after it."""
    text = open(path, encoding='utf-8').read()
    m = re.match(r'---\n(.*?)\n---\n', text, re.S)
    if not m:
        raise SystemExit(f'{path}: no front matter')
    meta, courses = {}, []
    for line in m.group(1).splitlines():
        if line.startswith('course: '):
            courses.append(line[8:])
        elif ':' in line:
            k, v = line.split(':', 1)
            meta[k.strip()] = v.strip()
    meta['courses'] = courses
    return meta, text[m.end():]


def refs(body):
    out = []
    for r in re.findall(r'\{src:([^}]+)\}', body):
        if r.strip() not in out:
            out.append(r.strip())
    return out


def file_lines(tag, path):
    if (tag, path) not in _lines:
        r = subprocess.run(['git', '-C', HARNESS, 'show', f'{tag}:{path}'], capture_output=True, text=True)
        _lines[(tag, path)] = None if r.returncode else r.stdout.count('\n') + 1
    return _lines[(tag, path)]


def sections(body):
    """(heading, text) for every '## ' section; the text before the first heading has heading None."""
    parts = re.split(r'^## (.+)$', body, flags=re.M)
    out = [(None, parts[0])]
    out += [(parts[i].strip(), parts[i + 1]) for i in range(1, len(parts), 2)]
    return out


def run(meta, body, base=SOURCE):
    """The problems of one page; `base` is the folder its picture paths start from."""
    p = []
    for k in ('title', 'subject', 'layer', 'file', 'harness_tag'):
        if not meta.get(k): p.append(f'front matter: "{k}:" is missing')
    if meta.get('layer') and meta['layer'] not in LAYERS: p.append(f'front matter: layer must be one of {", ".join(LAYERS)}')
    if meta.get('courses'): p.append('front matter: no "course:" lines here; a place that builds the Guide adds its own')
    tag, subject = meta.get('harness_tag', ''), meta.get('subject', '').lower()
    if tag and subprocess.run(['git', '-C', HARNESS, 'rev-parse', '--verify', '-q', tag + '^{commit}'], capture_output=True).returncode:
        return p + [f'harness {tag} is not in {HARNESS} (set HARNESS_REPO_DIR, or fetch the tag)']
    for ref in refs(body):
        path, _, rng = ref.partition('#')
        total = file_lines(tag, path)
        if total is None: p.append(f'{path} does not exist at {tag}'); continue
        if rng:
            m = re.fullmatch(r'L(\d+)(?:-L(\d+))?', rng)
            if not m: p.append(f'bad line range "{rng}" (use #L10 or #L10-L40)')
            elif m.group(2) and int(m.group(2)) < int(m.group(1)): p.append(f'{path}: line range {rng} runs backwards')
            elif int(m.group(2) or m.group(1)) > total: p.append(f'{path} has only {total} lines, cited {rng}')
    for head, text in sections(body):
        if head is None: continue
        if subject and subject not in head.lower(): p.append(f'section "{head}": the heading must name the subject "{meta["subject"]}"')
        if meta.get('layer') in ('overview', 'concept') and not re.search(r'\{src:', text) and not head.lower().endswith(('questions', 'terms')):
            p.append(f'section "{head}": no code location (every section on how the harness works cites code)')
    for alt, src in re.findall(r'!\[([^\]]*)\]\(([^)\s]+)', body):
        if not os.path.exists(os.path.join(base, src)): p.append(f'picture {src} does not exist')
        if len(alt.split()) < MIN_CAPTION_WORDS: p.append(f'picture {src}: the caption must say what it shows (at least {MIN_CAPTION_WORDS} words)')
    if re.search(r'\[\^[^\]]+\]', body): p.append('footnotes are not allowed: put the code location next to the claim')
    low = ' ' + re.sub(r'\s+', ' ', re.sub(r'\{src:[^}]+\}|`[^`]*`', ' ', body).lower()) + ' '
    for b in BANNED:
        if re.search(r'(?<![a-z0-9-])' + re.escape(b) + r'(?![a-z0-9-])', low): p.append(f'banned word "{b}"')
    for m in sorted({m.group(0).lower() for m in TUTORIAL.finditer(re.sub(r'\{src:[^}]+\}', ' ', body))}):
        p.append(f'names a harness tutorial ("{m}"): give the steps from the Guide, or name the Guide page that has them')
    return p


def page_paths(names):
    if not names:
        return sorted(glob.glob(os.path.join(SOURCE, 'pages', '*.md')))
    return [n if os.path.exists(n) else os.path.join(SOURCE, 'pages', n if n.endswith('.md') else n + '.md') for n in names]


def main(names):
    bad = 0
    for path in page_paths(names):
        meta, body = parse(path)
        probs = run(meta, body)
        name = os.path.splitext(os.path.basename(path))[0]
        print(f'{name}: ' + ('ok' if not probs else f'FAIL ({len(probs)})'))
        for x in probs: print('  -', x)
        bad += len(probs)
    if bad: sys.exit(f'{bad} problem(s)')


if __name__ == '__main__':
    main(sys.argv[1:])
