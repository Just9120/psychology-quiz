from pathlib import Path
import runpy
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
scope = runpy.run_path(str(ROOT / ".github/scripts/deployment_scope.py"))
classify = scope["classify"]
production_baseline = scope["production_baseline"]
requires_delivery = scope["requires_delivery"]
REPO = "Just9120/psychology-quiz"
SHA = "a" * 40


@pytest.mark.parametrize(("paths", "expected"), [
    ([""], False),
    (["README.md", "docs/delivery-plan.md", "docs/delivery-plan-archive.md"], False),
    (["AGENTS.md", "ci-cd-rules.md", ".github/workflows/deploy-production.yml",
      ".github/scripts/deployment_scope.py", "tests/test_ci_scope.py", "tests/test_deployment_scope.py"], False),
    (["README.md", "app/main.py"], True),
    (["content/questions/example.json"], True),
    (["pwa/src/App.tsx"], True),
    (["deploy.sh"], True),
    ([".github/workflows/ci.yml"], True),
    (["requirements.lock"], True),
])
def test_requires_delivery(paths, expected):
    assert requires_delivery(paths) is expected


def test_docs_after_an_undeployed_runtime_commit_still_require_delivery(tmp_path):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(tmp_path), *args], text=True).strip()

    git("init", "-q")
    git("config", "user.name", "Workflow test")
    git("config", "user.email", "workflow@example.test")
    (tmp_path / "README.md").write_text("base\n")
    git("add", ".")
    git("commit", "-qm", "deployed")
    deployed = git("rev-parse", "HEAD")
    (tmp_path / "README.md").write_text("docs change\n")
    git("commit", "-qam", "documentation")
    assert not classify(git("rev-parse", "HEAD"), deployed, root=tmp_path)

    (tmp_path / "app").mkdir()
    (tmp_path / "app/worker.py").write_text("runtime change\n")
    git("add", ".")
    git("commit", "-qm", "runtime")
    runtime = git("rev-parse", "HEAD")
    (tmp_path / "README.md").write_text("second docs change\n")
    git("commit", "-qam", "more documentation")
    candidate = git("rev-parse", "HEAD")
    assert classify(candidate, deployed, root=tmp_path)
    assert not classify(candidate, runtime, root=tmp_path)
    with pytest.raises(ValueError, match="Exact production base"):
        classify(runtime, deployed, root=tmp_path)


def test_only_reviewed_ci_transition_is_excluded_from_delivery(tmp_path, monkeypatch):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(tmp_path), *args], text=True).strip()

    git("init", "-q")
    git("config", "user.name", "Workflow test")
    git("config", "user.email", "workflow@example.test")
    path = ".github/workflows/ci.yml"
    workflow = tmp_path / path
    workflow.parent.mkdir(parents=True)
    workflow.write_text("name: original CI\n", encoding="utf-8")
    git("add", path)
    git("commit", "-qm", "deployed")
    older_deployment = git("rev-parse", "HEAD")
    (tmp_path / "app").mkdir()
    (tmp_path / "app/worker.py").write_text("initial runtime change\n", encoding="utf-8")
    git("add", "app/worker.py")
    git("commit", "-qm", "latest deployed runtime")
    deployed = git("rev-parse", "HEAD")

    def entry(revision):
        return git("ls-tree", revision, "--", path).partition("\t")[0]

    workflow.write_text("name: CI with manual validation\n", encoding="utf-8")
    git("commit", "-qam", "reviewed CI change")
    reviewed = git("rev-parse", "HEAD")
    monkeypatch.setitem(classify.__globals__, "MANUAL_REGRESSION_CI_TRANSITION",
                        (entry(deployed), entry(reviewed)))
    monkeypatch.setitem(classify.__globals__, "MANUAL_REGRESSION_ROLLOUT_PARENT", deployed)
    assert not classify(reviewed, deployed, root=tmp_path)
    with pytest.raises(ValueError, match="outside the manual regression rollout scope"):
        classify(reviewed, older_deployment, root=tmp_path)

    (tmp_path / "app/worker.py").write_text("runtime change\n", encoding="utf-8")
    git("commit", "-qam", "undeployed runtime change")
    assert classify(git("rev-parse", "HEAD"), deployed, root=tmp_path)

    git("checkout", "-qb", "unreviewed", reviewed)
    workflow.write_text("name: unreviewed CI\n", encoding="utf-8")
    git("commit", "-qam", "unreviewed CI change")
    assert classify(git("rev-parse", "HEAD"), deployed, root=tmp_path)

    git("rm", path)
    git("commit", "-qm", "remove CI workflow")
    assert classify(git("rev-parse", "HEAD"), deployed, root=tmp_path)


@pytest.mark.parametrize("workflow_path", ["cd.yml", "deploy.yml", "deploy-production.yml"])
@pytest.mark.parametrize(("job_status", "status", "run_sha"), [
    ("success", "success", SHA),
    ("failure", "success", SHA),
    ("success", "in_progress", SHA),
    ("success", "success", "b" * 40),
])
def test_baseline_requires_successful_exact_production_job(job_status, status, run_sha, workflow_path):
    responses = {
        "deployments?environment=production&per_page=20": [
            {"id": 1, "environment": "production", "ref": "main", "sha": SHA,
             "performed_via_github_app": {"slug": "github-actions"}},
        ],
        "deployments/1/statuses?per_page=1": [
            {"state": status, "log_url": f"https://github.com/{REPO}/actions/runs/2/job/3"},
        ],
        "actions/runs/2": {
            "path": f".github/workflows/{workflow_path}", "event": "workflow_run",
            "head_sha": run_sha, "head_branch": "main", "repository": {"full_name": REPO},
        },
        "actions/jobs/3": {
            "run_id": 2, "head_sha": SHA, "name": "Deploy production", "conclusion": job_status,
        },
    }

    def lookup(path):
        return responses[path.removeprefix(f"repos/{REPO}/")]

    if (job_status, status, run_sha) == ("success", "success", SHA):
        assert production_baseline(REPO, lookup) == SHA
    else:
        with pytest.raises(ValueError, match="No confirmed production deployment"):
            production_baseline(REPO, lookup)


def test_validation_split_ignores_only_reviewed_files_and_blocks_runtime_during_rollout(tmp_path, monkeypatch):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(tmp_path), *args], text=True).strip()

    def write(path, body):
        file = tmp_path / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(body, encoding="utf-8")

    ci = ".github/workflows/ci.yml"
    regression = ".github/workflows/full-regression.yml"
    selector = "scripts/ci_scope.py"
    git("init", "-q")
    git("config", "user.name", "Workflow test")
    git("config", "user.email", "workflow@example.test")
    write(ci, "old CI")
    write(selector, "old selector")
    git("add", ".")
    git("commit", "-qm", "deployed")
    deployed = git("rev-parse", "HEAD")
    write("app/example.py", "runtime change")
    git("add", ".")
    git("commit", "-qm", "undeployed runtime")
    runtime = git("rev-parse", "HEAD")
    write(ci, "new CI")
    write(regression, "new regression")
    write(selector, "new selector")
    git("add", ".")
    git("commit", "-qm", "validation rollout")
    rollout = git("rev-parse", "HEAD")
    transitions = {
        path: tuple(git("ls-tree", revision, "--", path).partition("\t")[0]
                    for revision in (deployed, rollout))
        for path in (ci, regression, selector)
    }
    monkeypatch.setitem(classify.__globals__, "VALIDATION_TRANSITIONS", transitions)
    assert not classify(rollout, runtime, root=tmp_path)
    with pytest.raises(ValueError, match="outside the validation workflow rollout scope"):
        classify(rollout, deployed, root=tmp_path)
    write(selector, "unreviewed selector change")
    git("commit", "-qam", "follow-up selector change")
    assert classify(git("rev-parse", "HEAD"), runtime, root=tmp_path)
