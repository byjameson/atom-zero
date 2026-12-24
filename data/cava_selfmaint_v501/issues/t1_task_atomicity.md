# calibrate.recommend_threshold huge bound OverflowError

recommend_threshold() converts target_precision/min_recall with float(value) but catches only (TypeError, ValueError); huge ints like 10**400 raise OverflowError instead of the required ValueError('invalid <name>: ...').

target_precision=10**400 and min_recall=10**400 (also negative) must raise ValueError matching 'invalid target_precision' or 'invalid min_recall'. Valid bounds still return the normal recommendation.
