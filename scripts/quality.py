"""Run every repository quality gate through one cross-platform command."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
WEB_ROOT = REPOSITORY_ROOT / "apps" / "web"


@dataclass(frozen=True)
class QualityStep:
    label: str
    command: tuple[str, ...]
    working_directory: Path = REPOSITORY_ROOT


def quality_steps() -> tuple[QualityStep, ...]:
    python = sys.executable
    npm = "npm.cmd" if os.name == "nt" else "npm"
    return (
        QualityStep("Python format", (python, "-m", "ruff", "format", "--check", ".")),
        QualityStep("Python lint", (python, "-m", "ruff", "check", ".")),
        QualityStep(
            "Python typecheck",
            (
                python,
                "-m",
                "mypy",
                "--strict",
                "apps/api",
                "src/gamedev_agent",
                "tests",
                "scripts",
            ),
        ),
        QualityStep("Python tests", (python, "-m", "pytest")),
        QualityStep(
            "Frontend typecheck, tests and build",
            (npm, "run", "check"),
            working_directory=WEB_ROOT,
        ),
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--list",
        action="store_true",
        help="List quality gates without running them.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    steps = quality_steps()
    if args.list:
        for step in steps:
            print(step.label)
        return 0

    for index, step in enumerate(steps, start=1):
        print(f"\n[{index}/{len(steps)}] {step.label}", flush=True)
        try:
            subprocess.run(
                step.command,
                cwd=step.working_directory,
                check=True,
            )
        except FileNotFoundError:
            print(f"Unable to execute command: {step.command[0]}", file=sys.stderr)
            return 127
        except subprocess.CalledProcessError as error:
            return error.returncode

    print("\nAll quality checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
