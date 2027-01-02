import { z } from "zod";
import type { IDiscordClient } from "../client/discordclient/IDiscordClient.ts";
import { DiscordId } from "../models/DiscordId.ts";
import { MessageContent } from "../models/MessageContent.ts";
import type { ITool } from "./ITool.ts";

const inputSchema = z.object({
  channelId: DiscordId.describe("チャンネルやスレッドの ID（list_channels で調べるか、メッセージのリンクの後ろから 2 番目の数字）"),
  content: MessageContent,
  replyToId: DiscordId.optional().describe("返信先のメッセージの ID（リンクの最後の数字）"),
});

export class PostMessageTool implements ITool<typeof inputSchema> {
  readonly name = "post_message";
  readonly description =
    "Discord のチャンネルやスレッドに、Bot としてメッセージを投稿する。既存のメッセージへの返信もできる。";
  readonly inputSchema = inputSchema;

  constructor(private readonly discord: IDiscordClient) {}

  async execute({ channelId, content, replyToId }: z.output<typeof inputSchema>): Promise<string> {
    const { url } = await this.discord.postMessage(channelId, content, replyToId);
    return `投稿しました：${url}`;
  }
}
