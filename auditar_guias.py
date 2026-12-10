#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
auditar_guias.py — Compara las guías Guia_Lab_W01..W18.md contra tu proyecto.

Qué revisa, semana por semana:
  1. Que existan todos los archivos que la guía pide crear/actualizar.
  2. Que cada archivo contenga las líneas de código que muestra la guía
     (detecta código pegado a medias o bloques que se saltaron).
  3. Que estén instalados los paquetes de los `pip install` de la guía.
  4. (opcional, --tests) Corre los tests de cada semana.

Uso (desde la terminal de VS Code, con el venv activado, parado en la raíz
del proyecto donde está manage.py):

    python auditar_guias.py --guias RUTA_A_LAS_GUIAS
    python auditar_guias.py --guias RUTA_A_LAS_GUIAS --semanas 5,12
    python auditar_guias.py --guias RUTA_A_LAS_GUIAS --tests
    python auditar_guias.py --guias RUTA_A_LAS_GUIAS --todo   (lista todas las líneas faltantes)

El reporte también se guarda en auditoria_guias.txt (dentro del proyecto).
"""
import argparse
import os
import re
import subprocess
import sys
from collections import OrderedDict, defaultdict
from pathlib import Path

PATH_EXT = {'.py', '.html', '.md', '.yml', '.yaml', '.css', '.sh', '.bat',
            '.txt', '.ini'}
ROOT_FILES = {'Procfile', 'Dockerfile', '.gitignore', '.dockerignore', '.env',
              '.env.example', 'docker-compose.yml', 'render.yaml',
              'requirements.txt'}
BARE_MAP = {
    'settings.py': 'core/settings.py',
    'settings_prod.py': 'core/settings_prod.py',
    'base.html': 'templates/base.html',
}
SKIP_DIRS = {'.git', 'venv', '.venv', 'env', 'node_modules', '__pycache__',
             'staticfiles', 'site-packages', '.idea', '.vscode', 'Lib',
             'python', 'media'}
SHELL_LANGS = {'cmd', 'bash', 'powershell', 'sh', 'shell', 'console'}
IGNORE_PKGS = {'pip', 'setuptools', 'wheel'}

OUT = []


def say(msg=''):
    OUT.append(msg)
    print(msg)


# ───────────────────────────── utilidades ──────────────────────────────

def norm_path(t):
    t = t.strip().replace('\\', '/')
    while t.startswith('./'):
        t = t[2:]
    return BARE_MAP.get(t, t)


def token_ok(t):
    t = t.strip()
    if not t or re.search(r'[\s{}<>*$()=,|:]', t):
        return False
    t = t.replace('\\', '/')
    if t in ROOT_FILES or t in BARE_MAP:
        return True
    ext = os.path.splitext(t)[1].lower()
    if '/' in t:
        return ext in PATH_EXT or os.path.basename(t) in ROOT_FILES
    return ext in {'.md', '.bat'}


def lang_allowed(lang, path):
    name = os.path.basename(path)
    ext = os.path.splitext(path)[1].lower()
    if ext in {'.md', '.bat'}:
        return False            # solo existencia
    if ext == '.py':
        return lang in {'python', 'py'}
    if ext == '.html':
        return lang in {'html', 'django', 'htmldjango'}
    if ext == '.css':
        return lang == 'css'
    if ext in {'.yml', '.yaml'}:
        return lang in {'yaml', 'yml'}
    if ext == '.sh':
        return lang in {'bash', 'sh', ''}
    if name == 'Dockerfile':
        return lang in {'dockerfile', ''}
    if name == 'requirements.txt':
        return lang in {'', 'txt', 'text'}
    if name in ROOT_FILES or name.startswith('.env'):
        return lang in {'', 'txt', 'gitignore', 'ini', 'text'}
    return False


PLACEHOLDER = re.compile(r'(\.\.\.|…|<[A-Za-z_ ]+>|TU_|tu_|XXXX|xxxx)')


def norm_line(s):
    s = s.strip().replace('"', "'")
    s = re.sub(r'\s+', ' ', s)
    return re.sub(r'\s*([,()=:\[\]{}])\s*', r'\1', s)


def compact(s):
    return re.sub(r'\s+', '', s.replace('"', "'"))


def doc_mask(code):
    """True para las líneas que están dentro de un docstring."""
    mask, inside = [], False
    for ln in code:
        n = ln.count('"""') + ln.count("'''")
        if inside:
            mask.append(True)
            if n % 2 == 1:
                inside = False
        else:
            if n % 2 == 1:
                inside = True
                mask.append(True)
            else:
                mask.append(n > 0)
    return mask


def significant(s):
    if len(s) < 6:
        return False
    if s.startswith(('#', '//', '{#', '<!--', '/*', '*', '-->', '"""', "'''")):
        return False
    if PLACEHOLDER.search(s):
        return False
    if not re.search(r'[A-Za-z0-9]', s):
        return False
    return True


def pkg_name(tok):
    tok = tok.strip('\'"')
    m = re.match(r'^([A-Za-z][A-Za-z0-9_.\-]*)(\[[^\]]+\])?([<>=!~].*)?$', tok)
    if not m:
        return None
    return m.group(1).lower().replace('_', '-')


# ───────────────────────────── parseo de guías ─────────────────────────

def parse_guide(path):
    text = path.read_text(encoding='utf-8-sig', errors='replace')
    lines = text.splitlines()
    expected = OrderedDict()          # ruta -> True
    blocks = []                       # dict(path, lines[(norm, orig, n)])
    installs = OrderedDict()
    target = None
    in_block = False
    fence = ''
    lang = ''
    buf = []
    start = 0

    for i, raw in enumerate(lines, 1):
        s = raw.strip()
        if not in_block:
            m = re.match(r'^(`{3,})\s*([\w+-]*)\s*.*$', s)
            if m:
                in_block, fence, lang = True, m.group(1), m.group(2).lower()
                buf, start = [], i
                continue
            h = re.match(r'^(#{2,4})\s+(.*)$', raw)
            if h:
                target = None
                for t in re.findall(r'`([^`]+)`', h.group(2)):
                    if token_ok(t):
                        target = norm_path(t)
                        expected[target] = True
                        break
            continue

        if re.match(r'^`{%d,}\s*$' % len(fence), s):
            in_block = False
            code = buf
            if lang in SHELL_LANGS:
                for ln in code:
                    for m in re.finditer(r'pip3?\s+install\s+([^&|>#\n]+)', ln):
                        toks = m.group(1).split()
                        skip = False
                        for tk in toks:
                            if skip:
                                skip = False
                                continue
                            if tk in {'-r', '--requirement', '-c', '-t',
                                      '--target', '-i', '--index-url', '-f',
                                      '--find-links'}:
                                skip = True
                                continue
                            if tk.startswith('-'):
                                continue
                            n = pkg_name(tk)
                            if n and n not in IGNORE_PKGS and '.' not in n[-4:]:
                                installs[n] = True
                continue
            if not target and not code:
                continue
            # ruta indicada en la primera línea del bloque (# productos/views.py)
            p = target
            first = next((c for c in code if c.strip()), '')
            m = re.match(r'^\s*(?:#|//|<!--|\{#)\s*([^\s]+)', first)
            if m and token_ok(m.group(1)) and '/' in m.group(1):
                p = norm_path(m.group(1))
                expected[p] = True
            if p and lang_allowed(lang, p):
                items = []
                mask = doc_mask(code) if lang in {'python', 'py'} else [False] * len(code)
                for k, c in enumerate(code):
                    nl = '' if mask[k] else norm_line(c)
                    items.append((nl, c.strip(), start + 1 + k))
                blocks.append({'path': p, 'lines': items})
            continue
        buf.append(raw)

    return {'expected': list(expected), 'blocks': blocks,
            'installs': list(installs)}


# ───────────────────────────── proyecto ────────────────────────────────

def build_index(root):
    idx = defaultdict(list)
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
        for f in files:
            idx[f].append(Path(d) / f)
    return idx


def locate(root, idx, p):
    cands = [root / p]
    if p.endswith('.bat'):
        cands += [root.parent / p, root.parent.parent / p]
    for c in cands:
        if c.is_file():
            return c, None
    hits = idx.get(os.path.basename(p), [])
    suf = [h for h in hits if h.as_posix().endswith('/' + p)]
    if suf:
        return suf[0], 'ubicado en ' + os.path.relpath(suf[0], root)
    if len(hits) == 1 and p.count('/') <= 1:
        return hits[0], 'ubicado en ' + os.path.relpath(hits[0], root)
    return None, None


def read_set(path):
    txt = Path(path).read_text(encoding='utf-8-sig', errors='replace')
    return {norm_line(l) for l in txt.splitlines()}, compact(txt)


def installed(name):
    try:
        from importlib import metadata
        metadata.version(name)
        return True
    except Exception:
        return False


# ───────────────────────────── principal ───────────────────────────────

def parse_weeks(s):
    out = set()
    for part in s.split(','):
        part = part.strip()
        if '-' in part:
            a, b = part.split('-')
            out.update(range(int(a), int(b) + 1))
        elif part:
            out.add(int(part))
    return out


def find_guides_dir(arg):
    cands = []
    if arg:
        cands.append(Path(arg))
    cwd = Path.cwd()
    cands += [cwd, cwd / 'guias', cwd / 'Guias', cwd.parent,
              cwd.parent / 'guias', cwd.parent / 'Guias']
    for c in cands:
        if c.is_dir() and list(c.glob('Guia_Lab_W*.md')):
            return c
    for d, dirs, files in os.walk(cwd):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
        if any(f.startswith('Guia_Lab_W') and f.endswith('.md') for f in files):
            return Path(d)
    return None


def run_tests(root, path):
    mod = path[:-3].replace('/', '.')
    try:
        r = subprocess.run([sys.executable, 'manage.py', 'test', mod],
                           cwd=root, capture_output=True, text=True,
                           timeout=900, encoding='utf-8', errors='replace')
    except subprocess.TimeoutExpired:
        return ['⏱  timeout (>15 min)']
    txt = (r.stderr or '') + '\n' + (r.stdout or '')
    res = []
    ran = re.search(r'Ran (\d+) tests?', txt)
    status = re.search(r'^(OK.*|FAILED.*)$', txt, re.M)
    if ran and status:
        res.append(f'{"✅" if status.group(1).startswith("OK") else "❌"} '
                   f'{ran.group(0)} — {status.group(1)}')
    else:
        tail = [l for l in txt.strip().splitlines() if l.strip()][-6:]
        res.append('❌ no se pudo ejecutar:')
        res += ['     ' + l for l in tail]
    for l in txt.splitlines():
        if l.startswith(('FAIL:', 'ERROR:')):
            res.append('     ' + l)
    return res


def main():
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    ap = argparse.ArgumentParser(description='Audita guías W01-W18 vs proyecto')
    ap.add_argument('--guias', help='carpeta con Guia_Lab_Wxx.md')
    ap.add_argument('--proyecto', default='.', help='raíz del proyecto (manage.py)')
    ap.add_argument('--semanas', help='ej: 5,12 o 1-6')
    ap.add_argument('--tests', action='store_true', help='correr tests de cada semana')
    ap.add_argument('--todo', action='store_true', help='mostrar todas las líneas faltantes')
    a = ap.parse_args()

    root = Path(a.proyecto).resolve()
    gdir = find_guides_dir(a.guias)
    if not gdir:
        print('No encontré las guías. Usa --guias RUTA')
        sys.exit(1)
    if not (root / 'manage.py').exists():
        say(f'⚠️  No hay manage.py en {root}. ¿Estás en la raíz del proyecto?')

    files = sorted(gdir.glob('Guia_Lab_W*.md'))
    guides = {}
    for f in files:
        m = re.search(r'W(\d+)', f.name)
        if m:
            guides[int(m.group(1))] = parse_guide(f)
    weeks = sorted(guides)
    if a.semanas:
        sel = parse_weeks(a.semanas)
        weeks = [w for w in weeks if w in sel]

    last_touch = {}
    for w in sorted(guides):
        for b in guides[w]['blocks']:
            last_touch[b['path']] = w

    idx = build_index(root)
    req_names = set()
    rq = root / 'requirements.txt'
    if rq.exists():
        for l in rq.read_text(encoding='utf-8-sig', errors='replace').splitlines():
            n = pkg_name(l.strip()) if l.strip() and not l.startswith('#') else None
            if n:
                req_names.add(n)

    say(f'Proyecto: {root}')
    say(f'Guías:    {gdir}')
    say('Leyenda: ✅ completo · ⚠️ le faltan líneas · ❌ no existe / muy incompleto · '
        '↪ lo reemplaza una guía posterior (normal)')
    summary = []

    for w in weeks:
        g = guides[w]
        say('')
        say('═' * 72)
        say(f'  W{w:02d}')
        say('═' * 72)
        n_ok = n_warn = n_miss = 0

        by_path = OrderedDict()
        for b in g['blocks']:
            by_path.setdefault(b['path'], []).extend(b['lines'])

        for p in g['expected']:
            loc, note = locate(root, idx, p)
            if not loc:
                say(f'  ❌ {p} — NO EXISTE')
                n_miss += 1
                continue
            tag = f'  ({note})' if note else ''
            if p not in by_path:
                say(f'  ✅ {p}{tag}')
                n_ok += 1
                continue

            lines = by_path[p]
            if os.path.basename(p) == 'requirements.txt':
                want = OrderedDict()
                for _, orig, n in lines:
                    nm = pkg_name(orig) if orig and not orig.startswith('#') else None
                    if nm:
                        want[nm] = orig
                miss = [v for k, v in want.items() if k not in req_names]
                if miss:
                    say(f'  ⚠️ {p} — faltan paquetes: ' + ', '.join(miss))
                    n_warn += 1
                else:
                    say(f'  ✅ {p} ({len(want)} paquetes)')
                    n_ok += 1
                continue

            fset, ctxt = read_set(loc)
            seen, miss, total = set(), [], 0
            for nl, orig, n in lines:
                if not significant(nl) or nl in seen:
                    continue
                seen.add(nl)
                total += 1
                if nl not in fset and compact(nl) not in ctxt:
                    miss.append((orig, n))
            if total == 0 or not miss:
                say(f'  ✅ {p}{tag}')
                n_ok += 1
                continue
            cov = 100 * (total - len(miss)) / total
            later = last_touch.get(p, w)
            if later > w:
                say(f'  ↪ {p} — {cov:.0f}% (lo reemplaza/amplía W{later:02d}; '
                    f'revisa contra esa guía)')
                n_ok += 1
                continue
            icon = '⚠️' if cov >= 85 else '❌'
            say(f'  {icon} {p} — {cov:.0f}% ({len(miss)} de {total} líneas no encontradas){tag}')
            show = miss if a.todo else miss[:6]
            for orig, n in show:
                say(f'       · guía L{n}: {orig[:105]}')
            if len(miss) > len(show):
                say(f'       … y {len(miss) - len(show)} más (usa --todo)')
            if icon == '⚠️':
                n_warn += 1
            else:
                n_miss += 1

        miss_pk = [pk for pk in g['installs']
                   if not installed(pk) and pk not in req_names]
        if miss_pk:
            say('  📦 pip install de la guía que no veo instalado ni en requirements: '
                + ', '.join(miss_pk))
            n_warn += 1

        if a.tests:
            for p in g['expected']:
                if re.match(r'^tests/test_w\d+_.*\.py$', p) and locate(root, idx, p)[0]:
                    say(f'  🧪 tests: {p}')
                    for l in run_tests(root, p):
                        say('     ' + l)
        summary.append((w, n_ok, n_warn, n_miss))

    say('')
    say('═' * 72)
    say('  RESUMEN')
    say('═' * 72)
    say('  Semana   ✅    ⚠️    ❌')
    for w, o, wn, m in summary:
        flag = '' if (wn == 0 and m == 0) else '   ← revisar'
        say(f'  W{w:02d}    {o:>3}  {wn:>3}  {m:>3}{flag}')

    try:
        (root / 'auditoria_guias.txt').write_text('\n'.join(OUT), encoding='utf-8')
        print(f'\nReporte guardado en {root / "auditoria_guias.txt"}')
    except Exception as e:
        print(f'(no pude guardar el reporte: {e})')


if __name__ == '__main__':
    main()