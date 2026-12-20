# agent_bridge.build_task_packet coerces non-string action fields

In `src/atomzero/agent_bridge.py`, `build_task_packet` wraps action fields in
`str()`, silently accepting non-string `action_id`/`kind`/`title`/`detail`/
`acceptance` values (`123 -> "123"`, `True -> "True"`, `["x"] -> "['x']"`,
`False` title -> default) and emitting corrupted handoff packets.

`build_task_packet` must require `action_id`, `kind`, `title`, `detail`, and
`acceptance` to be strings (allowing omitted/`None` optional `title`/`detail`
defaults) and reject non-string values with `ValueError`, while preserving
trimming, defaults, `requires_human`, path/check validation, and custom
constraints.
