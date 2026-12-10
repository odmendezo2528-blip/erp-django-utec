#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
parchar_test_w07.py — Después de W09, las vistas de ventas piden login.
Los tests de W07 de la guía las llaman sin sesión y reciben 302 en vez de 200.
Este parche hace que VentaVistaTest inicie sesión (con un usuario de prueba)
antes de cada test. Hace copia de tu archivo antes de tocarlo.

Uso (en la raíz del proyecto):   python parchar_test_w07.py
"""
import re
import shutil
import sys
from pathlib import Path

RUTA = Path('tests/test_w07_vistas_lectura.py')
IMPORT = 'from django.contrib.auth import get_user_model'
LOGIN = (
    "        self.client.force_login(\n"
    "            get_user_model().objects.create_superuser(\n"
    "                'tester_ventas', 'v@test.com', 'pass12345'\n"
    "            )\n"
    "        )\n"
)


def main():
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    if not RUTA.exists():
        print('❌ No encuentro tests/test_w07_vistas_lectura.py. '
              'Abre la terminal en la raíz del proyecto.')
        sys.exit(1)

    txt = RUTA.read_text(encoding='utf-8-sig').replace('\r\n', '\n')
    if 'tester_ventas' in txt:
        print('✅ Ya estaba parchado. No hago nada.')
        return

    m = re.search(r'(class VentaVistaTest\(TestCase\):.*?\n    def setUp\(self\):\n)', txt, re.S)
    if not m:
        print('❌ No encontré VentaVistaTest.setUp en el archivo.')
        sys.exit(1)

    shutil.copy2(RUTA, RUTA.with_suffix('.py.bak'))
    txt = txt[:m.end()] + LOGIN + txt[m.end():]
    if IMPORT not in txt:
        # después del primer "from django" o "import" del encabezado
        lineas = txt.split('\n')
        for i, ln in enumerate(lineas):
            if ln.startswith('from django.test import'):
                lineas.insert(i, IMPORT)
                break
        else:
            lineas.insert(0, IMPORT)
        txt = '\n'.join(lineas)
    RUTA.write_text(txt, encoding='utf-8', newline='\n')
    print('✅ Parche aplicado (copia en tests/test_w07_vistas_lectura.py.bak)')
    print('Ahora corre: python manage.py test tests.test_w07_vistas_lectura --verbosity=2')


if __name__ == '__main__':
    main()