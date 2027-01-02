/** 1 ページの件数（Discord の上限） */
export const PAGE_SIZE = 25;
/** 指定できる最後のページ（Discord が読み飛ばせるのは 9975 件まで） */
export const MAX_PAGE = 400;
/** 一度に指定できるチャンネルの数（Discord の上限） */
export const MAX_CHANNELS = 500;
/** 一度に指定できる投稿者の数（Discord の上限） */
export const MAX_AUTHORS = 100;
/** 並び順：新しい順・古い順・関連度順 */
export const SORT_ORDERS = ["newest", "oldest", "relevance"] as const;
/** メッセージに含まれるものの種類 */
export const ATTACHMENT_KINDS = [
  "image", "sound", "video", "file", "sticker", "embed", "link", "poll", "snapshot",
] as const;

/** 並び順 */
export type SortOrder = (typeof SORT_ORDERS)[number];
/** メッセージに含まれるもの */
export type AttachmentKind = (typeof ATTACHMENT_KINDS)[number];

/** メッセージの検索条件。 */
export type MessageSearchCondition = {
  /** 本文に含まれる語 */
  readonly keyword?: string;
  /** チャンネルの ID。どれかに一致 */
  readonly channelIds?: string[];
  /** 投稿者の ID。どれかに一致 */
  readonly authorIds?: string[];
  /** この日時以降 */
  readonly from?: Date;
  /** この日時より前 */
  readonly to?: Date;
  /** メッセージに含まれるもの */
  readonly has?: AttachmentKind[];
  /** 並び順 */
  readonly sort: SortOrder;
  /** ページ番号。1 から始まる */
  readonly page: number;
};
