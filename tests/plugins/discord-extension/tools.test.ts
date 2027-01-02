import { beforeEach, describe, expect, test } from "bun:test";
import type { IDiscordClient } from "../../../plugins/discord-extension/src/client/discordclient/IDiscordClient.ts";
import type { MessageSearchCondition } from "../../../plugins/discord-extension/src/models/MessageSearchCondition.ts";
import { ListChannelsTool } from "../../../plugins/discord-extension/src/tools/ListChannelsTool.ts";
import { SearchMembersTool } from "../../../plugins/discord-extension/src/tools/SearchMembersTool.ts";
import { SearchMessagesTool } from "../../../plugins/discord-extension/src/tools/SearchMessagesTool.ts";

class FakeDiscordClient implements IDiscordClient {
  guilds = [{ id: "100", name: "開発" }];
  members = [{ id: "1", name: "太郎" }];
  condition?: MessageSearchCondition;

  async getGuilds() {
    return this.guilds;
  }

  async getChannels() {
    return [{ id: "2", name: "雑談" }];
  }

  async searchMembers() {
    return this.members;
  }

  async searchMessages(_: string, condition: MessageSearchCondition) {
    this.condition = condition;
    const message = { authorName: "太郎", postedAt: new Date("2026-12-01T00:00:00Z") };
    return {
      total: 30,
      messages: [
        { ...message, id: "10", content: "こんにちは", url: "https://example.com/10" },
        { ...message, id: "9", content: "", url: "https://example.com/9" },
      ],
    };
  }
}

let discord: FakeDiscordClient;

beforeEach(() => {
  discord = new FakeDiscordClient();
});

describe("SearchMessagesTool", () => {
  const search = (input: object) => {
    const tool = new SearchMessagesTool(discord);
    return tool.execute(tool.inputSchema.parse({ guildId: "100", ...input }));
  };

  test("件数と、メッセージの投稿者・日時・リンク・本文を返す", async () => {
    expect(await search({})).toBe(
      [
        "全 30 件のうち、1 ページ目の 2 件",
        "太郎 2026-12-01T00:00:00.000Z https://example.com/10\nこんにちは",
        "太郎 2026-12-01T00:00:00.000Z https://example.com/9\n（本文なし）",
      ].join("\n\n"),
    );
  });

  test("期間は、時差を考慮して渡す", async () => {
    await search({ from: "2026-12-01T00:00:00+09:00", to: "2026-12-02T00:00:00Z" });

    expect(discord.condition?.from).toEqual(new Date("2026-11-30T15:00:00Z"));
    expect(discord.condition?.to).toEqual(new Date("2026-12-02T00:00:00Z"));
  });

  test.each([{ page: 1 }, { page: 400 }])("受け付ける条件：%p", async (input) => {
    await search(input);

    expect(discord.condition).toMatchObject(input);
  });

  test.each([
    { page: 0 },
    { page: 401 },
    { from: "2026-12-01" },
    { guildId: "../users" },
    { channelIds: ["general"] },
  ])("受け付けない条件：%p", (input) => {
    expect(() => search(input)).toThrow();
  });
});

describe("ListChannelsTool", () => {
  test("サーバーごとに、チャンネルの名前と ID を返す", async () => {
    expect(await new ListChannelsTool(discord).execute()).toBe("サーバー：開発（ID: 100）\n- 雑談（ID: 2）");
  });

  test("参加しているサーバーがなければ、その旨を返す", async () => {
    discord.guilds = [];

    expect(await new ListChannelsTool(discord).execute()).toContain("サーバーはありません");
  });
});

describe("SearchMembersTool", () => {
  test("メンバーの名前と ID を返す", async () => {
    expect(await new SearchMembersTool(discord).execute({ guildId: "100", name: "太" })).toBe("- 太郎（ID: 1）");
  });

  test("見つからなければ、その旨を返す", async () => {
    discord.members = [];

    expect(await new SearchMembersTool(discord).execute({ guildId: "100", name: "花" })).toContain("見つかりません");
  });
});
