import type { Channel } from "../../models/Channel.ts";
import type { Guild } from "../../models/Guild.ts";
import type { Member } from "../../models/Member.ts";
import type { MessageSearchCondition } from "../../models/MessageSearchCondition.ts";
import type { MessageSearchResult } from "../../models/MessageSearchResult.ts";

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
}
