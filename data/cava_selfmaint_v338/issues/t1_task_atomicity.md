# consensus._overlap does not fold Turkish dotted capital I

In `src/atomzero/consensus.py`, Claims with Turkish dotted capital I versus lowercase i fail to overlap: audit_consensus reports cluster_count=2, consensus_clusters=0 and cluster_claims returns 2 clusters for equivalent claims.

consensus._overlap must use repository turkish_lower case folding for tokens (including U+0130), preserving all other consensus behavior.
