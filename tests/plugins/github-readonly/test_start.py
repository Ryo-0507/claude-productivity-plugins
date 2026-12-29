import json
import os
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[3] / "plugins" / "github-readonly"
SERVER_ARGS = json.loads((PLUGIN_ROOT / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]["github"]["args"]
GITHUB_TOKEN_ENV_VARS = ("GITHUB_PERSONAL_ACCESS_TOKEN", "GITHUB_TOKEN", "GH_TOKEN")


def start_command(plugin_root: Path) -> list[str]:
    return [str(plugin_root / "bootstrap" / ("start.cmd" if os.name == "nt" else "start")), *SERVER_ARGS]


def plugin_env(data_dir: Path) -> dict[str, str]:
    env = {name: value for name, value in os.environ.items() if name not in GITHUB_TOKEN_ENV_VARS}
    return {**env, "CLAUDE_PLUGIN_DATA": str(data_dir)}


def list_tools(data_dir: Path) -> list[dict]:
    with subprocess.Popen(start_command(PLUGIN_ROOT), env=plugin_env(data_dir), encoding="utf-8",
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as server:
        def send(message: dict) -> None:
            server.stdin.write(json.dumps({"jsonrpc": "2.0", **message}) + "\n")
            server.stdin.flush()

        def request(method: str, params: dict) -> dict:
            send({"id": method, "method": method, "params": params})
            for line in server.stdout:
                message = json.loads(line)
                if message.get("id") == method:
                    return message["result"]
            raise RuntimeError(f"{method} に応答せずに終了しました")

        request("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                               "clientInfo": {"name": "test", "version": "0"}})
        send({"method": "notifications/initialized"})
        page = request("tools/list", {})
        tools = page["tools"]
        while cursor := page.get("nextCursor"):
            page = request("tools/list", {"cursor": cursor})
            tools += page["tools"]
        return tools


def test_使えるツールは_すべて読み取り専用である(tmp_path: Path):
    tools = list_tools(tmp_path / "plugin data")

    assert tools
    assert [tool["name"] for tool in tools if not tool.get("annotations", {}).get("readOnlyHint")] == []


def test_同時に起動しても_どちらも使えて途中のファイルを残さない(tmp_path: Path):
    data_dir = tmp_path / "plugin data"

    with ThreadPoolExecutor() as executor:
        first, second = executor.map(list_tools, [data_dir, data_dir])

    assert first
    assert first == second
    assert len(list(data_dir.iterdir())) == 1


def test_ハッシュが違えば_起動せずに止まりファイルを残さない(tmp_path: Path):
    plugin_root = tmp_path / "tampered plugin"
    data_dir = tmp_path / "plugin data"
    shutil.copytree(PLUGIN_ROOT, plugin_root)
    assets_path = plugin_root / "bootstrap" / "assets.txt"
    assets_path.write_text(re.sub(r"\b[0-9a-f]{64}\b", "0" * 64, assets_path.read_text(encoding="utf-8")),
                           encoding="utf-8")

    result = subprocess.run(start_command(plugin_root), env=plugin_env(data_dir), encoding="utf-8", errors="replace",
                            stdin=subprocess.DEVNULL, capture_output=True)

    assert result.returncode != 0
    assert re.search("ハッシュが一致しません|Hash mismatch", result.stderr)
    assert list(data_dir.iterdir()) == []
