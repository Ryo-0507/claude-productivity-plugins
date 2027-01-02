import { z } from "zod";
import type { IDiscordClient } from "../client/discordclient/IDiscordClient.ts";
import { DiscordId } from "../models/DiscordId.ts";
import { formatMessage } from "../models/Message.ts";
import { MAX_MESSAGES } from "../models/MessageRange.ts";
import type { ITool } from "./ITool.ts";

const inputSchema = z
  .object({
    channelId: DiscordId.describe("チャンネルやスレッドの ID（list_channels で調べるか、メッセージのリンクの後ろから 2 番目の数字）"),
    limit: z.int().min(1).max(MAX_MESSAGES).default(50).describe("返す件数"),
    before: DiscordId.optional().describe("この ID のメッセージより前を返す。続きを読むときに、いちばん古いメッセージの ID を指定する"),
    around: DiscordId.optional().describe("この ID のメッセージの前後を返す"),
  })
  .refine(({ before, around }) => !(before && around), "before と around は、どちらか一方だけを指定してください");

export class ReadMessagesTool implements ITool<typeof inputSchema> {
  readonly name = "read_messages";
  readonly description =
    "Discord のチャンネルやスレッドのメッセージを、古い順に返す。before も around も指定しなければ、新しいものから limit 件を返す。";
  readonly inputSchema = inputSchema;

  constructor(private readonly discord: IDiscordClient) {}

  async execute({ channelId, ...range }: z.output<typeof inputSchema>): Promise<string> {
    const messages = await this.discord.getMessages(channelId, range);
    return messages.map(formatMessage).join("\n\n") || "メッセージはありません";
  }
}
