"""What the scripts of the Harness Guide share: where things are, the front matter of a page, the code citations, the harness repository.
Python 3 standard library only."""
import os, re, subprocess, sys
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = os.path.join(ROOT, 'pages')
DIST = os.path.join(ROOT, 'dist')  # everything the scripts build; not in git
HARNESS_URL = 'https://github.com/Smars-Bin-Hu/copilot-agentic-harness'
LAYERS = ('overview', 'concept', 'reference', 'idea', 'history')

# A code citation in a page is a link whose text is the cited place itself, pinned to the page's harness_tag:
#   ([path/to/file.py#L10-L40](https://github.com/<owner>/<repo>/blob/<tag>/path/to/file.py#L10-L40))
# `{src:path#L10-L40}` is the short way to write one: `python3 scripts/make.py links` turns it into the link above.
MARKER = re.compile(r'\{src:([^}]+)\}')
CITE = re.compile(r'\(\[(?P<ref>[^\]\n]+)\]\(' + re.escape(HARNESS_URL) + r'/blob/(?P<tag>[^/\s)]+)/(?P<uref>[^)\n]+)\)\)')
HARNESS_LINK = re.compile(re.escape(HARNESS_URL) + r'/blob/(?P<tag>[^/\s)]+)/(?P<uref>[^)\s]+)')


def url_ref(ref):
    """The cited place as it is written in a URL (a space in a file name becomes %20)."""
    return quote(ref, safe="/#-._~")


def cite(tag, ref):
    return f'([{ref}]({HARNESS_URL}/blob/{tag}/{url_ref(ref)}))'


def markers_to_links(text, tag):
    return MARKER.sub(lambda m: cite(tag, m.group(1).strip()), text)


def citations(body):
    """[(ref, tag, ok)] for every code citation of a page; ok is False when the link does not spell the cited place."""
    return [(m.group('ref'), m.group('tag'), url_ref(m.group('ref')) == m.group('uref')) for m in CITE.finditer(body)]


def parse(path):
    """(meta, body) of a page; meta has the front matter lines as strings."""
    text = open(path, encoding='utf-8').read()
    m = re.match(r'---\n(.*?)\n---\n', text, re.S)
    if not m:
        raise SystemExit(f'{path}: no front matter')
    meta = {}
    for line in m.group(1).splitlines():
        if ':' in line:
            k, v = line.split(':', 1)
            meta[k.strip()] = v.strip()
    return meta, text[m.end():]


def page_names():
    return sorted(os.path.splitext(f)[0] for f in os.listdir(PAGES) if f.endswith('.md'))


def page_path(name):
    return os.path.join(PAGES, name + '.md')


def sections(body):
    """(heading, text) for every '## ' section; the text before the first heading has heading None."""
    parts = re.split(r'^## (.+)$', body, flags=re.M)
    return [(None, parts[0])] + [(parts[i].strip(), parts[i + 1]) for i in range(1, len(parts), 2)]


def read_version():
    return open(os.path.join(ROOT, 'VERSION'), encoding='utf-8').read().strip()


def harness_repo():
    """Where a clone of the harness is: $HARNESS_REPO, or the one line of scripts/harness.local.txt (not in git), or the folder
    `copilot-agentic-harness` next to this repository. It is only read."""
    for cand in (os.environ.get('HARNESS_REPO'), _first_line(os.path.join(ROOT, 'scripts', 'harness.local.txt')),
                 os.path.join(os.path.dirname(ROOT), 'copilot-agentic-harness')):
        if cand and os.path.isdir(os.path.join(os.path.expanduser(cand), '.git')):
            return os.path.expanduser(cand)
    sys.exit('No clone of the harness found. Clone https://github.com/Smars-Bin-Hu/copilot-agentic-harness next to this repository, '
             'or set HARNESS_REPO, or put its path in scripts/harness.local.txt.')


def _first_line(path):
    return open(path, encoding='utf-8').readline().strip() if os.path.exists(path) else None


_cache = {}


def harness_git(*args, check=True):
    r = subprocess.run(['git', '-C', harness_repo(), *args], capture_output=True, text=True)
    if check and r.returncode:
        raise SystemExit(f'git {" ".join(args)} failed in the harness clone:\n{r.stderr}')
    return r


def file_lines(tag, path):
    """Number of lines of `path` at `tag` in the harness, or None when it does not exist there."""
    if (tag, path) not in _cache:
        r = harness_git('show', f'{tag}:{path}', check=False)
        _cache[(tag, path)] = None if r.returncode else len(r.stdout.splitlines())
    return _cache[(tag, path)]


def commit_of(tag):
    r = harness_git('rev-parse', '--verify', tag + '^{commit}', check=False)
    return r.stdout.strip() if r.returncode == 0 else None


def on_origin(commit):
    """True when the commit is on a branch the harness clone knows from its remote (so the links to it work on GitHub)."""
    r = harness_git('branch', '-r', '--contains', commit, check=False)
    return r.returncode == 0 and bool(r.stdout.strip())
