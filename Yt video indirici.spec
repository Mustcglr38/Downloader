# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['İndirici.py'],  # Burası ana python kodunun adı, dokunma
    pathex=[],
    binaries=[],
    datas=[
        ('static', 'static'),
        ('downloads', 'downloads'),
        ('tmp_downloads', 'tmp_downloads'),
        ('cookies.txt', '.'),
        ('youtube_cookies.txt', '.'),
        ('ffmpeg.exe', '.'),
        ('ffplay.exe', '.'),
        ('ffprobe.exe', '.'),
        ('logo.png', '.'),  # Logonun klasörde kalması için buraya ekledik
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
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
    name='indirici',  # Uygulamanın adını indirici yaptık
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
)