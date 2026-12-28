"""GithubReleaseService のテスト。"""

import pytest

from fakes.fake_github_client import CreatedRelease


def test_creates_release_with_all_zips(repository):
    """未公開のバージョンがあれば、指定したコミットに全プラグインの zip を付けた Release を 1 つ作る。"""
    plugins = [repository.skill_plugin("a"), repository.skill_plugin("b")]
    repository.update(*plugins, tag="v1")

    repository.release(*plugins, target="merge-commit")

    assert repository.github_client.created_releases == [CreatedRelease("v1", "merge-commit", ["a.zip", "b.zip"])]


def test_creates_nothing_when_all_versions_are_published(repository):
    """すべて公開済みなら、何も作らない。"""
    plugin = repository.skill_plugin("a")
    repository.update(plugin, tag="v1")
    repository.github_client.published_tags = {"v1"}

    repository.release(plugin)

    assert repository.github_client.created_releases == []


def test_creates_release_for_each_unpublished_version(repository):
    """公開済みと未公開のバージョンが混ざっていれば、未公開のものだけを作る。"""
    a, b, c = (repository.skill_plugin(name) for name in "abc")
    # すべて公開済みにしておくと、後から加えたプラグインだけが新しいバージョンになる
    repository.github_client.published_tags = {"v1", "v2", "v3"}
    repository.update(a, tag="v1")
    repository.update(a, b, tag="v2")
    repository.update(a, b, c, tag="v3")
    repository.github_client.published_tags = {"v2"}

    repository.release(a, b, c)

    assert [release.tag for release in repository.github_client.created_releases] == ["v1", "v3"]


def test_stops_when_sha256_does_not_match(repository):
    """sha256 が marketplace.json と違うプラグインがあれば、その名前をすべて出して止まる。"""
    plugins = [repository.skill_plugin(name) for name in "cba"]
    repository.update(*plugins, tag="v1")
    repository.write_skill("c", "変更後")
    repository.write_skill("a", "変更後")

    with pytest.raises(SystemExit, match="一致しません: a, c$"):
        repository.release(*plugins)

    assert repository.github_client.created_releases == []


def test_stops_when_entry_is_missing(repository):
    """marketplace.json にエントリのないプラグインがあれば止まる。"""
    a, b = repository.skill_plugin("a"), repository.skill_plugin("b")
    repository.update(a, tag="v1")

    with pytest.raises(SystemExit, match="一致しません: b$"):
        repository.release(a, b)

    assert repository.github_client.created_releases == []
