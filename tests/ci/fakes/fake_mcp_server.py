"""github-mcp-server の代わりに起動する、ツールの一覧だけを返す MCP サーバー。

先頭に shebang と、EXPECTED_ARGS・TOOL_PAGES の値を付けて実行ファイルにする。
"""

import json
import os
import sys

EXPECTED_ARGS: list[str]
TOOL_PAGES: list[list[dict]]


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
    has_next = page + 1 < len(TOOL_PAGES)
    return {"tools": TOOL_PAGES[page], **({"nextCursor": str(page + 1)} if has_next else {})}


def main() -> None:
    """トークンを受け取らず、期待する引数で起動されたときだけ、リクエストに応答する。"""
    if {"GITHUB_PERSONAL_ACCESS_TOKEN", "GITHUB_TOKEN", "GH_TOKEN"} & os.environ.keys():
        sys.exit("GitHub のトークンが渡されています")
    if sys.argv[1:] != EXPECTED_ARGS:
        sys.exit(f"起動引数が違います: {sys.argv[1:]}")
    for line in sys.stdin:
        request = json.loads(line)
        if "id" in request:
            result = respond(request["method"], request.get("params") or {})
            print(json.dumps({"jsonrpc": "2.0", "id": request["id"], "result": result}), flush=True)


main()
