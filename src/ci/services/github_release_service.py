"""未公開のバージョンを GitHub Release に公開する。"""

from pathlib import Path

from clients.github_client.github_client_interface import GithubClientInterface
from entities.marketplace import Marketplace
from plugins.packagers.plugin_packager.plugin_packager_interface import PluginPackagerInterface


class GithubReleaseService:
    """全プラグインの zip を作り、marketplace.json と一致すれば、未公開のバージョンを公開する。"""

    def __init__(self, *packagers: PluginPackagerInterface, marketplace: Marketplace,
                 github_client: GithubClientInterface, out_dir: Path, target: str):
        """使う部品と、読み書きする場所、タグを付けるコミットを指定する。

        Args:
            packagers: 配布するプラグインごとの packager。
            marketplace: ビルドした zip と照合するマーケットプレイス。
            github_client: zip を置くリポジトリ。
            out_dir: zip の出力先ディレクトリ。
            target: リリースのタグを付けるコミット。
        """
        self._packagers = packagers
        self._marketplace = marketplace
        self._github_client = github_client
        self._out_dir = out_dir
        self._target = target

    def run(self) -> None:
        """marketplace.json の sha256 がビルドした zip と一致すれば、未公開のバージョンを公開する。"""
        builds = [packager.build_plugin(self._out_dir) for packager in self._packagers]
        mismatched = sorted(build.name for build in builds if self._marketplace.sha256_of(build.name) != build.sha256)
        if mismatched:
            raise SystemExit(f"marketplace.json の sha256 がビルドした zip と一致しません: {', '.join(mismatched)}")

        zip_paths = [build.zip_path for build in builds]
        versions = {version for build in builds if (version := self._marketplace.version_of(build.name))}
        # 待機中のリリースの実行が取り消されると、未公開のバージョンが複数残ることがある
        for version in sorted(versions):
            if not self._github_client.release_exists(version):
                self._github_client.create_release(version, self._target, zip_paths)
