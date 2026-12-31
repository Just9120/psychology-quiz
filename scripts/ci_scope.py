"""Keep required CI jobs active; skip runtime regressions only for pure documentation changes."""
from __future__ import annotations

import argparse
import os
from pathlib import Path, PurePosixPath
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
ROOT_DOCS = {"README.md", "AGENTS.md", "ci-cd-rules.md"}


# Inputs to the private search image, PostgreSQL transition and restore probe.
PGVECTOR_INPUTS = frozenset({
    ".dockerignore", "Dockerfile.search", "Dockerfile.search.dockerignore",
    ".github/workflows/ci.yml", "scripts/ci_scope.py", "docker-compose.yml",
    "app/private_search.py", "app/private_rag.py", "app/postgres_config.py",
    "app/database.py", "app/postgres_schema.py", "app/source_inventory.py",
    "app/source_aliases.py", "app/source_evidence.py", "content/source-corpus.json",
    "deploy/search-debian.sources", "sql/private-search-bootstrap.sql",
    "scripts/ci_pgvector_transition.sh", "scripts/postgres_vps.py",
    "tests/integration_private_search_postgres.py", "tests/conftest.py",
    "pyproject.toml", "pytest.ini",
})


def pgvector_required(paths: list[str] | None) -> bool:
    return not paths or any(
        path in PGVECTOR_INPUTS or re.fullmatch(r"requirements(?:-search|-bootstrap|-dev)?[.](txt|lock)", path)
        for path in paths
    )


def documentation_only(paths):
    def allowed(name):
        path = PurePosixPath(name)
        return (not path.is_absolute() and ".." not in path.parts and "\\" not in name
                and (name in ROOT_DOCS or (path.parts[0] == "docs" and path.suffix == ".md")))
    return bool(paths) and all(name and allowed(name) for name in paths)


def changed_paths(base, *, root=ROOT):
    if not re.fullmatch(r"[0-9a-f]{40}", base):
        raise ValueError("exact_ci_base_required")
    # Treat a rename as deletion plus addition: moving code into docs is a runtime change.
    return subprocess.check_output(["git", "-C", str(root), "diff", "--no-renames", "--name-only",
                                    "-z", base, "HEAD"]).decode().strip("\0").split("\0")


def dependency_lock(runtime_checks):
    """Only an explicit docs decision can omit the unused pytest toolchain.

    Validators/DB smoke and exact artifact builds still run. Unknown selection
    retains full development dependencies; it cannot silently skip a test.
    """
    return 'requirements.lock' if runtime_checks is False else 'requirements-dev.lock'


def comparison(base: str | None, *, root: Path = ROOT) -> tuple[str, list[str] | None]:
    """Give selection a verified diff, otherwise use the fallback only for hygiene."""
    git = ["git", "-C", str(root)]
    if base and re.fullmatch(r"[0-9a-f]{40}", base) and base != "0" * 40:
        ancestor = subprocess.run(
            [*git, "merge-base", "--is-ancestor", base, "HEAD"], capture_output=True,
        )
        if ancestor.returncode == 0:
            paths = changed_paths(base, root=root)
            if any(paths):
                return base, paths
    parent = subprocess.run([*git, "rev-parse", "--verify", "HEAD^"], capture_output=True)
    if parent.returncode == 0:
        return parent.stdout.decode().strip(), None
    empty_tree = subprocess.check_output([*git, "mktree"], input=b"").decode().strip()
    return empty_tree, None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--github-output", type=Path, required=True)
    args = parser.parse_args()
    manual = os.environ.get("CI_EVENT") == "workflow_dispatch"
    event_base = os.environ.get("PR_BASE") or os.environ.get("PUSH_BASE")
    base, paths = comparison(None if manual else event_base)
    vector = pgvector_required(paths)
    required = not documentation_only(paths or [])
    if paths is None:
        print("CI_SCOPE_FULL_REGRESSION" if manual else "CI_SCOPE_INCOMPLETE_DIFF")
    with args.github_output.open("a", encoding="utf-8") as output:
        output.write(f"runtime_checks={'true' if required else 'false'}\n")
        output.write(f"dependency_lock={dependency_lock(required)}\n")
        output.write(f"pgvector_checks={str(vector).lower()}\n")
        output.write(f"hygiene_base={base}\n")
    print(f"CI_SCOPE_PGVECTOR_REQUIRED={vector}")
    print("CI_SCOPE_RUNTIME_REQUIRED" if required else "CI_SCOPE_DOCUMENTATION_ONLY")


if __name__ == "__main__":
    main()
