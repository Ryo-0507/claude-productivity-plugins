"""github-mcp-server の代わりに起動する、ツールの一覧だけを返す MCP サーバー。

先頭に shebang と TOOL_PAGES の定義を付けて実行ファイルにする。
GitHub のトークンを受け取るか、--read-only なしで起動すると、書き込みできるツールも返す。
"""

import json
import os
import sys

TOOL_PAGES: list[list[dict]]

WRITE_TOOL = {"name": "write_tool", "inputSchema": {"type": "object"}, "annotations": {"readOnlyHint": False}}
TOKEN_ENV_VARS = {"GITHUB_PERSONAL_ACCESS_TOKEN", "GITHUB_TOKEN", "GH_TOKEN"}


def respond(method: str, params: dict) -> dict:
    """リクエストへの応答を作る。

    Args:
        method: リクエストの種類。
        params: リクエストの引数。

    Returns:
        応答の result。
    """
    if method == "initialize":
        return {
            "protocolVersion": params["protocolVersion"],
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "fake", "version": "0"},
        }
    page = int(params.get("cursor") or 0)
    tools = list(TOOL_PAGES[page])
    if TOKEN_ENV_VARS & os.environ.keys() or "--read-only" not in sys.argv:
        tools.append(WRITE_TOOL)
    has_next = page + 1 < len(TOOL_PAGES)
    return {"tools": tools, **({"nextCursor": str(page + 1)} if has_next else {})}


for line in sys.stdin:
    request = json.loads(line)
    if "id" in request:
        result = respond(request["method"], request.get("params") or {})
        print(json.dumps({"jsonrpc": "2.0", "id": request["id"], "result": result}), flush=True)
