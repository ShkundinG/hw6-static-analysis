import argparse
import os
import shlex
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "build" / "static-analysis.md"
CHECKS = {
    "black": ("Black", ("black", "--check", "--diff", "src", "tests")),
    "flake8": ("Flake8", ("flake8", "src", "--extend-ignore=CCR001")),
    "complexity": (
        "Когнитивная сложность",
        ("flake8", "src", "--select=CCR001", "--max-cognitive-complexity=7"),
    ),
    "pyrefly": (
        "Pyrefly",
        ("pyrefly", "check", "--config", "pyrefly.toml", "--python-interpreter-path"),
    ),
    "vulture": ("Vulture", ("vulture", "src", "vulture_whitelist.py")),
    "bandit": ("Bandit", ("bandit", "-r", "src")),
    "pytest": ("Pytest", ("pytest", "-q")),
}


def run_check(name: str) -> int:
    title, arguments = CHECKS[name]
    if name == "pyrefly":
        arguments = (*arguments, sys.executable)
    command = shlex.join(("python", "-m", *arguments))
    print(f"$ {command}", flush=True)

    completed = subprocess.run(
        [sys.executable, "-m", *arguments],
        cwd=ROOT,
        env=dict(os.environ, NO_COLOR="1", PYTHONUTF8="1"),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    output = completed.stdout
    print(output, end="")
    print(f"Код завершения: {completed.returncode}", flush=True)
    with REPORT.open("a", encoding="utf-8", newline="\n") as report:
        report.write(
            f"\n## {title}\n\n"
            f"````text\n$ {command}\n"
            f"{output.rstrip() or '(нет вывода)'}\n````\n\n"
            f"Код завершения **{completed.returncode}**.\n"
        )
    return completed.returncode


def main() -> int:
    parser = argparse.ArgumentParser(description="Запуск проверок домашнего задания")
    parser.add_argument("check", choices=tuple(CHECKS), nargs="?")
    selected = parser.parse_args().check
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    if selected in (None, "black") or not REPORT.exists():
        REPORT.write_text("# Фактический отчёт\n", encoding="utf-8", newline="\n")

    for name in (selected,) if selected else CHECKS:
        status = run_check(name)
        if status:
            return status
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
