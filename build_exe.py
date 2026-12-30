"""Build the standalone Windows executable on your machine.

Run on Windows after `uv sync --extra exe`:

    uv run python build_exe.py

Output: dist/rubika-relay.exe. Put a `.env` next to the exe with
MISTRAL_API_KEY and RUBIKA_BOT_TOKEN, then run it. The exe runs the agent
in-process, so `mistral agents serve` is not needed.
"""

import os

from PyInstaller.__main__ import run
from PyInstaller.utils.hooks import collect_all

PACKAGES = ("mistralai", "temporalio", "pydantic", "httpx", "httpcore", "anyio", "dotenv")


def collect(package: str) -> list[str]:
    datas, binaries, hiddenimports = collect_all(package)
    args: list[str] = []
    for source, target in datas:
        args += ["--add-data", f"{source}{os.pathsep}{target}"]
    for source, target in binaries:
        args += ["--add-binary", f"{source}{os.pathsep}{target}"]
    for name in hiddenimports:
        args += ["--hidden-import", name]
    return args


def main() -> None:
    args = [
        "relay.py",
        "--name=rubika-relay",
        "--onefile",
        "--console",
        "--noconfirm",
        "--distpath=dist",
    ]
    for package in PACKAGES:
        args += collect(package)
    run(args)


if __name__ == "__main__":
    main()
