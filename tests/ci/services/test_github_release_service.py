"""GithubReleaseService のテスト。"""

import pytest

from fakes.fake_github_client import CreatedRelease


def test_未公開のバージョンがあれば_指定したコミットに全プラグインのzipを付けたReleaseを1つ作る(repository):
    plugins = [repository.skill_plugin("a"), repository.skill_plugin("b")]
    repository.update(*plugins, tag="v1")

    repository.release(*plugins, target="merge-commit")

    assert repository.github_client.created_releases == [CreatedRelease("v1", "merge-commit", ["a.zip", "b.zip"])]


def test_すべて公開済みなら_何も作らない(repository):
    plugin = repository.skill_plugin("a")
    repository.update(plugin, tag="v1")
    repository.github_client.published_tags = {"v1"}

    repository.release(plugin)

    assert repository.github_client.created_releases == []


def test_公開済みと未公開が混ざっていれば_未公開のバージョンのReleaseだけを作る(repository):
    a, b, c = (repository.skill_plugin(name) for name in "abc")
    # すべて公開済みにしておくと、後から加えたプラグインだけが新しいバージョンになる
    repository.github_client.published_tags = {"v1", "v2", "v3"}
    repository.update(a, tag="v1")
    repository.update(a, b, tag="v2")
    repository.update(a, b, c, tag="v3")
    repository.github_client.published_tags = {"v2"}

    repository.release(a, b, c)

    assert [release.tag for release in repository.github_client.created_releases] == ["v1", "v3"]


def test_sha256が違うプラグインがあれば_名前をすべて出して止まる(repository):
    plugins = [repository.skill_plugin(name) for name in "cba"]
    repository.update(*plugins, tag="v1")
    repository.write_skill("c", "変更後")
    repository.write_skill("a", "変更後")

    with pytest.raises(SystemExit, match="一致しません: a, c$"):
        repository.release(*plugins)

    assert repository.github_client.created_releases == []


def test_エントリのないプラグインがあれば_名前を出して止まる(repository):
    a, b = repository.skill_plugin("a"), repository.skill_plugin("b")
    repository.update(a, tag="v1")

    with pytest.raises(SystemExit, match="一致しません: b$"):
        repository.release(a, b)

    assert repository.github_client.created_releases == []
