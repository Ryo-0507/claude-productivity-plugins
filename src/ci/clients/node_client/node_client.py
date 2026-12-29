"""HTTPS で Node.js の公式の配布物を調べる。"""

import urllib.request

from clients.node_client.node_client_interface import NodeClientInterface


class NodeClient(NodeClientInterface):
    """HTTPS で Node.js の公式の配布物を調べる。"""

    def archive_url(self, version: str, archive_name: str) -> str:
        return f"https://nodejs.org/dist/v{version}/{archive_name}"

    def fetch_checksums(self, version: str) -> dict[str, str]:
        with urllib.request.urlopen(self.archive_url(version, "SHASUMS256.txt"), timeout=120) as res:
            lines = res.read().decode().splitlines()
        return {name: sha256 for sha256, name in (line.split() for line in lines)}
