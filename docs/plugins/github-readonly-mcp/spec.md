# github-readonly プラグイン

Claude Code から GitHub を**参照だけ**できるようにするプラグイン。
更新・リリース・配信の流れは [MCP プラグインのリリース運用](../../operations/mcp-plugin-release.md) に従う。

## 目的

非エンジニアが、内容を理解しないまま `git push` などの実行を許可して、意図しない変更を push してしまう事故を防ぎつつ、GitHub のコードを参照・質問できるようにする。

## 配布物

### github-mcp-server

- [github/github-mcp-server](https://github.com/github/github-mcp-server) を同梱する
- 同梱バージョンの記載場所：`src/ci/plugins/plugins.toml`
- 待機期間：3 日
- 認証は、github-mcp-server に組み込まれた OAuth を使う。初回にブラウザからログインする。PAT は使わない
- `--read-only` で起動し、書き込み用のツールをそもそも提供しない（主な防御）
  - OAuth の `repo` スコープは読み書きが一体なので、トークンの権限では書き込みを止められない

### skills

#### github-access

- GitHub の参照には github-mcp-server を使うよう Claude に指示する
- `git push`・`gh`・`curl` などで直接アクセスさせない
- 書き込みを頼まれたら断らせる

### hooks

- Skill をすり抜けて `git push` や `gh` を実行しようとしたら、実行前にブロックする
- コマンドの書き方次第ですり抜けられるガードレールで、完全な防御ではない

## ビルドと検証

### src/ci/plugins/layers/plugin_layer/github_mcp_server_plugin_layer.py

- github-mcp-server を取得して配布物に加え、配布してよいかを自動でチェックする
- 自動チェックの内容
  - 公式のチェックサムとの照合
  - ビルド来歴の証明（attestation）の検証
  - 読み取り専用モードで、書き込み用のツールが 0 個であること

## 対象 OS

- Windows
- Mac Apple Silicon
- Mac Intel
