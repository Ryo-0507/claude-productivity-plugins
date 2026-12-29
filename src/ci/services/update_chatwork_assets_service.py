"""chatwork プラグインが初回の起動時に取得するファイルの一覧（assets.txt）を更新する。"""

import hashlib
from pathlib import Path

from clients.node_client.node_client_interface import NodeClientInterface
from clients.npm_client.npm_client_interface import NpmClientInterface

# chatwork-mcp-server を npm に公開するワークフロー
RELEASE_WORKFLOW = ".github/workflows/deploy.yaml"


class UpdateChatworkAssetsService:
    """chatwork-mcp-server と Node.js の URL と sha256 を調べ、assets.txt に書く。

    chatwork-mcp-server は、公式のリポジトリでビルドされたことを確かめてから書く。
    assets.txt の 1 行は「名前 URL sha256 アーカイブの中の実行するファイル」。Node.js の名前は「OS-CPU」。
    """

    # uname または PROCESSOR_ARCHITECTURE で分かる「OS-CPU」と、Node.js のアーカイブ名の末尾・実行ファイルのパス
    NODE_ARCHIVES = {
        "Darwin-arm64": ("darwin-arm64", ".tar.gz", "bin/node"),
        "Darwin-x86_64": ("darwin-x64", ".tar.gz", "bin/node"),
        "Windows-AMD64": ("win-x64", ".zip", "node.exe"),
        "Windows-ARM64": ("win-arm64", ".zip", "node.exe"),
    }
    # クラウドセッションには Node.js が入っているため、取得せずに使う
    PREINSTALLED_NODE_LINE = "Linux-x86_64 - - node"

    def __init__(self, npm_client: NpmClientInterface, node_client: NodeClientInterface, version: str,
                 node_version: str, assets_path: Path):
        """取得するバージョンと、一覧の保存先を指定する。

        Args:
            npm_client: chatwork-mcp-server のパッケージ。
            node_client: Node.js の公式サイト。
            version: chatwork-mcp-server のバージョン。
            node_version: Node.js のバージョン。
            assets_path: assets.txt のパス。
        """
        self._npm_client = npm_client
        self._node_client = node_client
        self._version = version
        self._node_version = node_version
        self._assets_path = assets_path

    def run(self) -> None:
        """取得するファイルを調べ、assets.txt に書く。"""
        lines = [self._server_line(), *self._node_lines(), self.PREINSTALLED_NODE_LINE]
        self._assets_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def _server_line(self) -> str:
        """chatwork-mcp-server を検証し、assets.txt の行を作る。

        Returns:
            assets.txt の行。
        """
        archive = self._npm_client.download_archive(self._version)
        self._npm_client.verify_provenance(self._version, archive, RELEASE_WORKFLOW)
        return " ".join(["chatwork-mcp-server", self._npm_client.archive_url(self._version),
                         hashlib.sha256(archive).hexdigest(), "package/dist/index.js"])

    def _node_lines(self) -> list[str]:
        """Node.js の、OS ごとの assets.txt の行を作る。

        Returns:
            assets.txt の行。
        """
        checksums = self._node_client.fetch_checksums(self._node_version)
        lines = []
        for platform, (suffix, extension, executable) in self.NODE_ARCHIVES.items():
            directory = f"node-v{self._node_version}-{suffix}"
            archive_name = directory + extension
            lines.append(" ".join([platform, self._node_client.archive_url(self._node_version, archive_name),
                                   checksums[archive_name], f"{directory}/{executable}"]))
        return lines
