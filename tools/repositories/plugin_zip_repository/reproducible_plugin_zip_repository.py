"""配布するプラグインの zip を、同じ入力から同じバイト列になるように保存する。"""

import hashlib
import zipfile
from pathlib import Path

from entities.plugin_build import PluginBuild
from entities.plugin_file import PluginFile
from repositories.plugin_zip_repository.i_plugin_zip_repository import IPluginZipRepository

# リリース時にビルドし直した zip の sha256 を、PR で承認した値と照合するため
FIXED_ZIP_TIMESTAMP = (1980, 1, 1, 0, 0, 0)
# Unix 以外だと、展開時に実行権限が無視される
ZIP_CREATED_ON_UNIX = 3


class ReproduciblePluginZipRepository(IPluginZipRepository):
    """ファイルの日時・並び順・権限を固定して、同じ入力から同じバイト列になる zip を保存する。"""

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
        self._write_zip(path, {".claude-plugin/plugin.json": self._plugin_json(name, description), **files})
        return PluginBuild(name, description, path, hashlib.sha256(path.read_bytes()).hexdigest())

    @staticmethod
    def _plugin_json(name: str, description: str) -> PluginFile:
        """plugin.json を作る。

        Args:
            name: プラグイン名。
            description: プラグインの説明。

        Returns:
            plugin.json のファイル。
        """
        # version は書かない。Claude Code は marketplace.json より plugin.json の version を優先するため
        return PluginFile.of_json({
            "name": name,
            "description": description,
            "author": {"name": "Ryo"},
            "license": "MIT",
        })

    @staticmethod
    def _write_zip(path: Path, files: dict[str, PluginFile]) -> None:
        """同じ入力から同じバイト列になる zip を書き出す。

        Args:
            path: 出力先。
            files: {zip 内のパス: ファイル}。
        """
        with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for name in sorted(files):
                file = files[name]
                info = zipfile.ZipInfo(name, date_time=FIXED_ZIP_TIMESTAMP)
                info.create_system = ZIP_CREATED_ON_UNIX
                info.external_attr = (0o100755 if file.executable else 0o100644) << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                zf.writestr(info, file.data)
