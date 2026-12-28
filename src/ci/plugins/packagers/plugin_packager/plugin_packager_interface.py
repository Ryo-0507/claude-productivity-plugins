"""プラグインの配布物の zip を作るインターフェース。"""

from abc import ABC, abstractmethod
from pathlib import Path

from entities.plugin_build import PluginBuild


class PluginPackagerInterface(ABC):
    """プラグイン 1 つの配布物の zip を作る。"""

    @abstractmethod
    def build_plugin(self, destination: Path) -> PluginBuild:
        """配布物の zip を作る。

        Args:
            destination: zip の出力先ディレクトリ。なければ作る。

        Returns:
            zip のビルド結果。
        """
