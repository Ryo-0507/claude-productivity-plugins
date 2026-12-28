#!/bin/bash
# Claude Code がコミットする前にテストを実行する。終了コード 2 でコミットを止め、標準エラー出力を Claude に伝える。

cd "$CLAUDE_PROJECT_DIR" || exit 2

python=.venv/bin/python
[ -x "$python" ] || python=python3

if ! "$python" -c "import mcp, pytest" 2>/dev/null; then
  echo "テスト用のライブラリがないため、コミットを止めました。python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt を実行してください" >&2
  exit 2
fi

if ! output=$("$python" -m pytest -q 2>&1); then
  echo "テストが失敗したため、コミットを止めました" >&2
  echo "$output" >&2
  exit 2
fi
