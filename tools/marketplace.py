#!/usr/bin/env python3
"""marketplace.json のうち、MCP プラグインの配布物（zip）を指すエントリを管理するスクリプト。

各プラグインの `plugins/<plugin>/tools/build.py build` が出力する builds.json を入力にする。
builds.json は {name, description, file, sha256} の配列。
配布物は `<plugin>-<YYYY.MM.DD>-<コミット>` というタグの GitHub Release に置く。

サブコマンド:
  tag     プラグインの配信中のタグを出力する（未登録なら何も出力しない）
  update  builds.json の内容で marketplace.json のエントリを書き換える
  verify  marketplace.json の sha256 が builds.json と一致することを確認する

Python の標準ライブラリだけで動作する。
"""

import argparse
import json
import re
from pathlib import Path

MARKETPLACE_JSON = Path(__file__).resolve().parent.parent / ".claude-plugin" / "marketplace.json"
VERSION_PATTERN = r"\d{4}\.\d{2}\.\d{2}-[0-9a-f]{7}"


def load_marketplace() -> dict:
    return json.loads(MARKETPLACE_JSON.read_text(encoding="utf-8"))


def load_builds(dist: str) -> list:
    return json.loads((Path(dist) / "builds.json").read_text(encoding="utf-8"))


def release_tag(entry: dict) -> str | None:
    source = entry.get("source", {})
    if source.get("source") != "archive" or "/releases/download/" not in source.get("url", ""):
        return None
    return source["url"].split("/releases/download/")[1].split("/")[0]


def cmd_tag(args: argparse.Namespace) -> None:
    pattern = re.compile(rf"{re.escape(args.plugin)}-{VERSION_PATTERN}")
    tags = {tag for entry in load_marketplace()["plugins"]
            if (tag := release_tag(entry)) and pattern.fullmatch(tag)}
    if len(tags) > 1:
        raise SystemExit(f"{args.plugin} のエントリが複数のタグを指しています: {', '.join(sorted(tags))}")
    if tags:
        print(tags.pop())


def cmd_update(args: argparse.Namespace) -> None:
    marketplace = load_marketplace()
    entries = {p["name"]: p for p in marketplace["plugins"]}
    for build in load_builds(args.dist):
        entries[build["name"]] = {
            "name": build["name"],
            "description": build["description"],
            "source": {
                "source": "archive",
                "url": f"https://github.com/{args.repo}/releases/download/{args.tag}/{build['file']}",
                "sha256": build["sha256"],
            },
        }
    marketplace["plugins"] = list(entries.values())
    MARKETPLACE_JSON.write_text(json.dumps(marketplace, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def cmd_verify(args: argparse.Namespace) -> None:
    expected = {b["name"]: b["sha256"] for b in load_builds(args.dist)}
    actual = {p["name"]: p.get("source", {}).get("sha256") for p in load_marketplace()["plugins"]}
    mismatched = [name for name, sha256 in expected.items() if actual.get(name) != sha256]
    if mismatched:
        raise SystemExit(f"marketplace.json の sha256 がビルドした zip と一致しません: {', '.join(mismatched)}")
    print(f"{len(expected)} 件の sha256 が一致しました")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    tag = sub.add_parser("tag", help="プラグインの配信中のタグを出力する")
    tag.add_argument("--plugin", required=True, help="plugins/ 配下のディレクトリ名")
    tag.set_defaults(func=cmd_tag)

    update = sub.add_parser("update", help="marketplace.json を更新する")
    update.add_argument("--dist", required=True, help="build の出力先ディレクトリ")
    update.add_argument("--repo", required=True, help="このリポジトリ（owner/repo）")
    update.add_argument("--tag", required=True, help="zip を添付するリリースのタグ")
    update.set_defaults(func=cmd_update)

    verify = sub.add_parser("verify", help="marketplace.json の sha256 が builds.json と一致することを確認する")
    verify.add_argument("--dist", required=True, help="build の出力先ディレクトリ")
    verify.set_defaults(func=cmd_verify)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
