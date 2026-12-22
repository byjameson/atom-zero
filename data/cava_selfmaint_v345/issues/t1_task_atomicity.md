# chat_human._parse_list_task_filters misparses 'high priority' word order

In `src/atomzero/chat_human.py`, _parse_list_task_filters misparses the priority filter word order high priority; trailing word priority is treated as bare sort shorthand, so list tasks high priority yields wrong sort/priority and ChatHuman reply header includes ', priority first'.

_parse_list_task_filters must accept priority filter in either order (priority high and high priority) without treating trailing priority as bare sort shorthand, preserving bare priority sort shorthand, explicit sort priority/sorted by priority, combined filters and existing behavior.
