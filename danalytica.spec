# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for DANALYTICA standalone build

from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, copy_metadata

block_cipher = None
root = Path(SPECPATH)

optional_files = [
    'app.py',
    'danalytica_analytics.py',
    'production_config.py',
    'config.py',
    'init_db.py',
    'requirements.txt',
    'VERSION',
    'geostrata_variogram_fitting.py',
    'geostrata_professional_kriging.py',
    'enhanced_charts.py',
]
optional_dirs = ['templates', 'static', 'modules', 'ui', 'assets', 'experiments', '.streamlit']

datas = []
for name in optional_files:
    path = root / name
    if path.is_file():
        datas.append((str(path), '.'))

for name in optional_dirs:
    path = root / name
    if path.is_dir():
        datas.append((str(path), name))

for package in (
    'streamlit',
    'altair',
    'pandas',
    'plotly',
    'pydeck',
    'cachetools',
    'protobuf',
    'tornado',
    'watchdog',
    'click',
    'packaging',
    'importlib_metadata',
):
    try:
        datas += copy_metadata(package)
    except Exception:
        pass

for package in ('streamlit', 'altair', 'pydeck'):
    try:
        datas += collect_data_files(package)
    except Exception:
        pass

a = Analysis(
    ['danalytica_launcher.py'],
    pathex=[str(root)],
    binaries=[],
    datas=datas,
    hiddenimports=[
        'flask', 'flask_sqlalchemy', 'flask_login', 'flask_mail', 'flask_cors',
        'werkzeug', 'jinja2', 'sqlalchemy', 'pandas', 'numpy', 'sklearn',
        'streamlit', 'streamlit.web.cli', 'streamlit.web.bootstrap',
        'plotly', 'statsmodels', 'scipy', 'xgboost', 'lightgbm',
        'celery', 'celery.fixups', 'celery.fixups.django', 'kombu', 'redis',
        'modules', 'modules.data_profiling', 'modules.model_validation',
        'modules.hyperparameter_tuning', 'modules.feature_engineering',
        'modules.experiment_tracking', 'modules.bootstrap', 'modules.streamlit_launcher',
        'ui.comprehensive_pages', 'app',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['voice_assistant', 'voice_ui'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='DANALYTICA',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(root / 'assets' / 'danalytica.ico'),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='DANALYTICA',
)
