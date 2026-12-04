#!/bin/bash
# 매일 08:30 KST — 서비스 새 소식 수집 → 하위 페이지 재생성 → 바뀐 게 있으면 main 에 커밋·push(=inayou.io 배포).
# 작업용 전용 클론에서만 돈다(사람이 쓰는 작업 폴더의 브랜치를 건드리지 않음).
set -eu
REPO=/Users/jensen/Desktop/inayou/inayou-site-auto
cd "$REPO"
git checkout -q main
git pull -q --ff-only
python3 tools/update-news.py
python3 tools/build-pages.py
git add data about b2b b2c neupai news sitemap.xml
if git diff --cached --quiet; then
  echo "새 소식 없음 — 배포 안 함"
  exit 0
fi
git commit -q -m "News: daily service updates $(TZ=Asia/Seoul date +%F)"
git push -q origin main
echo "배포 완료: https://inayou.io/news/"
git log -1 --stat --format='%h %s' | tail -n +1
