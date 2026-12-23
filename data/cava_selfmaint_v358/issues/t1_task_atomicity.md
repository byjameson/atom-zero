# accepted_tools._compile accepts falsey non-mapping provenance

In `src/atomzero/accepted_tools.py`, _compile silently accepts falsey non-mapping provenance values such as [], "" and 0 as {} instead of raising AcceptedToolError.

Require provenance to be a Mapping or missing/None; raise AcceptedToolError for any non-mapping including falsey values, preserving valid mapping and None behavior.
