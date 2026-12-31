import os
from pathlib import Path
import subprocess
import sys
import textwrap

import pytest

from scripts.ci_scope import changed_paths, comparison, documentation_only, dependency_lock, pgvector_required


@pytest.mark.parametrize(("ref", "expected_sha", "error"), [
    ("refs/heads/main", "a" * 40, None),
    ("refs/heads/main", "b" * 40, "does not match expected_sha"),
    ("refs/heads/main", "", "full 40-character Git SHA"),
    ("refs/heads/main", "a" * 39, "full 40-character Git SHA"),
    ("refs/heads/topic", "a" * 40, "on main"),
    ("refs/tags/main", "a" * 40, "on main"),
])
def test_manual_regression_sha_step(ref, expected_sha, error):
    workflow = Path(".github/workflows/full-regression.yml").read_text(encoding="utf-8")
    guard = workflow.split("- name: Verify requested regression SHA", 1)[1]
    assert "REGRESSION_EXPECTED_SHA: ${{ inputs.expected_sha }}" in guard
    assert "actions/checkout" not in workflow
    program = guard.split("python3 - <<'PY'\n", 1)[1].split("\n          PY", 1)[0]
    result = subprocess.run(
        [sys.executable, "-c", textwrap.dedent(program)],
        env={**os.environ, "GITHUB_REF": ref, "GITHUB_SHA": "a" * 40,
             "REGRESSION_EXPECTED_SHA": expected_sha},
        text=True, capture_output=True, check=False,
    )
    if error is None:
        assert result.returncode == 0, result.stderr
        assert f"REGRESSION_SHA_VALIDATED revision={expected_sha}" in result.stdout
    else:
        assert result.returncode != 0
        assert error in result.stderr


def test_regression_guard_preserves_automatic_ci_and_blocks_rejected_manual_jobs():
    workflow = Path(".github/workflows/ci.yml").read_text(encoding="utf-8")
    regression = Path(".github/workflows/full-regression.yml").read_text(encoding="utf-8")
    assert "on:\n  workflow_dispatch:\n    inputs:\n      expected_sha:" in regression
    assert "required: true" in regression.split("expected_sha:", 1)[1].split("permissions:", 1)[0]
    assert "regression:\n    needs: verify-revision\n    uses: ./.github/workflows/ci.yml" in regression
    assert "workflow_call:" in workflow
    assert "\n  workflow_dispatch:" not in workflow
    deploy = Path(".github/workflows/cd.yml").read_text(encoding="utf-8")
    assert "workflows: [CI]" in deploy
    assert "github.event.workflow_run.event == 'push'" in deploy
    condition = "if: always() && (github.event_name != 'workflow_dispatch' || needs.scope.result == 'success')"
    for name in ("pwa-client", "validate-and-smoke-test"):
        assert f"  {name}:\n    needs: scope\n    {condition}" in workflow
    assert "github.event_name == 'workflow_dispatch' && github.run_id || github.ref" in workflow
    assert "cancel-in-progress: ${{ github.event_name != 'workflow_dispatch' }}" in workflow


@pytest.mark.parametrize("paths,expected", [
    (["README.md", "AGENTS.md", "ci-cd-rules.md", "docs/project-spec.md"], True),
    (["docs/new-supporting-procedure.md"], True), ([], False),
    (["docs/project-spec.md", "app/main.py"], False),
    (["content/vault-notes.json"], False), (["vault/generated/Note.md"], False),
    (["requirements-bootstrap.lock"], False), ([".github/workflows/ci.yml"], False),
    (["docs/../app/main.md"], False), (["unknown.md"], False), (["docs/config.json"], False),
])
def test_only_explicit_non_runtime_documentation_can_skip_regressions(paths, expected):
    assert documentation_only(paths) is expected


def test_code_renamed_into_documentation_still_requires_runtime_checks(tmp_path):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(tmp_path), *args]).decode().strip()
    git("init", "-q")
    git("config", "user.name", "Synthetic CI test")
    git("config", "user.email", "ci@example.test")
    (tmp_path / "app").mkdir()
    (tmp_path / "app/main.py").write_text("synthetic code\n")
    git("add", ".")
    git("commit", "-qm", "base")
    base = git("rev-parse", "HEAD")
    (tmp_path / "docs").mkdir()
    git("mv", "app/main.py", "docs/example.md")
    git("commit", "-qm", "rename")
    head = git("rev-parse", "HEAD")
    assert comparison(base, root=tmp_path)[0] == base
    assert set(comparison(base, root=tmp_path)[1]) == {"app/main.py", "docs/example.md"}
    for invalid in (None, "bad", "0" * 40, "f" * 40, head):
        assert comparison(invalid, root=tmp_path) == (base, None)
    script = tmp_path / "scripts/ci_scope.py"
    script.parent.mkdir()
    script.write_bytes(Path("scripts/ci_scope.py").read_bytes())
    out = tmp_path / "selection.out"
    run = subprocess.run(
        [sys.executable, str(script), "--github-output", str(out)],
        env={**os.environ, "PR_BASE": "f" * 40, "PUSH_BASE": "", "CI_EVENT": "pull_request"},
        capture_output=True, text=True, check=True,
    )
    assert "CI_SCOPE_INCOMPLETE_DIFF" in run.stdout
    assert dict(line.split("=", 1) for line in out.read_text().splitlines()) == {
        "runtime_checks": "true", "dependency_lock": "requirements-dev.lock",
        "pgvector_checks": "true", "hygiene_base": base,
    }
    paths = changed_paths(base, root=tmp_path)
    assert set(paths) == {"app/main.py", "docs/example.md"}
    assert not documentation_only(paths)
    with pytest.raises(ValueError, match="exact_ci_base_required"):
        changed_paths("HEAD~1", root=tmp_path)


@pytest.mark.parametrize('decision,expected', [(False, 'requirements.lock'),
    (True, 'requirements-dev.lock'), (None, 'requirements-dev.lock'),
    ('false', 'requirements-dev.lock')])
def test_only_explicit_docs_selection_omits_unused_development_toolchain(decision, expected):
    assert dependency_lock(decision) == expected


def test_selected_lock_retains_every_runtime_pin_and_hash():
    from pathlib import Path
    import re
    def entries(path):
        text = Path(path).read_text(encoding='utf-8')
        return {match[1]: (match[2], set(re.findall(r'sha256:([a-f0-9]{64})', match[3])))
                for match in re.finditer(r'(?ms)^([a-z0-9_.-]+)==([^\s]+)(.*?)(?=^[a-z0-9_.-]+==|\Z)', text)}
    runtime, dev = entries('requirements.lock'), entries('requirements-dev.lock')
    assert runtime and all(dev.get(name) == value and value[1] for name, value in runtime.items())
    assert set(dev) - set(runtime) == {'pytest', 'iniconfig', 'packaging', 'pluggy', 'pygments'}


@pytest.mark.parametrize('lock,expected', [('', 'requirements-dev.lock'),
    ('requirements-dev.lock', 'requirements-dev.lock'), ('requirements.lock', 'requirements.lock'),
    ('untrusted.lock', None)])
def test_real_workflow_install_step_preserves_hashes_and_fails_closed(lock, expected):
    import os
    from pathlib import Path
    import shutil
    import textwrap
    workflow = Path('.github/workflows/ci.yml').read_text(encoding='utf-8')
    step = workflow.split('- name: Install dependencies', 1)[1]
    step = step.split('- name: Behavioral regression suite', 1)[0].split('run: |', 1)[1]
    bash = os.environ.get("GIT_BASH", "C:/Program Files/Git/bin/bash.exe") if os.name == 'nt' else shutil.which('bash')
    assert bash, 'Bash is required on the Linux CI runner'
    if os.name == 'nt':
        probe = subprocess.run([bash, '-c', ':'], capture_output=True, text=True, timeout=15)
        if probe.returncode and 'not found' in probe.stderr:
            pytest.skip('Local Windows Git Bash runtime missing; real shell test remains required in Linux CI')
    # The actual shell executes; its package boundary records commands instead
    # of downloading or installing anything in the test environment.
    script = 'python() { printf "PACKAGE_COMMAND %s\\n" "$*"; }\n' + textwrap.dedent(step)
    result = subprocess.run([bash, '-c', script], capture_output=True, text=True, timeout=15,
                            env={**os.environ, 'DEPENDENCY_LOCK': lock})
    if expected is None:
        assert result.returncode != 0 and 'PACKAGE_COMMAND' not in result.stdout
        assert 'Unknown dependency selection' in result.stderr
    else:
        assert result.returncode == 0, result.stderr
        assert result.stdout.splitlines() == [
            'PACKAGE_COMMAND -m pip install --require-hashes -r requirements-bootstrap.lock',
            'PACKAGE_COMMAND -m pip install --require-hashes -r ' + expected]


@pytest.mark.parametrize("paths,expected", [
    (None, True), ([], True), (["docs/runbook.md"], False),
    (["app/database.py"], True), (["app/postgres_schema.py"], True),
    (["README.md", "requirements.lock"], True), ([".dockerignore"], True),
    (["app/source_aliases.py"], True), (["requirements-search.lock"], True),
    (["scripts/ci_scope.py"], True), (["pwa/package-lock.json"], False),
])
def test_pgvector_includes_shared_inputs_and_unknown_diff(paths, expected):
    assert pgvector_required(paths) is expected


def test_docs_and_artifact_gates():
    workflow = Path(".github/workflows/ci.yml").read_text(encoding="utf-8")
    for step in ("Behavioral regression suite", "Browser regression with temporary SQLite",
                 "Browser regression after reconciled PostgreSQL"):
        assert workflow.split("- name: " + step)[1].splitlines()[1].strip() == (
            "if: needs.scope.outputs.runtime_checks != 'false'"
        )
    assert workflow.count("needs.scope.result == 'success' && needs.scope.outputs.runtime_checks != 'false' && 'postgres:") == 2
    assert "if: needs.scope.outputs.pgvector_checks != 'false'" in workflow
    for step in workflow.split("uses: actions/upload-artifact@")[:-1]:
        assert step.strip().endswith("if: github.event_name == 'push' && github.ref == 'refs/heads/main'")
    assert workflow.count("uses: actions/upload-artifact@") == 2
