# chatwork プラグイン

Claude Code から Chatwork を操作できるようにするプラグイン。
更新・リリース・配信の流れは [MCP プラグインのリリース運用](../../operations/mcp-plugin-release.md) に従う。

## 目的

Chatwork のメッセージやタスクの確認・投稿を、Claude Code から行えるようにする。使わせる操作の範囲は、利用者が自分で選べるようにする。

## 配布物

### chatwork-mcp-server

- [chatwork/chatwork-mcp-server](https://github.com/chatwork/chatwork-mcp-server) を同梱する
- 同梱バージョンの記載場所：`src/ci/plugins.toml`
- 待機期間：3 日
- 認証は、利用者が発行した Chatwork の API トークンを使う。プラグインを有効にするときに入力してもらう
  - トークンは Claude Code の認証情報の保存先に入り、`settings.json` には残らない

### Node.js

- chatwork-mcp-server の実行に使う Node.js の LTS を同梱する
  - 利用者の PC に Node.js がなくても、プロジェクトごとにバージョンが違っても、同じように動かすため
- 同梱バージョンの記載場所：`src/ci/plugins.toml`
- 待機期間：3 日

### ツールのスイッチ

- 利用者がプラグインの設定でオン・オフを切り替える
- オフのツールは Claude に見せず、呼び出しも拒否する
- 参照用のツールは常に使える

| スイッチ | 初期値 |
|---|---|
| メッセージの投稿・編集 | オン |
| タスクの作成・完了 | オン |
| 既読・未読の変更 | オン |
| ルーム・メンバー・招待リンク・コンタクトの管理 | オフ |
| メッセージ・ルーム・招待リンクの削除、ルームの退席 | オフ |

## ビルドと検証

- chatwork-mcp-server と Node.js を取得して配布物に加え、配布してよいかを自動でチェックする
- 自動チェックの内容
  - 公式のチェックサムとの照合
  - chatwork-mcp-server のビルド来歴の証明（provenance）の検証
  - すべてのツールが、「常に使える」かスイッチのどれかに分類されていること

## 対象 OS

- Windows
- Mac Apple Silicon
- Mac Intel
