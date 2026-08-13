import subprocess
import sys
from pathlib import Path
from typing import Any, cast

import yaml


def test_quality_command_lists_every_repository_gate() -> None:
    result = subprocess.run(
        [sys.executable, "scripts/quality.py", "--list"],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    assert result.stdout.splitlines() == [
        "Python format",
        "Python lint",
        "Python typecheck",
        "Python tests",
        "Frontend typecheck, tests and build",
    ]


def test_ci_uses_the_same_public_quality_command() -> None:
    workflow = cast(
        dict[str, Any],
        yaml.safe_load(Path(".github/workflows/quality.yml").read_text("utf-8")),
    )
    steps = cast(list[dict[str, Any]], workflow["jobs"]["quality"]["steps"])

    assert any(step.get("run") == "python scripts/quality.py" for step in steps)
