"""プラグインの配布物の zip を作るインターフェース。"""

from abc import ABC, abstractmethod
from pathlib import Path

from entities.plugin_build import PluginBuild


class IPluginPackager(ABC):
    """プラグインの配布物の zip を作る。実装はこのファイルと同じディレクトリに、プラグインごとに 1 つ置く。"""

    @abstractmethod
    def package(self, out_dir: Path) -> list[PluginBuild]:
        """上流の実行ファイルを検証してから、配布物の zip を作る。

        Args:
            out_dir: zip の出力先ディレクトリ。

        Returns:
            zip ごとのビルド結果。
        """
