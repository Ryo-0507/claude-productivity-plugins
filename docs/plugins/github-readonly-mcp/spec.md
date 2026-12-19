# github-readonly プラグイン

Claude Code から GitHub を**参照だけ**できるようにするプラグイン。
更新・リリース・配信の流れは [MCP プラグインのリリース運用](../../operations/mcp-plugin-release.md) に従う。
ここにはこのプラグイン固有の「なぜ」だけを書き、実装はコードを正とする。

## 目的

非エンジニアが、内容を理解しないまま `git push` などの実行を許可して、意図しない変更を push してしまう事故を防ぎつつ、GitHub のコードを参照・質問できるようにする。

制約：PAT を使わない / Docker なし / 利用者にターミナル操作をさせない / Windows と Mac の両方で動く

## 構成

```mermaid
flowchart LR
  subgraph PC["利用者の PC（Claude Code）"]
    Skill["Skill<br/>GitHub 参照は MCP を使うよう指示"]
    Hooks["hooks<br/>git push / gh をブロック"]
    MCP["github-mcp-server<br/>読み取り専用モード"]
  end
  MCP -- "OAuth（ブラウザでログイン）" --> GitHub[(GitHub)]
  Hooks -. "迂回経路を遮断" .-> GitHub
```

書き込みは 2 段構えで防ぐ。

- **主な防御**：github-mcp-server の `--read-only`。書き込み用のツールがそもそも提供されない
- **補助**：hooks。コマンドの書き方次第ですり抜けられるガードレールで、完全な防御ではない

OAuth の `repo` スコープは読み書きが一体なので、トークンの権限では書き込みを止められない。だからこの 2 つで止めている。

## リリース運用での固有の値

| 項目 | 値 |
| --- | --- |
| 上流の MCP サーバー | github/github-mcp-server |
| 同梱バージョンの記載場所 | `plugins/github-readonly/versions.env` |
| 待機期間 | 3 日 |
| 自動チェック | 公式のチェックサムとビルド来歴の証明（attestation）の検証、読み取り専用モードで書き込みツールが 0 個であること |
| 配布物 | OS 別の zip（Windows / Mac Apple Silicon / Mac Intel）。リポジトリに置くと全 OS 分が全員に複製されるため、Release に置く |

## 初期設定（コードに現れないもの）

組織の非公開リポジトリを参照するには、組織のオーナーが github-mcp-server の OAuth アプリを承認する必要がある。
承認すると組織のメンバーが `repo` スコープを渡せるようになるため、組織のセキュリティ担当と相談して判断する。
SAML SSO を使う組織では、メンバーごとにトークンの SSO 承認も必要。
