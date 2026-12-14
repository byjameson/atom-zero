# v45 held-out code-repair bundle

Status: tasks and local verification are frozen. No GPU, no
Colab/Kaggle job, no training, no commit, and no Terminal-Bench data
read or used. This bundle exists once for a single generalization
measurement of the frozen v44 1.5B terminal adapter, without any
training on these tasks.

## Held-out tasks

- tasks: 12
- task bundle SHA-256: `4b18c9e5ce2531372addec63d2afc87782b2fb29d3b01fbdc089d1974bc525b1`
- verification: `data/terminal_tool_v45/verification.json`, all_ok=true
- bundle hash rule: sha256 over `relpath + NUL + bytes + NUL` for
  every task file, sorted by repo-relative path
- each fix is a loop/conditional/accumulator/index rewrite adding at
  least two lines; no single literal or operator swaps

| task | added lines | buggy pytest | fixed pytest |
|---|---:|---|---|
| `spiral_order` | 22 | `3 failed, 3 passed in 0.12s` (exit 1) | `6 passed in 0.01s` (exit 0) |
| `expand_run_length` | 12 | `4 failed in 0.12s` (exit 1) | `4 passed in 0.01s` (exit 0) |
| `simplify_path` | 10 | `2 failed, 2 passed in 0.07s` (exit 1) | `4 passed in 0.01s` (exit 0) |
| `next_greater` | 5 | `3 failed, 2 passed in 0.13s` (exit 1) | `5 passed in 0.01s` (exit 0) |
| `evaluate_rpn` | 16 | `4 failed, 1 passed in 0.10s` (exit 1) | `5 passed in 0.01s` (exit 0) |
| `word_wrap` | 13 | `3 failed, 2 passed in 0.10s` (exit 1) | `5 passed in 0.02s` (exit 0) |
| `anagram_groups` | 9 | `4 failed, 1 passed in 0.10s` (exit 1) | `5 passed in 0.02s` (exit 0) |
| `count_paths` | 15 | `4 failed, 2 passed in 0.11s` (exit 1) | `6 passed in 0.02s` (exit 0) |
| `column_sums` | 6 | `3 failed, 2 passed in 0.10s` (exit 1) | `5 passed in 0.01s` (exit 0) |
| `split_csv` | 25 | `3 failed, 2 passed in 0.09s` (exit 1) | `5 passed in 0.01s` (exit 0) |
| `index_words` | 6 | `3 failed, 1 passed in 0.12s` (exit 1) | `4 passed in 0.02s` (exit 0) |
| `run_ledger` | 16 | `5 failed, 1 passed in 0.09s` (exit 1) | `6 passed in 0.02s` (exit 0) |

Every task ships `buggy.py`, `test_buggy.py` and `fixed.py`. Each
buggy body is a short wrong algorithm; the fixed body needs real
control flow, not a repaired constant.

## File hashes (SHA-256)

| task | buggy.py | test_buggy.py | fixed.py |
|---|---|---|---|
| `spiral_order` | `58edc4a5f653c4f7ff416431980dcd1bde0fb6bfae452f8f5da9115f975146e8` | `f37a6d26285f9c6c947075fc057ff067f57215148040e700340d9e9b282e5641` | `050584c07ef40cf2ff9f32c94a99031af927452e46000a20edb18dda70ec652d` |
| `expand_run_length` | `07db831b8ee8f1feebf6a03fea2739dd4dea6f80fe638baf7be60232334c1a11` | `2bfaa558bdeaa3d440fde4186d4b656d0ee597f8628b455557ac3b76c899900f` | `b7d72b632d2255ecc12d1e906820d77dd515c1bb47706d637052a98838ccf999` |
| `simplify_path` | `db21c092773b9c115e6a1b89f788743880b968e563d545b3f2b1e48f74f5ec85` | `4be6eacf840070f3711d105fe9c292e87eb63695095e1b78e3695b460983d48f` | `77642da6d92c2f8026ef985cdc7231203de7aef1010b61610f4f8a364279dbe5` |
| `next_greater` | `6e62fd529044963a2dce13a401e81c40733f949c6bf4fa71a9357b01721a40da` | `1eebfa6bf99057ebd1249ca1aad5585ac7db72eb51946f089ed444c2881c455b` | `8e88c05ba89c0fafab1f22f209fc772307f44b29bacbf51493cbce1dbca54568` |
| `evaluate_rpn` | `4602076a4ec03b06535e4765abdba9c3b0c74d9358aa5dad1f52d311926633d4` | `32a0f5f45bc1a0c43d53760a95eab91e3b5f1688bc7cefe38ab342af1a2709af` | `1e748b25f523b659d72899bc1aa7feb06c13ca6cf26317199c1fcb537742659f` |
| `word_wrap` | `4713e11bde464ff9cff990c7fd63a45086f866e0483b04599260f6bec669d3cc` | `d07720fac9316ea72e13e7f4218772c8f21bb7cd7ac21276711d750f6b6ce13e` | `eb73dd84b0db6391f35d7b75d1e2d887e9c4e737d497af37e30fdff41e733ec5` |
| `anagram_groups` | `b79e786786b959a855e6f5c7b71f1e29c3916bbbf612705b6081299dd9d9cf13` | `c9c2c3a9e170c2f2bf4016751b7e85ee35dc48c194789133a111f94e1c5a7869` | `f0cd6dd8910d95f803e76f3f29cf627a3a41fc11e1b075d9d57c784139efaf0d` |
| `count_paths` | `50eb793bf71f531f13ff3d113ba6b13d3f51e0ca5f4475758758276bbd1876ef` | `42d606fa15d34b75e02e184863490f3f6ff891c3d5142554d44520305c014166` | `524a07d9871a40f46db1d5775318b8d11b5c36987de5d50b4a02fdffb2dfe454` |
| `column_sums` | `3eecef45532adc194dd82ee97b9d8db37401bf92017ea30cb51fdc578964c2a1` | `486063603ed6492b268dbc3d71c171a7a3c94bee1e0e08f51c9ec0730d5b4bbf` | `f84c959628a9bcd756ec9ab3cb544d93ac093074b199cb24c6723d573a15deaf` |
| `split_csv` | `288f03ec8d63a163a8574fddc3708b6b5d75a297f66de24e50c7c3cb2b5d454f` | `a8080580e30b9dbf2219f9075c15750b34fb005d57fcad5dcd67e59b52416e06` | `789940ede1fd7854c2df1f53f756881b24ec958524756d828834325ad5763f7d` |
| `index_words` | `687bcc13c5c986b6af01da5f7efbd2b9265b23d271af2b43ae720be94adc5e92` | `983dca32a46bf73dae3296f428af81472bc78f12c4260fea461dbe2846ec02fb` | `2a554c4246c03dc3d7aead10733bea0468fcf1069e9b0b4ca9fbb1774872fa3d` |
| `run_ledger` | `3ee8d48518f7daf8ba18994a3cd8e52eba12345801a3e14364574f1684a004eb` | `2503aefa99d7069a943f43725bee58393318ef782f74be3eb9c4429cbe7e1223` | `05d5d4e22b44cdc80553cf59f541316f51284d2875e8b38c16b8d0502e51962b` |

## Use

- run once against the frozen v44 adapter; do not train on it
- record pass/fail per task before and after the repair attempt
- keep the failed runs and exact tails
