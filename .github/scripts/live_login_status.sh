#!/usr/bin/env bash
# 최근 실제 포털 점검의 로그인 통과 여부 한 줄 출력 (조회 실패도 NOT checked, 종료 코드 0 으로 릴리스는 막지 않음)
run=$(gh api "repos/$GITHUB_REPOSITORY/actions/workflows/PROJECT-SEJONG-LIVE-CHECK.yml/runs?status=completed&per_page=1" \
  --jq '.workflow_runs[0] | "\(.id) \(.created_at[0:10])"' 2>/dev/null) || run=""
read -r run_id run_date <<<"$run"
login=""
if [ -n "$run_id" ]; then
  login=$(gh api "repos/$GITHUB_REPOSITORY/actions/runs/$run_id/jobs" \
    --jq '[.jobs[].steps[] | select(.name == "Live check (three languages)")][0].conclusion' 2>/dev/null) || login=""
fi
if [ "$login" = success ]; then
  echo "Live portal login: checked ($run_date)"
else
  echo "Live portal login: NOT checked (latest live check ${run_date:-unknown}: ${login:-unknown})"
fi
