import type { Channel } from "../../models/Channel.ts";
import type { Guild } from "../../models/Guild.ts";
import type { Member } from "../../models/Member.ts";
import type { Message } from "../../models/Message.ts";
import type { MessageRange } from "../../models/MessageRange.ts";
import type { MessageSearchCondition } from "../../models/MessageSearchCondition.ts";
import type { MessageSearchResult } from "../../models/MessageSearchResult.ts";
import type { Thread } from "../../models/Thread.ts";

/** Discord を操作するクライアント。 */
export interface IDiscordClient {
  /**
   * Bot が参加しているサーバーを取得する。
   * @returns サーバーの一覧
   */
  getGuilds(): Promise<Guild[]>;

  /**
   * サーバーのチャンネルを取得する。
   * @param guildId サーバーの ID
   * @returns カテゴリーを除いたチャンネルの一覧
   */
  getChannels(guildId: string): Promise<Channel[]>;

  /**
   * メンバーを名前の前方一致で探す。
   * @param guildId サーバーの ID
   * @param name ユーザー名またはニックネームの先頭の文字
   * @returns 一致したメンバー（最大 100 人）
   */
  searchMembers(guildId: string, name: string): Promise<Member[]>;

  /**
   * メッセージを検索する。
   * @param guildId サーバーの ID
   * @param condition 検索条件
   * @returns 条件に合う全件数と、指定したページのメッセージ
   */
  searchMessages(guildId: string, condition: MessageSearchCondition): Promise<MessageSearchResult>;

  /**
   * チャンネルやスレッドのメッセージを取得する。
   * @param channelId チャンネルやスレッドの ID
   * @param range 取得する範囲
   * @returns 古い順のメッセージ
   */
  getMessages(channelId: string, range: MessageRange): Promise<Message[]>;

  /**
   * メッセージを投稿する。
   * @param channelId チャンネルやスレッドの ID
   * @param content 本文
   * @param replyToId 返信先のメッセージの ID
   * @returns 投稿したメッセージ
   */
  postMessage(channelId: string, content: string, replyToId?: string): Promise<Message>;

  /**
   * Bot が投稿したメッセージの本文を書き換える。
   * @param channelId チャンネルやスレッドの ID
   * @param messageId メッセージの ID
   * @param content 新しい本文
   * @returns 書き換えたメッセージ
   */
  editMessage(channelId: string, messageId: string, content: string): Promise<Message>;

  /**
   * メッセージを削除する。
   * @param channelId チャンネルやスレッドの ID
   * @param messageId メッセージの ID
   */
  deleteMessage(channelId: string, messageId: string): Promise<void>;

  /**
   * メッセージからスレッドを作る。
   * @param channelId チャンネルの ID
   * @param messageId スレッドの元にするメッセージの ID
   * @param name スレッド名
   * @returns 作ったスレッド
   */
  createThreadFromMessage(channelId: string, messageId: string, name: string): Promise<Thread>;

  /**
   * フォーラムに新しい投稿を作る。
   * @param channelId フォーラムの ID
   * @param name 投稿のタイトル
   * @param content 最初のメッセージの本文
   * @returns 作った投稿のスレッド
   */
  createForumPost(channelId: string, name: string, content: string): Promise<Thread>;
}
