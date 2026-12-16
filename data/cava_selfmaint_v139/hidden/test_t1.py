import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.briefing import rename_task_tag


def test_rename_failure_does_not_mutate_tasks():
    data = {"tasks": [{"tags": ["work"], "text": "no id"}]}
    with pytest.raises(ValueError):
        rename_task_tag(data, "work", "home")
    assert data["tasks"][0]["tags"] == ["work"]


def test_rename_still_renames_tasks_with_ids():
    data = {"tasks": [{"id": 1, "tags": ["work", "home"]},
                      {"id": 2, "tags": ["home"]}]}
    result = rename_task_tag(data, "work", "personal")
    assert result["task_ids"] == [1]
    assert data["tasks"][0]["tags"] == ["personal", "home"]
    assert data["tasks"][1]["tags"] == ["home"]
