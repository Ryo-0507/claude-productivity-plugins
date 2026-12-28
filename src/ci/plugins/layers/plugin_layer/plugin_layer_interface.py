"""プラグインの中身の一部を書き出すインターフェース。"""

from abc import ABC, abstractmethod
from pathlib import Path


class PluginLayerInterface(ABC):
    """プラグインの中身の一部。取得元ごとに実装を分ける。"""

    @abstractmethod
    def build(self, destination: Path) -> None:
        """プラグインに入れるファイルを書き出す。

        Args:
            destination: プラグインのルートになるディレクトリ。ほかのレイヤーのファイルが既にあることもある。
        """
