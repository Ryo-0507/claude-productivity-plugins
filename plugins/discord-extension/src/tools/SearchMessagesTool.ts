import { z } from "zod";
import type { IDiscordClient } from "../client/discordclient/IDiscordClient.ts";
import { DiscordId } from "../models/DiscordId.ts";
import type { Message } from "../models/Message.ts";
import {
  ATTACHMENT_KINDS, MAX_AUTHORS, MAX_CHANNELS, MAX_PAGE, SORT_ORDERS,
} from "../models/MessageSearchCondition.ts";
import type { ITool } from "./ITool.ts";

const inputSchema = z.object({
  guildId: DiscordId.describe("検索するサーバーの ID（list_channels で調べる）"),
  keyword: z.string().max(1024).optional().describe("本文に含まれる語"),
  channelIds: z.array(DiscordId).max(MAX_CHANNELS).optional().describe("チャンネルの ID（list_channels で調べる）。どれかに一致"),
  authorIds: z.array(DiscordId).max(MAX_AUTHORS).optional().describe("投稿者の ID（search_members で調べる）。どれかに一致"),
  from: z.iso.datetime({ offset: true }).optional().describe("この日時以降（例：2026-12-01T00:00:00+09:00）"),
  to: z.iso.datetime({ offset: true }).optional().describe("この日時より前（例：2027-01-01T00:00:00+09:00）"),
  has: z.array(z.enum(ATTACHMENT_KINDS)).optional().describe("メッセージに含まれるもの（file は添付ファイル全般）"),
  sort: z.enum(SORT_ORDERS).default("newest").describe("並び順：新しい順・古い順・関連度順"),
  page: z.int().min(1).max(MAX_PAGE).default(1).describe("何ページ目を返すか"),
});

export class SearchMessagesTool implements ITool<typeof inputSchema> {
  readonly name = "search_messages";
  readonly description =
    "Discord のサーバー内のメッセージを検索し、本文・投稿者・日時・リンクを返す。DM は対象外。";
  readonly inputSchema = inputSchema;

  constructor(private readonly discord: IDiscordClient) {}

  async execute({ guildId, from, to, ...condition }: z.output<typeof inputSchema>): Promise<string> {
    const { total, messages } = await this.discord.searchMessages(guildId, {
      ...condition,
      from: from ? new Date(from) : undefined,
      to: to ? new Date(to) : undefined,
    });
    const summary = `全 ${total} 件のうち、${condition.page} ページ目の ${messages.length} 件`;
    return [summary, ...messages.map((message) => this.format(message))].join("\n\n");
  }

  private format({ authorName, postedAt, url, content }: Message): string {
    return `${authorName} ${postedAt.toISOString()} ${url}\n${content || "（本文なし）"}`;
  }
}
