import type { Message } from "../models/Message.ts";

export function formatMessage({ authorName, postedAt, url, content }: Message): string {
  return `${authorName} ${postedAt.toISOString()} ${url}\n${content || "（本文なし）"}`;
}
