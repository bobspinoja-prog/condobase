# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ["backend/condobase_api.py"],
    pathex=["backend"],
    binaries=[],
    datas=[],
    hiddenimports=[
        "app.models",
        "app.models.audit_log",
        "app.models.condominium",
        "app.models.organization",
        "app.models.refresh_token",
        "app.models.role",
        "app.models.system_settings",
        "app.models.unit",
        "app.models.user",
    ],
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
    [],
    exclude_binaries=True,
    name="CondoBaseApi",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon="assets/app_icon.ico",
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="CondoBaseApi",
)
