# chatwork プラグイン

Claude Code から Chatwork を操作できるようにするプラグイン。

## 目的

Chatwork のメッセージやタスクの確認・投稿を、Claude Code から行えるようにする。

## 配布物

### chatwork-mcp-server

- npm で公開されている [chatwork/chatwork-mcp-server](https://github.com/chatwork/chatwork-mcp-server) を使う
- バージョンの記載場所：`src/ci/update_chatwork_assets.sh`
- 待機期間：3 日

### Node.js

- chatwork-mcp-server を動かすために使う
- PC では、プラグインが初回の起動時に [nodejs.org](https://nodejs.org/) から取得する。利用者が入れた Node.js は使わず、変更もしない
- バージョンの記載場所：`src/ci/update_chatwork_assets.sh`
- 待機期間：3 日

## 認証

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

## ツールのスイッチ

- 利用者がオン・オフを切り替える
  - クラウドセッション：クラウド環境の環境変数
    - 登録例（すべて初期値。登録しなければこの値になる）

      ```
      CHATWORK_ALLOW_POST=true
      CHATWORK_ALLOW_TASK=true
      CHATWORK_ALLOW_READ_STATUS=true
      CHATWORK_ALLOW_MANAGE=false
      CHATWORK_ALLOW_DELETE=false
      ```

    - 各スイッチの対象

      | 環境変数 | 対象 |
      |---|---|
      | `CHATWORK_ALLOW_POST` | メッセージの投稿・編集 |
      | `CHATWORK_ALLOW_TASK` | タスクの作成・完了 |
      | `CHATWORK_ALLOW_READ_STATUS` | メッセージの既読・未読の変更 |
      | `CHATWORK_ALLOW_MANAGE` | ルームの作成・変更、メンバーと招待リンクの管理、コンタクト承認依頼への対応 |
      | `CHATWORK_ALLOW_DELETE` | ルームの削除・退席、メッセージと招待リンクの削除 |

  - PC：プラグインの設定
- オフのツールは Claude に見せず、呼び出しも拒否する
- 参照用のツールは常に使える

## 検証

- バージョンの更新やプラグインの修正の PR で、配布してよいかを自動でチェックする
- 自動チェックの内容
  - ビルド来歴の証明（provenance）の検証
  - すべてのツールが、「常に使える」かスイッチのどれかに分類されていること

## 対象環境

- クラウドセッション
- Windows
- Mac
