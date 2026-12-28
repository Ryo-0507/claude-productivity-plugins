"""marketplace.json を、ビルドした zip に合わせて更新する。"""

from pathlib import Path

from clients.github_client.github_client_interface import GithubClientInterface
from entities.marketplace import ArchiveSource, Marketplace, MarketplacePlugin
from entities.plugin_build import PluginBuild
from plugins.packagers.plugin_packager.plugin_packager_interface import PluginPackagerInterface


class UpdateMarketplaceService:
    """全プラグインの zip を作り、中身が変わったプラグインのエントリを新しいバージョンに向ける。"""

    def __init__(self, *packagers: PluginPackagerInterface, marketplace: Marketplace, marketplace_path: Path,
                 github_client: GithubClientInterface, out_dir: Path):
        """使う部品と、読み書きする場所を指定する。

        Args:
            packagers: 配布するプラグインごとの packager。
            marketplace: 更新するマーケットプレイス。
            marketplace_path: 更新した marketplace.json の保存先。
            github_client: zip を置くリポジトリ。
            out_dir: zip の出力先ディレクトリ。
        """
        self._packagers = packagers
        self._marketplace = marketplace
        self._marketplace_path = marketplace_path
        self._github_client = github_client
        self._out_dir = out_dir

    def run(self) -> None:
        """中身が変わったプラグインのエントリを、新しいバージョンに向けて保存する。"""
        builds = [packager.build_plugin(self._out_dir) for packager in self._packagers]
        if not any(self._is_changed(build) for build in builds):
            print("中身が変わったプラグインはありません")
            return

        new_tag = self._github_client.new_release_tag()
        for build in builds:
            # release は未公開のバージョンごとに Release を作るため、マージ時点で 1 つにまとめる
            if self._is_changed(build) or self._is_waiting_for_release(build):
                self._marketplace.set_plugin(self._to_marketplace_plugin(build, new_tag))
                print(f"{build.name} を {new_tag} に向けました")
        self._marketplace.save(self._marketplace_path)

    def _is_changed(self, build: PluginBuild) -> bool:
        """ビルドした zip の中身が、エントリの指す zip と違うかどうかを返す。

        Args:
            build: ビルド結果。

        Returns:
            違えば True。エントリがないときも True。
        """
        return self._marketplace.sha256_of(build.name) != build.sha256

    def _is_waiting_for_release(self, build: PluginBuild) -> bool:
        """エントリが未公開のバージョンを指しているかどうかを返す。

        Args:
            build: ビルド結果。

        Returns:
            未公開のバージョンを指していれば True。エントリがなければ False。
        """
        version = self._marketplace.version_of(build.name)
        return version is not None and not self._github_client.release_exists(version)

    def _to_marketplace_plugin(self, build: PluginBuild, tag: str) -> MarketplacePlugin:
        """ビルド結果から、指定したリリースの zip を指すエントリを作る。

        Args:
            build: ビルド結果。
            tag: zip を置くリリースのタグ。

        Returns:
            マーケットプレイスのエントリ。
        """
        return MarketplacePlugin(
            name=build.name,
            version=tag,
            description=build.description,
            source=ArchiveSource(
                source="archive",
                url=self._github_client.release_asset_url(tag, build.zip_path.name),
                sha256=build.sha256,
            ),
        )
