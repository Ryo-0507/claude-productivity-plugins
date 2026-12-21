#!/usr/bin/env python3
"""MCP プラグインをビルドし、marketplace.json の更新と GitHub Release の公開を行う。"""

import argparse
import json
import runpy
import subprocess
from collections.abc import Iterable
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from entities.plugin_build import PluginBuild
from interfaces.plugin_builder import IPluginBuilder

REPO_ROOT = Path(__file__).resolve().parent.parent


class PluginBuilders:
    """tools/plugins/<プラグイン>/build.py にある IPluginBuilder の実装。"""

    def __init__(self, repo_root: Path):
        """build.py をすべて実行し、IPluginBuilder の実装を registry に登録させる。

        Args:
            repo_root: リポジトリのルート。
        """
        self.repo_root = repo_root
        for build_script in sorted((repo_root / "tools" / "plugins").glob("*/build.py")):
            runpy.run_path(str(build_script))

    def build_all(self, verify_attestations: bool = True) -> dict[str, PluginBuild]:
        """IPluginBuilder の実装をすべて呼び、dist に zip を作る。

        Args:
            verify_attestations: ビルド来歴の証明も検証するかどうか。

        Returns:
            {プラグイン名: PluginBuild}。
        """
        builds: dict[str, PluginBuild] = {}
        for builder in IPluginBuilder.registry:
            for build in builder().build(self.repo_root / "dist", verify_attestations):
                builds[build.name] = build
        return builds


class Marketplace:
    """marketplace.json。書き換えていないエントリはそのまま保存する。"""

    def __init__(self, path: Path):
        """marketplace.json を読み込む。

        Args:
            path: marketplace.json のパス。
        """
        self.path = path
        self.data = json.loads(path.read_text(encoding="utf-8"))
        self.entries: dict[str, dict[str, Any]] = {entry["name"]: entry for entry in self.data["plugins"]}

    def save(self) -> None:
        """marketplace.json に書き戻す。"""
        self.data["plugins"] = list(self.entries.values())
        self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def sha256(self, name: str) -> str | None:
        """エントリが指す zip の sha256 を返す。

        Args:
            name: プラグイン名。

        Returns:
            sha256。エントリがなければ None。
        """
        return self.entries.get(name, {}).get("source", {}).get("sha256")

    def version(self, name: str) -> str | None:
        """エントリのバージョンを返す。zip を置いたリリースのタグと同じ値。

        Args:
            name: プラグイン名。

        Returns:
            バージョン。エントリや version がなければ None。
        """
        return self.entries.get(name, {}).get("version")

    def versions(self, names: Iterable[str]) -> set[str]:
        """指定したプラグインのバージョンを集める。

        Args:
            names: プラグイン名。

        Returns:
            バージョンの集合。
        """
        return {version for name in names if (version := self.version(name))}

    def changed_plugins(self, builds: dict[str, PluginBuild]) -> set[str]:
        """ビルドした zip の sha256 がエントリと異なるプラグインを返す。

        Args:
            builds: {プラグイン名: PluginBuild}。

        Returns:
            プラグイン名の集合。エントリがないプラグインも含む。
        """
        return {name for name, build in builds.items() if self.sha256(name) != build.sha256}

    def set_entry(self, build: PluginBuild, version: str, url: str) -> None:
        """エントリを、指定したバージョンの zip を指すように書き換える。

        Args:
            build: ビルド結果。
            version: 新しいバージョン（リリースのタグ）。
            url: zip のダウンロード URL。
        """
        self.entries[build.name] = {
            "name": build.name,
            "version": version,
            "description": build.description,
            "source": {"source": "archive", "url": url, "sha256": build.sha256},
        }


class GitHubReleases:
    """リポジトリの GitHub Release。gh コマンドで操作する。"""

    TAG_TIMEZONE = timezone(timedelta(hours=9))

    def __init__(self, repo: str):
        """操作するリポジトリを指定する。

        Args:
            repo: owner/repo 形式のリポジトリ名。
        """
        self.repo = repo

    @classmethod
    def new_tag(cls) -> str:
        """現在の JST の日時からタグを作る。

        Returns:
            YYYY.MM.DD-HHMM 形式のタグ。
        """
        return datetime.now(cls.TAG_TIMEZONE).strftime("%Y.%m.%d-%H%M")

    def asset_url(self, tag: str, zip_path: Path) -> str:
        """リリースに添付した zip のダウンロード URL を返す。

        Args:
            tag: リリースのタグ。
            zip_path: 添付する zip。ファイル名だけを使う。

        Returns:
            ダウンロード URL。
        """
        return f"https://github.com/{self.repo}/releases/download/{tag}/{zip_path.name}"

    def exists(self, tag: str) -> bool:
        """リリースが公開済みかどうかを返す。404 以外のエラーでは終了する。

        Args:
            tag: リリースのタグ。

        Returns:
            公開済みなら True。
        """
        result = subprocess.run(["gh", "api", f"repos/{self.repo}/releases/tags/{tag}", "--silent"],
                                capture_output=True, text=True)
        if result.returncode == 0:
            return True
        if "HTTP 404" in result.stderr:
            return False
        raise SystemExit(f"{tag} のリリースを確認できませんでした: {result.stderr.strip()}")

    def unreleased(self, tags: set[str]) -> set[str]:
        """まだリリースがないタグを返す。

        Args:
            tags: 確認するタグ。

        Returns:
            未公開のタグの集合。
        """
        return {tag for tag in tags if not self.exists(tag)}

    def create(self, tag: str, target: str, zip_paths: list[Path]) -> None:
        """リリースを作成し、zip を添付する。

        Args:
            tag: リリースのタグ。
            target: タグを付けるコミット。
            zip_paths: 添付する zip。
        """
        subprocess.run(["gh", "release", "create", tag, *map(str, zip_paths), "--repo", self.repo,
                        "--target", target, "--title", tag, "--generate-notes"], check=True)


def update(repo: str, repo_root: Path = REPO_ROOT) -> None:
    """中身が変わったプラグインのエントリを、新しいバージョンに向けて marketplace.json に保存する。

    Args:
        repo: owner/repo 形式のリポジトリ名。
        repo_root: リポジトリのルート。
    """
    builds = PluginBuilders(repo_root).build_all()
    marketplace = Marketplace(repo_root / ".claude-plugin" / "marketplace.json")
    releases = GitHubReleases(repo)

    changed = marketplace.changed_plugins(builds)
    if not changed:
        print("中身が変わったプラグインはありません")
        return

    # release は未公開のバージョンごとに Release を作るため、マージ時点で 1 つにまとめる
    unreleased_versions = releases.unreleased(marketplace.versions(builds.keys()))
    waiting_for_release = {name for name in builds if marketplace.version(name) in unreleased_versions}

    version = releases.new_tag()
    for name in sorted(changed | waiting_for_release):
        build = builds[name]
        marketplace.set_entry(build, version, releases.asset_url(version, build.zip_path))
        print(f"{name} を {version} に向けました")
    marketplace.save()


def release(repo: str, target: str, repo_root: Path = REPO_ROOT) -> None:
    """marketplace.json の sha256 がビルドした zip と一致すれば、未公開のバージョンを公開する。

    Args:
        repo: owner/repo 形式のリポジトリ名。
        target: リリースのタグを付けるコミット。
        repo_root: リポジトリのルート。
    """
    builds = PluginBuilders(repo_root).build_all()
    marketplace = Marketplace(repo_root / ".claude-plugin" / "marketplace.json")
    releases = GitHubReleases(repo)

    changed = marketplace.changed_plugins(builds)
    if changed:
        raise SystemExit(f"marketplace.json の sha256 がビルドした zip と一致しません: {', '.join(sorted(changed))}")

    zip_paths = [build.zip_path for build in builds.values()]
    # 待機中のリリースの実行が取り消されると、未公開のバージョンが複数残ることがある
    for version in sorted(releases.unreleased(marketplace.versions(builds.keys()))):
        releases.create(version, target, zip_paths)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    build_parser = sub.add_parser("build", help="全プラグインをビルドし、dist に zip を作る（手元での確認用）")
    build_parser.add_argument("--skip-attestations", action="store_true",
                              help="ビルド来歴の証明の検証を省く（gh にログインしていない手元での確認用）")

    update_parser = sub.add_parser("update", help="中身が変わったプラグインのエントリを新しいバージョンに向ける")
    update_parser.add_argument("--repo", required=True, help="owner/repo")

    release_parser = sub.add_parser("release", help="未公開のバージョンを GitHub Release に公開する")
    release_parser.add_argument("--repo", required=True, help="owner/repo")
    release_parser.add_argument("--target", required=True, help="リリースのタグを付けるコミット")

    args = parser.parse_args()
    if args.command == "build":
        PluginBuilders(REPO_ROOT).build_all(verify_attestations=not args.skip_attestations)
    elif args.command == "update":
        update(args.repo)
    else:
        release(args.repo, args.target)


if __name__ == "__main__":
    main()
