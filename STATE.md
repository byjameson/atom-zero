# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + Streamft + JEPA)
  kanıt disipliniyle sürekli geliştirmek; ayrı dalları birbirini besleyen bir
  döngüye sokmak. JEPA olgunlaşınca ayrı applied branch + gate ile Atom Zero'ya
  entegre edip karşılaştırmak. Yerel-only repo: push/PR/paylaşım yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: `fc4e48da` (RESULT_STREAMFT_AUDIT31).
  Gate tally: **156/320**; v343-v345 paketlendi/doğrulandı (`7fb6781d`),
  çalıştırma bekliyor.
- Parent repo (streamft) son commit: `441112b` (audit 31 entegre, tüm streamft
  testleri **1188 passed**).
- Tam test suite (v340-v342 sonrası): **5170 passed** (754.60 s;
  `tmp/full_tests_after_v342.log`).
- Applied JEPA Round1 (`research/jepa-applied-round1`, `6f183386`, worktree
  `jepa_applied_round1_wt`): 12 final koşu lokal RTX 3050'de arka planda
  (`jepa_applied_round1_artifacts`). rolece_dense s0 arith .1194/date .0250,
  s1 .1333/.0111 (dense anchor düşük -> gate muhtemelen NO-GO; frozen eval
  tuning yok).
- Lium pod12 `cosmic-shark-95` (atomzero-gates12, gentle-orbit-cf, $0.31/h, 2h TTL):
  server health OK, SSH forward 18001 aktif, v343-v345 gate'leri
  `unattended_loop.py` ile calisiyor (log `tmp/unattended_v343_345.log`);
  bitince hemen destroy edilecek. Onceki bakiye $99.2702.
- BOINC Central: kullanılmıyor (CPU yavaş, CUDA probe Podman/CDI hatası;
- Streamft audit 32 + Cava audit 46 subagent'lari arka planda baslatildi.
  batch 295/296/297 iptal). Colab GPU kotası dolu; Kaggle AUP/batch uygun değil.

## Son yapılanlar (son 5-10 madde)
- Streamft audit 31 entegre: `disk_quant_store.fix_rotary` explicit head_dim
  fallback, `spiking_grow.grow_checkpoint` dim validation, `easy.synth_main`
  arg validation; 39 yeni hidden test, parent `441112b`, 1188 passed;
  `docs/RESULT_STREAMFT_AUDIT31_2026-12-22.md` (`fc4e48da`).
- v343-v345 audit45 paketlendi+doğrulandı (`7fb6781d`): v343
  chat_human.looks_like_question word boundary, v344 web_research.html_to_text
  EOF flush, v345 chat_human._parse_list_task_filters priority word order.
- Tam test suite v340-v342 sonrası: 5170 passed (`1ee2e576`).
- STATE.md eklendi (`562f3347`).
- JEPA Applied Round1 final 12 koşu başlatıldı; rolece_dense s0/s1 bitti.
- v340 FAIL, v341 FAIL, v342 PASS kapatıldı; Streamft audit 30 entegre
  (`83c196b`, 1149 test); BOINC CUDA probe sonuçları kaydedildi.

## Sıradaki adımlar
1. Pod12 server health hazır olunca v343-v345 gate'lerini `unattended_loop.py`
   ile 18001 endpoint'ine karşı koştur; sonuçları kapat (fix/hidden/RESULT/
   tally), pod12'yi destroy et ve `lium ps` boş + bakiye doğrula.
2. Applied Round1 12 koşu bitince `jepa_applied_round1_aggregate.py` +
   `jepa_applied_round1_product_eval.py`; sonucu commit et (muhtemelen NO-GO),
   train-only teşhis yaz, frozen eval tuning yapma.
3. Streamft audit 32 ve Cava audit 46 subagent sonuçlarını işle (entegrasyon /
   paketleme).
4. Uygun olduğunda full suite yeniden koştur, CONTINUE_HERE/HANDOFF/STATE/
   UNATTENDED_LOOP ledger güncelle.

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
- Atom: `STATE.md`, `docs/CONTINUE_HERE.md`, `docs/RESULT_STREAMFT_AUDIT31_2026-12-22.md`,
  `data/cava_selfmaint_v343..345/`, `docs/PREREG_CAVA_AGENT_SELFMAINT_V343..345.md`.
- Parent: `streamft/{disk_quant_store,spiking_grow,easy}.py`,
  `tests/test_streamft_audit31_*.py`.
- Applied JEPA worktree: `research/jepa_applied_round1_*.py`, manifest,
  `tests/test_jepa_applied_round1_contracts.py`, `docs/JEPA_APPLIED_ROUND1_PREREG.md`.

## Test/doğrulama komutları ve son sonuçlar
- Full suite: `python -m pytest -q` -> **5170 passed** (v340-v342 sonrası).
- Streamft: parent `tests/test_streamft*.py` -> **1188 passed** (audit31 sonrası).
- Streamft audit31 yeni hidden: 39 passed. v343-v345 validate: problems [],
  base_passed false, reference_passed true.
- Applied Round1 contracts: 9 passed + test_jepa 36 passed.

## Bilinen hatalar/riskler
- Applied Round1 dense anchor çok düşük (.1194/.0250, .1333/.0111): gate NO-GO
  olası; frozen eval tuning yasak, train-only teşhis + yeni prereg planlanmalı.
- Lium pod12 aktif: her kullanımdan sonra `lium ps` boş ve destroy doğrulanmalı.
- Çalışma ağacında ilgisiz değişiklik/untracked dosyalar var (kaggle/*,
  research/results/*, docs/drafts/*, docs/BATCH_1.7.0_PLAN.md, dist_*); sadece
  açık path'ler stage edilmeli; `data/` gitignored -> gate paketleri `git add -f`.

## Açık sorular
- Applied Round1 NO-GO çıkarsa Round17 için daha güçlü bütçe/mimari mi, daha
  dar görev mi (date-only/template sınırı) seçilmeli? Train-only teşhis + yeni
  prereg ile karar verilecek.
- Lium kredisi (~$99.27) büyük model deneyi için ne zaman kullanılmalı? Şimdilik
  gate koşuları için küçük tutuluyor.
