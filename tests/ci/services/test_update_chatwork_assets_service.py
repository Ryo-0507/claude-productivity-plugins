"""UpdateChatworkAssetsService のテスト。"""

import hashlib
from pathlib import Path

import pytest

from fakes.fake_node_client import FakeNodeClient
from fakes.fake_npm_client import FakeNpmClient
from services.update_chatwork_assets_service import UpdateChatworkAssetsService

VERSION = "1.2.3"
NODE_VERSION = "24.0.0"


@pytest.fixture
def npm_client() -> FakeNpmClient:
    """公式のワークフローがビルドした chatwork-mcp-server のパッケージを用意する。"""
    client = FakeNpmClient()
    client.archives = {VERSION: b"server"}
    client.attested_workflow = ".github/workflows/deploy.yaml"
    return client


@pytest.fixture
def node_client() -> FakeNodeClient:
    """Node.js の公式サイトを用意する。"""
    client = FakeNodeClient()
    client.checksums = {NODE_VERSION: {
        "node-v24.0.0-darwin-arm64.tar.gz": "mac-arm",
        "node-v24.0.0-darwin-x64.tar.gz": "mac-intel",
        "node-v24.0.0-win-x64.zip": "win-x64",
        "node-v24.0.0-win-arm64.zip": "win-arm",
        "node-v24.0.0.tar.gz": "source",
    }}
    return client


def test_取得するファイルのURLとsha256を_OSごとに書く(npm_client: FakeNpmClient, node_client: FakeNodeClient, tmp_path: Path):
    assets_path = tmp_path / "assets.txt"
    assets_path.write_text("古い内容", encoding="utf-8")

    UpdateChatworkAssetsService(npm_client, node_client, VERSION, NODE_VERSION, assets_path).run()

    node_url = "https://node.example/24.0.0/node-v24.0.0"
    assert assets_path.read_text(encoding="utf-8").splitlines() == [
        f"chatwork-mcp-server https://npm.example/1.2.3.tgz {hashlib.sha256(b'server').hexdigest()} package/dist/index.js",
        f"Darwin-arm64 {node_url}-darwin-arm64.tar.gz mac-arm node-v24.0.0-darwin-arm64/bin/node",
        f"Darwin-x86_64 {node_url}-darwin-x64.tar.gz mac-intel node-v24.0.0-darwin-x64/bin/node",
        f"Windows-AMD64 {node_url}-win-x64.zip win-x64 node-v24.0.0-win-x64/node.exe",
        f"Windows-ARM64 {node_url}-win-arm64.zip win-arm node-v24.0.0-win-arm64/node.exe",
        "Linux-x86_64 - - node",
    ]


def test_公式のワークフローがビルドしたと証明できなければ_書き換えずに止まる(
        npm_client: FakeNpmClient, node_client: FakeNodeClient, tmp_path: Path):
    npm_client.attested_workflow = ".github/workflows/other.yaml"
    assets_path = tmp_path / "assets.txt"

    with pytest.raises(RuntimeError, match="ビルド来歴を検証できません"):
        UpdateChatworkAssetsService(npm_client, node_client, VERSION, NODE_VERSION, assets_path).run()

    assert not assets_path.exists()
