#!/usr/bin/env python3
"""Build the pages into text-based A4 PDFs, one per page. The PDFs are a product of the build, not a source: they go to dist/pdf/,
which is not in git, and are published as a zip in a GitHub Release.

  python3 scripts/build.py [page name ...]        no names: every page

Needs: Python 3, pandoc, Google Chrome (or Chromium), node, and the node package playwright-core. playwright-core is looked up in
$GUIDE_NODE_DIR (a folder that holds node_modules/playwright-core), else in dist/. To install it here: `npm install --prefix dist playwright-core`.
Chrome: $CHROME, else the usual place on macOS, else google-chrome or chromium on PATH.

For each page: the citations become visible "(code: path lines a-b)" links and the closing section lists the full URLs (an agent that reads
the PDF sees words, not the link behind them); pandoc makes HTML; Chrome prints it. Then the page checks of scripts/check.py run, with the
picture check that needs the print (a picture that did not load). Work files: dist/work/, previews of the printed page: dist/preview/<name>/full.png.
Exit 1 when a check fails.
"""
import glob, html, json, os, re, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import guidelib as g
import check

OUT = os.path.join(g.DIST, 'pdf')
WORK = os.path.join(g.DIST, 'work')
PREVIEW = os.path.join(g.DIST, 'preview')
CSS = os.path.join(g.ROOT, 'scripts', 'style.css')


def gh(tag, ref):
    path, _, lines = ref.partition('#')
    return f'{g.HARNESS_URL}/blob/{tag}/{g.url_ref(ref)}', path + (' ' + lines.replace('L', 'lines ', 1).replace('-L', '–') if lines else '')


def expand(meta, body):
    """Citations -> a visible, linked code location next to the claim; then the closing section with the full URLs written out."""
    tag, refs = meta['harness_tag'], []

    def one(m):
        ref = m.group('ref').strip()
        if ref not in refs:
            refs.append(ref)
        url, label = gh(m.group('tag'), ref)
        return f'(code: [{label}]({url}))'
    body = g.CITE.sub(one, body)
    body = re.sub(r'\]\(\.\./((?:fig|img)/)', r'](\1', body)  # pictures are written relative to pages/; the print runs from the repository root
    tail = [f'\n\n## {meta["subject"]}: code locations\n',
            f'All code locations are in the harness repository at version {tag} ({g.HARNESS_URL}/tree/{tag}).\n']
    if meta['layer'] in ('reference', 'history'):  # hundreds of locations: the URL pattern once in visible text, then the path and lines of each
        tail.append(f'Every location below is at `{g.HARNESS_URL}/blob/{tag}/<path>#L<a>-L<b>`: the path, then its first and last line '
                    f'(a location with no lines is the whole file).\n')
        tail.append('; '.join(gh(tag, r)[1] for r in refs) + '.')
    else:
        for r in refs:
            url, label = gh(tag, r)
            tail.append(f'- {label}: {url}')
    head = f'# {meta["title"]}\n\nHarness Guide · harness version {tag} · {meta["layer"]}\n\n'
    return head + body.strip() + '\n' + '\n'.join(tail) + '\n', refs


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        raise SystemExit(f'{cmd[0]} failed:\n{r.stderr}')
    return r.stdout


def chrome():
    for cand in (os.environ.get('CHROME'), '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
                 shutil.which('google-chrome'), shutil.which('chromium'), shutil.which('chromium-browser')):
        if cand and os.path.exists(cand):
            return cand
    sys.exit('Google Chrome not found: set CHROME to its executable.')


def need(tool):
    if not shutil.which(tool):
        sys.exit(f'{tool} not found on PATH (see the top of scripts/build.py).')


def to_pdf(name, html_path, pdf_path, preview_dir):
    os.makedirs(preview_dir, exist_ok=True)
    node_dir = os.path.expanduser(os.environ.get('GUIDE_NODE_DIR') or g.DIST)
    js = os.path.join(WORK, name + '.mjs')
    open(js, 'w').write(f'''import {{ createRequire }} from 'node:module';
const {{ chromium }} = createRequire({json.dumps(os.path.join(node_dir, 'package.json'))})('playwright-core');
const b = await chromium.launch({{ executablePath: {json.dumps(chrome())}, headless: true }});
const p = await b.newPage({{ viewport: {{ width: 900, height: 1200 }}, deviceScaleFactor: 1.5 }});
await p.goto('file://' + {json.dumps(html_path)}); await p.evaluate(() => document.fonts.ready);
await p.waitForFunction(() => [...document.images].every(i => i.complete));
const broken = await p.$$eval('img', ims => ims.filter(i => !i.naturalWidth).map(i => i.getAttribute('src')));
const buf = await p.pdf({{ path: {json.dumps(pdf_path)}, format: 'A4', printBackground: true, margin: {{ top: '18mm', bottom: '18mm', left: '18mm', right: '18mm' }},
  displayHeaderFooter: true, headerTemplate: '<span></span>',
  footerTemplate: '<div style="font:8px Arial;color:#9a9a96;width:100%;padding:0 18mm;display:flex;justify-content:space-between"><span>Harness Guide</span><span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>' }});
const pages = (buf.toString('latin1').match(/\\/Type\\s*\\/Page[^s]/g) || []).length;
await p.screenshot({{ path: {json.dumps(os.path.join(preview_dir, 'full.png'))}, fullPage: true }});
console.log('REPORT ' + JSON.stringify({{ broken, pages }}));
await b.close();''')
    out = run(['node', js])
    return json.loads(out.split('REPORT ', 1)[1].splitlines()[0])


def build(name):
    """Build one page. Returns (meta, layout, problems)."""
    meta, body = g.parse(g.page_path(name))
    md, refs = expand(meta, body)
    os.makedirs(WORK, exist_ok=True)
    mdx = os.path.join(WORK, name + '.md')
    open(mdx, 'w', encoding='utf-8').write(md)
    html_path = os.path.join(WORK, name + '.html')
    run(['pandoc', mdx, '-f', 'markdown', '-t', 'html5', '-s', '--css', CSS, '--embed-resources', '--resource-path', g.ROOT,
         '--metadata', f'title={meta["title"]}', '--metadata', 'pagetitle=' + meta['title'], '-o', html_path,
         '--variable', 'title='])  # the title is written as the first heading by expand()
    os.makedirs(OUT, exist_ok=True)
    pdf = os.path.join(OUT, meta['file'] + '.pdf')
    layout = to_pdf(name, html_path, pdf, os.path.join(PREVIEW, name))
    problems = check.page_problems(name, meta, body, layout)
    return meta, layout, problems


def main(names):
    for tool in ('pandoc', 'node'):
        need(tool)
    chrome()
    all_names = g.page_names()
    bad_names = [n for n in names if n not in all_names]
    if bad_names:
        sys.exit(f'no such page: {", ".join(bad_names)}')
    if not names:
        shutil.rmtree(OUT, ignore_errors=True)  # a PDF of a page that is gone must not stay
    todo = names or all_names
    total_pages, bad = 0, []
    for n in todo:
        meta, layout, probs = build(n)
        total_pages += layout['pages']
        print(f'{n}: {layout["pages"]} pages -> {meta["file"]}.pdf' + ('' if not probs else f'  FAIL ({len(probs)})'))
        bad += [f'{n}: {p}' for p in probs]
    files = len(glob.glob(os.path.join(OUT, '*.pdf')))
    bad += check.totals(files, total_pages if len(todo) == files else None)
    if bad:
        print(f'\nFAIL: {len(bad)} problem(s)')
        for p in bad:
            print('  -', p)
        sys.exit(1)
    print(f'All checks passed. {files} PDF files, {total_pages} pages, in {os.path.relpath(OUT, g.ROOT)}/.')


if __name__ == '__main__':
    main(sys.argv[1:])
