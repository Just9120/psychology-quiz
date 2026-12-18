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
    "tests/test_deployment_scope.py",
})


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
        if (run["path"] == ".github/workflows/deploy-production.yml"
                and run["head_sha"] == sha and run["head_branch"] == "main"
                and run["repository"]["full_name"] == repository
                and run["event"] in {"workflow_run", "workflow_dispatch"}
                and job["run_id"] == int(run_id) and job["head_sha"] == sha
                and job["name"] == "Deploy production" and job["conclusion"] == "success"):
            return sha
    raise ValueError("No confirmed production deployment baseline in the latest 20 records")


def classify(candidate: str, baseline: str, *, root: Path = ROOT) -> bool:
    head = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    if not re.fullmatch(r"[0-9a-f]{40}", baseline) or head != candidate:
        raise ValueError("Exact production base and candidate checkout are required")
    subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", baseline, candidate],
                   check=True)
    return requires_delivery(changed_paths(baseline, root=root))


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
