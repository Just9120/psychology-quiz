"""Classify the candidate against the last confirmed production source revision."""
from __future__ import annotations

import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.check_deploy_candidate import api
from scripts.ci_scope import changed_paths, documentation_only


DELIVERY_CONTROL_FILES = frozenset({
    ".github/scripts/deployment_scope.py",
    ".github/workflows/deploy-production.yml",
    ".github/workflows/deploy.yml",
    ".github/workflows/cd.yml",
    "tests/test_deploy_production_contract.py",
    "tests/test_ci_scope.py",
    "tests/test_deployment_scope.py",
})
# This exact CI change adds the manual regression SHA guard and isolates manual runs.
# Any other CI workflow change remains delivery-sensitive.
CI_WORKFLOW = ".github/workflows/ci.yml"
MANUAL_REGRESSION_CI_TRANSITION = (
    "100644 blob ade085f89abf2fce5c36435f71d98006e6c9d214",
    "100644 blob 7cca8fd806a84b7075956d11c431055661a60e90",
)
MANUAL_REGRESSION_ROLLOUT_PARENT = "3d1d7dcf52e0895ae13a31c65f97c322b4e311d1"
# The CI-only profile migration is exempt only for these reviewed Git objects.
# In particular, later edits to the CI selector cannot silently skip delivery.
VALIDATION_TRANSITIONS = {
    CI_WORKFLOW: (
        "100644 blob ade085f89abf2fce5c36435f71d98006e6c9d214",
        "100644 blob 4589b6f8bf6867735810f61a2042fe1c79528c3c",
    ),
    ".github/workflows/full-regression.yml": (
        "",
        "100644 blob 2303ae438fc7077c53ed65dae79720ba288f051e",
    ),
    "scripts/ci_scope.py": (
        "100644 blob efc63d71e28d6d5924baa00fa6fa5584f08c9974",
        "100644 blob c948a6ffd2941a6c77f25f934434fc0caaf74e66",
    ),
}
DEPLOY_WORKFLOW_PATHS = {
    ".github/workflows/cd.yml", ".github/workflows/deploy.yml", ".github/workflows/deploy-production.yml",
}


def requires_delivery(paths: list[str]) -> bool:
    runtime_paths = [path for path in paths if path and path not in DELIVERY_CONTROL_FILES]
    return bool(runtime_paths) and not documentation_only(runtime_paths)


def production_baseline(repository: str, lookup=api) -> str:
    """Only accept successful Deploy production jobs from the canonical workflow."""
    deployments = lookup(f"repos/{repository}/deployments?environment=production&per_page=20")
    for deployment in deployments:
        app = deployment.get("performed_via_github_app") or {}
        sha = deployment.get("sha", "")
        if (deployment.get("environment") != "production" or deployment.get("ref") != "main"
                or app.get("slug") != "github-actions" or not re.fullmatch(r"[0-9a-f]{40}", sha)):
            continue
        statuses = lookup(f"repos/{repository}/deployments/{deployment['id']}/statuses?per_page=1")
        if not statuses or statuses[0]["state"] != "success":
            continue
        job_url = statuses[0].get("log_url", "")
        match = re.fullmatch(
            rf"https://github\.com/{re.escape(repository)}/actions/runs/(\d+)/job/(\d+)", job_url
        )
        if not match:
            continue
        run_id, job_id = match.groups()
        run = lookup(f"repos/{repository}/actions/runs/{run_id}")
        job = lookup(f"repos/{repository}/actions/jobs/{job_id}")
        if (run["path"] in DEPLOY_WORKFLOW_PATHS
                and run["head_sha"] == sha and run["head_branch"] == "main"
                and run["repository"]["full_name"] == repository
                and run["event"] in {"workflow_run", "workflow_dispatch"}
                and job["run_id"] == int(run_id) and job["head_sha"] == sha
                and job["name"] == "Deploy production" and job["conclusion"] == "success"):
            return sha
    raise ValueError("No confirmed production deployment baseline in the latest 20 records")


def tree_entry(root: Path, revision: str, path: str) -> str:
    return subprocess.check_output(
        ["git", "-C", str(root), "ls-tree", revision, "--", path], text=True,
    ).partition("\t")[0]


def classify(candidate: str, baseline: str, *, root: Path = ROOT) -> bool:
    head = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    if not re.fullmatch(r"[0-9a-f]{40}", baseline) or head != candidate:
        raise ValueError("Exact production base and candidate checkout are required")
    subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", baseline, candidate],
                   check=True)
    paths = set(changed_paths(baseline, root=root))
    ci_transition = None
    for path in paths.intersection(VALIDATION_TRANSITIONS):
        transition = (tree_entry(root, baseline, path), tree_entry(root, candidate, path))
        if path == CI_WORKFLOW:
            ci_transition = transition
        if transition == VALIDATION_TRANSITIONS[path] or (
            path == CI_WORKFLOW and transition == MANUAL_REGRESSION_CI_TRANSITION
        ):
            paths.remove(path)
    if not requires_delivery(list(paths)):
        return False
    if ci_transition and ci_transition[1] in (
        MANUAL_REGRESSION_CI_TRANSITION[1], VALIDATION_TRANSITIONS[CI_WORKFLOW][1],
    ):
        parent = subprocess.check_output(
            ["git", "-C", str(root), "rev-parse", f"{candidate}^1"], text=True,
        ).strip()
        if ci_transition[1] == MANUAL_REGRESSION_CI_TRANSITION[1] and parent == MANUAL_REGRESSION_ROLLOUT_PARENT:
            raise ValueError("Production delivery is outside the manual regression rollout scope")
        rollout_ci = VALIDATION_TRANSITIONS[CI_WORKFLOW][1]
        if ci_transition[1] == rollout_ci and tree_entry(root, parent, CI_WORKFLOW) != rollout_ci:
            raise ValueError("Production delivery is outside the validation workflow rollout scope")
    return True


def main() -> None:
    candidate = os.environ["CANDIDATE_SHA"]
    if os.environ["GITHUB_EVENT_NAME"] == "workflow_dispatch":
        print(f"DELIVERY_SCOPE_REQUIRED revision={candidate} reason=manual_delivery")
        required = True
    else:
        baseline = production_baseline(os.environ["GITHUB_REPOSITORY"])
        required = classify(candidate, baseline)
        decision = "REQUIRED" if required else "SKIP"
        print(f"DELIVERY_SCOPE_{decision} revision={candidate} production_base={baseline}")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        output.write(f"required={'true' if required else 'false'}\n")


if __name__ == "__main__":
    main()
