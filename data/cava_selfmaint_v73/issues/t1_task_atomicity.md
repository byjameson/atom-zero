# summarize_ledger orders record timestamps by UTC instant

Compare record timestamps by UTC instant and report last_at in canonical UTC Z form using _format_timestamp semantics. Offset timestamps must not beat a later UTC instant, and a later offset record is reported normalized in UTC Z form. Canonical Z records keep existing last_at. Replace only the record['at'] comparison block in summarize_ledger.
