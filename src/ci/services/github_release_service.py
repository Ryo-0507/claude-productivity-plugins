"""未公開のバージョンを GitHub Release に公開する。"""

from pathlib import Path

from clients.release_client.release_client import ReleaseClient
from entities.marketplace import Marketplace
from plugins.packagers.plugin_packager.plugin_packager import PluginPackager


class GithubReleaseService:
    """全プラグインの zip を作り、marketplace.json と一致すれば、未公開のバージョンを公開する。"""

    def __init__(self, *packagers: PluginPackager, marketplace_path: Path, release_client: ReleaseClient,
                 out_dir: Path, target: str):
        """使う部品と、読み書きする場所、タグを付けるコミットを指定する。

        Args:
            packagers: 配布するプラグインごとの packager。
            marketplace_path: marketplace.json のパス。
            release_client: zip を置くリリース。
            out_dir: zip の出力先ディレクトリ。
            target: リリースのタグを付けるコミット。
        """
        self._packagers = packagers
        self._marketplace_path = marketplace_path
        self._release_client = release_client
        self._out_dir = out_dir
        self._target = target

    def run(self) -> None:
        """marketplace.json の sha256 がビルドした zip と一致すれば、未公開のバージョンを公開する。"""
        marketplace = Marketplace.load(self._marketplace_path)
        builds = [packager.build_plugin(self._out_dir) for packager in self._packagers]
        mismatched = sorted(build.name for build in builds if marketplace.sha256_of(build.name) != build.sha256)
        if mismatched:
            raise SystemExit(f"marketplace.json の sha256 がビルドした zip と一致しません: {', '.join(mismatched)}")

        zip_paths = [build.zip_path for build in builds]
        versions = {version for build in builds if (version := marketplace.version_of(build.name))}
        # 待機中のリリースの実行が取り消されると、未公開のバージョンが複数残ることがある
        for version in sorted(versions):
            if not self._release_client.exists(version):
                self._release_client.create(version, self._target, zip_paths)
