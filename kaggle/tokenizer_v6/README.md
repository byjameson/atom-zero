# atom-zero-tokenizer-v6

Private Kaggle dataset: `gkhanava/atom-zero-tokenizer-v6`.

`chat_en_bpe8k.json` is the 8k BPE tokenizer used by the 300M/6B dense
product line. It is copied from
`checkpoints/atom-zero-300m-v6-base/chat_en_bpe8k.json` and mounted by the
dense 6B-base controller eval kernel (`kaggle/two_model_eval_6b_base`).

The JSON itself is kept out of git to avoid duplicating a model asset; the
dataset is the reproducible mount point.
