# MCP プラグインのリリース運用

上流の MCP サーバーを同梱して配布するプラグインに共通する、更新・リリース・配信の流れ。
手順の詳細はワークフローとコードを正とし、ここには流れと「なぜそうしているか」だけを書く。

## 1. 上流の更新を取り込む

```mermaid
sequenceDiagram
    participant UP as 上流の MCP サーバー<br/>公式 Release
    participant R as Renovate
    participant CK as 自動チェック
    participant MAIN as main

    UP->>R: 新バージョン公開（待機期間が過ぎたら検知）
    R->>CK: 同梱バージョンを上げる PR を作る
    CK-->>R: 検証OK
    R->>MAIN: 自動マージ
```

## 2. リリースして配信する

```mermaid
sequenceDiagram
    participant MAIN as main
    participant RL as リリース<br/>ワークフロー
    actor M as メンテナー
    actor U as 利用者

    MAIN->>RL: plugins/<プラグイン>/ の変更
    RL->>RL: 配布物を作って Release に公開
    RL->>M: marketplace.json 更新 PR
    Note over RL,M: 同じプラグインの古い更新 PR は自動で閉じる
    M->>MAIN: 確認して承認・マージ
    MAIN-->>U: 配信（自動更新 ON の人）
```

人が判断するのは、marketplace.json 更新 PR の承認の 1 か所だけ。
上流のメジャー更新もここで確認する（PR の差分リンクに加えて、上流のリリースノートを見る）。

## 3. 初期に設定したこと

コードに現れない設定。

- Settings > Actions > General で「Allow GitHub Actions to create and approve pull requests」を有効にした
- Mend Renovate の GitHub App をインストールした
- main にルールセットを設定し、PR 経由の変更だけを許可して、Code Owners のレビューを必須にした
- CODEOWNERS で `plugins/<プラグイン>/` だけオーナーなしにした。これで Renovate の PR は自動マージでき、marketplace.json などそれ以外の変更には承認が必要になる

## 4. プラグインごとに決めること

- 上流の MCP サーバーと、同梱バージョンの記載場所
- Renovate の待機期間
- 自動チェックで何を確認するか
- 配布物の単位（OS 別など）
