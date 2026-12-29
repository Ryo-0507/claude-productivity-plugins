"""UpdateMarketplaceService のテスト。"""

import hashlib
import json
import os
import zipfile
from pathlib import Path

import pytest

from fakes.fake_github_client import NEW_TAG, FakeGithubClient
from fakes.fake_github_mcp_server_release import (
    CHECKSUMS_NAME, EXECUTABLES, LINUX_ARCHIVE_NAME, READ_TOOL, SERVER_ARGS, UNKNOWN_TOOL, VERSION,
    WINDOWS_ARCHIVE_NAME, WRITE_TOOL, create_upstream,
)
from fakes.fake_plugin_repository import FakePluginRepository


class Testエントリの更新:
    def test_中身が変わらなければ_未公開でもファイルの日時や権限が変わっても書き換えない(
            self, repository: FakePluginRepository, tmp_path: Path):
        [a] = repository.skill_plugins("a")
        repository.write_entries({a: "v1"})
        for path in tmp_path.rglob("SKILL.md"):
            os.utime(path, (0, 1_000_000_000))
            path.chmod(0o600)
        before = repository.marketplace_path.read_bytes()

        repository.update(a)

        assert repository.marketplace_path.read_bytes() == before

    def test_marketplace_jsonに定義していない項目があれば_消さずに止まる(self, repository: FakePluginRepository):
        content = json.dumps({**repository.marketplace(), "unknown": "value"})
        repository.marketplace_path.write_text(content, encoding="utf-8")

        with pytest.raises(TypeError, match="unknown"):
            repository.update(*repository.skill_plugins("a"))

        assert repository.marketplace_path.read_text(encoding="utf-8") == content

    def test_中身が変わったら_未公開のプラグインも同じバージョンに向けて公開済みのものは残す(self, repository: FakePluginRepository):
        changed, published, unpublished = repository.skill_plugins("changed", "published", "unpublished")
        repository.write_entries({changed: "v1", published: "v1", unpublished: "v2"})
        repository.github_client.published_tags = {"v1"}
        repository.change_skill("changed")

        repository.update(changed, published, unpublished)

        assert repository.versions() == [("changed", NEW_TAG), ("published", "v1"), ("unpublished", NEW_TAG)]

    def test_エントリのないプラグインは_ビルド対象にないものも含めて既存の並び順を変えずに末尾に加える(
            self, repository: FakePluginRepository):
        not_built, existing, new = repository.skill_plugins("not_built", "existing", "new")
        repository.write_entries({not_built: "v1", existing: "v1"})
        repository.github_client.published_tags = {"v1"}

        repository.update(new, existing)

        assert repository.versions() == [("not_built", "v1"), ("existing", "v1"), ("new", NEW_TAG)]

    def test_ディレクトリをそのまま配信するプラグインのエントリは_変えずに残す(self, repository: FakePluginRepository):
        local_plugin = {"name": "local", "description": "local の説明", "source": "./plugins/local"}
        content = {**repository.marketplace(), "plugins": [local_plugin]}
        repository.marketplace_path.write_text(json.dumps(content), encoding="utf-8")

        repository.update(*repository.skill_plugins("a"))

        plugins = repository.marketplace()["plugins"]
        assert plugins[0] == local_plugin
        assert [plugin["name"] for plugin in plugins] == ["local", "a"]

    def test_エントリは_新しいリリースに置くzipを指す(self, repository: FakePluginRepository):
        repository.update(*repository.skill_plugins("a"))

        assert repository.marketplace() == {
            "name": "marketplace",
            "owner": {"name": "owner"},
            "metadata": {"description": "description"},
            "plugins": [{
                "name": "a",
                "version": NEW_TAG,
                "description": "a の説明",
                "source": {
                    "source": "archive",
                    "url": f"https://github.example/{NEW_TAG}/a.zip",
                    "sha256": hashlib.sha256(repository.zip_path("a").read_bytes()).hexdigest(),
                },
            }],
        }

    def test_日本語は_エスケープせずに保存する(self, repository: FakePluginRepository):
        repository.update(*repository.skill_plugins("a"))

        assert "a の説明" in repository.marketplace_path.read_text(encoding="utf-8")


class Testzipの中身:
    def test_スキルだけのプラグインには_スキルとライセンスとplugin_jsonを入れる(self, repository: FakePluginRepository):
        repository.update(*repository.skill_plugins("a"))

        contents = repository.zip_contents("a")
        # 並び順が環境によって変わると、同じ中身でも sha256 が変わる
        assert list(contents) == sorted(contents)
        plugin_json = json.loads(contents.pop(".claude-plugin/plugin.json"))
        assert plugin_json == {"name": "a", "description": "a の説明", "author": {"name": "Ryo"}, "license": "MIT"}
        assert contents == {"LICENSE": b"license", "skills/hello/SKILL.md": "変更前".encode()}

    @pytest.mark.parametrize(("platform", "executable_path"), [
        ("windows", "mcp-server/github-mcp-server.exe"),
        ("mac_apple_silicon", "mcp-server/github-mcp-server"),
        ("mac_intel", "mcp-server/github-mcp-server"),
    ])
    def test_配布先のOS用の実行ファイルを入れて_それを起動する設定を書く(
            self, repository: FakePluginRepository, platform: str, executable_path: str):
        repository.update(repository.github_plugin(create_upstream(), platform))

        contents = repository.zip_contents("github")
        assert contents[executable_path] == EXECUTABLES[platform]
        command = json.loads(contents[".mcp.json"])["mcpServers"]["github"]["command"]
        assert command == f"${{CLAUDE_PLUGIN_ROOT}}/{executable_path}"

    def test_MCPサーバーは_読み取り専用で使う範囲を絞って起動する(self, repository: FakePluginRepository):
        repository.update(repository.github_plugin(create_upstream()))

        mcp_json = json.loads(repository.zip_contents("github")[".mcp.json"])
        assert mcp_json["mcpServers"]["github"]["args"] == SERVER_ARGS

    def test_MCPサーバーと同梱ライブラリのライセンスを入れる(self, repository: FakePluginRepository):
        repository.update(repository.github_plugin(create_upstream()))

        licenses = {name: content for name, content in repository.zip_contents("github").items()
                    if name.startswith("licenses/")}
        assert licenses == {
            "licenses/github-mcp-server/LICENSE": b"upstream license",
            "licenses/github-mcp-server/third-party/library/LICENSE": b"library license",
        }

    def test_MCPサーバーの実行ファイルだけに_展開後も残る実行権限を付ける(self, repository: FakePluginRepository):
        repository.update(repository.github_plugin(create_upstream(), "mac_intel"))

        with zipfile.ZipFile(repository.zip_path("github")) as zf:
            infos = zf.infolist()
        assert [info.filename for info in infos if info.external_attr >> 16 & 0o111] == ["mcp-server/github-mcp-server"]
        # Unix（3）で作ったと記録しないと、展開時に実行権限が無視される
        assert {info.create_system for info in infos} == {3}


class TestGithubMcpServerの検査:
    @staticmethod
    def assert_stops(repository: FakePluginRepository, upstream: FakeGithubClient, error: type[BaseException],
                     message: str) -> None:
        """更新が止まり、エントリが加わらないことを確かめる。

        Args:
            repository: 配布元のリポジトリ。
            upstream: 問題のある github-mcp-server のリポジトリ。
            error: 起きるはずの例外。
            message: 例外のメッセージに含まれる文字列。
        """
        with pytest.raises(error, match=message):
            repository.update(repository.github_plugin(upstream))
        assert repository.versions() == []

    def test_配布する実行ファイルのチェックサムが公式の値と1文字でも違えば_止まる(self, repository: FakePluginRepository):
        upstream = create_upstream()
        files = upstream.assets[VERSION]
        sha256 = hashlib.sha256(files[WINDOWS_ARCHIVE_NAME]).hexdigest()
        one_character_off = sha256[:-1] + ("1" if sha256[-1] == "0" else "0")
        files[CHECKSUMS_NAME] = files[CHECKSUMS_NAME].replace(sha256.encode(), one_character_off.encode())

        self.assert_stops(repository, upstream, SystemExit, f"^{WINDOWS_ARCHIVE_NAME} のチェックサムが公式の値と一致しません")

    def test_検査で起動する実行ファイルのチェックサムが別のファイルのものなら_止まる(self, repository: FakePluginRepository):
        upstream = create_upstream()
        files = upstream.assets[VERSION]
        files[CHECKSUMS_NAME] = files[CHECKSUMS_NAME].replace(LINUX_ARCHIVE_NAME.encode(), b"other.tar.gz")

        self.assert_stops(repository, upstream, SystemExit, f"^{LINUX_ARCHIVE_NAME} のチェックサムが公式の値と一致しません")

    def test_公式のワークフローがビルドしたと証明できなければ_止まる(self, repository: FakePluginRepository):
        upstream = create_upstream()
        upstream.attested_workflow = ".github/workflows/other.yml"

        self.assert_stops(repository, upstream, RuntimeError, "ビルド来歴を検証できません")

    def test_同梱ライブラリのライセンスがなければ_止まる(self, repository: FakePluginRepository):
        upstream = create_upstream()
        upstream.files[VERSION] = {}

        self.assert_stops(repository, upstream, SystemExit, "third-party ディレクトリがありません")

    def test_ツールが1つもなければ_止まる(self, repository: FakePluginRepository):
        self.assert_stops(repository, create_upstream([[]]), SystemExit, "ツールが 1 つも提供されていません")

    def test_読み取り専用と確認できないツールがあれば_全ページから探して名前をすべて出して止まる(self, repository: FakePluginRepository):
        upstream = create_upstream([[WRITE_TOOL], [READ_TOOL], [UNKNOWN_TOOL]])

        self.assert_stops(repository, upstream, SystemExit, "含まれています: write_tool, unknown_tool$")

    def test_環境変数にGitHubのトークンがあっても_MCPサーバーに渡さない(
            self, repository: FakePluginRepository, monkeypatch: pytest.MonkeyPatch):
        for name in ("GITHUB_PERSONAL_ACCESS_TOKEN", "GITHUB_TOKEN", "GH_TOKEN"):
            monkeypatch.setenv(name, "secret")

        repository.update(repository.github_plugin(create_upstream()))

        assert repository.versions() == [("github", NEW_TAG)]
