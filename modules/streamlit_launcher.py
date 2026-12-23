"""Launch and manage the Streamlit analytics tool."""

from __future__ import annotations

import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

STREAMLIT_SCRIPT = "danalytica_analytics.py"
DEFAULT_PORT = 8501

_streamlit_process: subprocess.Popen | None = None


def is_frozen() -> bool:
    return getattr(sys, "frozen", False)


def get_bundle_dir() -> Path:
    bundle = os.environ.get("DANALYTICA_BUNDLE")
    if bundle:
        return Path(bundle)

    if is_frozen():
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))

    return Path(__file__).resolve().parent.parent


def get_script_path() -> Path:
    bundle = get_bundle_dir()
    script = bundle / STREAMLIT_SCRIPT
    if script.is_file():
        return script

    fallback = Path(__file__).resolve().parent.parent / STREAMLIT_SCRIPT
    if fallback.is_file():
        return fallback

    raise FileNotFoundError(f"{STREAMLIT_SCRIPT} not found")


def build_streamlit_argv(script: Path, port: int) -> list[str]:
    return [
        "streamlit",
        "run",
        str(script),
        "--global.developmentMode",
        "false",
        "--server.port",
        str(port),
        "--server.headless",
        "true",
        "--server.address",
        "localhost",
        "--server.enableCORS",
        "false",
        "--server.enableXsrfProtection",
        "false",
        "--browser.gatherUsageStats",
        "false",
        "--server.maxUploadSize",
        "200",
        "--server.maxMessageSize",
        "200",
    ]


def is_streamlit_healthy(port: int = DEFAULT_PORT) -> bool:
    """Return True when Streamlit responds on the health endpoint."""
    health_url = f"http://localhost:{port}/_stcore/health"
    try:
        with urllib.request.urlopen(health_url, timeout=2) as response:
            return response.status == 200
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


def wait_for_streamlit(port: int, timeout: float = 45.0) -> bool:
    health_url = f"http://localhost:{port}/_stcore/health"
    deadline = time.time() + timeout

    while time.time() < deadline:
        if _streamlit_process and _streamlit_process.poll() is not None:
            return False

        try:
            with urllib.request.urlopen(health_url, timeout=2) as response:
                if response.status == 200:
                    return True
        except (urllib.error.URLError, TimeoutError, OSError):
            time.sleep(1)

    return False


def _patch_frozen_package_metadata() -> None:
    """Allow Streamlit imports when PyInstaller omits dist-info metadata."""
    if not is_frozen():
        return

    import importlib.metadata

    if getattr(importlib.metadata, "_danalytica_patched", False):
        return

    original = importlib.metadata.version

    def version(name: str) -> str:
        try:
            return original(name)
        except importlib.metadata.PackageNotFoundError:
            return "0.0.0"

    importlib.metadata.version = version
    importlib.metadata._danalytica_patched = True


def run_streamlit_worker() -> int:
    """Run Streamlit when the standalone exe is spawned as a worker process."""
    _patch_frozen_package_metadata()

    script = os.environ.get("DANALYTICA_STREAMLIT_SCRIPT")
    port = os.environ.get("DANALYTICA_STREAMLIT_PORT", str(DEFAULT_PORT))

    if not script:
        print("[ERROR] DANALYTICA_STREAMLIT_SCRIPT is not set")
        return 1

    bundle = get_bundle_dir()
    os.chdir(bundle)
    os.environ.setdefault("STREAMLIT_GLOBAL_DEVELOPMENT_MODE", "false")
    sys.argv = build_streamlit_argv(Path(script), int(port))

    from streamlit.web.cli import main

    main()
    return 0


def stop_streamlit() -> None:
    global _streamlit_process

    if _streamlit_process and _streamlit_process.poll() is None:
        _streamlit_process.terminate()
        try:
            _streamlit_process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            _streamlit_process.kill()

    _streamlit_process = None

    if sys.platform == "win32":
        os.system("taskkill /f /im streamlit.exe 2>nul")
        os.system(
            f'for /f "tokens=5" %a in (\'netstat -ano ^| findstr :{DEFAULT_PORT}\') '
            f"do taskkill /F /PID %a >nul 2>&1"
        )
    else:
        os.system("pkill -9 -f 'streamlit run'")


def launch_streamlit(port: int = DEFAULT_PORT) -> tuple[bool, str]:
    """Start Streamlit and wait until the health check passes."""
    global _streamlit_process

    stop_streamlit()
    time.sleep(1)

    script = get_script_path()
    bundle = get_bundle_dir()
    tool_url = f"http://localhost:{port}"
    standalone = is_frozen() or os.environ.get("DANALYTICA_STANDALONE", "").lower() in (
        "1",
        "true",
        "yes",
    )

    print(f"[LAUNCH] Streamlit script: {script}")
    print(f"[LAUNCH] Bundle directory: {bundle}")

    if standalone:
        env = os.environ.copy()
        env["DANALYTICA_STREAMLIT_WORKER"] = "1"
        env["DANALYTICA_STREAMLIT_SCRIPT"] = str(script)
        env["DANALYTICA_STREAMLIT_PORT"] = str(port)
        env.setdefault("DANALYTICA_BUNDLE", str(bundle))
        env.setdefault("DANALYTICA_STANDALONE", "1")
        env["STREAMLIT_GLOBAL_DEVELOPMENT_MODE"] = "false"
        env["DANALYTICA_HOME"] = os.environ.get(
            "DANALYTICA_HOME", str(Path(sys.executable).parent if is_frozen() else bundle)
        )

        if is_frozen():
            log_dir = Path(os.environ.get("DANALYTICA_HOME", bundle)) / "logs"
            log_dir.mkdir(parents=True, exist_ok=True)
            log_handle = open(log_dir / "streamlit_worker.log", "a", encoding="utf-8")
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            command = [sys.executable]
        else:
            log_handle = subprocess.PIPE
            creationflags = 0
            launcher = bundle / "danalytica_launcher.py"
            command = [sys.executable, str(launcher)]

        _streamlit_process = subprocess.Popen(
            command,
            env=env,
            cwd=str(bundle),
            stdout=log_handle if is_frozen() else subprocess.PIPE,
            stderr=log_handle if is_frozen() else subprocess.PIPE,
            creationflags=creationflags,
        )
    else:
        command = [sys.executable, "-m"] + build_streamlit_argv(script, port)
        _streamlit_process = subprocess.Popen(
            command,
            cwd=str(bundle),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

    if wait_for_streamlit(port):
        print(f"[SUCCESS] Streamlit ready at {tool_url}")
        if _streamlit_process and _streamlit_process.pid:
            log_dir = Path(os.environ.get("DANALYTICA_HOME", bundle)) / "logs"
            log_dir.mkdir(parents=True, exist_ok=True)
            (log_dir / "streamlit.pid").write_text(str(_streamlit_process.pid), encoding="utf-8")
        return True, tool_url

    stderr = ""
    if _streamlit_process and _streamlit_process.stderr and not is_frozen():
        stderr = _streamlit_process.stderr.read().decode(errors="replace")[-2000:]
    elif is_frozen():
        stderr = "See logs/streamlit_worker.log in the DANALYTICA folder."

    print(f"[ERROR] Streamlit failed to start: {stderr or 'health check timed out'}")
    stop_streamlit()
    return False, stderr or "Streamlit failed to start"
