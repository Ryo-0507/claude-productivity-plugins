"""配布するプラグインの zip を保存するインターフェース。"""

from abc import ABC, abstractmethod
from pathlib import Path

from entities.plugin_build import PluginBuild
from entities.plugin_file import PluginFile


class IPluginZipRepository(ABC):
    """配布するプラグインの zip。"""

    @abstractmethod
    def save(self, path: Path, name: str, description: str, files: dict[str, PluginFile]) -> PluginBuild:
        """plugin.json を加えて zip を保存する。

        Args:
            path: 出力先。
            name: プラグイン名。
            description: プラグインの説明。
            files: plugin.json 以外の {zip 内のパス: ファイル}。

        Returns:
            保存した zip のビルド結果。
        """
