import { z } from "zod";
import type { IDiscordClient } from "../client/discordclient/IDiscordClient.ts";
import { DiscordId } from "../models/DiscordId.ts";
import type { ITool } from "./ITool.ts";

const inputSchema = z.object({
  channelId: DiscordId.describe("チャンネルやスレッドの ID（list_channels で調べるか、メッセージのリンクの後ろから 2 番目の数字）"),
  messageId: DiscordId.describe("メッセージの ID（リンクの最後の数字）"),
});

export class DeleteMessageTool implements ITool<typeof inputSchema> {
  readonly name = "delete_message";
  readonly description =
    "Discord のメッセージを 1 件削除する。元に戻せない。";
  readonly inputSchema = inputSchema;

  constructor(private readonly discord: IDiscordClient) {}

  async execute({ channelId, messageId }: z.output<typeof inputSchema>): Promise<string> {
    await this.discord.deleteMessage(channelId, messageId);
    return `削除しました（ID: ${messageId}）`;
  }
}
