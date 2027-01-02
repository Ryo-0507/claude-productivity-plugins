# コントリビューションガイド

## 開発

[Bun](https://bun.com/) 1.4 以上を使う。

```sh
bun install        # 型チェックとテストに使うライブラリを入れる
bun run typecheck  # 型をチェックする
bun run test       # すべてのプラグインをテストする
```

Claude Code がコミットするときは、型チェックとテストが自動で実行され、失敗するとコミットが止まる。

## 依存ライブラリの更新

Renovate が PR を作る。利用者に配るものは、公開から 3 日経ったバージョンだけを対象にする。

- 直接使うもの：新しいバージョンが出るたびに更新する
- 間接的に使うもの：週に 1 回、`bun.lock` を作り直してまとめて更新する

## MCP プラグインのリリース運用

上流の MCP サーバーを初回の起動時に取得するプラグインに共通する、更新・リリース・配信の流れ。

```mermaid
sequenceDiagram
    participant R as Renovate / 人
    participant CK as 自動チェック
    actor M as メンテナー
    participant U as 利用者

    R->>CK: PR を作る（取得するバージョンとハッシュの更新・プラグイン修正）
    CK->>CK: 上流の MCP サーバーのハッシュとビルド来歴を検証し、OS ごとに起動をテスト
    CK-->>M: チェック OK
    M->>U: 承認してマージ → 配信
```
