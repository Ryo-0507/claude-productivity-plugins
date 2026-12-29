"""GithubReleaseService のテスト。"""

import pytest

from fakes.fake_github_client import CreatedRelease
from fakes.fake_plugin_repository import FakePluginRepository


def test_未公開のバージョンがあれば_指定したコミットに全プラグインのzipを付けたReleaseを1つ作る(repository: FakePluginRepository):
    a, b = repository.skill_plugins("a", "b")
    repository.write_entries({a: "v1", b: "v1"})

    repository.release(a, b, target="merge-commit")

    assert repository.github_client.created_releases == [CreatedRelease("v1", "merge-commit", ["a.zip", "b.zip"])]


def test_未公開のバージョンが複数あれば_公開済みを除いてそれぞれのReleaseを作る(repository: FakePluginRepository):
    a, b, c = repository.skill_plugins("a", "b", "c")
    repository.write_entries({a: "v1", b: "v2", c: "v3"})
    repository.github_client.published_tags = {"v2"}

    repository.release(a, b, c)

    assert [release.tag for release in repository.github_client.created_releases] == ["v1", "v3"]


def test_zipがエントリと違うかエントリがないプラグインがあれば_名前をすべて出して止まる(repository: FakePluginRepository):
    changed, unchanged, missing = repository.skill_plugins("changed", "unchanged", "missing")
    repository.write_entries({changed: "v1", unchanged: "v1"})
    repository.change_skill("changed")

    with pytest.raises(SystemExit, match="一致しません: changed, missing$"):
        repository.release(missing, unchanged, changed)

    assert repository.github_client.created_releases == []
