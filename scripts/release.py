#!/usr/bin/env python3
"""Publish the PDFs of this Guide as a GitHub Release. Python 3 standard library and the GitHub CLI (`gh`).

  python3 scripts/release.py            # preview: check, build, zip; prints what would be published, publishes nothing
  python3 scripts/release.py --apply    # the same, then creates the Release and uploads the zip

The Release is tagged `harness-<version>` (the harness tag that VERSION's commit carries, e.g. harness-1.9.8) and holds one
file, `harness-guide-pdf-<version>.zip`, with one PDF per page at the top of the zip. Readers who cannot use an agent
download it from the Releases page. Run it on a clean, pushed main: the Release points at the commit that is on GitHub.
"""
import os, subprocess, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import guidelib  # noqa: E402


def run(*cmd, cwd=ROOT):
    print('$', ' '.join(cmd))
    subprocess.run(cmd, cwd=cwd, check=True)


def out(*cmd, cwd=ROOT):
    return subprocess.run(cmd, cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def harness_version(commit):
    tags = guidelib.harness_git('tag', '--points-at', commit).stdout.split()
    tags = [t for t in tags if t[:1].isdigit()]
    if len(tags) != 1:
        sys.exit(f'VERSION is {commit}: expected exactly one harness version tag on it, found {tags or "none"}.')
    return tags[0]


def main(apply):
    if out('git', 'status', '--porcelain'):
        sys.exit('The working tree has changes: commit them first, so the Release matches what is in git.')
    commit = guidelib.read_version()
    version = harness_version(commit)
    tag, name = f'harness-{version}', f'harness-guide-pdf-{version}.zip'

    run(sys.executable, 'scripts/check.py')
    run(sys.executable, 'scripts/build.py')

    pdfs = sorted(f for f in os.listdir(os.path.join(ROOT, 'dist', 'pdf')) if f.endswith('.pdf'))
    want = len(guidelib.page_names())
    if len(pdfs) != want:
        sys.exit(f'dist/pdf has {len(pdfs)} PDFs, the pages are {want}: run scripts/build.py again and look at its output.')
    zpath = os.path.join(ROOT, 'dist', name)
    with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED) as z:
        for f in pdfs:
            z.write(os.path.join(ROOT, 'dist', 'pdf', f), f)
    size = os.path.getsize(zpath) / 1e6

    head = out('git', 'rev-parse', 'HEAD')
    pushed = subprocess.run(['git', 'branch', '-r', '--contains', head], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    print(f'\nRelease {tag}: {name}, {len(pdfs)} PDFs, {size:.1f} MB, at {head[:8]} (harness {version}, {commit})')
    if not pushed:
        print('This commit is not on GitHub yet: push it before --apply.')
    if not apply:
        print('Preview only. Run again with --apply to publish.')
        return
    if not pushed:
        sys.exit('Not published: push first.')
    notes = (f'The Harness Guide at harness {version} ({commit}): {len(pdfs)} pages, one PDF each, in {name}. '
             f'The same pages are in this repository at this tag; ask an agent about them, see the README.')
    run('gh', 'release', 'create', tag, zpath, '--target', head, '--title', f'Harness Guide {version}', '--notes', notes)


if __name__ == '__main__':
    main('--apply' in sys.argv[1:])
