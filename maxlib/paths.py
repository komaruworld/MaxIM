"""Path helpers for code that must work from any current directory."""

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def project_path(*parts: str) -> Path:
    """Returns an absolute path inside the repository root."""
    return PROJECT_ROOT.joinpath(*parts)
