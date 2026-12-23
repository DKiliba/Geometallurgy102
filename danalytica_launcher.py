#!/usr/bin/env python3
"""
DANALYTICA standalone launcher.
Starts the Flask portal and opens the browser.
Works both from source and from PyInstaller bundle.
"""

from __future__ import annotations

import os
import sys
import threading
import time
import webbrowser
from pathlib import Path


def get_bundle_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent


def get_data_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent


def setup_environment(bundle: Path, data: Path) -> None:
    os.chdir(data)
    if str(bundle) not in sys.path:
        sys.path.insert(0, str(bundle))

    os.environ["DANALYTICA_HOME"] = str(data)
    os.environ["DANALYTICA_BUNDLE"] = str(bundle)
    os.environ.setdefault("DANALYTICA_STANDALONE", "1")
    os.environ.setdefault("DOMAIN_NAME", "localhost")
    os.environ.setdefault("SITE_URL", "http://localhost:5000")
    os.environ.setdefault("ADMIN_EMAIL", "danfordkiliba@gmail.com")

    db_path = (data / "instance" / "users.db").resolve().as_posix()
    os.environ["DATABASE_URL"] = f"sqlite:///{db_path}"


def ensure_data_dirs(data: Path) -> None:
    (data / "instance").mkdir(exist_ok=True)
    (data / "experiments").mkdir(exist_ok=True)
    (data / "logs").mkdir(exist_ok=True)


def bootstrap_standalone(bundle: Path, data: Path) -> None:
    setup_environment(bundle, data)
    ensure_data_dirs(data)

    from modules.bootstrap import bootstrap_database, configure_database

    import app as danalytica_app

    configure_database(
        danalytica_app.app,
        danalytica_app.db,
        os.environ["DATABASE_URL"],
    )
    bootstrap_database(danalytica_app.app, danalytica_app.db, danalytica_app.User)


def open_browser_when_ready(url: str = "http://localhost:5000", delay: float = 3.0) -> None:
    def _open():
        time.sleep(delay)
        webbrowser.open(url)

    threading.Thread(target=_open, daemon=True).start()


def run_flask_app(bundle: Path) -> None:
    from modules.bootstrap import configure_database

    import app as danalytica_app

    configure_database(
        danalytica_app.app,
        danalytica_app.db,
        os.environ.get("DATABASE_URL"),
    )
    danalytica_app.app.template_folder = str(bundle / "templates")
    if (bundle / "static").exists():
        danalytica_app.app.static_folder = str(bundle / "static")

    danalytica_app.app.run(
        host="localhost",
        port=5000,
        debug=False,
        use_reloader=False,
        threaded=True,
    )


def main() -> int:
    if os.environ.get("DANALYTICA_STREAMLIT_WORKER") == "1":
        from modules.streamlit_launcher import run_streamlit_worker

        return run_streamlit_worker()

    bundle = get_bundle_root()
    data = get_data_root()
    bootstrap_standalone(bundle, data)

    print("=" * 50)
    print("  DANALYTICA Analytics Platform")
    print("  Support: danfordkiliba@gmail.com")
    print("=" * 50)
    print(f"  Data:   {data}")
    print("  Portal: http://localhost:5000")
    print("  Close this window to stop DANALYTICA.")
    print("=" * 50)

    open_browser_when_ready()
    run_flask_app(bundle)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
