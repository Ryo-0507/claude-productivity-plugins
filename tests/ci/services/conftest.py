"""service のテストで共通に使う、配布元のリポジトリ。"""

import json
from pathlib import Path
from typing import Any

import pytest

from entities.marketplace import Marketplace
from fakes.fake_github_client import FakeGithubClient
from plugins.layers.plugin_layer.local_plugin_layer import LocalPluginLayer
from plugins.packagers.plugin_packager.layered_plugin_packager import LayeredPluginPackager
from plugins.packagers.plugin_packager.plugin_packager_interface import PluginPackagerInterface
from services.github_release_service import GithubReleaseService
from services.update_marketplace_service import UpdateMarketplaceService


class PluginRepository:
    """一時ディレクトリに作る、プラグインの配布元のリポジトリ。GitHub への通信だけを偽物にする。"""

    def __init__(self, root: Path):
        """エントリのない marketplace.json を持つリポジトリを作る。

        Args:
            root: リポジトリのルート。
        """
        self.out_dir = root / "dist"
        self.marketplace_path = root / "marketplace.json"
        self.github_client = FakeGithubClient()
        self._root = root
        self._license_path = root / "LICENSE"
        self._license_path.write_text("license", encoding="utf-8")
        self.marketplace_path.write_text(json.dumps({
            "name": "テスト用", "owner": {"name": "owner"}, "metadata": {"description": "説明"}, "plugins": [],
        }), encoding="utf-8")

    def write_skill(self, plugin_name: str, content: str) -> LocalPluginLayer:
        """プラグインにスキルを 1 つ書く。

        Args:
            plugin_name: プラグイン名。
            content: スキルの中身。

        Returns:
            スキルとライセンスを書き出す layer。
        """
        path = self._root / plugin_name / "skills" / "hello" / "SKILL.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return LocalPluginLayer(self._root / plugin_name, self._license_path)

    def skill_plugin(self, name: str, content: str = "変更前") -> LayeredPluginPackager:
        """スキルだけのプラグインを作る。

        Args:
            name: プラグイン名。
            content: スキルの中身。変えると zip の中身も変わる。

        Returns:
            プラグインの packager。
        """
        return LayeredPluginPackager(name, f"{name} の説明", self.write_skill(name, content))

    def update(self, *packagers: PluginPackagerInterface, tag: str) -> None:
        """UpdateMarketplaceService を実行する。

        Args:
            packagers: 配布するプラグイン。
            tag: 新しいリリースに付くタグ。
        """
        self.github_client.next_tag = tag
        UpdateMarketplaceService(*packagers, marketplace=Marketplace.load(self.marketplace_path),
                                 marketplace_path=self.marketplace_path, github_client=self.github_client,
                                 out_dir=self.out_dir).run()

    def release(self, *packagers: PluginPackagerInterface, target: str = "commit") -> None:
        """GithubReleaseService を実行する。

        Args:
            packagers: 配布するプラグイン。
            target: タグを付けるコミット。
        """
        GithubReleaseService(*packagers, marketplace=Marketplace.load(self.marketplace_path),
                             github_client=self.github_client, out_dir=self.out_dir, target=target).run()

    def marketplace(self) -> dict[str, Any]:
        """marketplace.json の中身を返す。

        Returns:
            marketplace.json の中身。
        """
        return json.loads(self.marketplace_path.read_text(encoding="utf-8"))

    def versions(self) -> list[tuple[str, str]]:
        """エントリのバージョンを、並び順のまま返す。

        Returns:
            （プラグイン名, バージョン）の一覧。
        """
        return [(plugin["name"], plugin["version"]) for plugin in self.marketplace()["plugins"]]


@pytest.fixture
def repository(tmp_path: Path) -> PluginRepository:
    """プラグインの配布元のリポジトリを用意する。"""
    return PluginRepository(tmp_path)
