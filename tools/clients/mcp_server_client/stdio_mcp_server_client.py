"""stdio で起動する MCP サーバーとやり取りする。"""

import asyncio
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import PaginatedRequestParams, Tool

from clients.mcp_server_client.i_mcp_server_client import IMcpServerClient


class StdioMcpServerClient(IMcpServerClient):
    """MCP サーバーを stdio で起動して、提供されるものを取得する。"""

    def list_tools(self, executable: Path, args: list[str], env: dict[str, str]) -> list[Tool]:
        """MCP サーバーを起動し、提供されるツールをすべて取得する。

        Args:
            executable: MCP サーバーの実行ファイル。
            args: 起動時の引数。
            env: 起動時の環境変数。

        Returns:
            ツールの一覧。
        """
        server = StdioServerParameters(command=str(executable), args=args, env=env)
        return asyncio.run(self._list_all_tools(server))

    @staticmethod
    async def _list_all_tools(server: StdioServerParameters) -> list[Tool]:
        """MCP サーバーに接続し、ページをたどってツールをすべて取得する。

        Args:
            server: 起動する MCP サーバー。

        Returns:
            ツールの一覧。
        """
        async with stdio_client(server) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.list_tools()
                tools = list(result.tools)
                while result.next_cursor:
                    result = await session.list_tools(params=PaginatedRequestParams(cursor=result.next_cursor))
                    tools += result.tools
                return tools
