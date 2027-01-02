# chatwork プラグイン

Claude Code から Chatwork を操作できるようにするプラグイン。

## 何ができるか

Chatwork のメッセージやタスクの確認・投稿を、Claude Code から行えるようにする。

## 使い方

### 必要なもの

- [Bun](https://bun.com/) 1.4 以上
  - クラウドセッション：標準で入っている
  - PC：利用者が入れておく

### インストール

- クラウドセッション：[claude.ai のプラグイン画面](https://claude.ai/customize/plugins)の「Add marketplace」で `Ryo-0507/claude-productivity-plugins` を追加し、`chatwork` を追加する
- PC：Claude Code で次のコマンドを実行する

  ```
  /plugin install chatwork --marketplace Ryo-0507/claude-productivity-plugins
  ```

### 認証

- 利用者が発行した Chatwork の API トークンを使う
  - クラウドセッション：クラウド環境のネットワークシークレットに登録する。トークンはセッションの外に保存され、Chatwork への通信にだけ付く
    - 登録例

      | 項目 | 値 |
      |---|---|
      | ホスト | `api.chatwork.com` |
      | ヘッダー名 | `X-ChatWorkToken` |
      | 接頭辞（Prefix） | 空にする |
      | 値 | 発行した API トークン |

  - PC：プラグインの設定で入力する。Mac ではキーチェーン、Windows では `~/.claude/.credentials.json` に保存される

### ツールのスイッチ

- 利用者がオン・オフを切り替える
  - クラウドセッション：クラウド環境の環境変数（[`.mcp.json`](.mcp.json) の `CHATWORK_ALLOW_*`）に、オンなら `true`、オフなら `false` を入れる
  - PC：プラグインの設定
- 各スイッチの対象と初期値の記載場所：[`.claude-plugin/plugin.json`](.claude-plugin/plugin.json)
- オフのツールは Claude に見せず、呼び出しも拒否する
- 参照用のツールは常に使える

## 仕様

更新・リリース・配信の流れは [MCP プラグインのリリース運用](https://github.com/Ryo-0507/claude-productivity-plugins/blob/main/CONTRIBUTING.md) に従う。

### 配布物

#### chatwork-mcp-server

- npm で公開されている [chatwork/chatwork-mcp-server](https://github.com/chatwork/chatwork-mcp-server) を、起動時に `bun install` で取得する。2 回目以降は取得済みのものを使う
- 取得するバージョンの記載場所：[`package.json`](package.json)
- 待機期間：3 日

### 検証

- バージョンの更新やプラグインの修正の PR で、配布してよいかを自動でチェックする
- 自動チェックの内容
  - chatwork-mcp-server と依存ライブラリの、npm の署名とビルド来歴の証明（provenance）の検証（`npm audit signatures`）
  - chatwork-mcp-server にビルド来歴の証明が付いていること
  - すべてのツールが、「常に使える」かスイッチのどれかに分類されていること

### 対象 OS

- Windows（x64・ARM）
- Mac（Apple Silicon・Intel）
- Linux（x64）
