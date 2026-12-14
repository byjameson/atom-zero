# v46 final held-out code-repair bundle

Status: tasks and local verification are frozen. No GPU, no
Colab/Kaggle job, no training, no commit, and no Terminal-Bench data
read or used. This is the final one-shot generalization holdout for
terminal policies after the v45 diagnostic; it must never be trained
on.

## Held-out tasks

- tasks: 12
- task bundle SHA-256: `8197cb994fbb75edb86b50e2159c2a9e62b3e4b6be7b627688a204c3a4f34226`
- verification: `data/terminal_tool_v46/verification.json`, all_ok=true
- bundle hash rule: sha256 over `relpath + NUL + bytes + NUL` for
  every task file, sorted by repo-relative path
- each fix is a loop/conditional/recursion/accumulator rewrite in
  the 5-25 added-line window; no literal or operator swaps
- concept set kept disjoint from v45 (spiral, RPN, run-length, word
  wrap, anagrams, CSV, grid paths, ledger, next greater, column sums,
  simplify path, index words)

| task | added lines | buggy pytest | fixed pytest |
|---|---:|---|---|
| `deep_merge` | 13 | `2 failed, 4 passed in 0.12s` (exit 1) | `6 passed in 0.03s` (exit 0) |
| `pack_bins` | 17 | `5 failed, 1 passed in 0.17s` (exit 1) | `6 passed in 0.03s` (exit 0) |
| `base_convert` | 12 | `5 failed, 1 passed in 0.12s` (exit 1) | `6 passed in 0.02s` (exit 0) |
| `rain_water` | 15 | `3 failed, 2 passed in 0.13s` (exit 1) | `5 passed in 0.02s` (exit 0) |
| `lis_length` | 8 | `3 failed, 3 passed in 0.16s` (exit 1) | `6 passed in 0.03s` (exit 0) |
| `min_coins` | 9 | `5 failed, 2 passed in 0.17s` (exit 1) | `7 passed in 0.02s` (exit 0) |
| `count_inversions` | 23 | `3 failed, 3 passed in 0.13s` (exit 1) | `6 passed in 0.03s` (exit 0) |
| `topo_order` | 21 | `3 failed, 2 passed in 0.11s` (exit 1) | `5 passed in 0.02s` (exit 0) |
| `hanoi_moves` | 11 | `3 failed, 2 passed in 0.09s` (exit 1) | `5 passed in 0.02s` (exit 0) |
| `majority_element` | 15 | `2 failed, 4 passed in 0.12s` (exit 1) | `6 passed in 0.03s` (exit 0) |
| `pair_sums` | 6 | `3 failed, 3 passed in 0.10s` (exit 1) | `6 passed in 0.03s` (exit 0) |
| `nth_prime` | 20 | `5 failed, 1 passed in 0.17s` (exit 1) | `6 passed in 0.03s` (exit 0) |

Every task ships `buggy.py`, `test_buggy.py` and `fixed.py`. Each
buggy body is a short wrong algorithm; the fixed body needs real
control flow, not a repaired constant.

## File hashes (SHA-256)

| task | buggy.py | test_buggy.py | fixed.py |
|---|---|---|---|
| `deep_merge` | `a90d19267eb0fb89260d8e1187c4643b3712115ae4c5a5eae2057b6530b89587` | `f3a7f951c1356d096f66eb0af059632b0836e4995410e231ad9abd171dc04d56` | `123c36593714b54c342fcfe38228c9a1e636098c131b7e8656edb2bf9a9455f4` |
| `pack_bins` | `534bea26ad334c064ac6ed9c24d8e660321e81167606a37eeecabb9df60c0a3d` | `c566761fbda545deda73305e64a66c7045fbec24cc0eac6420787b4787698b92` | `a46d1be8bdd411e1ec2f4e84ecca073452c1a3585896730d18bbf835b8f9e53d` |
| `base_convert` | `49bdbe05e1367e251076017d6325184259e13fd1f467fb7e596c7af501fc5d5f` | `f6387a2b7ed72fcb8f581fa344bae0358b52a316245525cc33c275a75bc81a2e` | `3cf53567676d4b4bbbd176d2a4841e9787bd820c1cfacd1f2b3bcc183a2abec2` |
| `rain_water` | `5142fba78fe03d1f44b4e571d0ed7ff672ccd175705eeafc334a432e83b97dfb` | `5ad9791950800ae0120efe6bebc65efcfad23307c7e004ad7d12910f5f3943f4` | `f41d9bf3dab92d52b3b705048d6e189196845acdb71be41f34c316ff7c26aa24` |
| `lis_length` | `dc26413975bc159e1b61b91c424fcef8dab1f8c37e6f9407bf59e1390e051bbb` | `5d2bd7e8d522f9e2dfb1f3ebcbb34b2e3ae92e6a2cf7cf8babacb06035b06886` | `0490a2b493d6c8a436902b364ebb2bf65c67a9b5360dfced74e126e5dd6df445` |
| `min_coins` | `d41d3bdef8682c6994c9acbd4573a8bac8ef4c2ddc39ed0870284b24ce118805` | `38b317dea01c6b33da35f3a4ac4a4e0d1c7eef64918aa62e62698175bd0ebefa` | `b360e0314af31add4fc2ee45ecd4e0652647ccb860b584dfb3730f819e94fcca` |
| `count_inversions` | `2b9209adec2fca795231a9edbdac8e5737f2a9ce300aace586e87627b1e4c68f` | `0595d71b288eb9fef3db13fbe94927bb576967d24e3de0c87596b3322d8edd39` | `7d20a113288f431e32af1e54ec8d5de09d61ff8ded4023b23e47dfe584eba6d8` |
| `topo_order` | `0bc03fbbd9ad5df8e2b35b3f82e9c3ff917c9fcec574db2209124e4a9c61e200` | `a2691656d467e4dc408b92db79d30e7558733246bf97e04416e4c56b2584bfa0` | `c191d7a7d4d1015fb2a97e647cda5a403635e5aceda9c9e1ecf8f443386ce49c` |
| `hanoi_moves` | `52764fe5a4f2510bc86f267139d376b9a0e10ba5f44005c198889eb2247c6cfd` | `aa5b4d41ed16cfcb32f5d451327065e735d29d49a9eda5b95d431904744e9465` | `7339f652862f62fd86487ad3ed9cf9bc39a9bd973b4855fb2e681fc4153a582f` |
| `majority_element` | `a27905bc8763184bc4990427ae2e369e3263a90d9069c4549d623a1d55900256` | `dc8a395540a254c4be35faf354b0d65fa2d5750992645aa59c5dc42a63ce4192` | `b39c44c38ceb6c8982a2edac788df8e3545f2155747ae38e0f4ef2c5414957bb` |
| `pair_sums` | `632f376475038d98e933a37fa180e3d733daaabadbaa135846aaa1cc8695cbd7` | `33484a53fdb0229010f353e535efc982d409098cf178eea71a73d1b69fdb171a` | `c4fdc62b59519e43f014db93ddda76a6053a0aec21788204fd65a8bfa442fc9a` |
| `nth_prime` | `fd60cf55498b448fe70f5e81d5b94448f971b572b2ffcae170fb854707a71711` | `f3bc842650275ce86b6007c4f08f9df9a8c36d554f430fcbe57901703a3bd5ac` | `e66ae78dc1cd75d0e597d3c913117317a176397fe754c7b88af0ad2fc9b90a2e` |

## Use

- run once against the frozen policy; do not train on it
- record pass/fail per task before and after the repair attempt
- keep the failed runs and exact tails
