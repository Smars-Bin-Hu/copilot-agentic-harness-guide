# Harness Guide: writes the pages Code map (32), Test map (33) and Release notes (90) from the harness repository at a tag.
# Run from anywhere:  python3 scripts/generate.py --tag 1.9.8 [--no-fit] [--level N] [--only code|test|release ...]
# Reads the harness with `git show <tag>:<path>` and `git ls-tree` in the clone that scripts/guidelib.py finds (never checks anything out).
# Writes pages/32-code-map.md, 33-test-map.md and 90-release-notes.md in the format of RULES.md, with a citation link (a {src:path#Lx-Ly}
# written as a link by guidelib) for every entry:
#   32 Code map: at module level only (the entry points and the hook extension, the engine core, the gate, the parts of the task module,
#      observe and evalcheck, policies, contracts, tool packs, agents, skills, text rules); a module's files are named, not cited one by one.
#   33 Test map: only the tests that guard a guarantee (gate, guardrails and integrity, approvals and person checks, write-back and git,
#      read-only turns, fail closed), the tests that guard the whole, how the tests run, and how `eval check` judges a run.
#   90 Release notes: one line for each Added, Changed and Retired entry of docs/07-release-notes.md, with its version and the line of the entry;
#      Fixed only when it touches safety (SAFETY_FIXED); grouped by minor version, newest first.
# It OVERWRITES those three pages. A correction by hand belongs in this script, not in the page: CODE_OWN (code map), DOC_FIXES and DOC_OWN (test map),
# SCOPED, NOTE_OWN and HAND_NOTES (release notes), CODE_UNITS (the units of the code map). Read `git diff`, and read those texts again after a release.
# It prints new engine files that no unit names, and the files the last unit of modules/task took because no other unit names them: a new file there is easy to miss.
# It then builds each page (scripts/build.py, so it needs what build.py needs) and, while its PDF is over its page budget (BUDGET), writes it again with less
# text per entry (shorter sentences, fewer key classes, shorter lead-ins); --no-fit writes the fullest text and builds nothing.
import argparse, ast, json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import guidelib as g
PAGES = g.PAGES
BUDGET = {'32-code-map': 14, '33-test-map': 10, '90-release-notes': 23}
HISTORY_LAYER = 'history'
RUN = 8  # entries of the release notes under one location in the Release notes page

# ---------- reading the harness at a tag ----------

def git(*args):
    r = subprocess.run(['git', '-C', g.harness_repo(), *args], capture_output=True, text=True)
    if r.returncode: raise SystemExit(f'git {" ".join(args)} failed:\n{r.stderr}')
    return r.stdout

_shown = {}
def show(tag, path):
    if (tag, path) not in _shown: _shown[(tag, path)] = git('show', f'{tag}:{path}')
    return _shown[(tag, path)]

def ls(tag, prefix):
    return [p for p in git('ls-tree', '-r', '--name-only', tag, '--', prefix).splitlines() if p]

def docstring(tag, path):
    """(text, first line, last line) of a Python file's module docstring, or None."""
    try: tree = ast.parse(show(tag, path))
    except SyntaxError: return None
    if tree.body and isinstance(tree.body[0], ast.Expr) and isinstance(getattr(tree.body[0], 'value', None), ast.Constant) \
            and isinstance(tree.body[0].value.value, str):
        n = tree.body[0]
        return n.value.value, n.lineno, n.end_lineno
    return None

def comment_header(tag, path):
    """The comment lines at the top of a script, page or style file: (text, first line, last line), or None."""
    lines, start, out = show(tag, path).splitlines(), None, []
    for i, line in enumerate(lines, 1):
        s = line.strip()
        if i == 1 and s.startswith('#!'): continue
        if s.lower() in ('@echo off',): continue
        m = re.match(r'^(?://|#|rem\b|::)\s?(.*)$', s, re.I)
        if m and not s.startswith('#!'):
            start = start or i; out.append(m.group(1)); continue
        if s.startswith('/*') and not out:
            j = i; body = []
            while j <= len(lines):
                body.append(lines[j - 1].strip().lstrip('/*').rstrip('*/').strip('* ').strip())
                if '*/' in lines[j - 1]: break
                j += 1
            return ' '.join(b for b in body if b), i, j
        break
    return (' '.join(out), start, start + len(out) - 1) if out else None

def front_matter(tag, path):
    """Simple YAML front matter of a Markdown file: {key: (value, line)}."""
    lines = show(tag, path).splitlines()
    if not lines or lines[0].strip() != '---': return {}
    out, i = {}, 1
    while i < len(lines) and lines[i].strip() != '---':
        m = re.match(r'^([A-Za-z_][\w-]*):\s*(.*)$', lines[i])
        if m:
            key, val, at = m.group(1), m.group(2).strip(), i + 1
            if val in ('>', '|', '>-', '|-', '>+', '|+'):
                block = []
                while i + 1 < len(lines) and (lines[i + 1].startswith(' ') or not lines[i + 1].strip()):
                    i += 1; block.append(lines[i].strip())
                val = ' '.join(b for b in block if b)
            elif val[:1] in ('"', "'"):
                q = val[0]
                while not (len(val) > 1 and val.endswith(q)) and i + 1 < len(lines):
                    i += 1; val += ' ' + lines[i].strip()
                val = val[1:-1].replace("''", "'") if q == "'" else val[1:-1].replace('\\"', '"')
            out[key] = (val, at)
        i += 1
    return out

def first_paragraph_md(tag, path):
    """The first plain paragraph of a Markdown file (after front matter and headings): (text, first line, last line)."""
    lines = show(tag, path).splitlines()
    i = 0
    if lines and lines[0].strip() == '---':
        i = 1
        while i < len(lines) and lines[i].strip() != '---': i += 1
        i += 1
    while i < len(lines):
        s = lines[i].strip()
        if s and not s.startswith(('#', '>', '|', '```', '<!--', '-', '*', '![')): break
        i += 1
    if i >= len(lines): return None
    start, buf = i + 1, []
    while i < len(lines) and lines[i].strip():
        buf.append(lines[i].strip()); i += 1
    return ' '.join(buf), start, i

def h1(tag, path):
    for n, line in enumerate(show(tag, path).splitlines(), 1):
        if line.startswith('# '): return line[2:].strip(), n
    return None

def key_line(tag, path, key, after=1):
    """The line of `"key":` in a JSON file, at or after a line."""
    for n, line in enumerate(show(tag, path).splitlines(), 1):
        if n >= after and re.match(r'\s*"' + re.escape(key) + r'"\s*:', line): return n
    return None

# ---------- turning source text into safe, short Markdown ----------

CJK = re.compile(r'[　-鿿＀-￯]')
REPLACE = {'simply': '', 'leverage': 'use', 'leverages': 'uses', 'unlock': 'open', 'unlocks': 'opens', 'powerful': 'strong',
           'magic': 'marker', 'seamless': 'smooth', 'seamlessly': 'smoothly', 'effortless': 'easy', 'empower': 'let',
           'amazing': 'good', 'incredible': 'large', 'supercharge': 'speed up', 'magical': 'special'}

_ID = r'(?:[A-Z]{1,4}-?\d+[A-Za-z0-9-]*|[A-Z]{1,4}-[A-Z]+\d*[A-Za-z0-9-]*)'
ITEM_ID = re.compile(r'^' + _ID + r'(?:\s+(?:' + _ID + r'|\d+[A-Za-z0-9-]*|[A-Z]{1,4}|\.\.\.|…|to|and))*$')

def drop_ids(m):
    """In a parenthesis, drop the internal item numbers of the harness's own plans (M15-4, B71, C13 FR 17a); keep versions and words."""
    tokens = [t.strip() for t in m.group(1).split(',')]
    keep = [t for t in tokens if t and not ITEM_ID.match(t)]
    return '(' + ', '.join(keep) + ')' if keep else ''

def code_split(text):
    """Pieces of text, alternately outside and inside backtick spans (outside first)."""
    return re.split(r'(`[^`]*`)', text)

def clean(text):
    """One line; no Chinese (internal file names of test rounds); no press-release words; Markdown escaped outside code."""
    text = re.sub(r'\s+', ' ', text).strip()
    text = re.sub(r'(?<!!)\[([^\[\]]+)\]\([^()\s]+\)', r'\1', text)          # a link of the harness's own file: its words
    text = re.sub(r'\s*\([^()]*' + CJK.pattern + r'[^()]*\)', '', text)       # a parenthesis that names a Chinese file
    text = re.sub(r'\(([^()`]*)\)', drop_ids, text)                              # internal item numbers (M15-4, B71, C13 FR 17a)
    parts = code_split(text)
    out = []
    for k, part in enumerate(parts):
        if k % 2:  # code span
            if CJK.search(part): continue
            out.append(part.replace('[^', '[ ^')); continue
        part = CJK.sub('', part)
        for w, r in REPLACE.items():
            part = re.sub(r'(?i)(?<![a-z0-9-])' + w + r'(?![a-z0-9-])', r, part)
        part = re.sub(r'(?i)under the hood', 'inside', part)
        part = re.sub(r'(?<![\w*])\*([A-Z][^*]{0,40})\*(?![\w*])', r'\1', part)  # *Start*: the name of a button
        part = part.replace('**', '')  # bold inside a text that may be cut: the pair would not survive the cut
        part = re.sub(r'([\\*_<>$~^\[\]#|])', r'\\\1', part)
        out.append(part)
    text = ''.join(out)
    text = re.sub(r'\(\s*\)', '', text)
    text = re.sub(r'\s+([,.;:)])(?=\s|$)', r'\1', text)
    return re.sub(r'\s{2,}', ' ', text).strip()

def sentences(text):
    """Split at '. ', '? ', '! ' (outside code spans) before a capital letter, a digit or a backtick."""
    parts, cur = [], ''
    for k, piece in enumerate(code_split(text)):
        if k % 2: cur += piece; continue
        bits = re.split(r'(?<=[.!?])\s+(?=[A-Z0-9`"(])', piece)
        for j, b in enumerate(bits):
            if j: parts.append(cur.strip()); cur = ''
            cur += b
    if cur.strip(): parts.append(cur.strip())
    return parts

def shorten(text, max_sentences, max_chars):
    """The first sentences of a text, at most max_chars long (cut at a word, never inside a code span)."""
    ss = sentences(text) or [text]
    out = ' '.join(ss[:max_sentences])
    k = max_sentences
    while k < len(ss) and len(out) < 80 and len(out) + 1 + len(ss[k]) <= max_chars:  # a very short first sentence takes the next one
        out += ' ' + ss[k]; k += 1
    if len(out) > max_chars:
        cuts, code = [], False
        for i, ch in enumerate(out[:max_chars + 1]):
            if ch == '`': code = not code
            elif ch == ' ' and not code: cuts.append(i)
        out = out[:cuts[-1] if cuts else max_chars].rstrip(' ,;:(') + ' …'
    if out.count('`') % 2: out += '`'
    return re.sub(r' {2,}', ' ', out)

def clause(text, max_chars):
    """The first sentence of a text; when it is too long, up to the last end of a clause that fits, marked as cut. '' when no clause ends in time: half a clause says nothing, or the opposite."""
    out = (sentences(text) or [text])[0]
    if len(out) <= max_chars: return out
    cuts, code = [], False
    for i, ch in enumerate(out[:max_chars + 1]):
        if ch == '`': code = not code
        elif not code and i >= 30 and (ch in ',;:' and out[i + 1:i + 2] == ' ' or ch == ' ' and out[i + 1:i + 2] == '('): cuts.append(i)
    cuts = [i for i in cuts if out[:i].count('(') == out[:i].count(')')]
    return out[:cuts[-1]].rstrip(' ,;:') + ' …' if cuts else ''

VER = re.compile(r'(?<![\w.])(?:1\.\d+(?:\.\d+|\.x)?|2\.0)(?![\w.])')

LEAD = re.compile(r'^\s*(?:\([^()]{0,80}\)\s*[,:]?|C\d+(?:\s+block\s+\w+)?\s*[,:]|Item \d+[a-z]?(?:\s*\([^()]*\))?\s*:|[A-Z]{2,}\s+[A-Z]\d+(?:-[A-Z]?\d+)?\s*:|[A-Z]-?\d+(?:-\d+)?\s*:|[,:])\s*')

def strip_versions(text):
    """Drop the history a docstring carries: a short parenthesis with a version in it, and '1.7.38, C13 block F2:' at the start."""
    def paren(m):
        g = m.group(1)
        return '' if (VER.search(g) or re.search(r'\b(?:stage|step|delivery|round)\b', g)) and len(g) <= 45 and '`' not in g else m.group(0)
    text = re.sub(r'\s*\(([^()]*)\)', paren, text)
    text = re.sub(r',?\s+since ' + VER.pattern + r',?', '', text)
    text = re.sub(r'^\s*(?:(?:' + VER.pattern + r')[,:]?\s*)+(?:(?:step|delivery|stage|block)\s+\w+[,:]?\s*)?(?:C\d+\s+(?:block\s+)?\w+[,:]?\s*)?', '', text)
    text = re.sub(r'(?<=\. )' + VER.pattern + r':\s*', '', text)
    for _ in range(3): text = LEAD.sub('', text, count=1)  # what is left at the start once the ids are gone
    text = re.sub(r'\s+', ' ', text).strip()
    return text[:1].upper() + text[1:] if text else text

def doc_summary(text, max_sentences, max_chars):
    """The first paragraph of a docstring, without its indented tables, cleaned and shortened."""
    para = []
    for line in text.strip().splitlines():
        if not line.strip():
            if para: break
            continue
        if line.startswith('  ') and para: break
        para.append(line.strip())
    return shorten(clean(strip_versions(' '.join(para))), max_sentences, max_chars)

def phrase(camel):
    """WaitingForAPersonIsNotToolTimeTests -> 'waiting for a person is not tool time'."""
    name = re.sub(r'Tests?$', '', camel)
    words = re.findall(r'[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+|\d+', name)
    return ' '.join(w if (w.isupper() and len(w) > 1) else w.lower() for w in words)

def table_cell(text):
    """Text for one cell of a pipe table: a '|' inside a code span would end the cell."""
    parts = code_split(text)
    return ''.join(p.replace('|', '\\|') if k % 2 else p for k, p in enumerate(parts))

def cite(path, a=None, b=None):
    if a is None: return '{src:' + path + '}'
    return '{src:' + path + f'#L{a}' + (f'-L{b}' if b and b != a else '') + '}'

def front(title, subject, file, tag, layer='reference'):
    return f'---\ntitle: {title}\nsubject: {subject}\nlayer: {layer}\nfile: {file}\nharness_tag: {tag}\n---\n'

def node_lines(tag, path, name):
    """(first line, last line) of the class or function `name` in a Python file (the first one found)."""
    for node in ast.walk(ast.parse(show(tag, path))):
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            return node.lineno, node.end_lineno
    raise SystemExit(f'{name} not found in {path} at {tag}')

# ---------- 32 Code map (module level) ----------

EN = '.harness/engine/'

# One unit is one module (or one part of the task module) of the engine: (label, folder under .harness/engine/, file names without extension
# separated by spaces; "kb*" is every file that starts with kb; messages is also messages.en.json and messages.zh.json), the file whose
# module docstring says what the unit does). First match wins; a file that no unit names goes to "other files" of its folder.
CODE_UNITS = {
    'entry points and the hook extension': [
        ('The hook entry and how it is started', '', 'hook launch hookclient hookdeadline', 'hook.py'),
        ('The command line', '', 'cli', 'cli.py'),
        ('Doctor', '', 'doctor', 'doctor.py'),
        ('The integrity list of the guardrail files', '', 'integrity', 'integrity.py'),
        ('Adapters (Copilot payloads in and out)', 'adapters', '*', 'adapters/__init__.py'),
        ('The module package', 'modules', '__init__', 'modules/__init__.py'),
    ],
    'engine core': [
        ('Events, session state, policy and messages', 'core', '__init__ events context state config registry paths repo_paths schema once procenv filecache treewatch '
         'lazywork failopen user output render messages clip miniyaml', 'core/__init__.py'),
        ('Approvals, person checks and held calls', 'core', 'approval approvals approvedrun personcmds boardperson outbox gitcard termcard pinfiles inputfiles statements '
         'askmark breaker', 'core/approval.py'),
        ('Guardrail floor and shared reading', 'core', 'guardrails govern gitread', 'core/guardrails.py'),
        ('Logs and call records', 'core', 'logs callrecord calls redact unseen hookack postmatch', 'core/logs.py'),
        ('Tasks, targets and watched jobs', 'core', 'tasks autorunfiles watches targets notify', 'core/tasks.py'),
        ('Connections, outside systems and tool packs', 'core', 'connections connlayers systems toolpacks reach netonly launchenv netway procrun programs pinpython '
         'readyitems', 'core/connections.py'),
        ('Write passes: the last check before a tool pack\'s own program writes', 'core', 'writepass', 'core/writepass.py'),
        ('Network drives of a Windows server', 'core', 'netdrives winnet', 'core/netdrives.py'),
        ('Knowledge base and company content', 'core', 'kb* domainskills company standards', 'core/kbstd.py'),
        ('Copilot and the board\'s agent host', 'core', 'agenthost ahp copilot_events copilotacct ghauth oldhooks', 'core/agenthost.py'),
        ('Speed and pace', 'core', 'meter pace speed speedhist speedhost speednet', 'core/speed.py'),
        ('Setup and the first-run wizard', 'core', 'setup wizard reinstall shortcmd starticon', 'core/setup.py'),
        ('The self-upgrade', 'core', 'updateapply updatecheck updatestate', 'core/updateapply.py'),
        ('Skills: the catalog, the pins and taking in a skill', 'core', 'skillcatalog skillpins skillintake kindskills skillboard skillcheck skillgroups', 'core/skillcatalog.py'),
    ],
    'gate module': [
        ('The gate handler, its policy and its refusals', 'modules/gate', '__init__ handler policy builtin fallback failclosed rules commands approvals outbox',
         'modules/gate/handler.py'),
        ('Terminal commands and git', 'modules/gate', 'terminal shellwords shellvars readings harnesscmd gitcmd gitcard buildtools scriptcheck listrules',
         'modules/gate/terminal.py'),
        ('The checker: a Copilot model that reports to the harness', 'modules/gate', 'checker plainread', 'modules/gate/checker.py'),
        ('A terminal line cut into its parts', 'modules/gate', 'segments', 'modules/gate/segments.py'),
        ('Secret files and a broken target file', 'modules/gate', 'keyguard targetfault', 'modules/gate/keyguard.py'),
        ('Outside systems, waiting and watched jobs', 'modules/gate', 'external pin wait jobwatch', 'modules/gate/external.py'),
        ('Network drives the person saved', 'modules/gate', 'drives', 'modules/gate/drives.py'),
        ('Read-only chats', 'modules/gate', 'askturn superagent', 'modules/gate/askturn.py'),
    ],
    'task module: hook service and judge guard': [
        ('The board\'s judging service for hook calls', 'modules/task', 'hookserve', 'modules/task/hookserve.py'),
        ('The guard of the board\'s own chats', 'modules/task', 'judgeguard', 'modules/task/judgeguard.py'),
    ],
    'task module: autorun': [
        ('Autorun: the run, its start, its relay and its spend limit', 'modules/task', 'autorun autorun_board autorun_relay autorun_spend autorun_start',
         'modules/task/autorun.py'),
        ('Subagents, workers and the choice of a model', 'modules/task', 'subagents subcalls subpick modelcheck modellist modelwords thinkfacts '
         'thinklevel thinkroute taskagents', 'modules/task/subagents.py'),
    ],
    'task module: super agent': [
        ('The super agent chat and its home', 'modules/task', 'superbrain superhome superjournal supermemory supercontext superlearn superskills supernames '
         'supernotes superday superloops superaccounts superbrief superfacts superstops superview superpreview superadvice superchats superfiles supernew superpower superspare', 'modules/task/superbrain.py'),
        ('What the board does for the super agent', 'modules/task', 'superexec superrun superact superdirect superroute supercand superprompt superundo',
         'modules/task/superexec.py'),
    ],
    'task module: board server and pages': [
        ('The board server', 'modules/task', 'boardserve boardacts boardbg boardlook boardnumbers boardpairs boardsplash boardstream boardterm boardtopics '
         'bundlejob hostmemo pickwindow boardwindow', 'modules/task/boardserve.py'),
        ('The state hub and the pages of a task', 'modules/task', 'statehub streamindex taskboard taskdesk taskhtml taskparts taskstages tasksub tasktrace '
         'taskfiles taskfileedit taskinbox taskrun tasksize health mdtree cmdview outview stmtview rewind openfolder', 'modules/task/statehub.py'),
        ('Chats and the link to VS Code', 'modules/task', 'vslink chat* callmatch promptsource skillsend helpchat', 'modules/task/vslink.py'),
        ('The Enter screen, setup and the knowledge base windows', 'modules/task', 'ready reachcheck setupjob kbview kbsetup companyview runtimeclean',
         'modules/task/ready.py'),
    ],
    'task module: checks, records and reports': [
        ('Independent checks and the review of how the agent worked', 'modules/task', 'taskreview reviewcheck gatereview tasksnap perfdata perfreview perfroll',
         'modules/task/taskreview.py'),
        ('Evidence, run records and reports', 'modules/task', 'evidence runrecord testrecord testdefects callrecord steps taskinsight task_report',
         'modules/task/evidence.py'),
    ],
    'task module: task life, commands and write-back': [
        ('Write-back to target repositories', 'modules/task', 'promote_target basesync refs commitmsg taskqueue', 'modules/task/promote_target.py'),
        ('The task, its life and its commands', 'modules/task', '*', 'modules/task/task.py'),  # everything the units above did not take
    ],
    'observe and evalcheck modules': [
        ('Observe: the log of a session and the numbers read from it', 'modules/observe', '*', 'modules/observe/__init__.py'),
        ('Evalcheck: fixed scenarios and `eval check`', 'modules/evalcheck', '*', 'modules/evalcheck/__init__.py'),
    ],
}

# A module whose own docstring is out of date or breaks off when it is cut: (words the docstring must still hold, the text the Guide gives in its place).
# When the words are gone the script stops: read the docstring and this text again.
CODE_OWN = {
    'modules/gate/handler.py': ('never blocks a read', 'The gate\'s hook handler. It judges every call before it runs (PreToolUse) and keeps its own state on four other events. It guards writes and some reads: '
                                'the harness\'s own secrets and the files on the sensitive-file list. For a chat that holds a task it keeps the edit tools inside the task\'s folder.'),
    'modules/gate/keyguard.py': ('Who may read the secret files', 'Who may read the secret files: `.harness/.env` (the person\'s identities), the key of the board\'s judging service, and the two approval records of the board, '
                                 'which hold the codes of the held calls. A read that names one is refused; a recursive search from the terminal is an accepted limit.'),
    'modules/task/task.py': ('two approvals by the person (the plan, the promote)', 'A task: one agent, a task folder, and the person\'s decisions: a requirement confirmed where the kind needs it, the plan and the promote approved, the result accepted.'),
}

def own_text(table, key, doc):
    """The Guide's own text for a docstring, or None; stops when the docstring no longer says what the text was written against."""
    if key not in table: return None
    words, text = table[key]
    if words not in re.sub(r'\s+', ' ', doc): raise SystemExit(f'{key} no longer says {words!r}: read the Guide\'s own text again')
    return text

def unit_match(rel, folder, spec):
    d, _, base = rel.rpartition('/')
    if d != folder: return False
    stem = base.split('.')[0]
    for t in spec.split():
        if t == '*' or t == stem or (t.endswith('*') and stem.startswith(t[:-1])): return True
    return False

def code_units(tag, lv):
    """{section: [(label, files, main, docstring summary or '', cite)]}: every engine file (but the board's pages) in the first unit that names it."""
    S, C = lv['sentences'], lv['chars']
    files = [f[len(EN):] for f in ls(tag, EN) if '/web/' not in f]
    taken, out = set(), {}
    for sec, units in CODE_UNITS.items():
        out[sec] = []
        for label, folder, spec, main in units:
            mine = [f for f in files if f not in taken and unit_match(f, folder, spec)]
            if not mine: continue
            taken.update(mine)
            d = docstring(tag, EN + main) if main in files else None
            summ = (own_text(CODE_OWN, main, d[0]) or doc_summary(d[0], S, C), cite(EN + main, d[1], d[2])) if d and d[0].strip() else ('', cite(EN + main) if main in files else '')
            out[sec].append((label, mine, summ))
    left = [f for f in files if f not in taken]
    rest = next(fs for sec in out.values() for label, fs, _ in sec if label == 'The task, its life and its commands')  # the unit that takes what no other names
    return out, left, rest

def code_map(tag, lv):
    S, C, M = lv['sentences'], lv['chars'], lv['minor']
    names = lv.get('names', True)
    units, left, rest = code_units(tag, lv)
    if left:  # a new file the units do not know: shown under its folder's section, by name, so nothing is lost
        units['entry points and the hook extension'].append(('Other engine files (not yet in a unit)', left, ('', '')))
    pyn = sum(len(fs) for sec in units.values() for _, fs, _ in sec)
    out = [front('Code map', 'Code map', '32 Code map', tag)]
    out.append('## Code map: what this file holds\n')
    idx = '.harness/INDEX.md'
    iline = next((n for n, l in enumerate(show(tag, idx).splitlines(), 1) if l.startswith('| `.harness/engine/` |')), None)
    out.append(f'The code map lists the harness at version {tag} one module at a time, not one file at a time: the entry points and the hook extension, the engine core, '
               f'the gate, the task module (in its parts), the observe and evalcheck modules, the policies, the contracts, the agents, the skills and the text rules. '
               f'Each entry names the module, says in a sentence what it does (taken from the module docstring of its main file, or from the `description` of a policy or a skill) '
               f'and gives the code location of that sentence; the files that belong to the module are named after it, with no location of their own. '
               f'The engine has {pyn} Python and data files under `.harness/engine/` (not counting the board\'s pages), grouped here into {sum(len(s) for s in units.values())} entries. '
               f'It answers "where in the code is X" and "which module does Y". The engine\'s own index of its parts is `.harness/INDEX.md` {cite(idx, iline)}.\n')

    def unit_lines(sec):
        res = []
        for label, fs, (summ, loc) in units[sec]:
            names_txt = ''
            if names:
                short = [f.rsplit('/', 1)[-1] for f in fs]
                names_txt = f' Files ({len(fs)}): ' + ', '.join(f'`{n}`' for n in short) + '.'
            elif len(fs) > 1:
                names_txt = f' {len(fs)} files.'
            res.append(f'- **{label}**: ' + (summ + ' ' if summ else '') + loc + names_txt)
        return res

    # entry points and the hook extension
    EXT = '.github/extensions/harness/'
    ext_main, ext_logic = EXT + 'extension.mjs', EXT + 'hooks.mjs'
    hk = ext_logic
    hook_lines = {}
    for n, l in enumerate(show(tag, hk).splitlines(), 1):
        m = re.match(r'^\s+on\w+: "(\w+)",$', l)
        if m: hook_lines[m.group(1)] = n
    out.append('## Code map: entry points and the hook extension\n')
    out.extend(unit_lines('entry points and the hook extension'))
    cm, cl = comment_header(tag, ext_main), comment_header(tag, ext_logic)
    out.append(f'- **The Copilot extension** (`{EXT}`): every hook call of a chat the board makes goes to it (a chat opened in the VS Code editor has no hooks). `extension.mjs` is the wiring {cite(ext_main, *cm[1:])}; '
               f'`hooks.mjs` is the logic: it translates the input, asks the board\'s judging service and, when no signed answer comes, starts `launch.py` once {cite(ext_logic, *cl[1:])}. '
               f'It answers {len(hook_lines)} events: ' + ', '.join(f'`{e}` {cite(hk, n)}' for e, n in hook_lines.items()) + '.')
    reg = '.harness/registry.json'
    mods = json.loads(show(tag, reg))['modules']
    mline = key_line(tag, reg, 'modules')
    out.append('- **The module registry** (`.harness/registry.json`) says which module gets which event:')
    for name, m in mods.items():
        ln = key_line(tag, reg, name, mline)
        ev = ', '.join(f'`{e}`' for e in m.get('events', [])) or 'no hook event (command line only)'
        out.append(f'  - `{name}` ({"on" if m.get("enabled") else "off"}): {ev}; {len(m.get("files", []))} files and folders {cite(reg, ln)}.')
    ents = [(f, comment_header(tag, f)) for f in ['.harness/bin/harness', '.harness/bin/harness.cmd', 'Start Harness.command', 'Start Harness.cmd'] if ls(tag, f)]
    out.append('- **The `harness` command and the start files**: ' + '; '.join(
        f'`{f}`: ' + (f'{shorten(clean(c[0]), 1, M)} {cite(f, c[1], c[2])}' if c else cite(f)) for f, c in ents) + '.')
    out.append('')
    # engine core, gate, task, observe
    for sec in ['engine core', 'gate module', 'task module: hook service and judge guard', 'task module: autorun', 'task module: super agent',
                'task module: board server and pages', 'task module: checks, records and reports', 'task module: task life, commands and write-back',
                'observe and evalcheck modules']:
        out.append(f'## Code map: {sec}\n')
        if sec == 'engine core':
            out.append('The engine core is what every module imports; the rule is that a module imports only `core/` and itself (`modules/__init__.py` says so; a few places of the task module also load `hook` and `doctor` with a plain import). The core is grouped here by what its files are for.\n')
        out.extend(unit_lines(sec))
        if sec == 'engine core':
            out.append(f'- Data files: `messages.en.json` and `messages.zh.json` hold the sentences the hooks and the CLI say, in English and Chinese (the fallback refusals of a hook that cannot start, is too slow or gets no answer are in the code, in English); `tool_kinds.json` of the adapters names the kinds of tool calls.')
        if sec == 'task module: board server and pages':
            web = [f for f in ls(tag, EN) if '/modules/task/web/' in f]
            bs = EN + 'modules/task/boardserve.py'
            d = docstring(tag, bs)
            pages = sorted(f.rsplit('/', 1)[1] for f in web if f.endswith('.html'))
            nj = len([f for f in web if f.endswith('.js')])
            out.append(f'- **The board\'s pages** (`modules/task/web/`): {len(web)} files, of which {len(pages)} pages ({", ".join("`" + p + "`" for p in pages)}), {nj} scripts, and style sheets and pictures; '
                       f'`task board --serve` serves them on 127.0.0.1 only {cite(bs, d[1], d[2])}.')
        out.append('')
    # policies and contracts
    out.append('## Code map: policies and contracts\n')
    out.append('Each policy is a JSON file the engine reads; its `description` says what it holds. An override goes in the `.override.json` file of the same name.\n')
    for f in ls(tag, '.harness/policies'):
        if not f.endswith('.json'): continue
        try: d = json.loads(show(tag, f)).get('description', '')
        except ValueError: d = ''
        out.append(f'- `{f.rsplit("/", 1)[1]}`: ' + (f'{shorten(clean(strip_versions(d)), 1, M)} ' + cite(f, key_line(tag, f, "description")) if d else cite(f)))
    out.append('')
    out.append('Contracts are the fixed forms other files must follow, in `.harness/contracts/`: the knowledge base standard, the tool pack protocol and the task templates.\n')
    tmpl = {}
    for f in ls(tag, '.harness/contracts'):
        rel = f.replace('.harness/contracts/', '')
        m = re.match(r'^templates/(\w+)/(\w+)/(.+)$', rel)
        if m: tmpl.setdefault(m.group(1), {}).setdefault(m.group(2), []).append((m.group(3), f)); continue
        if rel.startswith('kb/templates/'): continue
        if f.endswith('.md'):
            p = first_paragraph_md(tag, f); t = h1(tag, f)
            head = clean(t[0]) + ': ' if t else ''
            out.append(f'- `{rel}`: {head}' + (f'{shorten(clean(p[0]), 1, M)} ' + cite(f, p[1], p[2]) if p else cite(f)))
    kbt = [f for f in ls(tag, '.harness/contracts/kb/templates')]
    if kbt: out.append('- `kb/templates/`: the templates of a knowledge base domain: ' + ', '.join(f'`{f.split("kb/templates/", 1)[1]}`' for f in kbt) + f' {cite(kbt[0])}.')
    for kind, langs in tmpl.items():
        first = sorted(langs)[0]
        items = langs[first]
        out.append(f'- `templates/{kind}/<{"|".join(sorted(langs))}>/`: templates, the same files for each language: ' + ', '.join(f'`{n}`' for n, f in items) + f' {cite(items[0][1])}.')
    packs = sorted({f.split('/')[2] for f in ls(tag, '.harness/toolpacks') if f.count('/') >= 3})
    if packs:
        out.append(f'- Tool packs that ship with the harness (`.harness/toolpacks/<name>/`, each a folder with a `toolpack.json`, a README and often skills and a type): '
                   + ', '.join(f'`{p}`' + (' ' + cite(f'.harness/toolpacks/{p}/README.md') if ls(tag, f'.harness/toolpacks/{p}/README.md') else '') for p in packs) + '.')
    out.append('')
    # agents and skills
    out.append('## Code map: agents and skills\n')
    out.append('An agent file sets a Copilot agent\'s role, tools and models in its front matter. A skill is a `SKILL.md` whose `description` says when the agent loads it.\n')
    for f in ls(tag, '.github/agents'):
        fm = front_matter(tag, f)
        if 'description' in fm:
            d, ln = fm['description']
            tools = fm.get('tools', ('', 0))[0]
            out.append(f'- Agent `{f.rsplit("/", 1)[1]}`: {shorten(clean(d), 1, M)}' + (f' Tools: `{tools}`.' if tools and not lv.get('bare') else '') + f' {cite(f, ln, fm.get("tools", (None, ln))[1])}')
        else:
            out.append(f'- Agent `{f.rsplit("/", 1)[1]}` {cite(f)}')
    skills = [f for f in ls(tag, '.github/skills') + ls(tag, '.harness/skills') if re.match(r'^\.(?:github|harness)/skills/[^/]+/SKILL\.md$', f)]
    for f in skills:
        fm = front_matter(tag, f)
        d, ln = fm.get('description', ('', None))
        out.append(f'- Skill `{f.split("/")[2]}`' + (' (in `.harness/skills/`: Copilot does not load it by itself, the harness names it in a knowledge base task)' if f.startswith('.harness/') else '') + ': ' + ((f'{shorten(clean(d), 1, M)} ' if not lv.get('bare') else '') + cite(f, ln) if d else cite(f)))
    out.append('')
    out.append('The text rules are files the model is asked to follow; no code enforces them by itself:\n')
    for f in ['AGENTS.md', '.github/copilot-instructions.md'] + ls(tag, '.github/instructions') + ls(tag, '.harness/standards'):
        if not ls(tag, f): continue
        fm = front_matter(tag, f)
        if 'description' in fm:
            d, ln = fm['description']; ap = fm.get('applyTo', ('', None))[0]
            out.append(f'- `{f}`: {shorten(clean(d), 1, M)}' + (f' Applies to `{ap}`.' if ap and not lv.get('bare') else '') + f' {cite(f, ln)}')
        else:
            p = first_paragraph_md(tag, f)
            out.append(f'- `{f}`: ' + (f'{shorten(clean(p[0]), 1, M)} {cite(f, p[1], p[2])}' if p else cite(f)))
    out.append('')
    return '\n'.join(out), {'engine files': pyn, 'not in a unit': left, 'rest': rest}

# ---------- 33 Test map (the tests that guard a guarantee) ----------

def test_classes(src):
    try: tree = ast.parse(src)
    except SyntaxError: return [], 0
    names, count = [], 0
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            tests = [n for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith('test')]
            count += len(tests)
            if tests: names.append(node.name)
        elif isinstance(node, ast.FunctionDef) and node.name.startswith('test'):
            count += 1; names.append(node.name)
    return names, count

T = '.harness/tests/'

def guards(tag):
    """The hand-written section on the tests that guard the harness as a whole; every location is found at the tag."""
    def c(f, name=None):
        if name is None:
            d = docstring(tag, T + f); return cite(T + f, d[1], d[2])
        return cite(T + f, *node_lines(tag, T + f, name))
    rows = len(re.findall(r'^    \(f?["\']', show(tag, T + 'test_gate_redteam.py'), re.M))
    out = ['## Test map: the tests that guard the whole\n',
           'Most test files check one part of the harness. A few check the harness as a whole: every document, every shipped Python file, every engine import, '
           'every spelling of a dangerous call, every command only a person may run. A change anywhere can break them, so they are what stops a change in one place '
           'from quietly breaking a promise made in another.\n',
           f'- `test_docs.py`: the README and `docs/` agree with the code. Every relative link has a target, every command a document shows runs, every policy field the reference names exists '
           f'and every top-level policy field is documented, every hook event and task template is listed, and the launcher scripts work {c("test_docs.py")} '
           f'{c("test_docs.py", "test_every_command_a_document_shows_runs")}.',
           f'- `test_old_python.py`: every Python file the repository ships, tool pack scripts included, loads on Python 3.9. It refuses the f-string forms only Python 3.12 reads {c("test_old_python.py")} '
           f'{c("test_old_python.py", "test_every_shipped_python_file_loads_on_python_3_9")}.',
           f'- `test_doctor.py`, three tests on the engine as a whole: the engine imports only the Python standard library and its own packages, so nothing has to be installed '
           f'{c("test_doctor.py", "test_engine_code_uses_only_the_standard_library")}; no `from ... import` of a module names another module or the adapters (it does not look at a plain `import`, with which the task module loads `hook` and `doctor`) '
           f'{c("test_doctor.py", "test_modules_import_only_core")}; every file under `.github/` and `.harness/` that git tracks is on a list of `registry.json`, so no file escapes `harness doctor` '
           f'{c("test_doctor.py", "test_every_shipped_file_belongs_to_a_registry_list")}.',
           f'- `test_gate_redteam.py`: the red team of the gate. {rows} ways of writing a call to the SQL Server sample type (case, comments, brackets, included script files, batch separators and more), '
           f'each with the answer the gate must give: pass, ask or refuse. Every row must get its answer, the test requires at least 80 rows with all three answers, '
           f'and a sample of the rows goes through the real hook with the same result {c("test_gate_redteam.py")} {c("test_gate_redteam.py", "RedTeamTests")}.',
           f'- `test_task.py`, `test_only_a_person_at_a_terminal_approves`: approving the plan and confirming the requirement are refused when the command is not typed by a person in a terminal, '
           f'and `confirm-req`, `approve-plan`, `approve-promote` and `recover` in a terminal call of the agent are denied by the hook {c("test_task.py", "test_only_a_person_at_a_terminal_approves")}.',
           f'- `test_c13_f2.py`, the commands only a person may run: each spelling of `harness task close` the test lists (quotes, a variable, `bash -c`, `python3 -m cli`, a here-document) is denied and names `harness task deliver` instead, '
           f'while `harness --short task close` is not on the list and is not denied (the file 15 has the gap); '
           f'a harness call the gate cannot read (`xargs`, `$(...)`, a one-line interpreter) is denied; `approve-plan`, `confirm-req`, `approve-promote`, `approve-action`, `admin on`, `allow` and `review set` are read the same way; '
           f'and the harness commands an agent runs stay free {c("test_c13_f2.py", "HarnessCloseTests")}.',
           '']
    return out

# (area, the guarantee in a sentence, [(test file, [key classes])]): the tests that guard a safety guarantee the Guide states.
GUARANTEES = [
    ('the gate',
     'The gate refuses a write to a guardrail file, the edit tools\' writes outside the task\'s folder and a dangerous terminal command. A call to an outside system that no rule passes is refused, is a card for the person, or goes to the checker. A read of the harness\'s own secrets that names them is refused, a file on the sensitive-file list is refused to the editor\'s tools and is a card in the terminal, and other reads go on. Most of these tests send real hook input to the gate.',
     [('test_gate.py', ['GuardrailPolicyTests', 'TerminalTests', 'GateHookTests']), ('test_gate_dynamic.py', ['GateDynamicTests']), ('test_gate_lists.py', []),
      ('test_gate_external.py', []), ('test_gate_security.py', ['FenceTests', 'EditorToolTests']), ('test_gate_false_holds.py', []), ('test_gate_unseen.py', []), ('test_c13_fr3.py', [])]),
    ('the checker',
     'What no rule of the gate decides goes to the checker, a Copilot model the harness asks; the harness decides from its answer and from the environments its own code finds. An error, a timeout or an answer it cannot use is a card, or a refusal where the line reaches PROD or QAT, never a pass. '
     'Where the checker cannot run at all (no harness extension, or Copilot allows no workflows) the gate works as with the checker off, and what no rule decides runs. '
     'The tests fake the model\'s answer: they prove what the harness does with an answer, not that the model answers right.',
     [('test_checker.py', ['Verdict', 'Environments', 'Checker', 'MixedLines']), ('test_assisted.py', ['Assisted', 'DatabaseScripts']), ('test_writepass.py', ['WritePass'])]),
    ('guardrails and integrity',
     'The gate refuses writes to the guardrail files; admin mode is switched on by a person for one session; a call of the agent that names the secrets file, the key of the hook service or the approval records is refused (a recursive search from the terminal and a script that opens them are not: see the file 35); '
     'and when a guardrail file differs from the list the person accepted, commands and writes are refused until the person accepts the change or puts the file back (the board\'s judging service looks at its start, every 4 hours and after a write of the harness itself, so a change by hand can go unseen that long).',
     [('test_admin.py', ['SwitchTests', 'GateTests']), ('test_keyguard.py', ['HookTests', 'CommandTests']), ('test_gate_git.py', ['GateGitTests']),
      ('test_c13_fr.py', ['IntegrityTests', 'ScriptRunTests'])]),
    ('approvals and person checks',
     'A plan, a requirement, a promote and a call the gate holds wait for the person: the approval commands are refused on the agent\'s command line and check for a terminal or the paired board (what that check does not see: the file 35); for a held call the agent is given a handle and never the code; '
     'a changed plan or requirement undoes its approval; closing a task is the person\'s acceptance.',
     [('test_reqbinding.py', ['BindingTests']), ('test_gate_approval.py', ['GateGitCommandTests', 'PendingLifeTests']), ('test_approvedrun.py', ['RunByHandleTests']), ('test_outbox.py', ['OutboxTests']),
      ('test_git_card.py', []), ('test_terminal_card.py', []), ('test_hold.py', ['HoldTests']), ('test_accept.py', ['RulesForTheAgentTests']),
      ('test_no_person_runs.py', ['PersonCommandTests']), ('test_c13_d4.py', ['TheAgentClosesNothingTests'])]),
    ('write-back and git',
     'A promote writes only the approved files to a new branch of a target repository; when Push was left ticked at the approval it pushes only that branch, never forced and never a protected one, and not when the secret scan holds it; '
     'with rules in the company standards, the dry run of a dev or fix task makes no plan before each rule has a verdict; '
     'the gate refuses a write into a `.git` folder.',
     [('test_promote.py', ['PlanTests', 'ApproveTwiceTests', 'RecoverTests']), ('test_promote_push.py', ['PushTests', 'ProtectedTests', 'SecretTests', 'StaysOpenTests']),
      ('test_pack_abilities.py', ['PromoteChoices']), ('test_standardscheck.py', ['DryRunTests']), ('test_promote_delete.py', []), ('test_basesync.py', []), ('test_targets.py', []), ('test_writeback_loose_ends.py', []), ('test_gate_git.py', [])]),
    ('read-only turns',
     'A question to a task (a message that starts with `/harness-ask`) makes that one turn read-only and leaves the task as it was; the super agent chat (a session in which a prompt of the person starts with `/harness-super`) only reads; '
     'in both the gate refuses what would write.',
     [('test_gate_ask.py', ['MarkedTurnTests', 'NextPromptTests', 'UnreadableStateTests']), ('test_task_askturn.py', ['WaitKeptTests']),
      ('test_gate_super.py', ['RefusedTests', 'AllowedTests'])]),
    ('fail closed',
     'When the guardrails cannot decide (an engine file that does not load, a session state or a registry that cannot be read), commands and writes are refused and reads go on; '
     'a tool pack with a faulty file has every call of its programs held; autorun runs no call on a chat with no gate, but for one probe wake after each wait; and the hook answers before Copilot stops waiting for it.',
     [('test_c13_fr.py', ['EngineCannotLoadTests', 'BrokenStateAndRegistryTests', 'BrokenPacksFileTests']), ('test_c13_d4.py', ['BrokenPackTests']),
      ('test_judgeguard.py', ['PreflightTests']), ('test_autorun_gate.py', ['GateTests', 'StartGateTests']), ('test_hookdeadline.py', ['TheGuardCannotBeLoaded', 'TheLimit']),
      ('test_extension.py', []), ('test_hookequiv.py', [])]),
]

# What a test file's own docstring says too widely, or with a version in it: corrected by hand (read these again after a release).
DOC_FIXES = {
    'test_gate_false_holds.py': [('Fix/gate-false-holds (walk of 2026-12-11): holds', 'Holds')],
    'test_assisted.py': [('Gate.json `assisted`. A terminal', 'The `assisted` of `gate.json`: a terminal')],
    'test_writepass.py': [('Checkpoint 2: the last check', 'The last check')],
}
# A test file whose docstring is out of date, or breaks off when it is cut: (words it must still hold, the text the Guide gives in its place).
DOC_OWN = {
    'test_accept.py': ('a development task is accepted by its promote', 'Closing is the person\'s acceptance. The agent is not meant to close anything (the gate refuses `task close` in the spellings it reads; a leading `--short` is a gap, see the file 15). '
                       'A promoted task waits for the person\'s Accept, and every other task, a look and a ticket chore included, is delivered with a short summary and accepted on the board. The agent never asks "close the task?".'),
    'test_gate.py': ('It never blocks a read', 'The gate: guardrail files, the write scope of a task, dangerous terminal commands. An ordinary read is not blocked.'),
    'test_outbox.py': ('a write to an outside system waits for the person', 'The outbox: a write to an outside system that the gate holds waits for the person, who approves that exact command once (`approve-action`).'),
    'test_gate_approval.py': ('a write waits for a person', 'git commands and `approve-command`, by the gate\'s rules alone: a read passes, a write waits for a person, some are never approved. With the checker on, a git change goes to the checker first (`test_checker.py`).'),
    'test_checker.py': ('is read by the harness\'s checker', 'The `checker` of `gate.json`: a terminal command that no rule decides and that is no plain read is read by a Copilot model the extension asks; the harness decides from its answer and from the environments it finds itself. '
                        'Also the list of plain reads (`plainread`).'),
    'test_git_card.py': ('is the same card as an outside call', 'A git change that needs approval is the same card as an outside call: the agent is told a handle, never the code, and waits for it in the foreground; the person approves on the board; the command runs once, and the run is recorded.'),
    'test_terminal_card.py': ('is the same card as a git change or an outside call', 'A terminal command that a rule of the gate holds (a delete, the network, an install) is the same card as a git change or an outside call, with a handle for the agent. '
                              'With no task open there is no page to draw the card on, and Copilot asks in its own box.'),
    'test_hold.py': ('are held on the board for a few seconds', 'The person\'s decisions are held on the board for a few seconds, and the page can take them back; Today offers the Undo of what the person pressed.'),
    'test_keyguard.py': ('who may read `.harness/.env`', 'Who may read `.harness/.env`, the key of the judging service (`.harness/runtime/hookserve.json`) and the board\'s two approval records, which hold the codes the person types: the spellings, searches and commands the tests list are refused. '
                         'The rules are tested on their own, the safety items through the real hook.'),
}

def fixed_doc(f, text):
    for old, new in DOC_FIXES.get(f, []):
        if old not in text: raise SystemExit(f'DOC_FIXES: {f} no longer says {old!r}: read the correction again')
        text = text.replace(old, new)
    return text

def class_line(tag, f, cls, C):
    a, b = node_lines(tag, T + f, cls)
    tree = ast.parse(show(tag, T + f))
    node = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == cls)
    doc = ast.get_docstring(node)
    what = doc_summary(doc, 1, C) if doc else ''
    return f'`{cls}`: {what} {cite(T + f, a, b)}' if what else f'`{cls}` {cite(T + f, a, b)}'

def test_map(tag, lv):
    S, C, K = lv['sentences'], lv['chars'], lv['classes']
    allfiles = [f for f in ls(tag, '.harness/tests') if f.endswith('.py')]
    total_tests = sum(test_classes(show(tag, f))[1] for f in allfiles if f.count('/') == 2)
    nfiles = len([f for f in allfiles if f.count('/') == 2 and f.rsplit('/', 1)[1].startswith('test_')])  # not the files a test uses as its sample repository
    out = [front('Test map', 'Test map', '33 Test map', tag)]
    out.append('## Test map: what this file holds\n')
    out.append(f'The test map names the tests that guard a guarantee of the harness at version {tag}, and says how the tests run. The harness has {nfiles} test files with {total_tests} test methods under `.harness/tests/`; '
               f'this file lists the ones that guard what the Guide says is safe: the gate, the checker, the guardrails and their integrity, approvals and person checks, write-back and git, read-only turns, and fail closed. '
               f'The other test files check one feature each (the board, the super agent, autorun, the knowledge base, speed, setup) and are not listed; the test file of a feature is found by its name, `test_<feature>.py`. '
               f'It answers "is this guarantee tested" and "where is the test for it".\n')
    # how the tests are run
    out.append('## Test map: how the tests are run\n')
    idx = '.harness/INDEX.md'
    ln = next((n for n, l in enumerate(show(tag, idx).splitlines(), 1) if 'unittest discover' in l), None)
    admin = '.github/skills/harness-admin/SKILL.md'
    al = next((n for n, l in enumerate(show(tag, admin).splitlines(), 1) if 'unittest discover' in l), None) if ls(tag, admin) else None
    sup = docstring(tag, T + 'support.py')
    run = (f'The harness tests are plain Python `unittest`, standard library only: `python3 -m unittest discover -s .harness/tests` on macOS and Linux, `python -m unittest discover -s .harness/tests` on Windows '
               + (cite(idx, ln) if ln else '') + '. '
               f'The tests run `hook.py` and `cli.py` as real subprocesses with `HARNESS_ROOT` pointing at a temporary folder, so a test goes through the real hook entry point '
               + (cite(T + 'support.py', sup[1], sup[2]) if sup else '') + '. '
               + (f'They use recorded hook input from real Copilot sessions as samples {cite(".harness/eval/fixtures/hooks/copilot-sdk/README.md", 3, 4)}. ' if ls(tag, '.harness/eval/fixtures/hooks/copilot-sdk/README.md') else '')
               + (f'An admin who changes `.harness/engine/`, a policy or the hook configuration is told to run `harness doctor` and the tests after each change, and to add a test for a change of behaviour {cite(admin, al)}. ' if al else '')
               )
    out.append(run.rstrip() + '\n')
    out.extend(guards(tag))
    for area, line, items in GUARANTEES:
        out.append(f'## Test map: tests that guard a guarantee: {area}\n')
        out.append(line + '\n')
        for f, classes in items:
            src = show(tag, T + f)
            _, n = test_classes(src)
            d = docstring(tag, T + f)
            if d and d[0].strip():
                entry = f'- `{f}` ({n} tests): {own_text(DOC_OWN, f, d[0]) or fixed_doc(f, doc_summary(d[0], S, C))} {cite(T + f, d[1], d[2])}'
            else:
                entry = f'- `{f}` ({n} tests): {cite(T + f)}'
            if K and classes:
                entry += ' Key classes: ' + '; '.join(class_line(tag, f, cl, C) for cl in classes[:K]) + '.'
            out.append(entry)
        out.append('')
    # eval
    out.append('## Test map: eval scenarios and how `eval check` judges a run\n')
    sc, ck = '.harness/engine/modules/evalcheck/scenario.py', '.harness/engine/modules/evalcheck/checks.py'
    ds, dc = docstring(tag, sc), docstring(tag, ck)
    scen = [f for f in ls(tag, '.harness/eval/scenarios') if f.endswith('scenario.md')]
    eval_line = next((n for n, l in enumerate(show(tag, 'docs/02-features.md').splitlines(), 1) if 'eval check' in l), None)
    out.append('The eval scenarios are not unit tests. `harness eval show` gives a prompt that a person runs once in a real Copilot chat, and `harness eval check` judges from the session log and the files left behind whether it went right ' + cite('docs/02-features.md', eval_line) + '. '
               f'The check is deterministic: it reads and never asks a model {cite(sc, ds[1], ds[2])}. Every answer is yes or no with a reason {cite(ck, dc[1], dc[2])}. '
               f'A scenario is a folder `.harness/eval/scenarios/<id>/` with `scenario.md` (what to run, what a person checks) and `expect.json` (what a program can check afterwards: rows of the log, their order, files, values in a JSON file). '
               f'The harness ships {len(scen)} scenarios: ' + '; '.join(
                   f'`{f.split("/")[3]}`: ' + (clean(re.sub(r'^' + f.split("/")[3] + r'\\W*', '', h1(tag, f)[0], flags=re.I)) + ' ' + cite(f, h1(tag, f)[1]) if h1(tag, f) else cite(f)) for f in scen) + '.\n')
    fx = [f for f in ls(tag, '.harness/eval/fixtures') if f.endswith('README.md')]
    for f in fx:
        p = first_paragraph_md(tag, f)
        n = len([x for x in ls(tag, f.rsplit('/', 1)[0]) if not x.endswith('README.md')])
        out.append(f'Recorded hook input is under `{f.rsplit("/", 1)[0].replace(".harness/eval/", "")}/` ({n} files): ' + (f'{shorten(clean(p[0]), S, C)} {cite(f, p[1], p[2])}' if p else cite(f)) + '\n')
    return '\n'.join(out), {'test files': nfiles, 'tests': total_tests}

# ---------- 90 Release notes ----------

def vkey(v):
    """Sort key of a version: 1.8.58 < 1.9.0-beta."""
    return tuple(int(x) for x in re.findall(r'\d+', v)) + ((1,) if '-beta' in v else (2,))

VERSION = re.compile(r'(?<![\w.])1\.\d+\.\d+(?![\w.])')

def entry_versions(line):
    """The versions an entry of the compacted release notes is tagged with: the first parenthesis with a version in it,
    like `(1.8.58)`, `(1.7.4, 1.7.6, 1.7.38)`, `(Knowledge base; 1.8.30)` or `(1.8.47; since 1.8.43)`; `(1.9)` is 1.9.0."""
    for g in re.findall(r'\(([^()]*)\)', line):
        if not (VERSION.search(g) or re.search(r'(?<![\w.])1\.9(?![\w.])', g)): continue
        vs = []
        for part in g.split(';'):
            if part.strip().startswith('since'): continue
            for m in VERSION.finditer(part):
                if re.search(r'[A-Za-z]\s+$', part[:m.start()]) and not re.search(r'(?:since|in|from|at|to|and)\s+$', part[:m.start()]): continue  # `sqlserver 1.3.1`: a tool pack's version
                vs.append(m.group(0))
            if re.search(r'(?<![\w.])1\.9(?![\w.])', part): vs.append('1.9.0')
        if vs: return vs
    return []

def releases(tag):
    """The compacted release notes: one section for each minor version (1.9: one for each of the newest versions), entries tagged with their version.
    Returns (path, sections newest first); a section has head, line, first, last, dates and entries (category, lead-in, line, text, versions, the words for the versions when the entry names none)."""
    path = 'docs/07-release-notes.md'
    lines = show(tag, path).splitlines()
    sections, cat = [], None
    for n, l in enumerate(lines, 1):
        m = re.match(r'^## (\S+) \(([^)]*)\)\s*$', l)
        if m:
            head, inside = m.group(1), m.group(2)
            rng = re.match(r'(\d+\.\d+\.\d+)(?: – (\d+\.\d+\.\d+))?', inside)
            dates = re.findall(r'\d{4}-\d\d-\d\d', inside)
            sections.append({'head': head, 'line': n, 'first': (rng.group(1) if rng else head), 'last': (rng.group(2) or rng.group(1)) if rng else head,
                             'dates': dates, 'ranged': bool(rng), 'entries': []}); cat = None; continue
        m = re.match(r'^### (\w+)', l)
        if m: cat = m.group(1); continue
        if not sections or not l.startswith('- ') or cat is None: continue
        b = re.match(r'^- \*\*(.+?)\*\*:?\s*', l)
        lead, tail = (b.group(1).strip(), l[b.end():]) if b else (None, l[2:])
        vs = entry_versions(l) if sections[-1]['ranged'] else []  # a section of one version: every entry is of that version, a version in it is a tool pack's
        label = None
        if not vs:  # no tag: the newest version of the section; an entry of a section of several versions shows the whole range
            s = sections[-1]; vs = [s['last']]
            if s['ranged'] and s['first'] != s['last']: label = f"{s['first']} to {s['last']}"
        sections[-1]['entries'].append((cat, lead, n, tail, vs, label))
    return path, sections

def before_tag(text):
    """The words of an entry with no bold lead-in up to the parenthesis that names its version: that is what the entry is about."""
    m = re.search(r'\s*\([^()]*(?<![\w.])1\.\d+(?:\.\d+)?(?![\w.])[^()]*\)', text)
    head = text[:m.start()].strip() if m else ''
    return head if len(head) >= 15 else text

# Fixed entries that touch safety (the gate, an approval code, a call that ran without the gate): found by the start of their words, so a new tag keeps working.
SAFETY_FIXED = ('A git approval no longer gives the agent the code', 'Your approval code never reaches the agent', 'A held command could be judged twice two ways',
                'A write into the harness\'s runtime folder through a variable', 'The gate did not run on VS Code', 'A call could run without the gate',
                'On a slow work computer, calls of one session waited out', 'The gate let the agent run', 'A shell behind `harness as` or an unknown program was not judged',
                'The gate let a tool\'s program through', 'The gate now reads a GPT `apply_patch`', '`Push-Location` into a folder before a protected write',
                'A bare `git stash` was taken for a read', '`Q="DROP SCHEMA s"', 'The checker passed an answer of `write` or `read` before', 'ADO tool pack 0.6.2: `--out` writes only where it may',
                'Gate, holds that were missed', "A code typed on one card could approve another task's held call", 'An agent could set your switches through a proposed task',
                'A write you approved was held again when its command named the file by a shell variable', 'The gate took a quoted regular expression for a file name', 'ADO tool pack 0.6.3',
                'Long job watch: a command that writes, given as the read', 'Saved task page', "A task no longer shows another task's chat", 'The super agent shows no code or command before View')
# Fixed entries kept although not about safety: a question of the acceptance test asks for them (an acceptance question).
# So are the ones that changed how the work goes, which the notes file under Fixed.
KEEP_FIXED = ('The Agent Performance Review button made the agent stop', 'Finished work is checked once, as a whole', 'The plan is brought in line before the check',
              'A ticket update reads like a person wrote it', 'An RCA, a design or a Q&A is delivered without a confirmed requirement', 'An upgrade no longer stops on a file held for a moment',
              'Answers the agent writes into `QUESTIONS.md` for you now count')
# Hand-written lines added under a minor version: what of an old entry still holds at the pinned tag (an acceptance question). Checked against the code at the tag.
# {tag} and {line:<words>} (the line of the notes that holds the words) are filled in at the tag, so nothing here goes out of date by itself; read the claim again after a release.
HAND_NOTES = {'1.9': ['- For an upgrade by hand: the gate\'s files changed in 1.9.48 to 1.9.52, and the notes say to accept the guardrail files again {src:docs/07-release-notes.md#L{line:accept the guardrail files again}}. The first start of the board '
                      'on another version does that by itself, as the one-click upgrade does; `harness doctor --accept` is needed only when the same version was unzipped over a changed file, or the board is not started {src:.harness/engine/integrity.py#L{def:accept_on_start}}'],
              '1.8': ['- Still so at {tag}, from the old autorun of 1.8.0: the board offers only Claude models for the scheduling chat {src:.harness/engine/modules/task/autorun_board.py#L1-L3} {src:.harness/engine/modules/task/autorun_board.py#L34-L43}; '
                      'the run\'s default time of 480 minutes went with the time limit, retired in 1.9.1 {src:docs/07-release-notes.md#L{line:time limit and step limit}}']}

def fill(text, tag):
    """`{tag}`, `{line:<words>}` (a line of the release notes) and `{src:<file>#L{def:<name>}}` (a function, first to last line) in a hand-written text."""
    def of_def(m):
        node = next(x for x in ast.walk(ast.parse(show(tag, m.group(1)))) if isinstance(x, ast.FunctionDef) and x.name == m.group(2))
        return f'{{src:{m.group(1)}#L{node.lineno}-L{node.end_lineno}}}'
    text = re.sub(r'\{src:([^}#]+)#L\{def:(\w+)\}\}', of_def, text)
    lines = show(tag, 'docs/07-release-notes.md').splitlines()
    text = re.sub(r'\{line:([^}]+)\}', lambda m: str(next(n for n, l in enumerate(lines, 1) if m.group(1) in l)), text)
    return text.replace('{tag}', tag)

# Entries about how a screen looks: not in the release notes of this file.
SCREEN = re.compile(r'\b(colou?rs?|robots?|pixels?|px|footer|icons?|hover|pointer|dark theme|animation|font|spacing|wallpaper|splash|tooltip|badge|moon|stamps?|avatars?|motion|amber|top right|dot on|turning button|frame check|pop-out|menu at the|ring on every|segments)\b|⚠', re.I)

def minor_of(version):
    """The group of this file a version belongs to: 1.9, 1.8, 1.7, 1.6, 1.5, and 1.0 to 1.4 together."""
    major, minor = (int(x) for x in version.split('.')[:2])
    return '1.0-1.4' if (major, minor) <= (1, 4) else f'{major}.{minor}'

def minor_group(sec): return minor_of(sec['last'])

# Titles of the notes that say more than the code at the tag holds: the scope the Guide gives them is added after the title (see the files 15, 22 and 16).
SCOPED = (('Autorun never runs a call on a chat with no gate', 'one probe wake follows each wait, see the file 15'),
          ('The reviewer always runs on the strong model', 'while the host\'s model list is known and Harness cost optimization is on, see the file 22'),
          ('No worker runs below Claude Sonnet at medium effort', 'code holds the model, not the effort, and only while the host\'s model list is known and Harness cost optimization is on, see the file 22'),
          ('Git in three tiers', 'at 1.9.55 a fetch passes with no option, a remote and at most one branch, and a git change of the second tier goes to the checker first and may run with no card, see the file 16'),
          ('A held call is a card, for every kind', 'since 1.9.43 the checker reads a delete, the network and a git change first (at 1.9.55 also a command on another computer or on its shared folders), and since 1.9.51 a subagent gets no card'),
          ('A promote commits and pushes', 'since 1.9.12 the push is a choice of the person at the approval, see the file 16'),
          ('Terminal writes are not limited to the task folder', 'since 1.9.50, with the checker on, a write outside the workspace that the checker names waits on a card'),
          ('Quick (light) in New task', 'since 1.9.53 for the kind Other only, see the file 11', ' shows only'),
          ('Delivery needs a confirmed requirement', 'since 1.9.53 the kind of the task decides which tasks need one, see the file 13'),
          ('The harness upgrades itself', 'the board looks for a newer release at its start; it installs one only when the person clicks'),
          ('Accept and close at once', 'since 1.9.5 the wait is 5 seconds, see the file 12'),
          ('Workers start with a short tool list', 'at 1.9.55 the agent file names four tools and nothing adds a pack to them, see the file 22'),
          ('Autorun runs one worker at a time', 'while the task\'s workers switch is off; at 2 or 3 workers run together'),
          ('Every decision looks the same and can be undone', 'since 1.9.5 only what cannot be taken back waits'),
          ('Super\'s 1:1 view shows the agent\'s whole reply', 'the 1:1 view is gone since 1.9.19'),
          ('Message a task directly from the super view', 'gone since 1.9.19'),
          ('An opened connection passes only its write list', 'the retired rule; since 1.9.47 an opened connection does not pass a dropped database, schema, user or login either'),
          ('`default` and `assisted` permissions in New task', 'since 1.9.3 a board chat is no longer on Allow all, see the file 15'),
          ('The harness needs VS Code', 'since 1.8.28 VS Code only has to be installed, not open'),
          ('Code standards', 'since 1.9.50 every rules file in `company/standards/` is read'),
          ('Hook config', 'the file is gone since 1.9.3'),
          ('Open VS Code with identities, and the Check', 'that button is gone too since 1.8.28'))  # a third text: the entry whose title goes on with it is another one, left as it is

# Entries whose short form would mislead (cut before the condition) or say nothing (a title of one word): the Guide's own words, by the start of the title or of the entry. Checked against the full entry.
NOTE_OWN = (('The checker', 'The checker: a Copilot model the harness asks what a terminal command would do when no rule decides it; on as shipped where Copilot allows it, and it costs Credits (see the file 26)', '\'s'),
            ('Fewer cards with the checker', 'Fewer cards with the checker: a delete, the network and a git change go to it first, in place of the gate\'s card'),
            ('What runs and what waits, for a command the checker read', 'What runs and what waits, for a command the checker read: a git change of this repository (not a push), a delete in the task\'s `DEV/`, and reads and writes on a DEV connection the person opened run; '
             'any other delete, `curl`, `wget`, `ssh`, `winrs` and a changed `PATH` are cards (all by what the checker says of the command, see the file 26)'),
            ('Writes on this computer outside the workspace', 'Writes on this computer outside the workspace, with the checker on: a write in a temporary folder runs, a write anywhere else waits on a card that names the path; with the checker off both run'),
            ('A script that writes to a database goes to the checker', 'A script that writes to a database goes to the checker: it passes only when every connection it reaches is one the person opened for the task and none is PROD, and nothing in it drops a whole database, schema, user or login'),
            ('A subagent\'s command that only you could approve', 'A subagent\'s command that only you could approve is refused at once, with no card; in autorun its step is parked with the gate\'s reason'),
            ('A dropped database, schema, user or login is still yours', 'A dropped database, schema, user or login is still yours on an opened connection: on DEV and IST such a call is a card, on QAT and PROD it is refused (when the checker reads the call, by its answer, see the file 26)'),
            ('An opened connection passes only its write list', 'An opened connection passes only its write list: an opened connection now passes every call but the refuse list and what the gate cannot see'),
            ('The gate took a quoted regular expression for a file name', 'A line with more than 2,000 wildcards is held, not passed unread'),
            ('A write you approved was held again when its command named the file', 'A write you approved was held again when its command named the file by a shell variable: on a line you approved, a word the gate could not expand now matches any one word'),
            ('ADO tool pack 0.6.3', 'ADO tool pack 0.6.3: `--out` no longer writes a `package.json` or a `requirements.txt`'),
            ('Saved task page', 'A saved task page carries no approval code of a held call'),
            ('A task no longer shows another task\'s chat', 'A task no longer shows another task\'s chat: before, a message to one task could go to the chat of another'),
            ('Reply', 'Reply on more cards of the Super view: a requirement, a plan, a write-back or a delivery that waits has a box for the person\'s own words', ' to ', '…'),
            ('Clean up', 'Clean up in the Super view takes every handled line out of the chat with one press; the lines stay in Today'),
            ('Answer', 'Answer on a card of a task that stopped: the person\'s words go to that task\'s chat', 's the agent'),
            ('+ Add and Disconnect', '+ Add and Disconnect for network drives: the board connects a shared folder to a letter and sets it up, or takes a drive off this computer'),
            ('Final reply', 'Final reply: the last words of a round that ended are marked'),
            ('The checker\'s Credits and time', 'The checker\'s Credits and time have a line of their own in the task report'))

def note_text(lead, tail, lv, cat='Added'):
    start_of = lead or clean(before_tag(tail))
    own = next((words for start, words, *other in NOTE_OWN if start_of.startswith(start) and not any(start_of.startswith(start + more) for more in other)), None)
    text = own or note_text_plain(lead, tail, lv, cat)
    for start, scope, *later in SCOPED:  # the title may stand inside a title that gathers several (one lead-in), so look for it anywhere
        if start in text and scope not in text and not any(start + more in text for more in later): text = text.replace(start, f'{start} ({scope})', 1)
    return text

def note_text_plain(lead, tail, lv, cat='Added'):
    """`Lead: what it does` for one entry, short; the first words of the entry's own text after its version (for the kinds that need it)."""
    head = clean(lead) if lead else clean(before_tag(tail))
    head = shorten(head, 1, lv['head'] if lead else lv['head'] + 80).rstrip('.:; ')  # an entry with no title: its first sentence is the title, so it gets more room
    vague = lead and len(head) < 24 and lv.get('vague')  # a title of one or two words ("Rounds", "Intake") says nothing: add the start of the entry
    if not lead or not (lv.get('detail') or vague) or (cat not in lv.get('detail_cats', ('Added', 'Changed', 'Retired', 'Fixed')) and not vague): return head
    rest = re.sub(r'^[\s,:;]+', '', re.sub(r'^\s*\([^()]*\)\s*:?\s*', '', tail)).strip()
    rest = clause(clean(re.sub(r'\s*\(' + VERSION.pattern + r'\)', '', rest)), lv.get('detail') or lv['vague']).rstrip('.:; ') if rest else ''
    return head + (': ' + rest if rest and not rest.startswith(head[:25]) else '')

def release_notes(tag, lv):
    path, secs = releases(tag)
    groups = {}
    for s in secs: groups.setdefault(minor_group(s), []).append(s)
    by_minor = {}  # an entry tagged with a version of another minor than its section (a 1.9 entry in the 1.8 section) goes with its version
    for s in secs:
        for e in s['entries']: by_minor.setdefault(minor_of(max(e[4], key=vkey)), []).append(e)
    top, last = secs[0], secs[-1]
    named_all = {v for s in secs for e in s['entries'] for v in e[4]}
    out = [front('Release notes', 'Release notes', '90 Release notes', tag, layer=HISTORY_LAYER)]
    out.append('## Release notes: what this file holds\n')
    out.append(f'The release notes of the harness from {last["first"]} ({last["dates"][0]}) to {top["head"]} ({top["dates"][0]}), newest first, one line for each notable entry, taken from `{path}` at version {tag} {cite(path, 1, 9)}. '
               f'The notes keep four kinds of entry: Added (a new feature), Changed (what works differently now), Fixed (a bug that was fixed) and Retired (what was removed or works differently now, and what replaces it). This file keeps every Added, Changed and Retired entry '
               f'that is not about how a screen looks, each with its version in brackets as the notes write it (an entry the notes give no version has the range of its section) and the line of the full entry; of the Fixed entries it keeps only those that touch safety (the gate, an approval code, a call that ran without the gate) and a few that changed how the work goes. '
               f'The full notes have the rest. The notes give the dates of a section, not of a version. '
               f'It answers "when did X come in", "what changed in version Y" and "what was retired". Why a design changed is in the file Lessons and solutions.\n')
    kept_versions = set()
    groups_first = next(iter(groups))  # the newest minor version: what a reader asks about, so its entries say more
    for g, ss in groups.items():
        first, lastv = ss[-1]['first'], ss[0]['last']
        dates = [d for s in ss for d in s['dates']]
        span = f'{min(dates)} to {max(dates)}' if dates else ''
        title = '1.0.x to 1.4.x' if g == '1.0-1.4' else f'{g}.x'
        out.append(f'## Release notes: {title} (versions {first} to {lastv}' + (f', {span}' if span else '') + ')\n')
        heads = ', '.join(f'{s["head"]} {cite(path, s["line"])}' for s in ss)
        allv = {x for e in by_minor.get(g, []) for x in e[4] if minor_of(x) == g}
        out.append(''); head_at = len(out) - 1  # written below, when the versions the entries name are known
        ents = []
        for cat, lead, n, tail, vs, label in by_minor.get(g, []):
            vs = sorted(set(vs), key=vkey, reverse=True)
            text = lead or before_tag(tail)
            if cat == 'Fixed':
                if not any(text.startswith(x) for x in SAFETY_FIXED + KEEP_FIXED): continue
            elif cat not in ('Added', 'Changed', 'Retired'): continue
            elif SCREEN.search(text): continue
            if re.fullmatch(r'Nothing\.?', (lead or tail).strip()): continue
            ents.append((vkey(vs[0]), -n, cat, lead, tail, vs, n, label))
        # One bullet holds up to RUN entries of one kind on directly following lines of the notes (one line each, no other entry between): their titles,
        # each version once before its titles, and the lines they hold. So the cited range runs low to high and holds exactly the entries of the bullet.
        # Bullets are written newest first (by the highest version of their entries); inside a bullet the entries stand in the order of the notes.
        order = {'Added': 0, 'Changed': 1, 'Retired': 2, 'Fixed': 3}
        ents.sort(key=lambda e: (order[e[2]], e[6]))
        runs = []
        for _, _, cat, lead, tail, vs, n, label in ents:
            kept_versions.update(vs)
            item = ((label,) if label else tuple(vs), note_text(lead, tail, dict(lv, detail=lv.get('detail_now', lv.get('detail')), detail_cats=('Added', 'Changed', 'Retired', 'Fixed')) if g == groups_first else lv, cat), vs[0])
            if runs and runs[-1]['cat'] == cat and n == runs[-1]['lines'][-1] + 1 and len(runs[-1]['lines']) < lv.get('run', RUN):
                runs[-1]['lines'].append(n); runs[-1]['items'].append(item)
            else:
                runs.append({'cat': cat, 'lines': [n], 'items': [item]})
        for r in runs: r['top'] = max((i[2] for i in r['items']), key=vkey)
        runs.sort(key=lambda r: (order[r['cat']], tuple(-x for x in vkey(r['top'])), r['lines'][0]))
        for r in runs:
            a, b = r['lines'][0], r['lines'][-1]
            assert a <= b and len(r['lines']) == b - a + 1, r['lines']  # a cited range runs low to high and covers exactly the entries of the bullet
            parts, prev = [], None
            for vs, text, _ in r['items']:
                parts.append((f'({", ".join(vs)}) ' if vs != prev else '') + text); prev = vs
            out.append(f'- {r["cat"]}: ' + '; '.join(parts) + ' ' + cite(path, a, b if b != a else None))
        out.extend(fill(x, tag) for x in HAND_NOTES.get(g, []))
        out.append('')
        left = sorted(allv - kept_versions, key=vkey, reverse=True)
        out[head_at] = (f'The notes\' section' + ("s for this range start at " if len(ss) > 1 else ' for this range starts at ') + ('their headings' if len(ss) > 1 else 'the heading') + f': {heads}. '
                        f'The notes name {len(allv)} versions of this range, the entries below {len(allv & kept_versions)}.\n')
        if left:
            out.append(f'Versions of this range that the notes name only in entries about a screen or a smaller fix, left out above ({len(left)}): '
                       + ', '.join(left) + '.\n')
    return '\n'.join(out), {'versions named': len(named_all), 'versions in lines': len(kept_versions)}

# ---------- writing and fitting ----------

LEVELS = {
    '32-code-map': (code_map, [dict(sentences=1, chars=260, minor=150), dict(sentences=1, chars=230, minor=120), dict(sentences=1, chars=200, minor=100),
                               dict(sentences=1, chars=200, minor=80, bare=True), dict(sentences=1, chars=170, minor=60, bare=True), dict(sentences=1, chars=140, minor=50, bare=True),
                               dict(sentences=1, chars=110, minor=40, bare=True), dict(sentences=1, chars=90, minor=30, bare=True, names=False)]),
    '33-test-map': (test_map, [dict(sentences=2, chars=280, classes=4), dict(sentences=1, chars=220, classes=3), dict(sentences=1, chars=170, classes=2),
                               dict(sentences=1, chars=130, classes=1), dict(sentences=1, chars=100, classes=0), dict(sentences=1, chars=70, classes=0)]),
    '90-release-notes': (release_notes, [dict(head=120, detail=90, detail_now=220), dict(head=110, detail=70, detail_now=200), dict(head=100, detail=60, detail_now=170), dict(head=90, detail=60, detail_cats=('Retired', 'Changed'), detail_now=150),
                                         dict(head=80, detail=0, vague=60, detail_now=110), dict(head=80, detail=0, vague=40, detail_now=80), dict(head=60, detail=0)]),
}

def write(name, text):
    p = os.path.join(PAGES, name + '.md')
    tag = re.search(r'^harness_tag: (.+)$', text, re.M).group(1).strip()
    open(p, 'w', encoding='utf-8').write(g.markers_to_links(text, tag).rstrip() + '\n')
    return p

def main():
    ap = argparse.ArgumentParser(description='Write the reference pages of the Harness Guide (Code map, Test map, Release notes) from the harness at a tag.')
    ap.add_argument('--tag', required=True, help='a tag or commit of the harness, e.g. 1.9.8')
    ap.add_argument('--no-fit', dest='fit', action='store_false', help='write the fullest text only; do not build and shorten to the page budget')
    ap.add_argument('--level', type=int, default=0, help='start at this level of shortening (0: fullest)')
    ap.add_argument('--only', nargs='*', choices=['code', 'test', 'release'])
    a = ap.parse_args()
    pick = {'code': '32-code-map', 'test': '33-test-map', 'release': '90-release-notes'}
    names = [pick[o] for o in a.only] if a.only else list(LEVELS)
    git('rev-parse', '--verify', a.tag + '^{commit}')
    if a.fit:
        import build
    for name in names:
        fn, levels = LEVELS[name]
        for k in range(a.level, len(levels)):
            text, info = fn(a.tag, levels[k])
            write(name, text)
            if not a.fit:
                print(f'{name}: written (level {k}) {json.dumps({x: (len(v) if isinstance(v, list) else v) for x, v in info.items()})}'); break
            meta, layout, probs = build.build(name)
            print(f'{name}: level {k}, {layout["pages"]} pages (budget {BUDGET[name]})' + (f', {len(probs)} check problem(s)' if probs else ''))
            if layout['pages'] <= BUDGET[name]: break
        else:
            print(f'{name}: still over its budget at the shortest level')
        if info.get('rest'): print(f'  taken by "The task, its life and its commands" because no unit names them ({len(info["rest"])}): ' + ' '.join(f.rsplit('/', 1)[1].split('.')[0] for f in info['rest']))
        if info.get('not in a unit'): print(f'  files no unit names ({len(info["not in a unit"])}): ' + ', '.join(info['not in a unit']))
        if a.fit and probs:
            for p in probs: print('  -', p)

if __name__ == '__main__':
    main()
