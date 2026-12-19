"""One-time setup for login and encrypted storage (D034).

Writes a git-ignored `.env` with fresh random keys and creates one account per role. The generated passwords are
printed once and stored nowhere else (only their bcrypt hashes go in the database).

    python scripts/init_security.py

If `.env` already exists it is never overwritten: the data key in it encrypts the database, so replacing it would make
stored data unreadable. To start over, delete both `.env` and `data/lab/` yourself."""
from __future__ import annotations

import argparse
import base64
import os
import secrets
import string
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

ROLES = ("technician", "reviewer", "admin")
ALPHABET = string.ascii_letters + string.digits


def new_password(length: int = 16) -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(length))


def write_env(env_file: Path) -> None:
    secret = secrets.token_urlsafe(48)
    data_key = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode("ascii")
    env_file.write_text(f"DISCERN_SECRET_KEY={secret}\nDISCERN_DATA_KEY={data_key}\n", encoding="utf-8", newline="\n")
    try:
        env_file.chmod(0o600)          # owner only (no effect on Windows, which uses folder permissions)
    except OSError:
        pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--root", type=Path, default=ROOT, help="project folder (default: this repository)")
    parser.add_argument("--env-file", type=Path, help="where to keep the keys (default: <root>/.env). Use a folder that "
                        "is not synced to the cloud, then set DISCERN_ENV_FILE to that path when starting the app")
    parser.add_argument("--no-users", action="store_true", help="write the keys only; do not create accounts")
    args = parser.parse_args(argv)

    root = args.root.resolve()
    env_file = (args.env_file or root / ".env").resolve()
    if env_file.exists():
        print(f"Keeping the existing {env_file.name} (its data key protects the database).")
    else:
        write_env(env_file)
        print(f"Wrote {env_file} with new random keys. Keep a private backup of it.")
        if args.env_file:
            print(f"When you start the app, set DISCERN_ENV_FILE={env_file}")

    from discern.lab.context import build_context
    from discern.lab.passwords import hash_password

    os.environ.setdefault("DISCERN_REQUIRE_LOGIN", "1")
    os.environ["DISCERN_ENV_FILE"] = str(env_file)
    ctx = build_context(root)
    if ctx.store is None:
        print("Login is switched off in this environment; nothing more to do.")
        return 0
    if args.no_users:
        return 0
    if ctx.store.count_users() > 0:
        print("Accounts already exist; none were created. Use the admin page to add or change users.")
        return 0

    print("\nAccounts created. These passwords are shown ONCE; write them down now.\n")
    for role in ROLES:
        password = new_password()
        ctx.store.create_user(role, role, hash_password(password, ctx.config.bcrypt_rounds))
        ctx.store.add_audit("setup", "-", "user_create", "ok", {"target": role, "role": role, "via": "init_security"})
        print(f"  user: {role:<11} password: {password}")
    print("\nStart the app with:  python -m uvicorn discern.api.app:app --app-dir src --host 127.0.0.1 --port 8000")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
