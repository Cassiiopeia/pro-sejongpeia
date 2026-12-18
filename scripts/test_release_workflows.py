#!/usr/bin/env python3
"""릴리스 워크플로우 점검: 배포 실행 옵션과 PR 트리거 워크플로우의 시크릿 차단 (네트워크 없음)"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"
SCRIPT = ".github/scripts/dispatch_release_workflows.sh"
CHANGELOG = WORKFLOWS / "PROJECT-COMMON-AUTO-CHANGELOG-CONTROL.yaml"
DEFAULTS = re.search(r'^DEFAULT_WORKFLOWS="([^"]+)"', (ROOT / SCRIPT).read_text(encoding="utf-8"), re.M).group(1).split()
# Windows 의 bash.exe(WSL) 대신 Git Bash 를 사용
BASH = next(str(parent / "bin" / "bash.exe") for parent in Path(shutil.which("git")).parents
            if (parent / "bin" / "bash.exe").exists()) if os.name == "nt" else "bash"


def dispatch(value=None, fail="", arguments=("deploy",)):
    """가짜 gh 로 스크립트를 실행 > (종료 코드, 호출 목록)"""
    with tempfile.TemporaryDirectory() as directory:
        log = Path(directory, "calls.log")
        stub = 'gh() { echo "$*" >> "$GH_LOG"; [ "$3" != "$GH_FAIL" ]; }; export -f gh; '
        environment = dict(os.environ, GH_LOG=log.as_posix(), GH_FAIL=fail)
        environment.pop("RELEASE_DISPATCH_WORKFLOWS", None)
        if value is not None:
            environment["RELEASE_DISPATCH_WORKFLOWS"] = value
        result = subprocess.run([BASH, "-c", stub + f'bash {SCRIPT} "$@"', "-", *arguments],
                                cwd=ROOT, env=environment, capture_output=True)
        calls = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
        return result.returncode, calls


def run_calls(names):
    return [f"workflow run {name} --ref deploy" for name in names]


class DispatchOptionTest(unittest.TestCase):
    def test_unset_and_blank_use_defaults(self):
        for value in (None, "", "  \n "):
            self.assertEqual(dispatch(value), (0, run_calls(DEFAULTS)), repr(value))

    def test_override_with_spaces_commas_and_newlines(self):
        for value in ("a.yml b.yaml", "a.yml,b.yaml", "a.yml\r\nb.yaml\n"):
            self.assertEqual(dispatch(value), (0, run_calls(["a.yml", "b.yaml"])), repr(value))

    def test_none_disables(self):
        self.assertEqual(dispatch("none"), (0, []))

    def test_invalid_name_runs_nothing(self):
        for value in ("a.yml ../x.yml", "a.yml --repo", "none a.yml", "*"):
            self.assertEqual(dispatch(value), (2, []), value)

    def test_one_failure_keeps_going_and_fails(self):
        self.assertEqual(dispatch("a.yml b.yml", fail="a.yml"), (1, run_calls(["a.yml", "b.yml"])))

    def test_branch_is_required(self):
        code, calls = dispatch(arguments=())
        self.assertNotEqual(code, 0)
        self.assertEqual(calls, [])


class WorkflowContractTest(unittest.TestCase):
    def test_default_workflows_can_be_dispatched(self):
        for name in DEFAULTS:
            self.assertRegex((WORKFLOWS / name).read_text(encoding="utf-8"), r"(?m)^  workflow_dispatch:", name)

    def test_every_deploy_publisher_is_in_defaults(self):
        for path in WORKFLOWS.glob("*.y*ml"):
            text = path.read_text(encoding="utf-8")
            publishes = "PUBLISH" in path.name or "RELEASE" in path.name or "README-VERSION" in path.name
            if publishes and re.search(r'branches: \["deploy"\]', text):
                self.assertIn(path.name, DEFAULTS)

    def test_no_pull_request_target(self):
        for path in WORKFLOWS.glob("*.y*ml"):
            self.assertNotRegex(path.read_text(encoding="utf-8"), r"(?m)^\s+pull_request_target:", path.name)

    def test_piped_gradle_exit_code_is_read(self):
        # `gradlew | tee` 뒤의 $? 는 tee 의 종료 코드라 CI 가 항상 통과
        text = (WORKFLOWS / "PROJECT-SPRING-NEXUS-CI.yml").read_text(encoding="utf-8")
        self.assertEqual(text.count("_exit_code=${PIPESTATUS[0]}"), 3)
        self.assertNotIn("_exit_code=$?", text)

    def test_checks_do_not_run_on_the_release_pr(self):
        # 봇이 main 에 푸시하면 릴리스 PR 의 실행이 승인 대기 후 만료돼 빨간 표시가 남음
        for name in ("PROJECT-SEJONG-DOCS-CHECK.yml", "PROJECT-SEJONG-NODE-CI.yml", "PROJECT-SEJONG-PYTHON-CI.yml"):
            text = (WORKFLOWS / name).read_text(encoding="utf-8")
            self.assertIn('branches-ignore: ["deploy"]', text, name)

    def test_label_sync_reads_the_label_file(self):
        # ghaction-github-labeler v7 은 입력 이름이 files (yaml-file 은 무시되고 실패)
        text = (WORKFLOWS / "PROJECT-COMMON-SYNC-ISSUE-LABELS.yaml").read_text(encoding="utf-8")
        self.assertIn("files: .github/config/issue-labels.yml", text)
        self.assertNotIn("yaml-file:", text)
        self.assertIn('branches: ["main"]', text)

    def test_workflow_commits_do_not_skip_ci(self):
        # [skip ci] 가 HEAD 면 pull_request 워크플로우(릴리스)가 실행되지 않음
        for path in WORKFLOWS.glob("*.y*ml"):
            for line in path.read_text(encoding="utf-8").splitlines():
                if re.search(r"git commit -m|COMMIT_MSG=", line):
                    self.assertNotIn("[skip ci]", line, path.name)

    def test_release_pr_workflow_uses_only_the_job_token(self):
        text = CHANGELOG.read_text(encoding="utf-8")
        self.assertEqual(set(re.findall(r"secrets\.([A-Za-z_][A-Za-z0-9_]*)", text)), {"GITHUB_TOKEN"})
        self.assertIn("github.event.pull_request.head.repo.full_name == github.repository", text)
        self.assertIn("github.event.pull_request.head.ref == github.event.repository.default_branch", text)


def live_status(step_conclusion):
    """가짜 gh 로 상태 스크립트를 실행 > 출력 한 줄 (None 이면 조회 실패)"""
    stub = ('gh() { [ -n "$GH_STEP" ] || return 1; case "$2" in */jobs) echo "$GH_STEP";; '
            '*) echo "1 2026-01-02";; esac; }; export -f gh; ')
    environment = dict(os.environ, GH_STEP=step_conclusion or "", GITHUB_REPOSITORY="owner/repo")
    result = subprocess.run([BASH, "-c", stub + "bash .github/scripts/live_login_status.sh"],
                            cwd=ROOT, env=environment, capture_output=True, check=True)
    return result.stdout.decode("utf-8").strip()


class LiveLoginVisibilityTest(unittest.TestCase):
    # 로그인을 건너뛴 점검이 성공으로 보였던 문제 (#155)
    def test_release_says_whether_the_login_was_checked(self):
        self.assertEqual(live_status("success"), "Live portal login: checked (2026-01-02)")
        for step in ("skipped", "failure", None):
            self.assertIn("NOT checked", live_status(step), repr(step))

    def test_skipped_login_fails_a_named_job(self):
        text = (WORKFLOWS / "PROJECT-SEJONG-LIVE-CHECK.yml").read_text(encoding="utf-8")
        self.assertIn("name: live login not checked", text)
        self.assertIn("needs.live-check.outputs.should_login == 'false'", text)
        self.assertIn("- name: Live check (three languages)", text)


class ChangelogTest(unittest.TestCase):
    def test_generate_md_writes_metadata_in_english(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "CHANGELOG.json").write_text(
                json.dumps({
                    "metadata": {"currentVersion": "1.2.3", "lastUpdated": "2026-01-02"},
                    "releases": [{"version": "1.2.3", "date": "2026-01-02", "raw_summary": "기존 릴리스 노트"}],
                }),
                encoding="utf-8",
            )
            subprocess.run(
                [sys.executable, str(ROOT / ".github/scripts/changelog_manager.py"), "generate-md"],
                cwd=path,
                capture_output=True,
                check=True,
            )
            lines = (path / "CHANGELOG.md").read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines[:4], [
                "# Changelog", "", "**Current version:** 1.2.3  ", "**Last updated:** 2026-01-02  ",
            ])
            self.assertIn("기존 릴리스 노트", lines)


if __name__ == "__main__":
    unittest.main()
