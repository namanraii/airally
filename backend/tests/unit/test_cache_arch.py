"""Single-flight cache and the import layering test."""

import ast
import asyncio
from pathlib import Path

import pytest

from airally.core.cache import SingleFlightTTLCache, StaleBackup

_ROOT = Path(__file__).resolve().parents[2] / "src" / "airally"
_FORBIDDEN = {
    "domain": {"api", "services", "providers", "ai", "core"},
    "core": {"api", "services", "providers", "ai", "domain"},
    "providers": {"api", "services"},
    "ai": {"api", "services", "providers"},
    "services": {"api"},
    "knowledge": {"api", "services", "providers", "ai", "domain"},
}


@pytest.mark.asyncio
async def test_single_flight_one_upstream_call() -> None:
    """Why: fifty concurrent misses must still produce one load."""
    cache: SingleFlightTTLCache[str, int] = SingleFlightTTLCache(ttl_s=30)
    calls = {"n": 0}

    async def loader() -> int:
        calls["n"] += 1
        await asyncio.sleep(0.01)
        return 7

    results = await asyncio.gather(*(cache.get_or_load("delhi", loader) for _ in range(50)))
    assert calls["n"] == 1
    assert results == [7] * 50


def test_stale_backup_remembers() -> None:
    backup: StaleBackup[str, str] = StaleBackup(ttl_s=60)
    backup.remember("k", 10.0, "snap")
    assert backup.recall("k") == (10.0, "snap")


def test_architecture_layers() -> None:
    """Why: a lower layer importing a higher one means the layering is only a drawing."""
    violations: list[str] = []
    for path in _ROOT.rglob("*.py"):
        module = _module_name(path)
        layer = module.split(".")[1] if module.count(".") else ""
        for imported in _imports(path):
            if not imported.startswith("airally."):
                continue
            target = imported.split(".")[1]
            if layer == "providers" and path.name == "fakes.py" and target == "ai":
                continue
            if target in _FORBIDDEN.get(layer, set()):
                violations.append(f"{module} imports {imported}")
    assert violations == []


def _module_name(path: Path) -> str:
    relative = path.relative_to(_ROOT.parent).with_suffix("")
    return ".".join(relative.parts)


def _imports(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.append(node.module)
    return found
