#!/bin/bash
# Claude Code がコミットする前に型チェックとテストを実行する。終了コード 2 でコミットを止め、標準エラー出力を Claude に伝える。

cd "$CLAUDE_PROJECT_DIR" || exit 2

if ! output=$(bun install --frozen-lockfile 2>&1 && bun run typecheck 2>&1 && bun run test 2>&1); then
  echo "型チェックかテストが失敗したため、コミットを止めました" >&2
  echo "$output" >&2
  exit 2
fi
