"""service のテストで共通に使う fixture。"""

from pathlib import Path

import pytest

from fakes.fake_plugin_repository import FakePluginRepository


@pytest.fixture
def repository(tmp_path: Path) -> FakePluginRepository:
    """プラグインの配布元のリポジトリを用意する。"""
    return FakePluginRepository(tmp_path)
