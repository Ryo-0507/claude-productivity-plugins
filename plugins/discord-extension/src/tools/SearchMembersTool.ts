import { z } from "zod";
import type { IDiscordClient } from "../client/discordclient/IDiscordClient.ts";
import { DiscordId } from "../models/DiscordId.ts";
import type { ITool } from "./ITool.ts";

const inputSchema = z.object({
  guildId: DiscordId.describe("サーバーの ID（list_channels で調べる）"),
  name: z.string().min(1).describe("ユーザー名またはニックネームの先頭の文字"),
});

export class SearchMembersTool implements ITool<typeof inputSchema> {
  readonly name = "search_members";
  readonly description = "Discord のサーバーのメンバーを、名前の前方一致で探し、名前と ID を返す。";
  readonly inputSchema = inputSchema;

  constructor(private readonly discord: IDiscordClient) {}

  async execute({ guildId, name }: z.output<typeof inputSchema>): Promise<string> {
    const members = await this.discord.searchMembers(guildId, name);
    if (members.length === 0) {
      return `名前が「${name}」で始まるメンバーは見つかりません`;
    }
    return members.map((member) => `- ${member.name}（ID: ${member.id}）`).join("\n");
  }
}
