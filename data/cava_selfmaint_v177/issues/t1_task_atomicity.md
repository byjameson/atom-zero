# recommend_threshold misses feasible thresholds by rounding candidate probabilities

`recommend_threshold` in `src/atomzero/calibrate.py` builds its candidate
thresholds from a 0.01 grid and `round(predict(mapping, score), 4)`. Rounding
a predicted probability up (for example `8/9` becomes `0.8889` which is
larger than the true value) makes the candidate exclude that whole
probability level, so the highest-recall threshold meeting the precision
target can be missed. Its docstring promises "Pick the highest-recall
threshold meeting the precision target."

Build candidate thresholds from the exact predicted probabilities and a
threshold just above each one (`math.nextafter(probability, math.inf)` when
`<= 1.0`) in addition to the grid; the highest-recall feasible threshold must
be found while clean separations keep working.
