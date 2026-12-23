# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-23 12:52.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + Streamft + JEPA)
  kanıt disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye
  sokmak. JEPA ayrı applied branch + gate PASS etmeden `src/atomzero` değişmez.
  Yerel-only repo: push/PR/paylaşım yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: `849b1c1f` (v352-v355 paketleme+validate,
  base `0a28e8c4`, verdict ok x4). Gate tally: **161/329** (v349 PASS 1/1,
  v350 FAIL 0/1, v351 PASS 1/1 kapandı `ceca2abe`).
- Parent repo (streamft) son commit: `c9092d8` (audit 34 entegre; tüm streamft
  testleri **1285 passed**, 14 warnings). RESULT_STREAMFT_AUDIT34 atom docs
  commit `0a28e8c4`.
- Applied JEPA Round1: 12/12 koşu tamamlandı, aggregate **NO-GO** (G0 true,
  G1/G2/G3 false, G4 true). Product eval CPU simülasyonu bitti: noninterference
  ok, latency budget FAILED, `integrity_ok: false`, `product_checks.all_ok:
  false`. `docs/JEPA_APPLIED_ROUND1.md` + product_eval + train/dev teşhis
  branch'te `e218204b`; main docs `5eb670f3`, düzeltme commit'i.
- JEPA train/dev teşhisi (branch `bc018a12`): train_fit exact arith 1.000/
  date .52-.70; dev exact arith .03-.08/date .01-.02 -> belirgin ezber.
- Lium: pod14 v349-v351 sonrası destroy edildi (`lium ps` boş, 22m ~$0.09);
  bakiye **$99.0394**. **Pod15 `cosmic-matrix-54`/`atomzero-gates15` RUNNING**
  (RTX4090 105.30.48.146 ssh 20031, forward PID 23872 18001->8000, setup
  çalışıyor/model indiriliyor 12:50'de başladı); health watcher v352-v355
  koşusunu otomatik başlatacak. Bitişte derhal `lium rm cosmic-matrix-54 -y`.
- JEPA Applied Round2 (`research/jepa-applied-round2`, worktree
  `jepa_applied_round2_wt`, commit `d8cbef07`) prereg+generator+manifest+aggregate
  hazır: train-only 6000 arith + 4000 date augmentation (dev/eval prompt
  overlap 0, kanonik SHA 6ad45550...), steps=3500, aynı model/frozen eval.
  12 koşu lokal RTX 3050'de arka planda başladı (artifacts
  `jepa_applied_round2_artifacts`, log `train.log`).
- Disk: C: boş alan ~5.7GB. Streamft audit 35 ve Cava audit 49 (v356-v359)
  subagent'ları arka planda. Full suite `tmp/full_tests_after_v351.log`'da
  arka planda koşuyor (önceki koşu %6'da düştü).
- BOINC kullanılmıyor.

## Son yapılanlar (son 10 madde)
- v349 PASS/v350 FAIL/v351 PASS kapatıldı (`ceca2abe`): reference fix'ler
  uygulandı, yeni hidden test dosyaları, targeted+hidden 47/16/29 passed,
  RESULT V349-V351, ledger 161/329.
- Pod14 v349-v351 koşusu tamamlandı ve destroy edildi (22m ~$0.09, bakiye
  $99.0394, `lium ps` boş).
- Streamft audit 34 entegre (`c9092d8`): 3 fix, 30 hidden test (30 passed),
  tüm streamft 1285 passed; RESULT_STREAMFT_AUDIT34 (`0a28e8c4`).
- Cava audit 48 tamamlandı ve v352-v355 paketlendi+validate (`849b1c1f`).
- JEPA Applied Round1 doc/product_eval/train_dev_diag branch'e commit (`e218204b`);
  main docs senkron.
- JEPA train/dev teşhis script'i (`bc018a12`) çalıştırıldı; ezber doğrulandı.
- Hook v349-v351 otomatik health-watcher + unattended_loop ile çalıştırıldı.

## Sıradaki adımlar
1. Pod15 açılınca setup + v352-v355 unattended_loop koştur, kapat (fix+hidden+
   RESULT+ledger+commit), pod15 destroy + `lium ps` boş + bakiye kaydet.
2. JEPA Round17: train-only augmentation (v24 generator, date/arith aralık
   genişletme, dev/eval prompt dedup) + yeni prereg + yeni branch; 12 koşu
   RTX 3050'de, aggregate. Freeze edilmiş eval aynı kalır.
3. Streamft audit 35 gelince entegre et (mirror+patch+hidden+tüm streamft+
   RESULT+parent commit); Cava audit 49 gelince v356-v359 paketle/validate et.
4. Full suite sonucunu STATE/CONTINUE_HERE/HANDOFF'a işle; disk gerekirse
   storage box'a taşı.
5. Yeni audit turlarını (Streamft 36, Cava 50) sırayla başlat.

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen SHA yoksa ürün/yetenek iddiası
  yok. FAIL gate'lerde de referans fix ürüne uygulanır, hidden test ayrı dosyaya
  konur, RESULT/ledger güncellenir; task reuse yok.
- Applied Round1 holdout/mix worktree'den çıkarıldı; D silmeleri commit edilmez.
  Frozen eval üzerinde tuning yasak; NO-GO olduğu gibi kaydedilir.
- Lium gate koşuları: aynı `cava_14b_server.py` 4-bit nf4, SSH forward
  18001->pod:8000; her batch sonrası pod derhal rm, `lium ps` boş doğrula.
- `data/` gitignored -> gate paketleri `git add -f`; ilgisiz untracked dosyalar
  (kaggle/*, research/results/*, docs/drafts/*, dist_*) stage edilmez.
- Subagent modeli: `opendesign/deepseek-v4.1-flash-1214`.

## Değişen dosyalar (son commit'ler)
- Atom: `STATE.md`, `docs/CONTINUE_HERE.md`, `docs/RESULT_*`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`, `docs/PREREG_CAVA_AGENT_SELFMAINT_V352..V355.md`,
  `src/atomzero/{copy_tool,relations,doc_ingest}.py`, yeni hidden testler.
- Parent: `streamft/{adapter,easy,spiking}.py`, `tests/test_streamft_audit34_*.py`
  (`c9092d8`).
- JEPA branch: `docs/JEPA_APPLIED_ROUND1.md`,
  `research/results/jepa_applied_round1_{summary,product_eval,train_dev_diag}.json`,
  `research/jepa_applied_round1_train_dev_diag.py` (`e218204b`).

## Test/doğrulama komutları ve son sonuçlar
- Streamft: parent 118 dosya `tests/test_streamft*.py` -> **1285 passed**.
- v349-v351 targeted+hidden: 47/16/29 passed; validate ok x3; koşu 1/0/1.
- v352-v355 validate: verdict ok x4 (base `0a28e8c4`).
- Applied Round1: aggregate NO-GO; product_eval noninterference ok, latency fail.
- Full suite: son doğrulanmış 5214 passed 1 failed (v343-v345, disk OSError);
  v349-v351 sonrası koşu arka planda.

## Bilinen hatalar/riskler
- Applied Round1 dense anchor .124/.017 -> NO-GO; train/dev teşhisi ezberi
  doğruladı (train 1.0 arith vs dev .03-.08); Round17 train-only augmentation
  gerekli.
- Disk C: ~5.7GB boş; büyük işler öncesi izle (HF cache 24.7GB,
  scratch_corpus_v6 11.2GB aday).
- Lium GPU bulunurluğu değişken; retry döngüsü kullanılıyor, pod açık kalırsa
  hemen destroy.
- Full pytest paralel audit'lerle çakışınca bir kez %6'da düştü; sonuç henüz yok.

## Açık sorular
- Round17 veri büyüklüğü/adım sayısı: v24 generator ile train-only 20k/12k
  arith/date + 4000-6000 step mi, yoksa daha dar görev mi? Prereg ile karar.
- Diskteki HF cache / scratch_corpus_v6 için storage box'a taşıma planı.
