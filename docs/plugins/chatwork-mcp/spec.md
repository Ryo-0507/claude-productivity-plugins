# chatwork プラグイン

Claude Code から Chatwork を操作できるようにするプラグイン。
更新・リリース・配信の流れは [MCP プラグインのリリース運用](../../operations/mcp-plugin-release.md) に従う。

## 目的

Chatwork のメッセージやタスクの確認・投稿を、Claude Code から行えるようにする。

## 使い方

- claude.ai のアカウントにプラグインとして登録し、クラウドセッションで使う（主な使い方）
- 登録したプラグインは、同じアカウントでログインした PC の Claude Code にも同期される

## 配布物

### chatwork-mcp-server

- [chatwork/chatwork-mcp-server](https://github.com/chatwork/chatwork-mcp-server) を同梱する
- 同梱バージョンの記載場所：`src/ci/plugins.toml`
- 待機期間：3 日
- 実行には、環境に入っている Node.js（20 以上）を使う
  - 1 つのプラグインをクラウドと PC の両方で使うため、OS ごとに異なる Node.js は同梱しない
  - クラウドセッションには Node.js が最初から入っている。PC では利用者が入れる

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

## ビルドと検証

- chatwork-mcp-server を取得して配布物に加え、配布してよいかを自動でチェックする
- 自動チェックの内容
  - 公式のチェックサムとの照合
  - ビルド来歴の証明（provenance）の検証
  - すべてのツールが、「常に使える」かスイッチのどれかに分類されていること

## 対象環境

- クラウドセッション
- Windows
- Mac
