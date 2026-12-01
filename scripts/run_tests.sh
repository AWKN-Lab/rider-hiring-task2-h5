#!/usr/bin/env bash
# 一条命令跑完全部测试：单元测试 + Playwright E2E（含截图与验证记录所需输出）
# 用法：bash scripts/run_tests.sh
set -euo pipefail
cd "$(dirname "$0")/.."

PY=python3
if [ -x .venv/bin/python ]; then PY=.venv/bin/python; fi

# 依赖自举：当前解释器缺 fastapi/playwright/pytest 时自动建 venv 安装
if ! "$PY" -c "import fastapi, playwright, pytest" >/dev/null 2>&1; then
  echo "== 0/3 首次运行：创建 .venv 并安装依赖 =="
  [ -x .venv/bin/python ] || "$PY" -m venv .venv
  .venv/bin/pip install -q -r requirements.txt
  PY=.venv/bin/python
fi
export PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-/root/.cache/ms-playwright}"
PORT="${PORT:-8078}"

echo "== 1/3 启动被测服务（H5 + mock API，端口 $PORT）=="
"$PY" -m uvicorn app.main:app --host 127.0.0.1 --port "$PORT" >/tmp/task2_server.log 2>&1 &
SERVER_PID=$!
trap 'kill $SERVER_PID 2>/dev/null || true' EXIT

for i in $(seq 1 30); do
  if curl -sf "http://127.0.0.1:$PORT/api/v1/healthz" >/dev/null; then break; fi
  sleep 0.5
done
curl -sf "http://127.0.0.1:$PORT/api/v1/healthz" >/dev/null || { echo "服务启动失败"; cat /tmp/task2_server.log; exit 2; }
echo "服务就绪：http://127.0.0.1:$PORT"

echo
echo "== 2/3 单元测试（后端逻辑）=="
"$PY" -m unittest discover -s tests -p "test_unit*.py" -v

echo
echo "== 3/3 E2E 测试（Playwright）=="
"$PY" -m pytest tests/test_e2e.py -v --tb=short

echo
echo "全部通过。截图见 docs/screenshots/"
