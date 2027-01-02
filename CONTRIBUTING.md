# コントリビューションガイド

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
