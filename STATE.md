# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + Streamft + JEPA)
  kanıt disipliniyle sürekli geliştirmek; ayrı dalları birbirini besleyen bir
  döngüye sokmak. JEPA olgunlaşınca ayrı applied branch + gate ile Atom Zero'ya
  entegre edip karşılaştırmak. Yerel-only repo: push/PR/paylaşım yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: `61459610` (v343-v345 kapanış docs/STATE;
  fix commit `7cd51018`). Gate tally: **157/323** (v343 FAIL 0/1, v344 PASS
  1/1, v345 FAIL 0/1 kapandı).
- Parent repo (streamft) son commit: `441112b` (audit 31 entegre, tüm streamft
  testleri **1188 passed**; RESULT_STRESMFT_AUDIT31 atom docs `fc4e48da`).
- Tam test suite v340-v342 sonrası: **5170 passed** (754.60 s;
  `tmp/full_tests_after_v342.log`); v343-v345 sonrası suite çalışıyor
  (`tmp/full_tests_after_v345.log`).
- Applied JEPA Round1 (`research/jepa-applied-round1`, `6f183386`, worktree
  `jepa_applied_round1_wt`): 12 final koşu lokal RTX 3050'de arka planda.
  Bitenler: rolece_dense s0 .1194/.0250, s1 .1333/.0111, s2 .1194/.0139;
  rolejepa_final s0 .1083/.0111, s1 .0944/.0167 (arith/date). Dense anchor
  düşük -> gate muhtemelen NO-GO; frozen eval tuning yok, 12 koşu tamamlanacak.
- Lium: pod yok (`lium ps` boş), bakiye **$99.2136**; pod12 `atomzero-gates12`
  v343-v345 sonrası destroy edildi (12m ~$0.06).
- BOINC Central kullanılmıyor (CPU yavaş, CUDA probe Podman/CDI hatası; batch
  295/296/297 iptal). Colab GPU kotası dolu; Kaggle AUP/batch endpoint'e uygun
  değil.
- Streamft audit 32 + Cava audit 46 subagent'ları arka planda çalışıyor.

## Son yapılanlar (son 5-10 madde)
- v343 FAIL, v344 PASS, v345 FAIL kapatıldı (`7cd51018`): fix/hidden test/
  RESULT V343-V345/ledger; targeted 67/66/67 passed; pod12 destroy.
- Streamft audit 31 entegre (`441112b`): fix_rotary explicit head_dim,
  grow_checkpoint dim validation, synth_main arg validation; 39 yeni hidden
  test, parent 1188 passed; RESULT_STREAMFT_AUDIT31 (`fc4e48da`).
- v343-v345 audit45 paketlendi+doğrulandı (`7fb6781d`).
- Tam test suite v340-v342 sonrası: 5170 passed (`1ee2e576`).
- STATE.md eklendi/güncellendi; CONTINUE_HERE Update 36-38 eklendi.
- Applied JEPA Round1 final 12 koşu başlatıldı; 5 koşu bitti.
- v340 FAIL, v341 FAIL, v342 PASS kapatıldı; Streamft audit 30 entegre;
  BOINC CUDA probe sonuçları kaydedildi.

## Sıradaki adımlar
1. Audit 46 (v346-v348) bitince paketle+validate et, Lium pod13 aç, gate'leri
   koştur, kapat ve pod'u hemen destroy et (`lium ps` boş + bakiye doğrula).
2. Audit 32 sonucunu entegre et (mirror + reference patch + hidden testler,
   tüm streamft testleri, RESULT doc + commit).
3. Applied Round1 12 koşu bitince `jepa_applied_round1_aggregate.py` +
   `jepa_applied_round1_product_eval.py`; sonucu commit et (muhtemelen NO-GO),
   train-only teşhis yaz, frozen eval tuning yapma.
4. Full suite sonucunu (`tmp/full_tests_after_v345.log`) kaydet; CONTINUE_HERE/
   HANDOFF/STATE/ledger güncelle.

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen veri SHA olmadan ürün
  entegrasyonu/yetenek iddiası yok. JEPA applied gate PASS etmeden `src/atomzero`
  değişmez.
- Applied Round1'de holdout/mix dosyaları worktree'den çıkarıldı; sadece
  `arith_train`/`date_train`/manifest kullanılıyor; D silmeleri commit edilmez.
- Lium gate koşuları: aynı `cava_14b_server.py` 4-bit nf4, SSH port-forward
  (`18001 -> pod:8000`); her batch sonrası pod derhal rm, `lium ps` boş kontrol.
- BOINC şu an kullanılmıyor. Subagent modeli `opendesign/deepseek-v4.1-flash-1214`.

## Değişen dosyalar (son commit'ler)
- Atom: `STATE.md`, `docs/CONTINUE_HERE.md`, `docs/RESULT_CAVA_AGENT_SELFMAINT_V343..V345.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`, `src/atomzero/{chat_human,web_research}.py`,
  `tests/test_{chat_human_looks_like_question_word_boundary,web_research_html_to_text_eof_flush,chat_human_list_task_priority_word_order}.py`,
  `docs/RESULT_STREAMFT_AUDIT31_2026-12-22.md`.
- Parent: `streamft/{disk_quant_store,spiking_grow,easy}.py`,
  `tests/test_streamft_audit31_*.py`.
- Applied JEPA worktree: `research/jepa_applied_round1_*.py`, manifest,
  `tests/test_jepa_applied_round1_contracts.py`, `docs/JEPA_APPLIED_ROUND1_PREREG.md`.

## Test/doğrulama komutları ve son sonuçlar
- Full suite: `python -m pytest -q` -> **5170 passed** (v340-v342 sonrası);
  v343-v345 sonrası çalışıyor (`tmp/full_tests_after_v345.log`).
- Streamft: parent `tests/test_streamft*.py` -> **1188 passed** (audit31 sonrası).
- v343-v345 targeted+hidden: 67/66/67 passed; validate: problems [],
  base_passed false, reference_passed true.
- Applied Round1 contracts: 9 passed + test_jepa 36 passed.

## Bilinen hatalar/riskler
- Applied Round1 dense anchor çok düşük (.1194/.0250 vb.): gate NO-GO olası;
  frozen eval tuning yasak, train-only teşhis + yeni prereg planlanmalı.
- Lium pod açılırsa her kullanımdan sonra destroy + `lium ps` boş doğrulanmalı.
- Çalışma ağacında ilgisiz değişiklik/untracked dosyalar var (kaggle/*,
  research/results/*, docs/drafts/*, docs/BATCH_1.7.0_PLAN.md, dist_*); sadece
  açık path'ler stage edilmeli; `data/` gitignored -> gate paketleri `git add -f`.

## Açık sorular
- Applied Round1 NO-GO çıkarsa Round17 için daha güçlü bütçe/mimari mi, daha
  dar görev mi (date-only/template sınırı) seçilmeli? Train-only teşhis + yeni
  prereg ile karar verilecek.
- Lium kredisi (~$99.21) büyük model deneyi için ne zaman kullanılmalı? Şimdilik
  gate koşuları için küçük tutuluyor.
