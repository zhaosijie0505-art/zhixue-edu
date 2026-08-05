#!/usr/bin/env bash
# 把人教版理科四科电子课本作为「教材」入库到对应 scope（国内 · 数学/物理/化学/生物）。
# 幂等：已存在同名文件自动跳过，可反复运行。
set -euo pipefail

API="${API:-http://localhost:8002}"
ROOT="${ROOT:-./高中全科电子课本}"   # 电子课本根目录，可用 ROOT=/path/to/books 覆盖
LOGIN_USER="${LOGIN_USER:-teacher}"
LOGIN_PASS="${LOGIN_PASS:-teacher123}"
CURRICULUM="domestic"

# 学科目录 → subject id
MAP=(
  "高中数学/人教版(A版):math"
  "高中物理/人教版:physics"
  "高中化学/人教版:chemistry"
  "高中生物/人教版:biology"
)

echo "登录 $API ..."
TOKEN=$(curl -s -X POST "$API/api/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  --data-urlencode "username=$LOGIN_USER" --data-urlencode "password=$LOGIN_PASS" \
  | python3 -c "import sys,json;print(json.load(sys.stdin)['access_token'])")
[ -n "$TOKEN" ] || { echo "登录失败"; exit 1; }
auth="Authorization: Bearer $TOKEN"

for pair in "${MAP[@]}"; do
  dir="${pair%%:*}"; sid="${pair##*:}"
  full="$ROOT/$dir"
  echo ""
  echo "=== $dir -> subject=$sid ==="
  [ -d "$full" ] || { echo "  [skip] 目录不存在"; continue; }

  # 该 scope 下已入库的文件名
  existing=$(curl -s "$API/api/docs?doc_type=teaching&curriculum=$CURRICULUM&subject=$sid" -H "$auth" \
    | python3 -c "import sys,json;[print(d['filename']) for d in json.load(sys.stdin)]" 2>/dev/null || true)

  while IFS= read -r -d '' f; do
    name="$(basename "$f")"
    if printf '%s\n' "$existing" | grep -Fxq "$name"; then
      echo "  [skip] 已存在：$name"; continue
    fi
    echo "  [up]   $name"
    curl -s -X POST "$API/api/docs/upload" -H "$auth" \
      -F "file=@${f}" -F "doc_type=teaching" \
      -F "curriculum=$CURRICULUM" -F "subject=$sid" \
      -o /dev/null -w "         %{http_code}  %{size_upload} bytes"$'\n'
  done < <(find "$full" -iname "*.pdf" -print0)
done

echo ""
echo "完成。各 scope 当前数量："
for pair in "${MAP[@]}"; do
  sid="${pair##*:}"
  n=$(curl -s "$API/api/docs?doc_type=teaching&curriculum=$CURRICULUM&subject=$sid" -H "$auth" \
    | python3 -c "import sys,json;print(len(json.load(sys.stdin)))")
  echo "  domestic/$sid : $n"
done
