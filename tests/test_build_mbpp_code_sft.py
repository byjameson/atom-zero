from research import build_mbpp_code_sft as build


def test_select_excludes_held_out_and_portfolio():
    rows = [{"task_id": 11}, {"task_id": 41}, {"task_id": 71},
            {"task_id": 100}, {"task_id": 550}, {"task_id": 520},
            {"task_id": 602}, {"task_id": 601}, {"task_id": 101},
            {"task_id": 510}]
    selected = [r["task_id"] for r in build.select_rows(rows)]
    assert selected == [520, 602, 601, 101, 510]


def test_make_row_is_plain_user_assistant():
    row = {"task_id": 602, "text": "Return the input.",
           "code": "def identity(value):\n    return value\n"}
    built = build.make_row(row)
    assert built["task"] == "mbpp_602"
    assert "def identity(value):" in built["user"]
    assert "raise NotImplementedError" in built["user"]
    assert "<|user|>" not in built["user"]
    assert built["assistant"].startswith("def identity")
