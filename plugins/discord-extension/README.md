# discord-extension プラグイン

Claude Code から使える Discord の機能を増やすプラグイン。

## 何ができるか

Discord のメッセージの検索・閲覧・投稿を、Claude Code から行えるようにする。公式の [Discord プラグイン](https://github.com/anthropics/claude-plugins-official/tree/main/external_plugins/discord)がなくても使える。

## 使い方

### 必要なもの

- [Bun](https://bun.com/) 1.4 以上
  - クラウドセッション：標準で入っている
  - PC：利用者が入れておく
- Discord の Bot
  - 使いたいサーバーに参加させる
  - サーバーでの権限：「チャンネルを見る」「メッセージ履歴を読む」
  - 投稿するなら追加する権限：「メッセージを送信」「スレッドでメッセージを送信」「公開スレッドの作成」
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

### ツールのスイッチ

- 利用者がオン・オフを切り替える
  - クラウドセッション：クラウド環境の環境変数に、オンなら `true`、オフなら `false` を入れる
  - PC：プラグインの設定

| スイッチ | 環境変数 | 初期値 |
|---|---|---|
| 投稿・編集 | `DISCORD_ALLOW_POST` | オン |
| 削除 | `DISCORD_ALLOW_DELETE` | オフ |

- オフのツールは Claude に見せず、呼び出しも拒否する
- 参照用のツールは常に使える

## 仕様

### ツール

| ツール | スイッチ | 内容 |
|---|---|---|
| `search_messages` | 常に使える | メッセージを検索し、本文・投稿者・日時・メッセージへのリンクを返す |
| `read_messages` | 常に使える | チャンネルやスレッドの新しいメッセージ、または指定したメッセージの前後を返す |
| `list_channels` | 常に使える | Bot が参加しているサーバーとチャンネルの一覧を返す |
| `search_members` | 常に使える | 名前からメンバーを探す（投稿者の絞り込みやメンションに使う） |
| `post_message` | 投稿・編集 | チャンネルやスレッドに投稿する。既存のメッセージへの返信もできる |
| `edit_message` | 投稿・編集 | Bot が投稿したメッセージの本文を書き換える |
| `create_thread` | 投稿・編集 | メッセージからスレッドを作る。フォーラムでは新しい投稿を作る |
| `delete_message` | 削除 | メッセージを 1 件削除する。他人のメッセージは、Bot に「メッセージの管理」権限があるときだけ削除できる |

### 検索

- Discord 公式の [Search Guild Messages](https://docs.discord.com/developers/resources/message#search-guild-messages) API を使う
- 絞り込み：キーワード、チャンネル、投稿者、期間、添付ファイルやリンクの有無
- 並び順：新しい順（初期値）、古い順、関連度順
- 1 回に返すのは最大 25 件。続きはページを送って取得する
- 対象はサーバー内のメッセージだけで、DM は検索できない
- Discord 側で検索の準備中や回数制限中のときは、指定された秒数だけ待って再試行する

### 閲覧

- 1 回に返すのは最大 100 件。続きは、いちばん古いメッセージより前を指定して取得する
- 古い順に並べて返す

### 投稿・編集

- 投稿者は Bot になる
- 本文は 2,000 文字まで。超えるときは投稿せず、エラーを返す
- 通知が届くのは、個人宛てのメンションと、返信先の投稿者だけ。`@everyone`・`@here`・ロール宛ては、文字として表示されるだけで通知されない

### 配布物

#### MCP サーバー

- このプラグインに含まれる自作のサーバー
- 依存ライブラリは、起動時に `bun install` で npm から取得する。2 回目以降は取得済みのものを使う
- 依存ライブラリのバージョンの記載場所：[`package.json`](package.json)
- 待機期間：3 日

### 更新と配信

- MCP サーバーの変更は人が、依存ライブラリの更新は Renovate が PR を作る
- 自動チェックを通った PR を、メンテナーが承認してマージする
- 利用者への配信は、[リリース](https://github.com/Ryo-0507/claude-productivity-plugins/blob/main/CONTRIBUTING.md#リリース) の手順に従う

### 検証

- バージョンの更新やプラグインの修正の PR で、配布してよいかを自動でチェックする
- 自動チェックの内容
  - 起動して、スイッチに応じたツールだけが提供されること
  - 検索条件や投稿内容が Discord の API に正しく渡ること（模擬の API を使う）

### 対象 OS

- Windows（x64・ARM）
- Mac（Apple Silicon・Intel）
- Linux（x64）
