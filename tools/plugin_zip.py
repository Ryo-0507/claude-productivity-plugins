"""配布するプラグインの zip を書き出す。全プラグインの build.py が使う。"""

import hashlib
import zipfile
from pathlib import Path

from entities.plugin_build import PluginBuild
from entities.plugin_file import PluginFile

# リリース時にビルドし直した zip の sha256 を、PR で承認した値と照合するため
FIXED_ZIP_TIMESTAMP = (1980, 1, 1, 0, 0, 0)
# Unix 以外だと、展開時に実行権限が無視される
ZIP_CREATED_ON_UNIX = 3


def write_plugin_zip(path: Path, name: str, description: str, files: dict[str, PluginFile]) -> PluginBuild:
    """plugin.json を加えて、同じ入力から同じバイト列になる zip を書き出す。

    Args:
        path: 出力先。
        name: プラグイン名。
        description: プラグインの説明。
        files: plugin.json 以外の {zip 内のパス: ファイル}。

    Returns:
        書き出した zip のビルド結果。
    """
    write_reproducible_zip(path, {".claude-plugin/plugin.json": plugin_json(name, description), **files})
    return PluginBuild(name, description, path, hashlib.sha256(path.read_bytes()).hexdigest())


def plugin_json(name: str, description: str) -> PluginFile:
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


def write_reproducible_zip(path: Path, files: dict[str, PluginFile]) -> None:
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
