"""プラグインのビルドとリリースの設定（plugins.toml）を表す型。"""

import tomllib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PluginSetting:
    """配布するプラグイン 1 つの設定。"""
    name: str
    description: str


@dataclass(frozen=True)
class McpServerSetting:
    """同梱する MCP サーバー 1 つの設定。plugins のキーは配布先の OS。"""
    repository: str
    version: str
    local_path: str
    upstream_license_paths: list[str]
    plugins: dict[str, PluginSetting]


@dataclass(frozen=True)
class PluginSettings:
    """plugins.toml の全体。パスはリポジトリのルートからの相対パス。"""
    out_dir: str
    marketplace_path: str
    license_path: str
    mcp_servers: dict[str, McpServerSetting]

    @classmethod
    def load(cls, path: Path) -> "PluginSettings":
        """plugins.toml を読み込む。

        Args:
            path: plugins.toml のパス。

        Returns:
            読み込んだ設定。
        """
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        mcp_servers = {
            server_name: McpServerSetting(**{
                **server,
                "plugins": {platform: PluginSetting(**plugin) for platform, plugin in server["plugins"].items()},
            })
            for server_name, server in data["mcp_servers"].items()
        }
        return cls(**{**data, "mcp_servers": mcp_servers})
