#!/usr/bin/env bash
# 배포 워크플로우 실행: GITHUB_TOKEN 으로 푸시한 deploy 는 push 트리거가 뜨지 않아 직접 깨움
#   목록 변경: gh variable set RELEASE_DISPATCH_WORKFLOWS --body "a.yml b.yaml"  (none = 실행 안 함, 미설정 = 아래 기본값)
set -euo pipefail

DEFAULT_WORKFLOWS="PROJECT-SEJONG-NPM-PUBLISH.yml PROJECT-SEJONG-PYPI-PUBLISH.yml PROJECT-SEJONG-JAVA-CENTRAL-PUBLISH.yml PROJECT-SEJONG-GITHUB-RELEASE.yml PROJECT-COMMON-README-VERSION-UPDATE.yaml PROJECT-SPRING-NEXUS-PUBLISH.yml PROJECT-SPRING-GITHUB-PACKAGES-PUBLISH.yml"
ref="${1:?usage: dispatch_release_workflows.sh <branch>}"

read -r -a workflows <<< "$(printf '%s' "${RELEASE_DISPATCH_WORKFLOWS:-}" | tr ',\r\n' '   ')"
if [ "${#workflows[@]}" -eq 0 ]; then read -r -a workflows <<< "$DEFAULT_WORKFLOWS"; fi
if [ "${workflows[*]}" = "none" ]; then echo "[release dispatch] disabled by RELEASE_DISPATCH_WORKFLOWS=none"; exit 0; fi

# 잘못된 이름은 아무것도 실행하기 전에 거절
for workflow in "${workflows[@]}"; do
  if ! [[ "$workflow" =~ ^[A-Za-z0-9._-]+\.ya?ml$ ]]; then echo "[release dispatch] invalid workflow file name : $workflow" >&2; exit 2; fi
done

# 하나가 실패해도 나머지는 실행하고 마지막에 실패 처리
failed=()
for workflow in "${workflows[@]}"; do
  if gh workflow run "$workflow" --ref "$ref"; then echo "[release dispatch] started : $workflow ($ref)"; else failed+=("$workflow"); fi
done
if [ "${#failed[@]}" -gt 0 ]; then echo "[release dispatch] failed : ${failed[*]}" >&2; exit 1; fi
