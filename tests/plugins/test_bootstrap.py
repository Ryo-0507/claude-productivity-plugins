from pathlib import Path

import pytest

PLUGINS_DIR = Path(__file__).resolve().parents[2] / "plugins"


@pytest.mark.parametrize("name", ["start", "start.cmd", "prepare.ps1"])
def test_起動スクリプトは_すべてのプラグインで同じである(name: str):
    scripts = list(PLUGINS_DIR.glob(f"*/bootstrap/{name}"))

    assert len(scripts) == len(list(PLUGINS_DIR.iterdir()))
    assert len({script.read_bytes() for script in scripts}) == 1
