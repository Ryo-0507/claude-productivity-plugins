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

## リリース

`main` にマージしただけでは、すでに使っている人に配信されない。[release-please](https://github.com/googleapis/release-please) が作るリリース PR をマージすると、タグと GitHub Release が作られ、配信される。

- リリース PR：変更のあったプラグインの `plugin.json` の `version` と `CHANGELOG.md` を更新する。タグは `chatwork--v1.0.0` の形式
- 上がるバージョン：プラグインのディレクトリを変更したコミットの種類で決まる

  | コミット | バージョン |
  |---|---|
  | `feat!:` など、`!` が付くもの | メジャー |
  | `feat:` | マイナー |
  | `fix:` `perf:` `revert:` `refactor:` `chore:` | パッチ |
  | `docs:` `test:` `ci:` `build:` `style:` | 上がらない |

- PR のタイトル：`feat:` などを付けない。付けると、リリースノートに PR のタイトルとコミットが重複して載る。Renovate の PR は自動で付くため、そのままでよい
- PR を作ったあとに同じプラグインがリリースされたとき：PR を `main` にリベースしてからマージする。しないと、リリースより古い日時のコミットがリリース PR に載らず、バージョンも上がらない
- プラグインを増やすとき：`plugin.json` に `"version": "0.0.0"` を書き、`release-please-config.json` の `packages` に加える。最初のリリースは `1.0.0` になる

## MCP プラグインのリリース運用

上流の MCP サーバーを初回の起動時に取得するプラグインに共通する、更新・リリース・配信の流れ。

```mermaid
sequenceDiagram
    participant R as Renovate / 人
    participant CK as 自動チェック
    participant RP as release-please
    actor M as メンテナー
    participant U as 利用者

    R->>CK: PR を作る（取得するバージョンとハッシュの更新・プラグイン修正）
    CK->>CK: 上流の MCP サーバーのハッシュとビルド来歴を検証し、OS ごとに起動をテスト
    CK-->>M: チェック OK
    M->>RP: 承認してマージ
    RP-->>M: リリース PR を作る
    M->>U: リリース PR をマージ → タグを作成・配信
```
