export const PAGE_SIZE = 25;
export const MAX_PAGE = 400;
export const SORT_ORDERS = ["newest", "oldest", "relevance"] as const;
export const ATTACHMENT_KINDS = [
  "image", "sound", "video", "file", "sticker", "embed", "link", "poll", "snapshot",
] as const;

export type SortOrder = (typeof SORT_ORDERS)[number];
export type AttachmentKind = (typeof ATTACHMENT_KINDS)[number];

export type MessageSearchCondition = {
  readonly keyword?: string;
  readonly channelIds?: string[];
  readonly authorIds?: string[];
  readonly from?: Date;
  readonly to?: Date;
  readonly has?: AttachmentKind[];
  readonly sort: SortOrder;
  readonly page: number;
};
