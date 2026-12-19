# github-readonly プラグイン

Claude Code から GitHub を**参照だけ**できるようにするプラグイン。
更新・リリース・配信の流れは [MCP プラグインのリリース運用](../../operations/mcp-plugin-release.md) に従う。
ここにはこのプラグイン固有の「なぜ」だけを書き、実装はコードを正とする。

## 目的

非エンジニアが、内容を理解しないまま `git push` などの実行を許可して、意図しない変更を push してしまう事故を防ぎつつ、GitHub のコードを参照・質問できるようにする。

制約：PAT を使わない / Docker なし / 利用者にターミナル操作をさせない / Windows と Mac の両方で動く

## 構成

### 認証

- github-mcp-server に組み込まれた OAuth で、初回にブラウザからログインする
- PAT は使わない

### github-mcp-server（主な防御）

- `--read-only` で起動し、書き込み用のツールをそもそも提供しない
- OAuth の `repo` スコープは読み書きが一体なので、トークンの権限では書き込みを止められない

### Skill

- GitHub の参照には github-mcp-server を使うよう Claude に指示する
- `git push`・`gh`・`curl` などで直接アクセスさせない
- 書き込みを頼まれたら断らせる

### hooks（補助）

- Skill をすり抜けて `git push` や `gh` を実行しようとしたら、実行前にブロックする
- コマンドの書き方次第ですり抜けられるガードレールで、完全な防御ではない

## リリース運用での固有の値

### 上流の MCP サーバー

- [github/github-mcp-server](https://github.com/github/github-mcp-server)
- 同梱バージョンの記載場所：`plugins/github-readonly/versions.env`
- 待機期間：3 日

### 自動チェック

- 公式のチェックサムとの照合
- ビルド来歴の証明（attestation）の検証
- 読み取り専用モードで、書き込み用のツールが 0 個であること

### 配布物

- OS 別の zip
  - Windows
  - Mac Apple Silicon
  - Mac Intel
- リポジトリに置くと全 OS 分が全員に複製されて無駄に容量を使うため、Release に置く
