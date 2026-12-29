"""プラグインの配布元のリポジトリの代わりに使う、一時ディレクトリ。"""

import json
import zipfile
from pathlib import Path
from typing import Any

from entities.marketplace import Marketplace
from fakes.fake_github_client import FakeGithubClient
from fakes.fake_github_mcp_server_release import LICENSE_PATHS, VERSION
from plugins.layers.plugin_layer.github_mcp_server_plugin_layer import GithubMcpServerPluginLayer
from plugins.layers.plugin_layer.local_plugin_layer import LocalPluginLayer
from plugins.packagers.plugin_packager.layered_plugin_packager import LayeredPluginPackager
from plugins.packagers.plugin_packager.plugin_packager_interface import PluginPackagerInterface
from services.github_release_service import GithubReleaseService
from services.update_marketplace_service import UpdateMarketplaceService


class FakePluginRepository:
    """プラグインの配布元のリポジトリ。GitHub への通信だけを偽物にして、本物の service を動かす。"""

    def __init__(self, root: Path):
        """エントリのない marketplace.json を持つリポジトリを作る。

        Args:
            root: リポジトリのルート。
        """
        self.github_client = FakeGithubClient()
        self.marketplace_path = root / "marketplace.json"
        self._root = root
        self._out_dir = root / "dist"
        self._license_path = root / "LICENSE"
        self._license_path.write_text("license", encoding="utf-8")
        self.write_entries({})

    def skill_plugins(self, *names: str) -> list[PluginPackagerInterface]:
        """スキルだけのプラグインを作る。

        Args:
            names: プラグイン名。

        Returns:
            プラグインごとの packager。
        """
        return [LayeredPluginPackager(name, f"{name} の説明", self._skill_layer(name)) for name in names]

    def github_plugin(self, upstream: FakeGithubClient, platform: str = "windows") -> PluginPackagerInterface:
        """スキルと github-mcp-server を入れたプラグインを作る。

        Args:
            upstream: github-mcp-server のリポジトリ。
            platform: 配布先の OS。

        Returns:
            プラグインの packager。
        """
        return LayeredPluginPackager("github", "github の説明", self._skill_layer("github"),
                                     GithubMcpServerPluginLayer(upstream, VERSION, LICENSE_PATHS, platform))

    def change_skill(self, plugin_name: str) -> None:
        """プラグインのスキルを書き換えて、zip の中身が変わるようにする。

        Args:
            plugin_name: プラグイン名。
        """
        self._write_skill(plugin_name, "変更後")

    def write_entries(self, versions: dict[PluginPackagerInterface, str]) -> None:
        """今の中身でビルドした zip を指すエントリを、marketplace.json に書く。

        Args:
            versions: プラグインの packager と、エントリのバージョン。
        """
        builds = [(packager.build_plugin(self._out_dir), version) for packager, version in versions.items()]
        self.marketplace_path.write_text(json.dumps({
            "name": "marketplace",
            "owner": {"name": "owner"},
            "metadata": {"description": "description"},
            "plugins": [{
                "name": build.name,
                "version": version,
                "description": build.description,
                "source": {"source": "archive", "url": "https://github.example/", "sha256": build.sha256},
            } for build, version in builds],
        }), encoding="utf-8")

    def update(self, *packagers: PluginPackagerInterface) -> None:
        """UpdateMarketplaceService を実行する。

        Args:
            packagers: 配布するプラグイン。
        """
        UpdateMarketplaceService(*packagers, marketplace=Marketplace.load(self.marketplace_path),
                                 marketplace_path=self.marketplace_path, github_client=self.github_client,
                                 out_dir=self._out_dir).run()

    def release(self, *packagers: PluginPackagerInterface, target: str = "commit") -> None:
        """GithubReleaseService を実行する。

        Args:
            packagers: 配布するプラグイン。
            target: タグを付けるコミット。
        """
        GithubReleaseService(*packagers, marketplace=Marketplace.load(self.marketplace_path),
                             github_client=self.github_client, out_dir=self._out_dir, target=target).run()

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

    def zip_path(self, plugin_name: str) -> Path:
        """ビルドした zip のパスを返す。

        Args:
            plugin_name: プラグイン名。

        Returns:
            zip のパス。
        """
        return self._out_dir / f"{plugin_name}.zip"

    def zip_contents(self, plugin_name: str) -> dict[str, bytes]:
        """ビルドした zip の中身を返す。

        Args:
            plugin_name: プラグイン名。

        Returns:
            {ファイルのパス: 中身}。
        """
        with zipfile.ZipFile(self.zip_path(plugin_name)) as zf:
            return {name: zf.read(name) for name in zf.namelist()}

    def _skill_layer(self, plugin_name: str) -> LocalPluginLayer:
        """スキルを 1 つ書き、それをプラグインに入れる layer を作る。

        Args:
            plugin_name: プラグイン名。

        Returns:
            スキルとライセンスを書き出す layer。
        """
        self._write_skill(plugin_name, "変更前")
        return LocalPluginLayer(self._root / plugin_name, self._license_path)

    def _write_skill(self, plugin_name: str, content: str) -> None:
        """プラグインのスキルを書く。

        Args:
            plugin_name: プラグイン名。
            content: スキルの中身。
        """
        path = self._root / plugin_name / "skills" / "hello" / "SKILL.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
