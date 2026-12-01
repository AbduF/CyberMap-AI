# -*- mode: python ; coding: utf-8 -*-
# CyberMap AI - PyInstaller spec for a single-file Windows 11 build.
#
#   pip install pyinstaller
#   pyinstaller packaging/windows/cybermap.spec --noconfirm
#
# Result: dist/CyberMapAI.exe (templates/, static/ and static/data/ bundled).

a = Analysis(
    ["../../app.py"],
    pathex=["../.."],
    binaries=[],
    datas=[
        ("../../templates", "templates"),
        ("../../static", "static"),
    ],
    hiddenimports=["core.attack_engine", "core.news_feed", "core.speed_monitor",
                   "core.ai_assistant", "core.geo"],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="CyberMapAI",
    debug=False,
    strip=False,
    upx=False,
    console=False,
    icon=None,
)
