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

## 3. プラグインごとに決めること

- 上流の MCP サーバーと、同梱バージョンの記載場所
- Renovate の待機期間
- 自動チェックで何を確認するか
- 配布物の単位（OS 別など）
