"""配布する OS ごとの設定を表す型。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Platform:
    """配布する OS ごとの設定。OS ごとに別のプラグインとして配布する。"""
    plugin_name: str
    description: str
    upstream_archive: str
    executable_name: str
