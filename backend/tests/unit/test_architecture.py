"""Architectural fitness tests enforcing ADR-002 and RNF04."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

DOMAIN_DIR = Path(__file__).resolve().parents[2] / "src" / "language_learning" / "domain"

FORBIDDEN_DOMAIN_ROOT_MODULES: frozenset[str] = frozenset(
    {
        "arq",
        "asyncpg",
        "fastapi",
        "faster_whisper",
        "httpx",
        "langchain",
        "langchain_core",
        "langgraph",
        "livekit",
        "parselmouth",
        "pydantic",
        "redis",
        "sqlalchemy",
        "starlette",
    }
)

FORBIDDEN_INTERNAL_PREFIXES: tuple[str, ...] = (
    "language_learning.adapters",
    "language_learning.application",
)


def _extract_imported_modules(file_path: Path) -> list[tuple[int, str, int]]:
    """Return (lineno, module_name, relative_level) for every import in a Python file."""
    tree = ast.parse(file_path.read_text(encoding="utf-8"), filename=str(file_path))
    imports: list[tuple[int, str, int]] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append((node.lineno, alias.name, 0))
        elif isinstance(node, ast.ImportFrom):
            imports.append((node.lineno, node.module or "", node.level))

    return imports


@pytest.mark.unit
def test_domain_layer_has_no_framework_or_outer_layer_imports() -> None:
    """RNF04 / ADR-002: domain/ must remain 100% pure Python without framework imports."""
    assert DOMAIN_DIR.is_dir(), f"Expected domain directory at {DOMAIN_DIR}"

    violations: list[str] = []
    for py_file in sorted(DOMAIN_DIR.rglob("*.py")):
        rel_path = py_file.relative_to(DOMAIN_DIR.parent)
        depth_inside_domain = len(py_file.relative_to(DOMAIN_DIR).parent.parts)
        for lineno, module_name, level in _extract_imported_modules(py_file):
            if level > depth_inside_domain + 1:
                dots = "." * level
                msg = f"{rel_path}:{lineno} escapes domain/ via '{dots}{module_name}'"
                violations.append(msg)
                continue
            if not module_name:
                continue
            root_module = module_name.split(".", maxsplit=1)[0]
            is_forbidden_external = root_module in FORBIDDEN_DOMAIN_ROOT_MODULES
            is_forbidden_internal = module_name.startswith(FORBIDDEN_INTERNAL_PREFIXES)
            if is_forbidden_external or is_forbidden_internal:
                violations.append(f"{rel_path}:{lineno} imports forbidden module '{module_name}'")

    assert not violations, "Domain purity violations (ADR-002 / RNF04):\n" + "\n".join(violations)
