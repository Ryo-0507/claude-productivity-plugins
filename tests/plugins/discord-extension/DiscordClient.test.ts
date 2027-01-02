import { beforeEach, describe, expect, test } from "bun:test";
import { DiscordClient } from "../../../plugins/discord-extension/src/client/discordclient/DiscordClient.ts";
import type { IHttpClient } from "../../../plugins/discord-extension/src/client/httpclient/IHttpClient.ts";
import type { MessageSearchCondition } from "../../../plugins/discord-extension/src/models/MessageSearchCondition.ts";

const GUILD_ID = "100";
const DEFAULT_CONDITION: MessageSearchCondition = { sort: "newest", page: 1 };

class FakeHttpClient implements IHttpClient {
  path = "";
  params = new URLSearchParams();
  body: unknown;

  async get<Body>(path: string, params = new URLSearchParams()): Promise<Body> {
    this.path = path;
    this.params = params;
    return this.body as Body;
  }
}

let http: FakeHttpClient;
let discord: DiscordClient;

beforeEach(() => {
  http = new FakeHttpClient();
  discord = new DiscordClient(http);
});

describe("searchMessages", () => {
  const search = (condition: Partial<MessageSearchCondition> = {}) =>
    discord.searchMessages(GUILD_ID, { ...DEFAULT_CONDITION, ...condition });

  beforeEach(() => {
    http.body = { total_results: 0, messages: [] };
  });

  test("条件を指定しなければ、新しい順の1ページ目を検索する", async () => {
    await search();

    expect(http.path).toBe(`/guilds/${GUILD_ID}/messages/search`);
    expect(http.params.toString()).toBe("limit=25&offset=0&sort_by=timestamp&sort_order=desc");
  });

  test("絞り込みの条件を、Discord の形にして渡す", async () => {
    await search({ keyword: "会議 メモ", channelIds: ["1", "2"], authorIds: ["3", "4"], has: ["file", "link"] });

    expect(http.params.get("content")).toBe("会議 メモ");
    expect(http.params.getAll("channel_id")).toEqual(["1", "2"]);
    expect(http.params.getAll("author_id")).toEqual(["3", "4"]);
    expect(http.params.getAll("has")).toEqual(["file", "link"]);
  });

  test.each([
    ["oldest", "timestamp", "asc"],
    ["relevance", "relevance", null],
  ] as const)("並び順 %s を、Discord の形にして渡す", async (sort, sortBy, sortOrder) => {
    await search({ sort });

    expect(http.params.get("sort_by")).toBe(sortBy);
    expect(http.params.get("sort_order")).toBe(sortOrder);
  });

  test.each([
    ["2014-12-31T23:59:59.999Z", "0", "0"],
    ["2015-01-01T00:00:00.000Z", "0", "0"],
    ["2015-01-01T00:00:00.001Z", "4194303", "4194304"],
  ])("期間は、開始の日時を含み、終了の日時を含まない（%s）", async (moment, minId, maxId) => {
    await search({ from: new Date(moment), to: new Date(moment) });

    expect(http.params.get("min_id")).toBe(minId);
    expect(http.params.get("max_id")).toBe(maxId);
  });

  test.each([
    [1, "0"],
    [2, "25"],
    [400, "9975"],
  ])("%d ページ目を、読み飛ばす件数に直す", async (page, offset) => {
    await search({ page });

    expect(http.params.get("offset")).toBe(offset);
  });

  test("見つかったメッセージを、表示名とリンクを付けて返す", async () => {
    const message = { channel_id: "5", timestamp: "2026-12-01T00:00:00+00:00" };
    http.body = {
      total_results: 30,
      messages: [
        [{ ...message, id: "10", content: "こんにちは", author: { id: "7", username: "taro", global_name: "太郎" } }],
        [{ ...message, id: "9", content: "", author: { id: "8", username: "hook", global_name: null } }],
      ],
    };

    const postedAt = new Date("2026-12-01T00:00:00Z");
    expect(await search()).toEqual({
      total: 30,
      messages: [
        { id: "10", content: "こんにちは", authorName: "太郎", postedAt, url: "https://discord.com/channels/100/5/10" },
        { id: "9", content: "", authorName: "hook", postedAt, url: "https://discord.com/channels/100/5/9" },
      ],
    });
  });
});

test("getGuilds は、Bot が参加しているサーバーを返す", async () => {
  http.body = [{ id: GUILD_ID, name: "開発", owner: false }];

  expect(await discord.getGuilds()).toEqual([{ id: GUILD_ID, name: "開発" }]);
  expect(http.path).toBe("/users/@me/guilds");
});

test("getChannels は、カテゴリーを除いたチャンネルを返す", async () => {
  http.body = [
    { id: "1", name: "カテゴリー", type: 4 },
    { id: "2", name: "雑談", type: 0 },
  ];

  expect(await discord.getChannels(GUILD_ID)).toEqual([{ id: "2", name: "雑談" }]);
  expect(http.path).toBe(`/guilds/${GUILD_ID}/channels`);
});

test("searchMembers は、ニックネーム、表示名、ユーザー名の順に名前を使う", async () => {
  http.body = [
    { nick: "たろちゃん", user: { id: "1", username: "taro", global_name: "太郎" } },
    { nick: null, user: { id: "2", username: "taro2", global_name: "太郎2" } },
    { nick: null, user: { id: "3", username: "taro3", global_name: null } },
  ];

  expect(await discord.searchMembers(GUILD_ID, "た")).toEqual([
    { id: "1", name: "たろちゃん" },
    { id: "2", name: "太郎2" },
    { id: "3", name: "taro3" },
  ]);
  expect(http.path).toBe(`/guilds/${GUILD_ID}/members/search`);
  expect(http.params.get("query")).toBe("た");
});
