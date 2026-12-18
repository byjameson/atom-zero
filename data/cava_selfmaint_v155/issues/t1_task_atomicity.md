# The sandbox environment still exposes real credentials

`sanitized_env` in `src/atomzero/sandbox.py` promises a scrubbed environment
rooted in a temporary home, and `backend_info` says credential and token-like
variables are removed. The name heuristic only catches a few of them:
`MYSQL_PWD`, `SSH_AUTH_SOCK` and `GIT_CONFIG_GLOBAL` pass through verbatim, and
`APPDATA`/`LOCALAPPDATA`/`XDG_CONFIG_HOME` still point at the real user profile,
so `gh`, `gcloud`, `npm`, git and ssh can find real credentials inside the
sandbox.

Replace the selected `env.update({...})` statement so the profile directories
are redirected to the temporary home and the known credential carriers are
blanked. `HOME`, `USERPROFILE`, the temp variables and the existing git
hardening must stay unchanged.
