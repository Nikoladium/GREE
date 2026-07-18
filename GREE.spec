# -*- mode: python ; coding: utf-8 -*-

import json
import os
from pathlib import Path


VARIANTS = {
    'administracion': {
        'name': 'GREE_Administracion',
        'role': 'admin_secretaria',
        'display_name': 'Administracion',
    },
    'cafeteria': {
        'name': 'GREE_Cafeteria',
        'role': 'admin_cafeteria',
        'display_name': 'Cafeteria',
    },
}

variant_key = os.getenv('GREE_BUILD_VARIANT', 'administracion').strip().lower()
if variant_key not in VARIANTS:
    raise ValueError(f'Variante de compilacion no valida: {variant_key!r}')
variant = VARIANTS[variant_key]

identity_dir = Path('build') / 'identities'
identity_dir.mkdir(parents=True, exist_ok=True)
identity_path = identity_dir / 'device_identity.json'
identity_path.write_text(
    json.dumps(
        {
            'role': variant['role'],
            'display_name': variant['display_name'],
        },
        ensure_ascii=True,
    ),
    encoding='utf-8',
)

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('.env', '.'),
        (str(identity_path), '.'),
        ('assets', 'assets'),
        ('models/database_schema.sql', 'models'),
        ('models/migrations', 'models/migrations'),
        ('data/seeds', 'data/seeds'),
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name=variant['name'],
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['assets\\icono_escritorio_GREE_v3_transparente.ico'],
)
