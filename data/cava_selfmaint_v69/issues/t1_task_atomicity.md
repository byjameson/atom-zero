# build_weekly_review converts aware now datetimes

When now is a timezone-aware datetime, convert it with astimezone() before removing tzinfo so it matches the aware string/ISO branch. Replace only the anchor = now.replace(tzinfo=None) assignment in build_weekly_review; keep the string branch and naive datetimes unchanged.
