#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
crear_docs_faltantes.py — Crea los 6 archivos de documentación que faltan
(retrospectivas y fichas de W09, W15 y W18) copiándolos de las guías.

Crea los archivos que NO existen y, en los que ya existen, solo completa
las fechas en blanco y el número de tests (no pisa tu texto).

Uso (en la raíz del proyecto, donde está manage.py):

    python crear_docs_faltantes.py --guias E:\\ --nombre "Odalis Denisse Mendez Obregon"

Después abre cada archivo y llena las fechas (___/___/_____), tu nombre,
los problemas encontrados, las lecciones aprendidas y las horas.
"""
import argparse
import re
import sys
from pathlib import Path

DOCS = [
    ('09', 'sprint2_retrospective.md'),
    ('09', 'fichas/espiral_03_crud_auth.md'),
    ('15', 'sprint4_retrospective.md'),
    ('15', 'fichas/espiral_05_ecommerce.md'),
    ('18', 'sprint5_retrospective.md'),
    ('18', 'fichas/espiral_06_async.md'),
]


# Fechas tomadas del historial de Git (inicio, cierre) y número de tests real
DATOS = {
    'sprint2_retrospective.md':       ('21/10/2026', '26/10/2026', None),
    'fichas/espiral_03_crud_auth.md': ('21/10/2026', '26/10/2026', (100, 85)),
    'sprint4_retrospective.md':       ('17/11/2026', '23/11/2026', None),
    'fichas/espiral_05_ecommerce.md': ('17/11/2026', '23/11/2026', (147, 165)),
    'sprint5_retrospective.md':       ('24/11/2026', '24/11/2026', None),
    'fichas/espiral_06_async.md':     ('24/11/2026', '24/11/2026', (171, 165)),
}


def rellenar(txt, ruta):
    inicio, cierre, tests = DATOS[ruta]
    if ruta.endswith('_retrospective.md'):
        txt = txt.replace('**Fecha:** ___/___/_____', f'**Fecha:** {cierre}')
    else:
        txt = txt.replace('| **Fecha de inicio** | ___/___/_____ |',
                          f'| **Fecha de inicio** | {inicio} |')
        txt = txt.replace('| **Fecha de cierre** | ___/___/_____ |',
                          f'| **Fecha de cierre** | {cierre} |')
    if tests:
        viejo, nuevo = tests
        txt = txt.replace(f'Ran {viejo} tests', f'Ran {nuevo} tests')
        txt = txt.replace(f'{viejo} tests acumulados OK', f'{nuevo} tests acumulados OK')
        txt = txt.replace(f'| {viejo} tests OK |', f'| {nuevo} tests OK |')
    return txt


def leer(dir_guias, semana):
    cands = [Path(dir_guias)] if dir_guias else []
    cwd = Path.cwd()
    cands += [cwd, cwd.parent, cwd / 'guias', Path('E:/')]
    for c in cands:
        f = c / f'Guia_Lab_W{semana}.md'
        if f.is_file():
            return f.read_text(encoding='utf-8-sig', errors='replace').replace('\r\n', '\n').split('\n')
    return None


def bloque(lineas, ruta):
    patron = re.compile(r'^###\s.*`' + re.escape(ruta) + r'`')
    for i, ln in enumerate(lineas):
        if patron.search(ln):
            for j in range(i + 1, len(lineas)):
                if lineas[j].strip() == '```markdown':
                    out = []
                    for k in range(j + 1, len(lineas)):
                        if lineas[k].strip() == '```':
                            return '\n'.join(out).rstrip('\n') + '\n'
                        out.append(lineas[k])
    return None


def main():
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument('--guias')
    ap.add_argument('--nombre', default='', help='tu nombre completo (va en "Responsable")')
    a = ap.parse_args()

    root = Path.cwd()
    if not (root / 'manage.py').exists():
        print('⚠️  Abre la terminal en la raíz del proyecto (donde está manage.py).')
        sys.exit(1)

    cache = {}
    for sem, ruta in DOCS:
        destino = root / ruta
        if destino.exists():
            actual = destino.read_text(encoding='utf-8-sig', errors='replace')
            nuevo = rellenar(actual, ruta)
            if nuevo != actual:
                with open(destino, 'w', encoding='utf-8', newline='\n') as fh:
                    fh.write(nuevo)
                print(f'✅ ya existía, le puse las fechas: {ruta}')
            else:
                print(f'✅ ya existe y tiene fechas: {ruta}')
            continue
        if sem not in cache:
            cache[sem] = leer(a.guias, sem)
        if cache[sem] is None:
            print(f'❌ No encontré Guia_Lab_W{sem}.md (usa --guias RUTA)')
            continue
        txt = bloque(cache[sem], ruta)
        if txt is None:
            print(f'❌ No encontré la plantilla de {ruta} en W{sem}')
            continue
        txt = txt.replace(' Fable 5', '')          # texto suelto que trae la guía
        txt = rellenar(txt, ruta)
        if a.nombre:
            txt = txt.replace('[Nombre del estudiante]', a.nombre)
        destino.parent.mkdir(parents=True, exist_ok=True)
        with open(destino, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(txt)
        print(f'✅ creado: {ruta}')

    print('\nAhora abre cada archivo y completa: fechas, nombre, evidencias reales '
          '(número de tests, URL), problemas, lecciones y horas.')


if __name__ == '__main__':
    main()