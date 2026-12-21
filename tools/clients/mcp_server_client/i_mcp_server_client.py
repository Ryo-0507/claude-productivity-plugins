"""MCP サーバーとやり取りするインターフェース。"""

from abc import ABC, abstractmethod
from pathlib import Path

from mcp.types import Tool


class IMcpServerClient(ABC):
    """MCP サーバーを起動して、提供されるものを取得する。"""

    @abstractmethod
    def list_tools(self, executable: Path, args: list[str], env: dict[str, str]) -> list[Tool]:
        """MCP サーバーを起動し、提供されるツールをすべて取得する。

        Args:
            executable: MCP サーバーの実行ファイル。
            args: 起動時の引数。
            env: 起動時の環境変数。

        Returns:
            ツールの一覧。
        """
