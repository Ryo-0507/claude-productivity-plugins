# discord-extension プラグイン

Claude Code から使える Discord の機能を増やすプラグイン。

## 何ができるか

公式の [Discord プラグイン](https://github.com/anthropics/claude-plugins-official/tree/main/external_plugins/discord)にない機能を補う。

## 使い方

### 必要なもの

- [Bun](https://bun.com/) 1.4 以上
  - クラウドセッション：標準で入っている
  - PC：利用者が入れておく
- Discord の Bot
  - 使いたいサーバーに参加させる
  - サーバーでの権限：「チャンネルを見る」「メッセージ履歴を読む」
  - [Developer Portal](https://discord.com/developers/applications) の設定：Message Content Intent をオンにする

### インストール

- クラウドセッション：[claude.ai のプラグイン画面](https://claude.ai/customize/plugins)の「Add marketplace」で `Ryo-0507/claude-productivity-plugins` を追加し、`discord-extension` を追加する
- PC：Claude Code で次のコマンドを実行する

  ```
  /plugin install discord-extension --marketplace Ryo-0507/claude-productivity-plugins
  ```

### 認証

- Bot のトークンを使う。公式プラグインと同じ Bot でよい
  - クラウドセッション：クラウド環境のネットワークシークレットに登録する。トークンはセッションの外に保存され、Discord への通信にだけ付く
    - 登録例

      | 項目 | 値 |
      |---|---|
      | ホスト | `discord.com` |
      | ヘッダー名 | `Authorization` |
      | 接頭辞（Prefix） | `Bot` |
      | 値 | Bot のトークン |

  - PC：プラグインの設定で入力する。Mac ではキーチェーン、Windows では `~/.claude/.credentials.json` に保存される

## 仕様

### ツール

| ツール | 内容 |
|---|---|
| `search_messages` | メッセージを検索し、本文・投稿者・日時・メッセージへのリンクを返す |
| `list_channels` | Bot が参加しているサーバーとチャンネルの一覧を返す（検索の絞り込みに使う） |
| `search_members` | 名前からメンバーを探す（投稿者の絞り込みに使う） |

### 検索

- Discord 公式の [Search Guild Messages](https://docs.discord.com/developers/resources/message#search-guild-messages) API を使う
- 絞り込み：キーワード、チャンネル、投稿者、期間、添付ファイルやリンクの有無
- 並び順：新しい順（初期値）、古い順、関連度順
- 1 回に返すのは最大 25 件。続きはページを送って取得する
- 対象はサーバー内のメッセージだけで、DM は検索できない
- Discord 側で検索の準備中や回数制限中のときは、指定された秒数だけ待って再試行する

### 配布物

#### MCP サーバー

- このプラグインに含まれる自作のサーバー
- 依存ライブラリは、起動時に `bun install` で npm から取得する。2 回目以降は取得済みのものを使う
- 依存ライブラリのバージョンの記載場所：[`package.json`](package.json)
- 待機期間：3 日

### 更新と配信

- MCP サーバーの変更は人が、依存ライブラリの更新は Renovate が PR を作る
- 自動チェックを通った PR を、メンテナーが承認してマージすると利用者に配信される

### 検証

- バージョンの更新やプラグインの修正の PR で、配布してよいかを自動でチェックする
- 自動チェックの内容
  - 起動して、「ツール」の表にあるツールだけが提供されること
  - 検索条件が Discord の API に正しく渡ること（模擬の API を使う）

### 対象 OS

- Windows（x64・ARM）
- Mac（Apple Silicon・Intel）
- Linux（x64）
