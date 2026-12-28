"""UpdateMarketplaceService のテスト。"""

import hashlib
import json
import os
import zipfile

import pytest

from fakes.fake_github_client import FakeGithubClient
from fakes.fake_github_mcp_server_release import (
    CHECKSUMS_NAME, LICENSE_PATHS, LINUX_ARCHIVE_NAME, MAC_ARM_EXECUTABLE, MAC_INTEL_EXECUTABLE, READ_TOOL, VERSION,
    WINDOWS_EXECUTABLE, tool, upstream_with_tools,
)
from plugins.layers.plugin_layer.github_mcp_server_plugin_layer import GithubMcpServerPluginLayer
from plugins.packagers.plugin_packager.layered_plugin_packager import LayeredPluginPackager


def github_plugin(repository, upstream: FakeGithubClient, platform: str = "windows") -> LayeredPluginPackager:
    """スキルと github-mcp-server を入れたプラグインを作る。

    Args:
        repository: 配布元のリポジトリ。
        upstream: github-mcp-server のリポジトリ。
        platform: 配布先の OS。

    Returns:
        プラグインの packager。
    """
    return LayeredPluginPackager("github", "github の説明", repository.write_skill("github", "スキル"),
                                 GithubMcpServerPluginLayer(upstream, VERSION, LICENSE_PATHS, platform))


class Testエントリの更新:
    @pytest.mark.parametrize("published_tags", [{"v1"}, set()], ids=["published", "unpublished"])
    def test_中身が変わらなければ_marketplace_jsonを書き換えない(self, repository, published_tags):
        plugins = [repository.skill_plugin("a"), repository.skill_plugin("b")]
        repository.update(*plugins, tag="v1")
        repository.github_client.published_tags = published_tags
        before = repository.marketplace_path.read_bytes()

        repository.update(*plugins, tag="v2")

        assert repository.marketplace_path.read_bytes() == before

    def test_残りが公開済みなら_変わったプラグインだけを新しいバージョンに向ける(self, repository):
        plugins = [repository.skill_plugin("a"), repository.skill_plugin("b")]
        repository.update(*plugins, tag="v1")
        repository.github_client.published_tags = {"v1"}
        repository.write_skill("a", "変更後")

        repository.update(*plugins, tag="v2")

        assert repository.versions() == [("a", "v2"), ("b", "v1")]

    def test_残りが未公開なら_変わっていないプラグインも同じバージョンに向ける(self, repository):
        plugins = [repository.skill_plugin("a"), repository.skill_plugin("b")]
        repository.update(*plugins, tag="v1")
        repository.write_skill("a", "変更後")

        repository.update(*plugins, tag="v2")

        assert repository.versions() == [("a", "v2"), ("b", "v2")]

    def test_エントリのないプラグインは_既存の並び順を変えずに末尾に加える(self, repository):
        b, c = repository.skill_plugin("b"), repository.skill_plugin("c")
        repository.update(b, c, tag="v1")
        repository.github_client.published_tags = {"v1"}

        repository.update(repository.skill_plugin("a"), b, c, tag="v2")

        assert repository.versions() == [("b", "v1"), ("c", "v1"), ("a", "v2")]

    def test_ビルド対象にないプラグインのエントリは_そのまま残す(self, repository):
        a, b = repository.skill_plugin("a"), repository.skill_plugin("b")
        repository.update(a, b, tag="v1")
        repository.write_skill("b", "変更後")

        repository.update(b, tag="v2")

        assert repository.versions() == [("a", "v1"), ("b", "v2")]

    def test_ファイルの日時だけが変わっても_中身が変わったとは扱わない(self, repository):
        plugin = repository.skill_plugin("a")
        repository.update(plugin, tag="v1")
        for path in repository.marketplace_path.parent.rglob("*"):
            os.utime(path, (0, 1_000_000_000))

        repository.update(plugin, tag="v2")

        assert repository.versions() == [("a", "v1")]


class Testzipとエントリの中身:
    def test_MCPサーバーのないプラグインも_zipにしてエントリを加える(self, repository):
        repository.update(repository.skill_plugin("a"), tag="v1")

        zip_path = repository.out_dir / "a.zip"
        with zipfile.ZipFile(zip_path) as zf:
            assert zf.namelist() == [".claude-plugin/plugin.json", "LICENSE", "skills/hello/SKILL.md"]
        assert repository.marketplace() == {
            "name": "テスト用",
            "owner": {"name": "owner"},
            "metadata": {"description": "説明"},
            "plugins": [{
                "name": "a",
                "version": "v1",
                "description": "a の説明",
                "source": {
                    "source": "archive",
                    "url": "https://github.example/v1/a.zip",
                    "sha256": hashlib.sha256(zip_path.read_bytes()).hexdigest(),
                },
            }],
        }

    def test_日本語は_エスケープせずに保存する(self, repository):
        repository.update(repository.skill_plugin("a"), tag="v1")

        assert '"description": "a の説明"' in repository.marketplace_path.read_text(encoding="utf-8")

    @pytest.mark.parametrize(("platform", "executable_name", "executable"), [
        ("windows", "github-mcp-server.exe", WINDOWS_EXECUTABLE),
        ("mac_apple_silicon", "github-mcp-server", MAC_ARM_EXECUTABLE),
        ("mac_intel", "github-mcp-server", MAC_INTEL_EXECUTABLE),
    ])
    def test_github_mcp_serverのプラグインには_配布先のOS用の実行ファイルとライセンスと起動設定を入れる(
            self, repository, platform, executable_name, executable):
        upstream = upstream_with_tools([READ_TOOL], [READ_TOOL])

        repository.update(github_plugin(repository, upstream, platform), tag="v1")

        with zipfile.ZipFile(repository.out_dir / "github.zip") as zf:
            contents = {name: zf.read(name) for name in zf.namelist()}
            modes = {info.filename: info.external_attr >> 16 for info in zf.infolist()}
            created_systems = {info.create_system for info in zf.infolist()}
        plugin_json = json.loads(contents.pop(".claude-plugin/plugin.json"))
        mcp_json = json.loads(contents.pop(".mcp.json"))
        executable_path = f"mcp-server/{executable_name}"
        assert contents == {
            "LICENSE": b"license",
            "licenses/github-mcp-server/LICENSE": b"upstream license",
            "licenses/github-mcp-server/third-party/library/LICENSE": b"library license",
            executable_path: executable,
            "skills/hello/SKILL.md": "スキル".encode(),
        }
        assert {name for name, mode in modes.items() if mode == 0o100755} == {executable_path}
        # Unix で作ったと記録しないと、展開時に実行権限が無視される
        assert created_systems == {3}
        assert plugin_json == {
            "name": "github", "description": "github の説明", "author": {"name": "Ryo"}, "license": "MIT",
        }
        server = mcp_json["mcpServers"]["github"]
        assert server["command"] == f"${{CLAUDE_PLUGIN_ROOT}}/{executable_path}"
        assert {"--read-only", "--lockdown-mode"} <= set(server["args"])


class TestGithubMcpServerの検査:
    @staticmethod
    def assert_stops(repository, upstream: FakeGithubClient, error: type[BaseException], message: str) -> None:
        """更新が止まり、marketplace.json が変わらないことを確かめる。

        Args:
            repository: 配布元のリポジトリ。
            upstream: 問題のある github-mcp-server のリポジトリ。
            error: 起きるはずの例外。
            message: 例外のメッセージに含まれる文字列。
        """
        before = repository.marketplace_path.read_bytes()
        with pytest.raises(error, match=message):
            repository.update(github_plugin(repository, upstream), tag="v1")
        assert repository.marketplace_path.read_bytes() == before

    def test_チェックサムが公式の値と違えば_止まる(self, repository):
        upstream = upstream_with_tools([READ_TOOL])
        upstream.assets[CHECKSUMS_NAME] = f"{'0' * 64}  {LINUX_ARCHIVE_NAME}\n".encode()

        self.assert_stops(repository, upstream, SystemExit, "チェックサムが公式の値と一致しません")

    def test_公式のワークフローがビルドしたと証明できなければ_止まる(self, repository):
        upstream = upstream_with_tools([READ_TOOL])
        upstream.attested_workflow = ".github/workflows/other.yml"

        self.assert_stops(repository, upstream, RuntimeError, "ビルド来歴を検証できません")

    def test_同梱ライブラリのライセンスがなければ_止まる(self, repository):
        upstream = upstream_with_tools([READ_TOOL])
        upstream.files = {}

        self.assert_stops(repository, upstream, SystemExit, "third-party ディレクトリがありません")

    def test_ツールが1つもなければ_止まる(self, repository):
        self.assert_stops(repository, upstream_with_tools([]), SystemExit, "ツールが 1 つも提供されていません")

    @pytest.mark.parametrize("tool_pages", [
        [[READ_TOOL, tool("bad_tool", {"readOnlyHint": False})]],
        [[READ_TOOL, tool("bad_tool", None)]],
        [[READ_TOOL], [tool("bad_tool", {"readOnlyHint": False})]],
    ], ids=["writable", "no_annotations", "second_page"])
    def test_読み取り専用と確認できないツールがあれば_名前を出して止まる(self, repository, tool_pages):
        self.assert_stops(repository, upstream_with_tools(*tool_pages), SystemExit, "含まれています: bad_tool$")

    @pytest.mark.parametrize("name", ["GITHUB_PERSONAL_ACCESS_TOKEN", "GITHUB_TOKEN", "GH_TOKEN"])
    def test_環境変数にGitHubのトークンがあっても_MCPサーバーに渡さない(self, repository, monkeypatch, name):
        monkeypatch.setenv(name, "secret")

        repository.update(github_plugin(repository, upstream_with_tools([READ_TOOL])), tag="v1")

        assert repository.versions() == [("github", "v1")]
