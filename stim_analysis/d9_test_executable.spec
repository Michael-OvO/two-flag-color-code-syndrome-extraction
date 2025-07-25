# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['d9_test_executable.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('d9_2flag.py', '.'),
        ('d7_2flag.py', '.'),
        ('steane_circuit_level.py', '.'),
    ],
    hiddenimports=[
        'stim',
        'tqdm',
        'numpy',
        'typing',
        'dataclasses',
        'pathlib',
        'itertools',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'matplotlib',
        'tkinter',
        'scipy',
        'pandas',
        'jupyter',
        'notebook',
        'IPython',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='d9_test_executable',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)