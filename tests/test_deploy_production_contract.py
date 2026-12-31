import copy
import os
from pathlib import Path
import shutil
import subprocess
import textwrap

import pytest

from scripts.check_deploy_candidate import select_candidate, validate_records

SHA = "a" * 40
OLD = "b" * 40
REPO = "Just9120/psychology-quiz"


def records():
    return {"workflow_runs": [{"head_sha": SHA, "head_branch": "main", "event": "push",
            "status": "completed", "conclusion": "success", "path": ".github/workflows/ci.yml",
            "repository": {"full_name": REPO}}]}


def test_exact_trusted_success_allows_candidate():
    event = {"workflow_run": {**records()["workflow_runs"][0], "head_repository": {"full_name": REPO}}}
    assert select_candidate(event, "workflow_run", REPO, OLD) == SHA
    validate_records(SHA, {"commit": {"sha": SHA}}, records())
    assert select_candidate({}, "workflow_dispatch", REPO, SHA, "refs/heads/main") == SHA


@pytest.mark.parametrize("field,value", [("event", "pull_request"), ("conclusion", "failure"), ("head_branch", "feature")])
def test_untrusted_trigger_refused(field, value):
    run = {**records()["workflow_runs"][0], "head_repository": {"full_name": REPO}, field: value}
    with pytest.raises(ValueError):
        select_candidate({"workflow_run": run}, "workflow_run", REPO, SHA)


def test_fork_and_manual_feature_refused():
    run = {**records()["workflow_runs"][0], "head_repository": {"full_name": "fork/project"}}
    with pytest.raises(ValueError):
        select_candidate({"workflow_run": run}, "workflow_run", REPO, SHA)
    with pytest.raises(ValueError):
        select_candidate({"ref": "refs/heads/feature"}, "workflow_dispatch", REPO, SHA)


@pytest.mark.parametrize("field,value", [("status", "in_progress"), ("conclusion", "failure"), ("head_sha", OLD), ("path", ".github/workflows/other.yml")])
def test_later_incomplete_failed_or_wrong_run_cannot_reuse_old_success(field, value):
    runs = records()
    latest = copy.deepcopy(runs["workflow_runs"][0])
    latest[field] = value
    runs["workflow_runs"].insert(0, latest)
    with pytest.raises(ValueError):
        validate_records(SHA, {"commit": {"sha": SHA}}, runs)


def test_stale_or_missing_primary_record_refused():
    with pytest.raises(ValueError):
        validate_records(SHA, {"commit": {"sha": OLD}}, records())
    with pytest.raises(ValueError):
        validate_records(SHA, {"commit": {"sha": SHA}}, {"workflow_runs": []})


# Real shell procedure, fake system boundaries: no Docker/SSH/Git mutations.
BOUNDARIES = r'''
FAKE_HEAD="$OLD"
DEPLOY_STARTED=0
cd() { :; }
pwd() { echo /opt/psychology-quiz; }
flock() { [[ "$FAULT" != lock ]]; }
git() {
  printf 'git %s\n' "$*" >> "$COMMAND_LOG"
  case "$*" in
    'rev-parse --show-toplevel') echo /opt/psychology-quiz ;;
    'branch --show-current') echo main ;;
    'remote get-url origin') echo https://github.com/Just9120/psychology-quiz.git ;;
    'diff --quiet') [[ "$FAULT" != dirty ]] ;;
    'rev-parse HEAD') echo "$FAKE_HEAD" ;;
    'rev-parse origin/main') if [[ "$FAULT" == stale || ( "$FAULT" == advanced && "$DEPLOY_STARTED" == 1 ) ]]; then echo "$OLD"; else echo "$EXPECTED"; fi ;;
    'diff --name-only '*)
      if [[ "$FAULT" == docs ]]; then echo README.md;
      elif [[ "$FAULT" == frontend ]]; then echo pwa/src/App.tsx;
      elif [[ "$FAULT" == first_adoption ]]; then echo app/main.py;
      elif [[ "$FAULT" == snapshot_change ]]; then echo app/attempt_content.py;
      elif [[ "$FAULT" == identity_change ]]; then echo app/identity_schema.py;
      elif [[ "$FAULT" == auth_change ]]; then echo app/auth_schema.py;
      elif [[ "$FAULT" == schema_change ]]; then echo app/privacy_schema.py;
      elif [[ "$FAULT" == lockfile_change ]]; then echo requirements.lock;
      elif [[ "$FAULT" == quality_review_change ]]; then echo content/learning-quality-reviews.json;
      elif [[ "$FAULT" == publication_certificate_change ]]; then echo content/publication-certificates.json;
      elif [[ "$FAULT" == publication_receipt_change ]]; then echo content/publication-receipts.json;
      elif [[ "$FAULT" == receipt_policy_change ]]; then echo app/publication_receipt.py;
      elif [[ "$FAULT" == publication_key_change ]]; then echo content/publication-review-public-key.hex;
      elif [[ "$FAULT" == evidence_policy_change ]]; then echo app/source_evidence.py;
      elif [[ "$FAULT" == case_policy_change ]]; then echo app/case_content.py;
      elif [[ "$FAULT" == pg_upgrade || "$FAULT" == pg_upgrade_failed ]]; then echo app/postgres_config.py;
      elif [[ "$FAULT" == pg_deletion_change ]]; then echo app/deletion_journal.py;
      else echo app/db.py; fi ;;
    'merge --ff-only '*) FAKE_HEAD="$EXPECTED" ;;
    *) return 0 ;;
  esac
}
docker() {
  printf 'docker %s\n' "$*" >> "$COMMAND_LOG"
  if [[ "$1" == context ]]; then echo default; return; fi
  if [[ "$1" == inspect ]]; then
    case "$3" in
      *State.Running*) echo true ;;
      *com.docker.compose.project*) if [[ "$FAULT" == project ]]; then echo foreign; else echo psychology-quiz; fi ;;
      *com.docker.compose.service*) echo "${@: -1}" ;;
      *org.opencontainers.image.revision*)
        if [[ "$DEPLOY_STARTED" == 1 && "$FAULT" != image ]]; then echo "$EXPECTED";
        elif [[ "$FAULT" == first_adoption ]]; then echo '<no value>';
        else echo "$OLD"; fi ;;
      *Image*) if [[ "$DEPLOY_STARTED" == 1 && "$FAULT" != image_id ]]; then printf 'sha256:%064d\n' 0; else echo sha256:test-image; fi ;;
    esac
    return
  fi
  shift 7
  if [[ "$1 $2" == 'ps -q' ]]; then echo "$3"; return; fi
  case "$*" in
    build*) [[ "$FAULT" != build ]] ;;
    *deployment_db.py\ backend) if [[ "$FAULT" == pg* ]]; then echo postgresql; else echo sqlite; fi ;;
    *deployment_db.py\ preflight) cat >/dev/null ;;
    *deployment_db.py\ backup) [[ "$FAULT" != backup ]] || return 2; echo /data/backups/release-test/quiz.sqlite3 ;;
    *scripts/init_db.py) [[ "$FAULT" != migration ]] ;;
    *deployment_db.py\ verify*) [[ "$FAULT" != preservation ]] ;;
    *deployment_db.py\ smoke) [[ "$FAULT" != content_parity ]] ;;
    up*) DEPLOY_STARTED=1 ;;
    *deployment_http_smoke.py*) [[ "$FAULT" != health ]] ;;
    *) return 0 ;;
  esac
}
python3() {
  printf 'python3 %s\n' "$*" >> "$COMMAND_LOG"
  case "$*" in
    *backend_artifact.py\ load*) [[ "$FAULT" != backend_artifact ]] || return 2; printf 'sha256:%064d\n' 0 ;;
    *pwa_cd.py\ prepare*)
      [[ "$FAULT" != pwa_prepare ]] || return 2
      if [[ "$FAULT" == docs ]]; then echo "$OLD $OLD"; else echo "$OLD $EXPECTED"; fi ;;
    *pwa_cd.py\ publish*)
      [[ "$FAULT" != pwa_publish ]] || return 2
      if [[ "$FAULT" == docs ]]; then target="$OLD"; else target="$EXPECTED"; fi
      echo "PWA_DELIVERY_OK revision=$target source=$EXPECTED previous=$OLD" ;;
    *postgres_vps.py\ backup*) [[ "$FAULT" != pg_backup ]] || return 2; echo /opt/psychology-quiz/.postgres/backups/release-test/record.json ;;
    *postgres_vps.py\ prepare-deletion-journal*) echo DELETION_JOURNAL_READY ;;
    *postgres_vps.py\ image-state*) if [[ "$FAULT" == pg_upgrade* ]]; then echo previous; else echo current; fi ;;
    *postgres_vps.py\ stage-vector-image*) echo VECTOR_IMAGE_STAGED ;;
    *postgres_vps.py\ upgrade-vector-image*) [[ "$FAULT" != pg_upgrade_failed ]] || return 2; echo /opt/psychology-quiz/.postgres/backups/release-test/record.json ;;
    *postgres_vps.py\ rehearse-user-recovery*) [[ "$FAULT" != pg_recovery && "$FAULT" != pg_upgrade_recovery ]] || return 2; echo /opt/psychology-quiz/.postgres/recovery-rehearsals/rehearsal-test/record.json ;;
    *postgres_vps.py\ verify*) [[ "$FAULT" != pg_preservation ]] ;;
    *install_backup_retention.py\ preflight*) [[ "$FAULT" != pg_timer_preflight ]] ;;
    *install_backup_retention.py\ install*) [[ "$FAULT" != pg_timer_install ]] ;;
    *privacy_runtime_check.py*) [[ "$FAULT" != pg_privacy_runtime ]] ;;
    *runtime_exposure.py*) [[ "$FAULT" != exposure ]] ;;
    *) return 99 ;;
  esac
}
nginx() { printf 'nginx %s\n' "$*" >> "$COMMAND_LOG"; [[ "$FAULT" != nginx ]]; }
'''


def run_deploy(tmp_path, fault="", through_workflow=False):
    bash = (os.environ.get("GIT_BASH", "C:/Program Files/Git/bin/bash.exe") if os.name == "nt" else shutil.which("bash"))
    assert bash and Path(bash).exists(), "Bash is required for deployment behavior tests"
    (tmp_path / ".env").write_text("BOT_TOKEN=synthetic\n", encoding="utf-8")
    (tmp_path / "docker-compose.yml").write_text("services: {}\n", encoding="utf-8")
    log = tmp_path / "commands.log"
    env = {**os.environ, "COMMAND_LOG": log.as_posix(), "FAULT": fault, "OLD": OLD, "EXPECTED": SHA}
    env.pop("DOCKER_HOST", None)
    env.pop("COMPOSE_FILE", None)
    script = Path("deploy.sh").read_text(encoding="utf-8")
    code = BOUNDARIES + "\n" + script
    if through_workflow:
        # Execute the actual workflow step; fake SSH runs its received remote command.
        (tmp_path / "deploy.sh").write_text(code, encoding="utf-8", newline="\n")
        workflow = Path(".github/workflows/cd.yml").read_text(encoding="utf-8")
        step = workflow.split("- name: Deploy exact revision over verified SSH", 1)[1]
        step = step.split("run: |", 1)[1].split("\n      - name:", 1)[0]
        code = 'ssh() { bash -c "${@: -1}"; }\n' + textwrap.dedent(step)
        env.update(EXPECTED_SHA=SHA, DEPLOY_USER="test", DEPLOY_HOST="localhost", RUNNER_TEMP=tmp_path.as_posix(),
                   REMOTE_DIR="/tmp/psychology-pwa.ABC123xy", ARTIFACT_DIGEST="c" * 64, BACKEND_DIGEST="d" * 64)
    # Windows truncates a long bash -c command at the process argument limit.
    test_script = tmp_path / "deployment-test.sh"
    test_script.write_text(code, encoding="utf-8", newline="\n")
    result = subprocess.run([bash, test_script.as_posix(), SHA, "/tmp/psychology-pwa.ABC123xy/artifact.zip", "c" * 64, "/tmp/psychology-pwa.ABC123xy/backend.zip", "d" * 64], input="",
                            cwd=tmp_path, env=env, capture_output=True, text=True, timeout=20)
    return result, log.read_text() if log.exists() else ""


@pytest.mark.parametrize("change", ["", "snapshot_change", "identity_change", "auth_change", "schema_change",
                                    "quality_review_change", "publication_certificate_change", "publication_key_change",
                                    "publication_receipt_change", "receipt_policy_change",
                                    "evidence_policy_change", "case_policy_change"])
def test_deployment_loads_verified_image_before_backup_migration_and_checks_running_revision(tmp_path, change):
    result, log = run_deploy(tmp_path, change)
    assert result.returncode == 0, result.stderr + result.stdout
    ordered = ["pwa_cd.py prepare", "backend_artifact.py load", "deployment_db.py preflight", "stop psych_quiz_bot",
               "deployment_db.py backup", "scripts/init_db.py", "scripts/seed_questions.py", "deployment_db.py verify",
               "deployment_db.py smoke", "up -d --no-build", "deployment_http_smoke.py", "pwa_cd.py publish"]
    positions = [log.index(command) for command in ordered]
    assert positions == sorted(positions)
    assert "build psych_quiz_bot" not in log
    assert f"DEPLOY_OK revision={SHA}" in result.stdout
    assert (tmp_path / ".env").read_text() == "BOT_TOKEN=synthetic\n"


@pytest.mark.parametrize('fault', ['pg', 'pg_backup', 'pg_preservation', 'pg_recovery'])
def test_postgres_delivery_requires_native_restore_and_preservation(tmp_path, fault):
    result, log = run_deploy(tmp_path, fault)
    assert 'deployment_db.py backup' not in log
    assert 'postgres_vps.py backup' in log
    if fault == 'pg':
        assert result.returncode == 0, result.stdout + result.stderr
        commands = ['stop psych_quiz_bot', 'postgres_vps.py backup', 'postgres_vps.py rehearse-user-recovery', 'scripts/init_db.py', 'postgres_vps.py verify', 'up -d', 'deployment_http_smoke.py']
        positions = [log.index(value) for value in commands]
        assert positions == sorted(positions)
    else:
        assert result.returncode != 0
        assert 'up -d' not in log and 'DEPLOY_OK' not in result.stdout
        if fault in {'pg_backup', 'pg_recovery'}: assert 'scripts/init_db.py' not in log


def test_pgvector_upgrade_stages_before_outage_and_rehearses_before_migration(tmp_path):
    result, log = run_deploy(tmp_path, 'pg_upgrade')
    assert result.returncode == 0, result.stdout + result.stderr
    commands = ['postgres_vps.py image-state', 'postgres_vps.py stage-vector-image',
                'stop psych_quiz_bot', 'postgres_vps.py upgrade-vector-image',
                'postgres_vps.py rehearse-user-recovery', 'scripts/init_db.py', 'postgres_vps.py verify', 'up -d']
    assert [log.index(command) for command in commands] == sorted(log.index(command) for command in commands)
    assert 'postgres_vps.py backup' not in log


def test_deletion_recovery_rehearsed_without_reseeding_production(tmp_path):
    result, log = run_deploy(tmp_path, 'pg_deletion_change')
    assert result.returncode == 0, result.stdout + result.stderr
    commands = ['stop psych_quiz_bot', 'postgres_vps.py prepare-deletion-journal',
                'postgres_vps.py backup', 'postgres_vps.py rehearse-user-recovery', 'up -d']
    positions = [log.index(command) for command in commands]
    assert positions == sorted(positions)
    assert 'scripts/init_db.py' not in log and 'scripts/seed_questions.py' not in log


@pytest.mark.parametrize('fault,restarts_original', [('pg_recovery', True), ('pg_upgrade_recovery', False)])
def test_failed_user_recovery_prevents_live_migration_and_preserves_existing_recovery_rules(tmp_path, fault, restarts_original):
    result, log = run_deploy(tmp_path, fault)
    assert result.returncode != 0
    assert 'postgres_vps.py rehearse-user-recovery' in log
    assert 'scripts/init_db.py' not in log and 'scripts/seed_questions.py' not in log
    assert 'up -d' not in log and 'pwa_cd.py publish' not in log
    assert 'USER_RECOVERY_OK' not in result.stdout and 'DEPLOY_OK' not in result.stdout
    assert ('start psych_quiz_bot psych_quiz_miniapp_api' in log) == restarts_original


def test_failed_pgvector_upgrade_never_starts_application_or_reports_delivery(tmp_path):
    result, log = run_deploy(tmp_path, 'pg_upgrade_failed')
    assert result.returncode != 0
    assert 'postgres_vps.py upgrade-vector-image' in log
    assert 'start psych_quiz_bot' not in log and 'up -d' not in log
    assert 'DEPLOY_OK' not in result.stdout


@pytest.mark.parametrize("fault,forbidden", [("lock", "git fetch"), ("dirty", "git fetch"),
        ("stale", "git merge --ff-only"), ("project", "git merge --ff-only"),
        ("backend_artifact", "deployment_db.py backup"), ("backup", "scripts/init_db.py"),
        ("migration", "up -d"), ("preservation", "up -d"), ("content_parity", "up -d"),
        ("pwa_prepare", "backend_artifact.py load"), ("advanced", "pwa_cd.py publish"), ("nginx", "pwa_cd.py publish")])
def test_failure_stops_before_dependent_operation(tmp_path, fault, forbidden):
    result, log = run_deploy(tmp_path, fault)
    assert result.returncode != 0
    assert forbidden not in log
    assert "DEPLOY_OK" not in result.stdout
    if fault == "backup":
        assert "start psych_quiz_bot psych_quiz_miniapp_api" in log
    if fault in {"migration", "preservation"}:
        assert "start psych_quiz_bot" not in log


@pytest.mark.parametrize("fault", ["health", "image", "pwa_publish"])
def test_failed_postcheck_does_not_report_success_or_restore(tmp_path, fault):
    result, log = run_deploy(tmp_path, fault)
    assert result.returncode != 0
    assert "DEPLOY_OK" not in result.stdout
    assert "restore" not in log


def test_documentation_change_only_syncs_source(tmp_path):
    result, log = run_deploy(tmp_path, "docs")
    assert result.returncode == 0, result.stderr
    assert "SOURCE_SYNC_OK" in result.stdout
    assert "build psych_quiz_bot" not in log


def test_dependency_lock_change_loads_candidate_and_restarts_backend(tmp_path):
    result, log = run_deploy(tmp_path, "lockfile_change")
    assert result.returncode == 0, result.stderr + result.stdout
    assert "backend_artifact.py load" in log
    assert "build psych_quiz_bot" not in log
    assert "up -d --no-build" in log
    assert "scripts/init_db.py" not in log
    assert f"DEPLOY_OK revision={SHA}" in result.stdout


def test_frontend_only_change_publishes_after_health_without_backend_restart(tmp_path):
    result, log = run_deploy(tmp_path, "frontend")
    assert result.returncode == 0, result.stderr
    assert "build psych_quiz_bot" not in log and "up -d" not in log
    assert log.index("pwa_cd.py prepare") < log.index("deployment_http_smoke.py") < log.index("pwa_cd.py publish")
    assert f"PWA_DELIVERY_OK revision={SHA}" in result.stdout


def test_first_versioned_image_rehearses_backup_without_unneeded_seed(tmp_path):
    result, log = run_deploy(tmp_path, "first_adoption")
    assert result.returncode == 0, result.stderr + result.stdout
    assert "deployment_db.py backup" in log
    assert "deployment_db.py verify" in log
    assert "scripts/init_db.py" not in log
    assert "scripts/seed_questions.py" not in log


def test_ssh_transport_cannot_lose_script_to_a_child_reading_stdin(tmp_path):
    result, log = run_deploy(tmp_path, through_workflow=True)
    assert result.returncode == 0, result.stderr + result.stdout
    assert "scripts/init_db.py" in log
    assert "deployment_http_smoke.py" in log
    assert f"DEPLOY_OK revision={SHA}" in result.stdout


@pytest.mark.parametrize("output", ["PREFLIGHT_OK", f"[deploy] DEPLOY_OK revision={SHA}"])
def test_workflow_rejects_zero_exit_without_completion_record(tmp_path, output):
    # A command may end successfully without executing the complete remote procedure.
    workflow = Path(".github/workflows/cd.yml").read_text(encoding="utf-8")
    step = workflow.split("- name: Deploy exact revision over verified SSH", 1)[1]
    step = step.split("run: |", 1)[1].split("\n      - name:", 1)[0]
    (tmp_path / "deploy.sh").write_text("# synthetic script\n", encoding="utf-8")
    env = {**os.environ, "EXPECTED_SHA": SHA, "DEPLOY_USER": "test", "DEPLOY_HOST": "localhost", "RUNNER_TEMP": tmp_path.as_posix(),
           "REMOTE_DIR": "/tmp/psychology-pwa.ABC123xy", "ARTIFACT_DIGEST": "c" * 64}
    bash = os.environ.get("GIT_BASH", "C:/Program Files/Git/bin/bash.exe") if os.name == "nt" else shutil.which("bash")
    result = subprocess.run([bash, "-c", "ssh() { cat >/dev/null; printf '%s\\n' '" + output + "'; }\n" + textwrap.dedent(step)],
                            cwd=tmp_path, env=env, capture_output=True, text=True, timeout=20)
    assert result.returncode != 0


@pytest.mark.parametrize("fault", ["backend_artifact", "image_id", "exposure"])
def test_backend_artifact_and_running_runtime_checks_are_fail_closed(tmp_path, fault):
    result, log = run_deploy(tmp_path, fault)
    assert result.returncode != 0
    assert "DEPLOY_OK" not in result.stdout
    assert "pwa_cd.py publish" not in log
    if fault == "backend_artifact":
        assert "stop psych_quiz_bot" not in log
        assert "deployment_db.py backup" not in log
    else:
        assert "up -d --no-build" in log


@pytest.mark.parametrize('fault', ['pg_timer_preflight', 'pg_timer_install', 'pg_privacy_runtime'])
def test_owned_backup_timer_failure_does_not_claim_delivery(tmp_path, fault):
    result, log = run_deploy(tmp_path, fault)
    assert result.returncode != 0
    assert 'DEPLOY_OK' not in result.stdout
    if fault == 'pg_timer_preflight':
        assert 'stop psych_quiz_bot' not in log
    else:
        assert 'up -d --no-build' in log
        assert log.index('pwa_cd.py publish') < log.index('install_backup_retention.py install')


def test_owned_timer_is_installed_after_successful_postgres_delivery(tmp_path):
    result, log = run_deploy(tmp_path, 'pg')
    assert result.returncode == 0, result.stderr + result.stdout
    order = ['install_backup_retention.py preflight', 'stop psych_quiz_bot',
             'runtime_exposure.py', 'pwa_cd.py publish', 'install_backup_retention.py install', 'privacy_runtime_check.py']
    assert [log.index(x) for x in order] == sorted(log.index(x) for x in order)
