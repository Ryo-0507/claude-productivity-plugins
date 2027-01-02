# github-readonly プラグイン

Claude Code から GitHub を**参照だけ**できるようにするプラグイン。

## 何ができるか

非エンジニアが、内容を理解しないまま `git push` などの実行を許可して、意図しない変更を push してしまう事故を防ぎつつ、GitHub のコードを参照・質問できるようにする。

## 使い方

### インストール

- PC：Claude Code で次のコマンドを実行する

  ```
  /plugin install github-readonly --marketplace Ryo-0507/claude-productivity-plugins
  ```

### 認証

- 初回にブラウザから GitHub にログインする（github-mcp-server に組み込まれた OAuth を使う）
- PAT は使わない
- クラウドセッションではログインできない。ログイン後の戻り先がセッションの中の `localhost` になり、利用者のブラウザから届かないため

## 仕様

更新・リリース・配信の流れは [MCP プラグインのリリース運用](https://github.com/Ryo-0507/claude-productivity-plugins/blob/main/CONTRIBUTING.md) に従う。

### 配布物

#### github-mcp-server

- [github/github-mcp-server](https://github.com/github/github-mcp-server) の公式リリースを、初回の起動時に取得する。2 回目以降は取得済みのものを使う
- 取得するバージョンの記載場所：[`bootstrap/assets.txt`](bootstrap/assets.txt)
- 待機期間：3 日
- `--read-only` で起動し、書き込み用のツールをそもそも提供しない（主な防御）
  - OAuth の `repo` スコープは読み書きが一体なので、トークンの権限では書き込みを止められない
- そのほかの起動オプション
  - `--toolsets`：上流の既定値が変わっても、ツールが増えないようにする
  - `--oauth-scopes`：権限が足りないツールを隠す
  - `--lockdown-mode`：push 権限のない人が書いたイシューやコメントを隠す（プロンプトインジェクション対策）

#### skills/github-access

- GitHub の参照には github-mcp-server を使うよう Claude に指示する
- `git push`・`gh`・`curl` などで直接アクセスさせない
- 書き込みを頼まれたら断らせる

#### hooks

- Skill をすり抜けて `git push` や `gh` を実行しようとしたら、実行前にブロックする
- コマンドの書き方次第ですり抜けられるガードレールで、完全な防御ではない

### 起動と検証

パスはリポジトリのルートから書く。

- `plugins/github-readonly/bootstrap`
  - OS に合う github-mcp-server を取得し、`assets.txt` の sha256 と一致したときだけ起動する
- `.github/workflows/mcp-plugin-check.yml`
  - `assets.txt` の各ファイルの、ビルド来歴の証明（attestation）を検証する
- `tests/plugins/github-readonly/start.test.ts`
  - 対象 OS で `assets.txt` のファイルを取得して起動し、ハッシュが一致することと、書き込み用のツールが 0 個であることを確かめる

### 対象 OS

- Windows（x64・ARM）
- Mac（Apple Silicon・Intel）
- Linux（x64）
