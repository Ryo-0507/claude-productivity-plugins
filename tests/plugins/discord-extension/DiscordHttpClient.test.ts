import { afterEach, beforeEach, expect, type Mock, mock, spyOn, test } from "bun:test";
import { DiscordHttpClient } from "../../../plugins/discord-extension/src/client/httpclient/DiscordHttpClient.ts";

const MAX_ATTEMPTS = 5;
const FOUND = [200, { id: "1" }] as const;
const INDEX_NOT_READY = [202, { code: 110000, retry_after: 0 }] as const;
const RATE_LIMITED = [429, { retry_after: 3 }] as const;

let fetchMock: Mock<typeof fetch>;
let sleepMock: Mock<typeof Bun.sleep>;

beforeEach(() => {
  fetchMock = spyOn(globalThis, "fetch");
  sleepMock = spyOn(Bun, "sleep").mockResolvedValue();
});

afterEach(() => {
  mock.restore();
});

function respondWith(...responses: (readonly [number, object])[]): void {
  for (const [status, body] of responses) {
    fetchMock.mockResolvedValueOnce(Response.json(body, { status }));
  }
}

const get = (token = "secret") => new DiscordHttpClient(token).get("/path", new URLSearchParams({ q: "会議" }));

test("トークンを Bot のトークンとして付けて、応答の本文を返す", async () => {
  respondWith(FOUND);

  expect(await get()).toEqual({ id: "1" });
  const [url, init] = fetchMock.mock.calls[0]!;
  expect(url).toBe("https://discord.com/api/v10/path?q=%E4%BC%9A%E8%AD%B0");
  expect(new Headers(init?.headers).get("Authorization")).toBe("Bot secret");
});

test("トークンがなければ、Discord に問い合わせない", async () => {
  await expect(get("")).rejects.toThrow("設定されていません");
  expect(fetchMock).not.toHaveBeenCalled();
});

test.each([
  ["検索の準備中", INDEX_NOT_READY, 500],
  ["回数制限中", RATE_LIMITED, 3000],
])("%sなら、指定された時間だけ待って、上限の回数まで試す", async (_, wait, waitMs) => {
  respondWith(...Array(MAX_ATTEMPTS - 1).fill(wait), FOUND);

  expect(await get()).toEqual({ id: "1" });
  expect(sleepMock.mock.calls).toEqual(Array(MAX_ATTEMPTS - 1).fill([waitMs]));
});

test("上限の回数まで試しても回数制限中なら、あきらめる", async () => {
  respondWith(...Array(MAX_ATTEMPTS).fill(RATE_LIMITED));

  await expect(get()).rejects.toThrow("時間をおいて");
  expect(fetchMock).toHaveBeenCalledTimes(MAX_ATTEMPTS);
});

test("エラーは、内容をそのまま伝える", async () => {
  respondWith([403, { message: "Missing Access" }]);

  await expect(get()).rejects.toThrow(/403.*Missing Access/);
});
