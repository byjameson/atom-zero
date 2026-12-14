# v50 final held-out code-repair bundle

Status: tasks and local verification are frozen. No GPU, no
Colab/Kaggle job, no training, no commit, and no Terminal-Bench data
read or used. This is the final one-shot generalization holdout for
the DAgger-trained 1.5B terminal policy; it must never be trained
on.

## Held-out tasks

- tasks: 12
- task bundle SHA-256: `de42e0671e57a7e8316a30797d1f1dc30c6edce952c67a4049f8b8bc37e61269`
- verification: `data/terminal_tool_v50/verification.json`, all_ok=true
- bundle hash rule: sha256 over `relpath + NUL + bytes + NUL` for
  every task file, sorted by repo-relative path
- each fix is a loop/conditional/recursion/accumulator rewrite in
  the 5-25 added-line window; no literal or operator swaps
- concept set disjoint from v45 (spiral, RPN, run-length, word wrap,
  anagrams, CSV, grid paths, ledger, next greater, column sums,
  simplify path, index words) and v46 (deep merge, bin packing, base
  conversion, rain water, LIS, coin change, inversions, topo sort,
  Hanoi, majority, pair sums, primes)

| task | added lines | buggy pytest | fixed pytest |
|---|---:|---|---|
| `morse_decode` | 17 | `4 failed, 1 passed in 0.10s` (exit 1) | `5 passed in 0.03s` (exit 0) |
| `template_render` | 17 | `3 failed, 2 passed in 0.16s` (exit 1) | `5 passed in 0.02s` (exit 0) |
| `scrabble_score` | 11 | `4 failed, 1 passed in 0.18s` (exit 1) | `5 passed in 0.02s` (exit 0) |
| `luhn_check` | 13 | `4 failed, 2 passed in 0.12s` (exit 1) | `6 passed in 0.03s` (exit 0) |
| `clock_angle` | 6 | `4 failed, 2 passed in 0.12s` (exit 1) | `6 passed in 0.03s` (exit 0) |
| `pascal_row` | 10 | `3 failed, 1 passed in 0.11s` (exit 1) | `4 passed in 0.02s` (exit 0) |
| `gray_code` | 7 | `2 failed, 3 passed in 0.11s` (exit 1) | `5 passed in 0.02s` (exit 0) |
| `collatz_steps` | 10 | `3 failed, 2 passed in 0.17s` (exit 1) | `5 passed in 0.03s` (exit 0) |
| `next_permutation` | 10 | `3 failed, 5 passed in 0.11s` (exit 1) | `8 passed in 0.05s` (exit 0) |
| `dutch_flag` | 15 | `3 failed, 3 passed in 0.17s` (exit 1) | `6 passed in 0.04s` (exit 0) |
| `stock_profit` | 10 | `4 failed, 2 passed in 0.14s` (exit 1) | `6 passed in 0.03s` (exit 0) |
| `tic_tac_toe_winner` | 11 | `4 failed, 2 passed in 0.12s` (exit 1) | `6 passed in 0.03s` (exit 0) |

Every task ships `buggy.py`, `test_buggy.py` and `fixed.py`. Each
buggy body is a short wrong algorithm; the fixed body needs real
control flow, not a repaired constant.

## File hashes (SHA-256)

| task | buggy.py | test_buggy.py | fixed.py |
|---|---|---|---|
| `morse_decode` | `50624ca07d296f08dbb26a50c4c0ad3ed1ada8b1706186c4df6758220739b458` | `b80f90843868df2b644926014235fd26b9547a063a6558baf30b8b6f3c979171` | `b5c1d327d40704e351b9d7e1397c964ea388814341c4e79bbb73f6c49986d626` |
| `template_render` | `3de75cd94f07edb17b4b05b457a5722539ab3395981af8f4470ba286f41537e1` | `32c8a7e3f0979aff76672d86738ac896ce9c8fa1953701eefc7085a14030802e` | `b5297fae75527447a2a023d3545a35576787f1956bfa9c8b1a0ff10a576d068a` |
| `scrabble_score` | `76f14a5891169e863dd9b1fa3babac2bde021700e5df66a406ae19ec78779af8` | `137bcb7dce22fd645f26dbbda31a07c8835fe60cd2bf0ad07f2d81f3fdbf4929` | `d2f7f65522c01d07a190bf72108c122cfdf43757f1a38248e19d0d070cf24b43` |
| `luhn_check` | `59246eb28b737c61b710ccebf040e0cd44e7eaaf7de51bb52ed49c025f4f5545` | `f6ce8d232c1fb1973b73d476584de074d02fe0ad9124c94d91dc08f1a1254068` | `a59d77d446334928c8c76b6b13cdc9948fe1d20cd1d30a2796953911b7ef4b0f` |
| `clock_angle` | `9dd1c7363b0cd322747c0b665e64d538346c593c09cddb9f9ae6ab95cf393eb7` | `6e0637cae3fa39cb817cf45ad999efbda853c92c73c6d3f976bcb657b0f970e5` | `b3fc01f3d067956af5a40e9a23e7abda2143d47bf97fbad9902bd0aaa2e32e6b` |
| `pascal_row` | `df6fe92f6e19f8fb396ee347ccf935cee16b8e2f226629b79c0133e75ef9c1dd` | `ddd000dd32b32f56610fceb7ed1b610a091e79321def244ba350000e71004d4a` | `accf1eaa97edf1509ab22244c555d9bd7c9e5fbcde65c9e1dad018cfe35d86e0` |
| `gray_code` | `6c6ace154893f5b903ddbf2ccc988a122cfca7edfce0962f06220ac97953f4d6` | `0fd5167aea605c9a03c696a92f40e0a3abdc36f5efd16b8d3f33377999aa5c36` | `613ea565c85c5c41bf4dd82834f5423ed50549a73a210d5edfb14f5c1029464d` |
| `collatz_steps` | `9f9f099b479297a161ccbd916909c0cd95078acc8f6e3059316e0a23dbdafe7f` | `5ed52d15636f5c4c60defa3811388e3394e9a35fc76022301f5e70de092bb4b9` | `eaad92bbc6f9d205ae0ed4c4184640a4f37945f95b006d13d250c6a169f29d98` |
| `next_permutation` | `75abda6f7035ddbf0e6f37969135f41c0fa2094f2b0e2a210db8f339316e93a0` | `16659cc4fb51d410087a321c1706e719628875177de9d22f921e3d7c7e70d5d6` | `75eecd3a907f84538c8e580534a6c0f7d3f7fcf234da19149bb0bb749a616e56` |
| `dutch_flag` | `5f70f0f2200c5d0b7fb2600b4b7d36ac5e16b76e9b8e3ddf7d32b82ededb684b` | `42fdb398ded58ba734424fde51f04498b8e0c2ac6c3ab74c3f44b61dbb23470a` | `9fe99f3308875c585c29f69c33dbcffe16d8b80b92509d31013a2d28995fa8fa` |
| `stock_profit` | `b57ccb0434343097650205acb8d5ad35ae93c01ff1fbd057b3933345580ac82f` | `2590858c316953c30b34414732b7fe1a83b15501f0c090fe567a501401a5f125` | `b2aa23b29542d629d6e91439d6ee8748c49d46d7e21f74ce9b1916cc2d48e8f2` |
| `tic_tac_toe_winner` | `386d29d3bef869b4f3fd19c900c198d96871cda8695ae9346ba18e10d3cdb27c` | `20d0ac299ba66faa873b537a6c58624b9e0a45e8f37626585ec44b62e796f2fe` | `92391081d0c52634d1ceb0b7dbc4de060f9217a9eef02bc7a6caac6c78483469` |

## Use

- run once against the frozen policy; do not train on it
- record pass/fail per task before and after the repair attempt
- keep the failed runs and exact tails
