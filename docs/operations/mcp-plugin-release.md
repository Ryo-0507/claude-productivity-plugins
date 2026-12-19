# MCP プラグインのリリース運用

上流の MCP サーバーを同梱して配布するプラグインに共通する、更新・リリース・配信の流れ。
手順の詳細はワークフローとコードを正とし、ここには流れと「なぜそうしているか」だけを書く。

## 1. 流れ

```mermaid
sequenceDiagram
    participant R as Renovate / 人
    participant CK as 自動チェック
    actor M as メンテナー
    participant RL as リリース<br/>ワークフロー
    participant U as 利用者

    R->>CK: PR を作る（同梱バージョン更新・プラグイン修正）
    CK->>CK: zip をビルドして検証
    CK->>R: sha256 を書いた marketplace.json を PR にコミット
    M->>CK: 「Approve workflows to run」を押す
    CK-->>M: 再チェック OK
    M->>RL: 承認してマージ
    RL->>RL: ビルドし直して、sha256 が一致するか確認
    RL->>U: 一致したら Release を公開 → 配信
```

- Renovate は、上流の新バージョンが公開されてから待機期間が過ぎたものだけを PR にする
- 承認する時点で、配布する中身（sha256）が PR に書かれている。だから「承認した内容 = 配布する中身」になる
- 上流のメジャー更新は、PR を承認する前に上流のリリースノートを確認する
- 配布物は同じ入力から同じバイト列になるようにビルドする（ファイルの日時・並び順・権限を固定）。だから、PR でのビルドとマージ後のビルドで sha256 が一致する
- 一致しなければ公開しない。承認した中身と違う配布物が届くことはない
- マージから公開までの数分間は、marketplace.json が指す配布物がまだ無い。この間に更新した利用者は失敗するが、次の更新で取り直せる

## 2. 初期に設定したこと

- main にルールセットを設定し、PR 経由の変更だけを許可して、Code Owners のレビューを必須にした
- CODEOWNERS ですべてのファイルのオーナーをメンテナーにした
- Mend Renovate の GitHub App をインストールした
- Renovate の `gitIgnoredAuthors` に github-actions[bot] を入れた。自動チェックが PR にコミットしても、Renovate がその PR の更新を止めないようにするため

## 3. プラグインを追加するときにやること

共通のワークフロー（`mcp-plugin-check` と `mcp-plugin-release`）は、`plugins/*/tools/build.py` があるディレクトリをすべてプラグインとして扱う。

- `plugins/<プラグイン>/tools/build.py` に `build --out <ディレクトリ> --version <バージョン>` を作る
  - 上流の実行ファイルを検証してから、配布物の zip を作る
  - zip の一覧を `builds.json`（`name`・`description`・`file`・`sha256` の配列）に書く
  - 同じ入力から同じ zip ができるようにする（ファイルの日時・並び順・権限を固定）
- 同梱する上流のバージョンを `plugins/<プラグイン>/versions.env` に書く
  - 直前の行に `# renovate: datasource=... depName=...` を付ける
- `renovate.json` の `packageRules` に、上流の待機期間（`minimumReleaseAge`）を追加する
- `docs/plugins/` に、上流の MCP サーバー・自動チェックで確認すること・配布物の単位を書く

Release のタグは `<プラグイン>-<日付>-<コミット>` になる。
