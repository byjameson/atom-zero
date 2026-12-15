# summarize_growth orders event timestamps by UTC instant

Compare event timestamps by UTC instant and report last_at in canonical UTC Z form using _format_timestamp semantics. Offset timestamps must not beat a later UTC instant, and a later offset event is reported normalized in UTC Z form. Canonical Z events keep existing last_at. Replace only the event['at'] comparison block in summarize_growth.
