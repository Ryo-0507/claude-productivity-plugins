import { z } from "zod";

const MAX_LENGTH = 2000;

/** 投稿するメッセージの本文の形式。 */
export const MessageContent = z
  .string()
  .min(1)
  .max(MAX_LENGTH)
  .describe("本文。個人へのメンションは <@メンバーの ID> と書く（search_members で調べる）");
