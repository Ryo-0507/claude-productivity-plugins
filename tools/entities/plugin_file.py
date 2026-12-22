"""プラグインの zip に格納するファイルを表す型。"""

import json
from dataclasses import dataclass


@dataclass(frozen=True)
class PluginFile:
    """zip に格納する 1 ファイルの中身と、実行権限を付けるかどうか。"""
    data: bytes
    executable: bool = False

    @classmethod
    def of_json(cls, obj: object) -> "PluginFile":
        """JSON ファイルを作る。

        Args:
            obj: JSON にするオブジェクト。

        Returns:
            整形した JSON を中身とするファイル。
        """
        return cls((json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
