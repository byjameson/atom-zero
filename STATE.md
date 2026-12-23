# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-23 14:28.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + Streamft + JEPA)
  kanıt disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye
  sokmak. JEPA ayrı applied branch + gate PASS etmeden `src/atomzero` değişmez.
  Yerel-only repo: push/PR/paylaşım yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: `126c4481` (v372-v375 closure). Gate
  tally: **175/353** (v372 PASS, v373 PASS, v374 PASS, v375 FAIL); v376-v379
  paket `1e4d9f32` (validate ok x4, base `27543f01`), pod20 bekleniyor.
- Parent repo (streamft) son commit: `e66acf9` (audit 37: 32 hidden passed;
  tüm streamft **1375 passed** in 172s). RESULT_STREAMFT_AUDIT37 atom doc
  `4fa88f08`. Streamft audit 38 arka planda.
- Full suite v351 sonrası: **5270 passed in 1042s** (`tmp/full_tests_after_v351.log`).
- Applied JEPA Round1: 12/12 koşu tamamlandı, aggregate **NO-GO** (G0 true,
  G1/G2/G3 false, G4 true). Product eval: noninterference ok, latency FAILED.
  `docs/JEPA_APPLIED_ROUND1.md`; branch `e218204b`.
- JEPA train/dev teşhisi: train_fit exact arith 1.000/date .52-.70 vs dev
  exact arith .03-.08/date .01-.02 -> ezber.
- JEPA Applied Round2 tamam (`research/jepa-applied-round2` head `64cd82c8`;
  main doc `c06681a6`): **NO-GO** — G0 true, **G1 false** (dense arith .4231,
  date .1195; eşik >=.50), G2 true (gaps .1972/.0842, combined .1408),
  G3 true, G4 true. Model sonuçları: dense .4231/.1195, rolejepa .3944/.1907,
  rolece .1972/.1065, tokenlm .0120/.0102 (Round1'e göre büyük artış).
- JEPA Applied Round3 (`research/jepa-applied-round3` head `5ef73a49`, worktree
  `jepa_applied_round3_wt`): subagent teşhisi dense'in ezber değil veri/adım
  sınırlı olduğunu ve date hatalarının gün hassasiyetinde olduğunu buldu.
  Round3: train-only 10k arith + 10k date (balanced, genişletilmiş), steps
  8000, aynı model/threshold/frozen eval; 12 koşu RTX 3050'de background
  (`jepa_applied_round3_artifacts`), tahmini ~3.5 saat.
- Lium: pod19 `zesty-eagle-2a` destroy edildi (22m ~$0.09; `lium ps` boş;
  bakiye **$98.4770**). Pod20 retry döngüsü arka planda; açılınca v376-v379.
  Koşular: v360-363 0/0/0/1, v364-367 0/1/1/0, v368-371 0/1/1/0,
  v372-375 1/1/1/0.
- Disk: C: boş alan ~5.7GB. Streamft audit 37 ve Cava audit 52 (v368-v371)
  subagent'ları arka planda. BOINC kullanılmıyor.

## Son yapılanlar (son 10 madde)
- v372-v375 kapatıldı (`126c4481`): v372 PASS, v373 PASS, v374 PASS, v375 FAIL;
  fix'ler + 4 hidden dosya; targeted 69/43/56/40 passed; ledger 175/353.
- Pod19 destroy (22m ~$0.09, bakiye $98.4770, `lium ps` boş); pod20 retry
  döngüsü başladı; Cava audit 55 (v380-v383) başlatıldı.
- Cava audit 54 v376-v379 paketlendi+validate ok x4 (`1e4d9f32`, base `27543f01`).
- JEPA Round2 NO-GO (G1 false; dense .4231/.1195); main doc `c06681a6`.
- JEPA Round3 hazırlık tamam (`5ef73a49`): teşhis + genişletilmiş aug + steps
  8000 + prereg; 12 koşu RTX 3050'de başlatıldı.
- Streamft audit 37 entegre (`e66acf9`): cli masked eval restore,
  spiking_server falsy messages validation, autotune tied-head GPU flag;
  32 hidden passed, tüm streamft 1375 passed; RESULT + Streamft 38 başlatıldı.
- v360-v363 kapatıldı (`c33946fc`): 0/0/0/1; targeted 57/31/87/25 passed.
- Cava audit 50 v360-v363 paket+validate ok x4 (`4dd7a16a`).
- Cava audit 51 v364-v367 paket+validate ok x4 (`b6991613`, base `a38a1326`).
- Streamft audit 36 entegre (`e4a5ab0`): spiking query_color_copy guard,
  lm_resume step accounting, easy eval-mode restore; 27 hidden passed.
- RESULT_STREAMFT_AUDIT36 yazıldı (`17969f7f`).
- Streamft audit 37 ve Cava audit 52 (v368-v371) başlatıldı.
- JEPA Round2 seed 0 tamam, seed 1 devam ediyor.

## Sıradaki adımlar
1. Pod20 açılınca setup+tünel+watcher kur, v376-v379 koştur; bitince destroy +
   `lium ps` boş + bakiye; sonuçları kapat (fix+hidden+RESULT+ledger+commit).
2. Streamft audit 38 gelince entegre et; Cava audit 55 (v380-v383) gelince
   paketle+validate; yeni turlar (Streamft 39, Cava 56) başlat.
3. JEPA Round3 12 koşu bitince aggregate; sonucu dürüstçe yaz (branch + main doc).
4. Full pytest'i son closure'lardan sonra yeniden koştur; STATE/CONTINUE_HERE
   güncelle.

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
- Atom: `STATE.md`, `docs/RESULT_CAVA_AGENT_SELFMAINT_V356..V359.md`,
  `docs/RESULT_STREAMFT_AUDIT36_2026-12-23.md`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V360..V367.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`, `src/atomzero/*`, yeni hidden testler.
- Parent: `streamft/{spiking,easy,lm_resume}.py`,
  `tests/test_streamft_audit36_*.py` (`e4a5ab0`).
- JEPA branch: `docs/JEPA_APPLIED_ROUND1.md`, Round1 results (`e218204b`).

## Test/doğrulama komutları ve son sonuçlar
- Streamft: audit 36 hidden 27 passed; tüm streamft temiz rerun **1343 passed**
  in 151.32s (ilk koşuda 1 transient verify_server fail, tek başına 13/13).
- v356-v359 validate ok x4; koşu 0/1/0/1; targeted 81/70/59/76 passed.
- v360-v363 koşu 0/0/0/1; targeted 57/31/87/25 passed.
- v364-v367 koşu 0/1/1/0; targeted 39/64/67/29 passed.
- v368-v371 koşu 0/1/1/0; targeted 77/31/60/44 passed.
- v372-v375 koşu 1/1/1/0; targeted 69/43/56/40 passed; ledger 175/353.
- v360-v379 paketleri validate ok x4.
- Applied Round1: aggregate NO-GO; product_eval noninterference ok, latency fail.
- Applied Round2: aggregate NO-GO (G1 false: dense .4231/.1195; G0/G2/G3/G4 true).
- Full suite: son doğrulanmış 5270 passed in 1042s (v351 sonrası).

## Bilinen hatalar/riskler
- Applied Round1 NO-GO; Round2 train-only augmentation ile ezberi kırmayı test ediyor.
- Disk C: ~5.7GB boş; büyük işler öncesi izle (HF cache 24.7GB,
  scratch_corpus_v6 11.2GB aday).
- Lium GPU bulunurluğu değişken; pod17 açık kaldıkça ücret işler, bitince kapat.
- Streamft full suite'te bir kez verify_server 404 control testi transient düştü;
  rerun sonucu izlenmeli.
- JEPA Round2 seed 1 yavaş (~10 dk/koşu); toplam ~1.5 saat daha sürebilir.

## Açık sorular
- Streamft 36 rerun temiz geçerse transient olarak kaydedilecek mi?
- Diskteki HF cache / scratch_corpus_v6 için storage box'a taşıma planı.
