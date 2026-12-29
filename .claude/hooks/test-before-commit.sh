#!/bin/bash
# Claude Code がコミットする前にテストを実行する。終了コード 2 でコミットを止め、標準エラー出力を Claude に伝える。

cd "$CLAUDE_PROJECT_DIR" || exit 2

if ! output=$(node --test tests/plugins/*/*.test.mjs 2>&1); then
  echo "テストが失敗したため、コミットを止めました" >&2
  echo "$output" >&2
  exit 2
fi
