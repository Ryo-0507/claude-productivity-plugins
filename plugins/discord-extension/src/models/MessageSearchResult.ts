import type { Message } from "./Message.ts";

export type MessageSearchResult = {
  readonly total: number;
  readonly messages: Message[];
};
