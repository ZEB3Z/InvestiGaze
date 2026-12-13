from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FRONTEND = ROOT / "frontend"


def run(command: list[str], *, cwd: Path = ROOT) -> None:
    print("+", " ".join(command), flush=True)
    subprocess.run(command, cwd=cwd, check=True)


def npm(args: list[str]) -> None:
    command = (["cmd", "/c", "npm"] if os.name == "nt" else ["npm"]) + args
    run(command, cwd=FRONTEND)


def setup() -> None:
    run([sys.executable, "-m", "pip", "install", "-e", ".[ml,dev]"])
    npm(["install"])
    types()


def migrate() -> None:
    run([sys.executable, "-m", "alembic", "upgrade", "head"])


def dev() -> None:
    run([sys.executable, "-m", "uvicorn", "backend.app.main:app", "--host", "127.0.0.1", "--port", "8000", "--reload"])


def test() -> None:
    run([sys.executable, "-m", "pytest"])
    npm(["run", "typecheck"])
    npm(["test"])


def lint() -> None:
    run([sys.executable, "-m", "ruff", "check", "."])
    npm(["run", "typecheck"])


def types() -> None:
    run([sys.executable, "backend/scripts/export_openapi.py"])
    npm(["run", "types"])


COMMANDS = {
    "setup": setup,
    "migrate": migrate,
    "dev": dev,
    "test": test,
    "lint": lint,
    "types": types,
}


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        print(f"Usage: python tasks.py <{'|'.join(COMMANDS)}>", file=sys.stderr)
        raise SystemExit(2)
    COMMANDS[sys.argv[1]]()
