"""GithubReleaseService のテスト。"""

import pytest

from fakes.fake_github_client import CreatedRelease


@pytest.mark.parametrize(("names", "zip_names"), [
    pytest.param(["a"], ["a.zip"], id="one_plugin"),
    pytest.param(["a", "b"], ["a.zip", "b.zip"], id="two_plugins"),
])
def test_未公開のバージョンがあれば_指定したコミットに全プラグインのzipを付けたReleaseを1つ作る(repository, names, zip_names):
    plugins = [repository.skill_plugin(name) for name in names]
    repository.update(*plugins, tag="v1")

    repository.release(*plugins, target="merge-commit")

    assert repository.github_client.created_releases == [CreatedRelease("v1", "merge-commit", zip_names)]


@pytest.mark.parametrize("names", [
    pytest.param([], id="no_plugins"),
    pytest.param(["a"], id="one_plugin"),
    pytest.param(["a", "b"], id="two_plugins"),
])
def test_未公開のバージョンがなければ_何も作らない(repository, names):
    plugins = [repository.skill_plugin(name) for name in names]
    repository.update(*plugins, tag="v1")
    repository.github_client.published_tags = {"v1"}

    repository.release(*plugins)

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
