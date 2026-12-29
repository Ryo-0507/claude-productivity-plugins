"""プラグインのビルドとリリースの設定（plugins.toml）を表す型。

from_dict は、plugins.toml の対応する表を受け取って型に変換する。
"""

import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class PluginSetting:
    """配布するプラグイン 1 つの設定。"""
    name: str
    description: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PluginSetting":
        return cls(
            name=data["name"],
            description=data["description"],
        )


@dataclass(frozen=True)
class PlatformPluginsSetting:
    """配布先の OS ごとのプラグインの設定。"""
    windows: PluginSetting
    mac_apple_silicon: PluginSetting
    mac_intel: PluginSetting

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PlatformPluginsSetting":
        return cls(
            windows=PluginSetting.from_dict(data["windows"]),
            mac_apple_silicon=PluginSetting.from_dict(data["mac_apple_silicon"]),
            mac_intel=PluginSetting.from_dict(data["mac_intel"]),
        )


@dataclass(frozen=True)
class McpServerSetting:
    """同梱する MCP サーバー 1 つの設定。"""
    repository: str
    version: str
    local_path: str
    upstream_license_paths: list[str]
    plugins: PlatformPluginsSetting

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "McpServerSetting":
        return cls(
            repository=data["repository"],
            version=data["version"],
            local_path=data["local_path"],
            upstream_license_paths=data["upstream_license_paths"],
            plugins=PlatformPluginsSetting.from_dict(data["plugins"]),
        )


@dataclass(frozen=True)
class NodeSetting:
    """MCP サーバーを動かす Node.js の設定。"""
    version: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "NodeSetting":
        return cls(version=data["version"])


@dataclass(frozen=True)
class ChatworkMcpServerSetting:
    """初回の起動時に取得する chatwork-mcp-server の設定。"""
    repository: str
    package: str
    version: str
    assets_path: str
    node: NodeSetting

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ChatworkMcpServerSetting":
        return cls(
            repository=data["repository"],
            package=data["package"],
            version=data["version"],
            assets_path=data["assets_path"],
            node=NodeSetting.from_dict(data["node"]),
        )


@dataclass(frozen=True)
class McpServersSetting:
    """MCP サーバーごとの設定。"""
    chatwork: ChatworkMcpServerSetting
    github: McpServerSetting

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "McpServersSetting":
        return cls(
            chatwork=ChatworkMcpServerSetting.from_dict(data["chatwork"]),
            github=McpServerSetting.from_dict(data["github"]),
        )


@dataclass(frozen=True)
class PluginSettings:
    """plugins.toml の全体。パスはリポジトリのルートからの相対パス。"""
    out_dir: str
    marketplace_path: str
    license_path: str
    mcp_servers: McpServersSetting

    @classmethod
    def load(cls, path: Path) -> "PluginSettings":
        """plugins.toml を読み込む。

        Args:
            path: plugins.toml のパス。

        Returns:
            読み込んだ設定。
        """
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        return cls(
            out_dir=data["out_dir"],
            marketplace_path=data["marketplace_path"],
            license_path=data["license_path"],
            mcp_servers=McpServersSetting.from_dict(data["mcp_servers"]),
        )
