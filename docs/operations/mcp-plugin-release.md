# MCP プラグインのリリース運用

上流の MCP サーバーを同梱して配布するプラグインに共通する、更新・リリース・配信の流れ。
手順の詳細はワークフローとコードを正とし、ここには流れと「なぜそうしているか」だけを書く。

## 1. PR で配布物を確定させる

```mermaid
sequenceDiagram
    participant UP as 上流の MCP サーバー<br/>公式 Release
    participant R as Renovate
    participant CK as 自動チェック
    actor M as メンテナー
    participant MAIN as main

    UP->>R: 新バージョン公開（待機期間が過ぎたら検知）
    R->>CK: 同梱バージョンを上げる PR を作る
    Note over R,CK: プラグインを直す PR を人が作ったときも同じ
    CK->>CK: 配布物をビルドして検証
    CK->>CK: 配布物の sha256 を marketplace.json に書き、PR にコミット
    M->>MAIN: 確認して承認・マージ
```

- 承認する時点で、配布する中身（sha256）が PR に書かれている。だから「承認した内容 = 配布する中身」になる
- 上流のメジャー更新は、PR を承認する前に上流のリリースノートを確認する

## 2. リリースして配信する

```mermaid
sequenceDiagram
    participant MAIN as main
    participant RL as リリース<br/>ワークフロー
    participant REL as Release
    actor U as 利用者

    MAIN->>RL: マージされた
    RL->>RL: marketplace.json のバージョンでビルドし直す
    RL->>RL: sha256 が marketplace.json と一致するか確認
    RL->>REL: 一致したら配布物を公開
    U->>REL: 自動更新 ON なら、新しい配布物を取得
```

- 配布物は同じ入力から同じバイト列になるようにビルドする（ファイルの日時・並び順・権限を固定）。だから、PR でのビルドとマージ後のビルドで sha256 が一致する
- 一致しなければ公開しない。承認した中身と違う配布物が届くことはない
- マージから公開までの数分間は、marketplace.json が指す配布物がまだ無い。この間に更新した利用者は失敗するが、次の更新で取り直せる

## 3. 初期に設定したこと

- main にルールセットを設定し、PR 経由の変更だけを許可して、Code Owners のレビューを必須にした
- CODEOWNERS ですべてのファイルのオーナーをメンテナーにした
- Mend Renovate の GitHub App をインストールした
- Renovate の `gitIgnoredAuthors` に github-actions[bot] を入れた。自動チェックが PR にコミットしても、Renovate がその PR の更新を止めないようにするため

## 4. プラグインごとに決めること

- 上流の MCP サーバーと、同梱バージョンの記載場所
- Renovate の待機期間
- 自動チェックで何を確認するか
- 配布物の単位（OS 別など）
