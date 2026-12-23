"""Database bootstrap and owner admin setup for DANALYTICA."""

from __future__ import annotations

import os
import traceback
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import func

OWNER_EMAIL = os.environ.get("ADMIN_EMAIL", "danfordkiliba@gmail.com").lower()
DEFAULT_OWNER_PASSWORD = os.environ.get("DANALYTICA_DEFAULT_PASSWORD", "DanalyticaAdmin2026")


def resolve_database_uri() -> str:
    """Resolve SQLite path for standalone/desktop installs."""
    uri = os.environ.get("DATABASE_URL", "").strip()
    if uri:
        return uri

    home = os.environ.get("DANALYTICA_HOME")
    if home:
        db_file = Path(home) / "instance" / "users.db"
        db_file.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{db_file.as_posix()}"

    return "sqlite:///users.db"


def configure_database(app, db, uri: str | None = None) -> str:
    """Apply database URI and rebind SQLAlchemy engine if needed."""
    uri = uri or resolve_database_uri()

    if uri.startswith("sqlite:///") and not uri.endswith(":memory:"):
        db_file = Path(uri.replace("sqlite:///", "", 1))
        db_file.parent.mkdir(parents=True, exist_ok=True)
        if db_file.exists() and db_file.stat().st_size == 0:
            db_file.unlink()

    if app.config.get("SQLALCHEMY_DATABASE_URI") == uri:
        return uri

    app.config["SQLALCHEMY_DATABASE_URI"] = uri

    with app.app_context():
        try:
            db.engine.dispose()
        except Exception:
            pass

        ext = app.extensions.get("sqlalchemy")
        if ext is not None and hasattr(ext, "engines"):
            ext.engines.clear()

    return uri


def log_standalone_error(message: str) -> None:
    """Write errors to logs/danalytica.log when running standalone."""
    if os.environ.get("DANALYTICA_STANDALONE", "").lower() not in ("1", "true", "yes"):
        return

    home = Path(os.environ.get("DANALYTICA_HOME", Path.cwd()))
    log_dir = home / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "danalytica.log"

    with log_file.open("a", encoding="utf-8") as handle:
        handle.write(f"\n[{datetime.utcnow().isoformat()}Z] {message}\n")


def is_owner_email(email: str) -> bool:
    return (email or "").strip().lower() == OWNER_EMAIL


def apply_owner_admin(user) -> bool:
    """Grant full admin access to the product owner."""
    if not is_owner_email(getattr(user, "email", "")):
        return False
    user.role = "admin"
    user.subscription_tier = "pro"
    user.payment_status = "active"
    user.is_verified = True
    if not user.trial_end or user.trial_end < datetime.utcnow() + timedelta(days=365):
        user.trial_end = datetime.utcnow() + timedelta(days=3650)
    return True


def bootstrap_database(app, db, user_model) -> None:
    """Create tables and ensure owner admin account exists."""
    configure_database(app, db)

    with app.app_context():
        db.create_all()

        owner = user_model.query.filter(
            func.lower(user_model.email) == OWNER_EMAIL
        ).first()

        if owner:
            if apply_owner_admin(owner):
                db.session.commit()
            return

        username = OWNER_EMAIL.split("@")[0] or "owner"
        base_username = username
        n = 1
        while user_model.query.filter_by(username=username).first():
            username = f"{base_username}{n}"
            n += 1

        owner = user_model(
            username=username,
            email=OWNER_EMAIL,
            first_name="Owner",
            last_name="Admin",
            subscription_tier="pro",
            payment_status="active",
            is_verified=True,
            trial_start=datetime.utcnow(),
            trial_end=datetime.utcnow() + timedelta(days=3650),
        )
        owner.set_password(DEFAULT_OWNER_PASSWORD)
        apply_owner_admin(owner)
        db.session.add(owner)
        db.session.flush()
        owner.generate_api_key()
        db.session.commit()

        print("[INFO] Owner admin account ready")
        print(f"       Email:    {OWNER_EMAIL}")
        print(f"       Username: {username}")
        print(f"       Password: {DEFAULT_OWNER_PASSWORD}")
        print("       Change your password after first login.")


def format_exception(exc: BaseException) -> str:
    return "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
