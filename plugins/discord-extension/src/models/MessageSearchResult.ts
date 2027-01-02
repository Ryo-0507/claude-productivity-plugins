import type { Message } from "./Message.ts";

/** メッセージの検索結果。 */
export type MessageSearchResult = {
  /** 条件に合う全件数 */
  readonly total: number;
  /** 指定したページのメッセージ */
  readonly messages: Message[];
};
