#!/usr/bin/env python3
"""Build a small Font Awesome (CSS + woff2) with only the icons the site uses.

Source: tools/fontawesome-full/ (Font Awesome Free 6.5.1, untouched).
Output: assets/vendor/fontawesome/css/all.min.css and webfonts/*.woff2.
Run from the repo root after adding a new icon anywhere:
    pip install fonttools brotli && python3 tools/fa_subset.py
then bump the ?v= version on every page.
"""
import glob, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'tools', 'fontawesome-full')
OUT = os.path.join(ROOT, 'assets', 'vendor', 'fontawesome')
STYLE = {'fa-solid', 'fa-regular', 'fa-brands', 'fa-classic', 'fa-sharp'}

def used_names():
    files = [f for f in glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True) if '/tools/' not in f]
    files += glob.glob(os.path.join(ROOT, 'assets', 'js', '*.js'))
    names = set()
    for f in files:
        names |= set(re.findall(r'\bfa-([a-z0-9-]+)', open(f, encoding='utf-8').read()))
    return names

def split_rules(css):
    out, depth, start = [], 0, 0
    for i, ch in enumerate(css):
        if ch == '{': depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0:
                out.append(css[start:i + 1]); start = i + 1
    return out

def main():
    names = used_names()
    css = open(os.path.join(SRC, 'css', 'all.min.css'), encoding='utf-8').read()
    header = css[:css.index('*/') + 2]
    rules, cps = [], set()
    icon_sel = re.compile(r'^\.fa-([a-z0-9-]+)::?before$')
    for r in split_rules(css[len(header):]):
        sel, body = r.split('{', 1)
        if sel.startswith('@font-face'):
            fam = re.search(r'font-family:"([^"]+)"', body).group(1)
            if not fam.startswith('Font Awesome 6'):
                continue  # v4/v5 compatibility faces are not used
            body = re.sub(r',url\([^)]*\.ttf\) format\("truetype"\)', '', body)
            rules.append(sel + '{' + body); continue
        sels = sel.split(',')
        if all(icon_sel.match(s) for s in sels) and body.startswith('content:'):
            keep = [s for s in sels if icon_sel.match(s).group(1) in names]
            if not keep: continue
            val = re.search(r'content:"((?:[^"\\]|\\.)*)"', body).group(1)
            if val.startswith('\\'): cps.add(int(val[1:], 16))
            else: cps.update(ord(c) for c in val)
            rules.append(','.join(keep) + '{' + body); continue
        rules.append(r)
    os.makedirs(os.path.join(OUT, 'css'), exist_ok=True)
    os.makedirs(os.path.join(OUT, 'webfonts'), exist_ok=True)
    open(os.path.join(OUT, 'css', 'all.min.css'), 'w', encoding='utf-8').write(header + ''.join(rules))
    uni = ','.join('U+%04X' % c for c in sorted(cps))
    for f in ('fa-brands-400', 'fa-regular-400', 'fa-solid-900'):
        subprocess.run([sys.executable, '-m', 'fontTools.subset', os.path.join(SRC, 'webfonts', f + '.woff2'),
                        '--unicodes=' + uni, '--flavor=woff2', '--layout-features=', '--no-hinting',
                        '--output-file=' + os.path.join(OUT, 'webfonts', f + '.woff2')], check=True)
    missing = sorted(n for n in names if n not in STYLE and not re.search(r'\.fa-%s::?before' % re.escape(n), css)
                     and not re.search(r'\.fa-%s\b' % re.escape(n), header + ''.join(rules)))
    print('icons kept:', len(cps), '| unknown fa- names (ok if utility/typo):', missing)

if __name__ == '__main__':
    main()
