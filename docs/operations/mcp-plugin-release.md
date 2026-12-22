# MCP プラグインのリリース運用

上流の MCP サーバーを同梱して配布するプラグインに共通する、更新・リリース・配信の流れ。

## 1. 流れ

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

## 2. プラグインを追加するときにやること

共通のワークフロー（`mcp-plugin-check` と `mcp-plugin-release`）は、`tools/cli/marketplace_cli.py` の `packagers` に並べた packager をすべてプラグインとして扱う。
配布する中身は `plugins/<プラグイン>/` に置く。

- `tools/plugins/packagers/plugin_packager/<プラグイン>_packager.py` に、同じディレクトリの `plugin_packager.py` にある `PluginPackager` を実装したクラスを 1 つ作る
  - 使う client や repository は、interface の型でコンストラクタから受け取る
  - `package(out_dir)` で、上流の実行ファイルを検証してから配布物の zip を作り、`PluginBuild` のリストを返す
  - zip は `PluginZipRepository` の `save` で保存する
    - 同じ入力から同じ zip になるよう、ファイルの日時・並び順・権限を固定して書き出す
    - `plugin.json` は `version` を書かずに自動で加わる
  - 上流のリリースの取得は `McpServerReleaseClient` を、MCP サーバーのツール一覧の取得は `McpServerClient` を使う
- `tools/cli/marketplace_cli.py` の `packagers` のリストに、作った packager を実装を渡して組み立てて加える
- 同梱する上流のバージョンを `tools/plugins/versions/<プラグイン>.env` に書く
  - 直前の行に `# renovate: datasource=... depName=...` を付ける
- `renovate.json` の `packageRules` に、上流の待機期間（`minimumReleaseAge`）を追加する
- `docs/plugins/` に、上流の MCP サーバー・自動チェックで確認すること・配布物の単位を書く
- 手元で `tools` ディレクトリに移り、`python3 -m cli.marketplace_cli build --skip-attestations` を実行して、ビルドできることを確かめる（先に `pip install -r requirements.txt`）

## 3. tools のディレクトリ構成

services 以外は、interface と実装クラスを組にする。
役割のディレクトリ（クラス名の最後の単語を複数形にしたもの）の中に interface ごとのディレクトリを切り、interface とその実装クラスだけを置く。
interface は役割の名前（ディレクトリ名と同じ。例：`MarketplaceRepository`）にし、実装は何で実現するかを前に付けた名前（例：`JsonMarketplaceRepository`）にする。ファイル名はクラス名を snake_case にしたものにする。
実装は `tools/cli/` で組み立てて（手動 DI）、service やほかの実装には interface の型で渡す。
docstring は interface のクラスとメソッドに書く。実装のクラスには、何で実現するかと実装に固有の振る舞いだけを書き、interface のメソッドを実装したところには書かない。実装の `__init__`・private メソッド・モジュールの関数には書く。

| ディレクトリ | 置くもの |
|---|---|
| `tools/entities/` | データの入れ物（`PluginBuild`, `PluginFile`, `Platform`） |
| `tools/services/` | 〜Service。処理の流れを書き、client・repository・packager を interface 越しに使う。1 ユースケースにつき 1 クラスとし、公開メソッドは引数なしの `execute()` だけにする。部品も入力もコンストラクタで受け取る。ほかの service は使わない。interface は作らない |
| `tools/repositories/<interface>/` | 〜Repository。自分たちのデータの読み書き（`marketplace.json`、配布する zip） |
| `tools/clients/<interface>/` | 〜Client。外の仕組み（GitHub Release、上流のリリース、MCP サーバー）とのやり取り |
| `tools/plugins/packagers/<interface>/` | 〜Packager。プラグインを 1 つ足すと 1 つ増える |
| `tools/plugins/versions/` | 同梱する上流のバージョン。プラグインごとに 1 ファイル |
| `tools/cli/` | 〜Cli。引数を読み、実装を組み立てて service に渡す |
