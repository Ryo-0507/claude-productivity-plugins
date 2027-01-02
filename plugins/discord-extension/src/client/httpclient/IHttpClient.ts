/** HTTP で API を呼び出すクライアント。 */
export interface IHttpClient {
  /**
   * GET リクエストを送る。
   * @param path API のパス（例：/users/@me/guilds）
   * @param params クエリパラメーター
   * @returns JSON を変換した応答の本文
   */
  get<Body>(path: string, params?: URLSearchParams): Promise<Body>;

  /**
   * POST リクエストを送る。
   * @param path API のパス
   * @param body JSON にして送る内容
   * @returns JSON を変換した応答の本文
   */
  post<Body>(path: string, body: object): Promise<Body>;

  /**
   * PATCH リクエストを送る。
   * @param path API のパス
   * @param body JSON にして送る内容
   * @returns JSON を変換した応答の本文
   */
  patch<Body>(path: string, body: object): Promise<Body>;

  /**
   * DELETE リクエストを送る。
   * @param path API のパス
   */
  delete(path: string): Promise<void>;
}
