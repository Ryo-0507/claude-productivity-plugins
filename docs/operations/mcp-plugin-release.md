# MCP プラグインのリリース運用

上流の MCP サーバーを同梱して配布するプラグインに共通する、更新・リリース・配信の流れ。

## 流れ

```mermaid
sequenceDiagram
    participant R as Renovate / 人
    participant CK as 自動チェック
    actor M as メンテナー
    participant RL as リリース<br/>ワークフロー
    participant U as 利用者

    R->>CK: PR を作る（同梱バージョン更新・プラグイン修正）
    CK->>CK: 上流の MCP サーバーを同梱したプラグインの zip をビルドして検証
    CK->>R: sha256 が変わったプラグインを新しいタグに向けた marketplace.json を PR にコミット
    M->>CK: 「Approve workflows to run」を押す
    CK-->>M: 再チェック OK
    M->>RL: 承認してマージ
    RL->>RL: プラグインの zip をビルドし直し、sha256 が marketplace.json と一致するか確認
    RL->>U: 一致したら未公開のタグの Release を公開 → 配信
```
