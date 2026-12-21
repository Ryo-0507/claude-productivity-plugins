"""全プラグインの配布物の zip を作る。"""

from pathlib import Path

from entities.plugin_build import PluginBuild
from plugins.packagers.plugin_packager.i_plugin_packager import IPluginPackager


class PluginPackagingService:
    """全プラグインの packager を呼び、zip を作る。"""

    def __init__(self, packagers: list[IPluginPackager], out_dir: Path):
        """使う packager と zip の出力先を指定する。

        Args:
            packagers: プラグインごとの packager。
            out_dir: zip の出力先ディレクトリ。
        """
        self.packagers = packagers
        self.out_dir = out_dir

    def package_all(self) -> dict[str, PluginBuild]:
        """全プラグインの zip を作る。

        Returns:
            {プラグイン名: PluginBuild}。
        """
        builds: dict[str, PluginBuild] = {}
        for packager in self.packagers:
            for build in packager.package(self.out_dir):
                builds[build.name] = build
        return builds
