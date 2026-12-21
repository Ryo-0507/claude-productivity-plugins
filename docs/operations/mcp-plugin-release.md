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

共通のワークフロー（`mcp-plugin-check` と `mcp-plugin-release`）は、`tools/plugins/*/build.py` があるディレクトリをすべてプラグインとして扱う。
配布する中身は `plugins/<プラグイン>/` に、ビルドに使うものは `tools/plugins/<プラグイン>/` に、同じディレクトリ名で置く。

- `tools/plugins/<プラグイン>/build.py` に、`tools/interfaces/plugin_builder.py` の `IPluginBuilder` を実装したクラスを 1 つ作る
  - 引数なしでインスタンスを作れるようにする（`tools/marketplace.py` が引数なしで作り、`build(out_dir, verify_attestations)` を呼ぶ）
  - 上流の実行ファイルを検証してから、配布物の zip を作る
  - zip は `tools/plugin_zip.py` の `write_plugin_zip` で書き出し、返ってきた `PluginBuild` のリストを返す
    - 同じ入力から同じ zip になるよう、ファイルの日時・並び順・権限を固定して書き出す
    - `plugin.json` は `version` を書かずに自動で加わる
- 同梱する上流のバージョンを `tools/plugins/<プラグイン>/versions.env` に書く
  - 直前の行に `# renovate: datasource=... depName=...` を付ける
- `renovate.json` の `packageRules` に、上流の待機期間（`minimumReleaseAge`）を追加する
- `docs/plugins/` に、上流の MCP サーバー・自動チェックで確認すること・配布物の単位を書く
- 手元で `python3 tools/marketplace.py build --skip-attestations` を実行し、ビルドできることを確かめる（先に `pip install -r requirements.txt`）
