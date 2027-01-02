import { z } from "zod";
import type { IDiscordClient } from "../client/discordclient/IDiscordClient.ts";
import { DiscordId } from "../models/DiscordId.ts";
import { MessageContent } from "../models/MessageContent.ts";
import type { Thread } from "../models/Thread.ts";
import type { ITool } from "./ITool.ts";

const MAX_NAME_LENGTH = 100;

const inputSchema = z
  .object({
    channelId: DiscordId.describe("チャンネルやフォーラムの ID（list_channels で調べる）"),
    name: z.string().min(1).max(MAX_NAME_LENGTH).describe("スレッド名。フォーラムでは投稿のタイトル"),
    messageId: DiscordId.optional().describe("スレッドの元にするメッセージの ID（リンクの最後の数字）。フォーラムでは指定しない"),
    content: MessageContent.optional().describe("フォーラムに作る投稿の本文。フォーラム以外では指定しない"),
  })
  .refine(
    ({ messageId, content }) => Boolean(messageId) !== Boolean(content),
    "messageId と content は、どちらか一方だけを指定してください",
  );

export class CreateThreadTool implements ITool<typeof inputSchema> {
  readonly name = "create_thread";
  readonly description =
    "Discord のメッセージからスレッドを作る。フォーラムでは、本文を指定して新しい投稿を作る。";
  readonly inputSchema = inputSchema;

  constructor(private readonly discord: IDiscordClient) {}

  async execute(input: z.output<typeof inputSchema>): Promise<string> {
    const { name, url } = await this.create(input);
    return `スレッド「${name}」を作りました：${url}`;
  }

  private create({ channelId, name, messageId, content }: z.output<typeof inputSchema>): Promise<Thread> {
    return messageId
      ? this.discord.createThreadFromMessage(channelId, messageId, name)
      : this.discord.createForumPost(channelId, name, content!);
  }
}
