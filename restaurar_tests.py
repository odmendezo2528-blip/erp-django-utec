#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
restaurar_tests.py — Pone los tests COMPLETOS de las guías W07 y W09
(los que te faltan) copiándolos tal cual de la guía.

Antes de reemplazar cada archivo guarda una copia en _respaldo_tests/.

Uso (en la raíz del proyecto, donde está manage.py):

    python restaurar_tests.py --guias E:\\
    python restaurar_tests.py --guias E:\\ --semanas 7      (solo W07)
"""
import argparse
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

TESTS = {
    '07': 'tests/test_w07_vistas_lectura.py',
    '09': 'tests/test_w09_auth_rbac.py',
}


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
                if lineas[j].strip() == '```python':
                    out = []
                    for k in range(j + 1, len(lineas)):
                        if lineas[k].strip() == '```':
                            return '\n'.join(out).rstrip('\n') + '\n'
                        out.append(lineas[k])
    return None


def contar(txt):
    return len(re.findall(r'^\s+def test_', txt, re.M))


def main():
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument('--guias')
    ap.add_argument('--semanas', default='7,9', help='ej: 7 o 7,9')
    a = ap.parse_args()

    root = Path.cwd()
    if not (root / 'manage.py').exists():
        print('⚠️  Abre la terminal en la raíz del proyecto (donde está manage.py).')
        sys.exit(1)

    sel = {f'{int(s):02d}' for s in a.semanas.split(',') if s.strip()}
    respaldo = root / '_respaldo_tests' / datetime.now().strftime('%Y%m%d_%H%M%S')

    for sem in sorted(sel):
        ruta = TESTS.get(sem)
        if not ruta:
            print(f'(W{sem}: no está en este script)')
            continue
        g = leer(a.guias, sem)
        if g is None:
            print(f'❌ No encontré Guia_Lab_W{sem}.md (usa --guias RUTA)')
            continue
        nuevo = bloque(g, ruta)
        if nuevo is None:
            print(f'❌ No encontré el bloque de {ruta} en W{sem}')
            continue
        destino = root / ruta
        antes = 0
        if destino.exists():
            antes = contar(destino.read_text(encoding='utf-8-sig', errors='replace'))
            copia = respaldo / ruta
            copia.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(destino, copia)
        destino.parent.mkdir(parents=True, exist_ok=True)
        with open(destino, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(nuevo)
        print(f'✅ {ruta}: {antes} tests → {contar(nuevo)} tests (copia de lo anterior en _respaldo_tests/)')

    print('\nSiguiente paso: correr los tests, por ejemplo:')
    print('  python manage.py test tests.test_w07_vistas_lectura tests.test_w09_auth_rbac --verbosity=2')


if __name__ == '__main__':
    main()