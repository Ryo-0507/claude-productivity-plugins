/** 一度に取得できるメッセージの数（Discord の上限） */
export const MAX_MESSAGES = 100;

/** 取得するメッセージの範囲。before も around もなければ、新しいものから取得する。 */
export type MessageRange = {
  /** 取得する件数 */
  readonly limit: number;
  /** このメッセージより前を取得する */
  readonly before?: string;
  /** このメッセージの前後を取得する */
  readonly around?: string;
};
