"""GitHub と通信しない GithubClientInterface。"""

from dataclasses import dataclass
from pathlib import Path

from clients.github_client.github_client_interface import GithubClientInterface


@dataclass(frozen=True)
class CreatedRelease:
    """create_release で作られたリリース。"""
    tag: str
    target: str
    asset_names: list[str]


class FakeGithubClient(GithubClientInterface):
    """リリースとファイルをメモリに持つリポジトリ。テストは属性を書き換えて状態を作る。"""

    def __init__(self) -> None:
        """リリースもファイルもないリポジトリを作る。"""
        self.next_tag = "new-tag"
        self.published_tags: set[str] = set()
        self.created_releases: list[CreatedRelease] = []
        self.assets: dict[str, bytes] = {}
        self.files: dict[str, str] = {}
        self.attested_workflow = ""

    def new_release_tag(self) -> str:
        return self.next_tag

    def release_asset_url(self, tag: str, asset_name: str) -> str:
        return f"https://github.example/{tag}/{asset_name}"

    def release_exists(self, tag: str) -> bool:
        return tag in self.published_tags

    def create_release(self, tag: str, target: str, asset_paths: list[Path]) -> None:
        self.created_releases.append(CreatedRelease(tag, target, [path.name for path in asset_paths]))

    def download_release_asset(self, tag: str, asset_name: str) -> bytes:
        return self.assets[asset_name]

    def verify_release_asset_attestation(self, tag: str, asset_name: str, asset: bytes, workflow: str) -> None:
        if workflow != self.attested_workflow:
            raise RuntimeError(f"{asset_name} のビルド来歴を検証できません")

    def download_files(self, tag: str, patterns: list[str], destination: Path) -> None:
        for name, content in self.files.items():
            if any(f"/{name}".startswith(pattern) for pattern in patterns):
                path = destination / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
