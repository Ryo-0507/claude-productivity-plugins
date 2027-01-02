import { type Mock, spyOn } from "bun:test";

export type FakeResponse = { status?: number; body?: unknown };

/** Discord との通信と待ち時間だけを偽物にし、届いたリクエストを記録する。 */
export class FakeDiscord {
  private readonly fetchMock: Mock<typeof fetch> = spyOn(globalThis, "fetch");
  private readonly sleepMock: Mock<typeof Bun.sleep> = spyOn(Bun, "sleep").mockResolvedValue();

  respond(...responses: FakeResponse[]): void {
    for (const { status = 200, body } of responses) {
      this.fetchMock.mockResolvedValueOnce(new Response(JSON.stringify(body), { status }));
    }
  }

  get requests() {
    return this.fetchMock.mock.calls.map(([url, init]) => {
      const { origin, pathname, searchParams } = new URL(String(url));
      const authorization = new Headers(init?.headers).get("Authorization");
      return { method: init?.method, url: origin + pathname, params: searchParams, authorization, body: init?.body };
    });
  }

  /** 書き込みのリクエストを、メソッド・パス・本文の組で返す。 */
  get writes() {
    return this.requests
      .filter(({ method }) => method !== "GET")
      .map(({ method, url, body }) => [method, url, body && JSON.parse(String(body))]);
  }

  get waitedMs() {
    return this.sleepMock.mock.calls.map(([ms]) => ms);
  }
}
