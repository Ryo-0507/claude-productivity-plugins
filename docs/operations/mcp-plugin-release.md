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

共通のワークフロー（`mcp-plugin-check` と `mcp-plugin-release`）は、`src/ci/cli/marketplace_cli.py` の `packagers` に並べた packager をすべてプラグインとして扱う。
配布する中身のうち、このリポジトリで管理するファイルは `plugins/<プラグイン>/` に置く。ディレクトリの中身がすべて zip に入る。

- `src/ci/plugins.toml` に、同梱する MCP サーバーの `[mcp_servers.<MCP サーバー>]` と、配布先の OS ごとの `[mcp_servers.<MCP サーバー>.plugins.<OS>]` を書く
  - `version` の直前の行に `# renovate: datasource=... depName=...` を付ける
  - `src/ci/entities/plugin_settings.py` の `McpServersSetting` に、同じ名前の項目と、`from_dict` での読み込みを加える
- `src/ci/plugins/layers/plugin_layer/` に、同じディレクトリの `plugin_layer.py` にある `PluginLayer` を実装したクラスを作る
  - `build(destination)` で、上流の MCP サーバーを取得・検証し、実行ファイル・ライセンス・`.mcp.json` を `destination` に書き出す
  - 同じ入力からは同じ内容を書き出す
- `src/ci/cli/marketplace_cli.py` の `packagers` に、`LocalPluginLayer` と作った layer を渡した `LayeredPluginPackager` を、配布先の OS ごとに加える
  - `plugin.json` は `LayeredPluginPackager` が `version` を書かずに自動で加える
- `renovate.json` の `packageRules` に、上流の待機期間（`minimumReleaseAge`）を追加する
- `docs/plugins/` に、上流の MCP サーバー・自動チェックで確認すること・配布物の単位を書く
- 手元で `src/ci` ディレクトリに移り、`python3 -m cli.marketplace_cli update --repo <owner/repo>` を実行して、ビルドできることを確かめる（先に `pip install -r requirements.txt` と `gh auth login`）
  - zip は `dist/` にできる
  - 中身が変わると `.claude-plugin/marketplace.json` も書き換わる。PR では自動チェックが書き換えるので、手元の変更はコミットせずに戻す

## 3. src/ci のディレクトリ構成

clients・packagers・layers は、interface と実装クラスを組にする。
役割のディレクトリ（クラス名の最後の単語を複数形にしたもの）の中に interface ごとのディレクトリを切り、interface とその実装クラスだけを置く。
interface は役割の名前（ディレクトリ名と同じ。例：`ReleaseClient`）にし、実装は何で実現するかを前に付けた名前（例：`GithubReleasesClient`）にする。ファイル名はクラス名を snake_case にしたものにする。
実装は `src/ci/cli/` で組み立てて（手動 DI）、service やほかの実装には interface の型で渡す。
docstring は interface のクラスとメソッドに書く。実装のクラスには、何で実現するかと実装に固有の振る舞いだけを書き、interface のメソッドを実装したところには書かない。実装の `__init__`・private メソッド・モジュールの関数には書く。

| ディレクトリ | 置くもの |
|---|---|
| `src/ci/entities/` | データを表す型。設定ファイルに対応する型（`Marketplace`, `PluginSettings`）は、そのファイルの読み書きも持つ |
| `src/ci/services/` | 〜Service。処理の流れを書き、client・packager を interface 越しに使う。1 ユースケースにつき 1 クラスとし、公開メソッドは引数なしの `run()` だけにする。部品も入力もコンストラクタで受け取る。ほかの service は使わない。interface は作らない |
| `src/ci/clients/<interface>/` | 〜Client。外の仕組み（GitHub Release）とのやり取り |
| `src/ci/plugins/packagers/<interface>/` | 〜Packager。プラグイン 1 つ分の zip を作る |
| `src/ci/plugins/layers/<interface>/` | 〜Layer。プラグインの中身を取得元ごとに書き出す。同梱する MCP サーバーを 1 つ足すと 1 つ増える |
| `src/ci/plugins.toml` | ビルドとリリースの設定。同梱する上流のバージョン、プラグインの名前・説明、入出力のパス |
| `src/ci/cli/` | 〜Cli。引数を読み、実装を組み立てて service に渡す |
