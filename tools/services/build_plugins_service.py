"""全プラグインの配布物の zip を作る。"""

from pathlib import Path

from plugins.packagers.plugin_packager.plugin_packager import PluginPackager


class BuildPluginsService:
    """全プラグインの zip を作る。"""

    def __init__(self, packagers: list[PluginPackager], out_dir: Path):
        """使う部品と zip の出力先を指定する。

        Args:
            packagers: プラグインごとの packager。
            out_dir: zip の出力先ディレクトリ。
        """
        self.packagers = packagers
        self.out_dir = out_dir

    def execute(self) -> None:
        """全プラグインの zip を作る。"""
        for packager in self.packagers:
            packager.package(self.out_dir)
