"""このリポジトリにあるファイルをプラグインに入れる。"""

import shutil
from pathlib import Path

from plugins.layers.plugin_layer.plugin_layer_interface import PluginLayerInterface


class LocalPluginLayer(PluginLayerInterface):
    """このリポジトリにあるディレクトリの中身とライセンスを、プラグインのルートにコピーする。"""

    def __init__(self, path: Path, license_path: Path):
        """コピー元を指定する。

        Args:
            path: 中身を丸ごとコピーするディレクトリ。
            license_path: このリポジトリのライセンス。
        """
        self._path = path
        self._license_path = license_path

    def build(self, destination: Path) -> None:
        shutil.copytree(self._path, destination, dirs_exist_ok=True)
        shutil.copy(self._license_path, destination)
