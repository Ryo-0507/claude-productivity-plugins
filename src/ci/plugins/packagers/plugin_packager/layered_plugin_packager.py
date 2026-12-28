"""PluginLayerInterface を重ねて、プラグインの配布物の zip を作る。"""

import hashlib
import json
import stat
import tempfile
import zipfile
from pathlib import Path

from entities.plugin_build import PluginBuild
from plugins.layers.plugin_layer.plugin_layer_interface import PluginLayerInterface
from plugins.packagers.plugin_packager.plugin_packager_interface import PluginPackagerInterface

# リリース時にビルドし直した zip の sha256 を、PR で承認した値と照合するため
FIXED_ZIP_TIMESTAMP = (1980, 1, 1, 0, 0, 0)
# Unix 以外だと、展開時に実行権限が無視される
ZIP_CREATED_ON_UNIX = 3


class LayeredPluginPackager(PluginPackagerInterface):
    """PluginLayerInterface を渡された順に 1 つのディレクトリへ書き出し、plugin.json を加えて zip にする。

    同じ入力から同じバイト列の zip を作る。
    """

    def __init__(self, name: str, description: str, *layers: PluginLayerInterface):
        """プラグインの情報と、重ねるレイヤーを指定する。

        Args:
            name: プラグイン名。zip のファイル名にも使う。
            description: プラグインの説明。
            layers: プラグインの中身。同じパスのファイルは、後のレイヤーが上書きする。
        """
        self._name = name
        self._description = description
        self._layers = layers

    def build_plugin(self, destination: Path) -> PluginBuild:
        destination.mkdir(parents=True, exist_ok=True)
        zip_path = destination / f"{self._name}.zip"
        with tempfile.TemporaryDirectory() as tmp:
            plugin_root = Path(tmp)
            for layer in self._layers:
                layer.build(plugin_root)
            self._write_plugin_json(plugin_root)
            self._write_zip(plugin_root, zip_path)

        sha256 = hashlib.sha256(zip_path.read_bytes()).hexdigest()
        print(f"{zip_path.name}  sha256={sha256}")
        return PluginBuild(self._name, self._description, zip_path, sha256)

    def _write_plugin_json(self, destination: Path) -> None:
        """plugin.json を書き出す。

        Args:
            destination: プラグインのルートになるディレクトリ。
        """
        # version は書かない。Claude Code は marketplace.json より plugin.json の version を優先するため
        content = {
            "name": self._name,
            "description": self._description,
            "author": {"name": "Ryo"},
            "license": "MIT",
        }
        path = destination / ".claude-plugin" / "plugin.json"
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    @staticmethod
    def _write_zip(source: Path, zip_path: Path) -> None:
        """ファイルの日時・並び順・権限を固定して zip を書き出す。

        Args:
            source: zip にするディレクトリ。
            zip_path: 出力先。
        """
        files = {path.relative_to(source).as_posix(): path for path in source.rglob("*") if path.is_file()}
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for name, path in sorted(files.items()):
                executable = path.stat().st_mode & stat.S_IXUSR
                info = zipfile.ZipInfo(name, date_time=FIXED_ZIP_TIMESTAMP)
                info.create_system = ZIP_CREATED_ON_UNIX
                info.external_attr = (0o100755 if executable else 0o100644) << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                zf.writestr(info, path.read_bytes())
