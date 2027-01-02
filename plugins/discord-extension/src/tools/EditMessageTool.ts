import { z } from "zod";
import type { IDiscordClient } from "../client/discordclient/IDiscordClient.ts";
import { DiscordId } from "../models/DiscordId.ts";
import { MessageContent } from "../models/MessageContent.ts";
import type { ITool } from "./ITool.ts";

const inputSchema = z.object({
  channelId: DiscordId.describe("チャンネルやスレッドの ID（list_channels で調べるか、メッセージのリンクの後ろから 2 番目の数字）"),
  messageId: DiscordId.describe("メッセージの ID（リンクの最後の数字）"),
  content: MessageContent,
});

export class EditMessageTool implements ITool<typeof inputSchema> {
  readonly name = "edit_message";
  readonly description =
    "Bot が Discord に投稿したメッセージの本文を書き換える。";
  readonly inputSchema = inputSchema;

  constructor(private readonly discord: IDiscordClient) {}

  async execute({ channelId, messageId, content }: z.output<typeof inputSchema>): Promise<string> {
    const { url } = await this.discord.editMessage(channelId, messageId, content);
    return `編集しました：${url}`;
  }
}
