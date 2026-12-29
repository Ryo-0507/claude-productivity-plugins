# chatwork プラグイン

Claude Code から Chatwork を操作できるようにするプラグイン。

## 目的

Chatwork のメッセージやタスクの確認・投稿を、Claude Code から行えるようにする。

## 使い方

- claude.ai のアカウントにプラグインとして登録し、クラウドセッションで使う（主な使い方）
- 登録したプラグインは、同じアカウントでログインした PC の Claude Code にも同期される

## 配布物

- プラグインの中身を `plugins/chatwork` に置き、`marketplace.json` から直接参照する
- main にマージすると配信される。zip のビルドと GitHub Release の公開はしない

### chatwork-mcp-server

- npm で公開されている [chatwork/chatwork-mcp-server](https://github.com/chatwork/chatwork-mcp-server) を使う
- プラグインには同梱せず、起動用スクリプトが初回の起動時に npm から取得する
  - claude.ai から同期したプラグインでは、Claude Code による依存パッケージの自動インストールが動かないため
- 取得するバージョンとハッシュの記載場所：`plugins/chatwork/package-lock.json`
- 待機期間：3 日
- 実行には、環境に入っている Node.js（20 以上）と npm を使う
  - クラウドセッションには最初から入っている。PC では利用者が入れる

### 認証

- 利用者が発行した Chatwork の API トークンを使う
- クラウドセッション：クラウド環境のネットワークシークレットに登録する。トークンはセッションの外に保存され、Chatwork への通信にだけ付く
- PC：プラグインの設定で入力する。Mac ではキーチェーン、Windows では `~/.claude/.credentials.json` に保存される

### ツールのスイッチ

- 利用者がオン・オフを切り替える
  - クラウドセッション：クラウド環境の環境変数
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
