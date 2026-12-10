#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
aplicar_w17_w18.py — Completa lo que falta de W17 y W18 copiando de las guías:

  1. core/settings_prod.py  → EMAIL_BACKEND de SendGrid          (W17)
  2. core/settings.py       → import timedelta y CELERY_BEAT_SCHEDULE (W18)
  3. ventas/tasks.py        → tarea reporte_ventas_diario         (W18)
  4. tests/test_w18_beat.py → los tests completos de la guía      (W18)

Es seguro: solo agrega lo que falta, y antes de tocar un archivo guarda una
copia en _respaldo_w18/.

Uso (en la raíz del proyecto, donde está manage.py):

    python aplicar_w17_w18.py --guias E:\\
"""
import argparse
import py_compile
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path


def leer(dir_guias, semana):
    cands = [Path(dir_guias)] if dir_guias else []
    cwd = Path.cwd()
    cands += [cwd, cwd.parent, cwd / 'guias', Path('E:/')]
    for c in cands:
        f = c / f'Guia_Lab_W{semana}.md'
        if f.is_file():
            return f.read_text(encoding='utf-8-sig', errors='replace').replace('\r\n', '\n').split('\n')
    return None


def bloque(lineas, patron_titulo, lang='python'):
    pat = re.compile(patron_titulo)
    for i, ln in enumerate(lineas):
        if pat.search(ln):
            for j in range(i + 1, len(lineas)):
                if lineas[j].strip() == '```' + lang:
                    out = []
                    for k in range(j + 1, len(lineas)):
                        if lineas[k].strip() == '```':
                            return '\n'.join(out).rstrip('\n') + '\n'
                        out.append(lineas[k])
    return None


def sin_comentario_inicial(txt):
    ls = txt.split('\n')
    while ls and (ls[0].startswith('#') or not ls[0].strip()):
        # solo quitar los comentarios "de instrucción" que empiezan con "# archivo —"
        if ls[0].startswith('#') and ('—' in ls[0] or 'agregar' in ls[0].lower()):
            ls.pop(0)
        elif not ls[0].strip():
            ls.pop(0)
        else:
            break
    return '\n'.join(ls).rstrip('\n') + '\n'


def main():
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument('--guias')
    a = ap.parse_args()

    root = Path.cwd()
    if not (root / 'manage.py').exists():
        print('⚠️  Abre la terminal en la raíz del proyecto (donde está manage.py).')
        sys.exit(1)

    g18 = leer(a.guias, '18')
    if g18 is None:
        print('❌ No encontré Guia_Lab_W18.md (usa --guias RUTA)')
        sys.exit(1)

    respaldo = root / '_respaldo_w18' / datetime.now().strftime('%Y%m%d_%H%M%S')

    def copia(rel):
        src = root / rel
        if src.exists():
            dst = respaldo / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)

    def leer_arch(rel):
        p = root / rel
        return p.read_text(encoding='utf-8-sig', errors='replace').replace('\r\n', '\n') if p.exists() else None

    def escribir(rel, txt):
        with open(root / rel, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(txt)

    # ── 1. settings_prod.py: EMAIL_BACKEND ────────────────────────────────
    rel = 'core/settings_prod.py'
    t = leer_arch(rel)
    if t is None:
        print(f'⚠️  No existe {rel}')
    elif 'anymail.backends.sendgrid' in t:
        print(f'✅ {rel}: ya tenía el backend de SendGrid')
    else:
        copia(rel)
        t = t.rstrip('\n') + ("\n\n# En producción: usar SendGrid via anymail\n"
                              "EMAIL_BACKEND = 'anymail.backends.sendgrid.EmailBackend'\n")
        escribir(rel, t)
        print(f'✅ {rel}: agregado EMAIL_BACKEND de SendGrid')

    # ── 2. settings.py: timedelta + CELERY_BEAT_SCHEDULE ──────────────────
    rel = 'core/settings.py'
    t = leer_arch(rel)
    if t is None:
        print(f'⚠️  No existe {rel}')
    else:
        original = t
        copia(rel)
        if not re.search(r'^\s*from datetime import .*\btimedelta\b', t, re.M):
            ls = t.split('\n')
            for i, ln in enumerate(ls):
                if re.match(r'^(import |from )', ln):
                    ls.insert(i, 'from datetime import timedelta')
                    break
            else:
                ls.insert(0, 'from datetime import timedelta')
            t = '\n'.join(ls)
            print(f'✅ {rel}: agregado "from datetime import timedelta"')
        else:
            print(f'✅ {rel}: ya importaba timedelta')

        if 'CELERY_BEAT_SCHEDULE' not in t:
            beat = bloque(g18, r'^### 3\.1')
            if beat:
                t = t.rstrip('\n') + '\n\n' + sin_comentario_inicial(beat)
                print(f'✅ {rel}: agregado CELERY_BEAT_SCHEDULE')
            else:
                print('⚠️  No pude extraer CELERY_BEAT_SCHEDULE de la guía.')
        else:
            falta = [x for x in ('ventas.reporte_ventas_diario', 'ventas.verificar_stock_bajo',
                                 'crontab') if x not in t]
            if falta:
                print(f'⚠️  {rel}: tu CELERY_BEAT_SCHEDULE no menciona: ' + ', '.join(falta)
                      + ' (revísalo contra la guía W18, sección 3.1)')
            else:
                print(f'✅ {rel}: CELERY_BEAT_SCHEDULE ya está completo')
        if t != original:
            escribir(rel, t)

    # ── 3. tasks.py: reporte_ventas_diario ────────────────────────────────
    rel = 'ventas/tasks.py'
    t = leer_arch(rel)
    if t is None:
        print(f'⚠️  No existe {rel}')
    elif 'def reporte_ventas_diario' in t:
        print(f'✅ {rel}: ya tenía reporte_ventas_diario')
    else:
        tarea = bloque(g18, r'^### 2\.2')
        if tarea is None:
            print('⚠️  No pude extraer la tarea de la guía.')
        else:
            copia(rel)
            # La guía filtra por Pedido.fecha_pedido; si tu modelo usa otro nombre
            # de campo (por ejemplo "creado"), se adapta para que no falle.
            modelos = leer_arch('ventas/models.py') or ''
            m_ped = re.search(r'class Pedido\(.*?(?=\nclass |\Z)', modelos, re.S)
            cuerpo_ped = m_ped.group(0) if m_ped else modelos
            if 'fecha_pedido' not in cuerpo_ped and re.search(r'^\s+creado\s*=', cuerpo_ped, re.M):
                tarea = tarea.replace('fecha_pedido__date', 'creado__date')
                print('ℹ️  Tu modelo Pedido usa "creado": adapté el filtro de la tarea a creado__date')
            t = t.rstrip('\n') + '\n\n\n' + sin_comentario_inicial(tarea)
            escribir(rel, t)
            print(f'✅ {rel}: agregada la tarea reporte_ventas_diario')
            faltan = [n for n in ('shared_task', 'logger', 'settings',
                                  'EmailMultiAlternatives', 'render_to_string')
                      if not re.search(r'\b' + n + r'\b', t.split('def reporte_ventas_diario')[0])]
            if faltan:
                print('⚠️  Revisa los imports al inicio de ventas/tasks.py, no veo: ' + ', '.join(faltan))

    # ── 4. test_w18_beat.py: tests completos ──────────────────────────────
    rel = 'tests/test_w18_beat.py'
    nuevo = bloque(g18, r'^### 6\.1')
    if nuevo is None:
        print('⚠️  No pude extraer los tests de la guía.')
    else:
        copia(rel)
        (root / 'tests').mkdir(exist_ok=True)
        escribir(rel, nuevo)
        n = len(re.findall(r'^\s+def test_', nuevo, re.M))
        print(f'✅ {rel}: reemplazado con los {n} tests de la guía')

    # ── comprobar sintaxis ────────────────────────────────────────────────
    for rel in ('core/settings.py', 'core/settings_prod.py', 'ventas/tasks.py',
                'tests/test_w18_beat.py'):
        if (root / rel).exists():
            try:
                py_compile.compile(str(root / rel), doraise=True)
            except py_compile.PyCompileError as e:
                print(f'❌ error de sintaxis en {rel}:\n{e}')

    print(f'\nCopias de seguridad en: {respaldo}')
    print('Siguiente paso:')
    print('  python manage.py check')
    print('  python manage.py test tests.test_w18_beat tests.test_w17_correo --verbosity=2')


if __name__ == '__main__':
    main()