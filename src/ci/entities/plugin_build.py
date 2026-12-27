"""プラグインのビルド結果を表す型。"""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PluginBuild:
    """ビルドした配布物の zip 1 つ。marketplace.json のエントリ 1 件に対応する。"""
    name: str
    description: str
    zip_path: Path
    sha256: str
