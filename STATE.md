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
- Atom repo (`agent/dev`) son commit: `6d84d768` (v368-v371 closure). Gate
  tally: **172/349** (v368 FAIL, v369 PASS, v370 PASS, v371 FAIL); v372-v375
  paket `c94c1b5a` (validate ok x4, base `bf076d37`), pod19 açılıyor.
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
  Round3: subagent train/dev teşhisi + prereg/script hazırlığı yapıyor.
- Lium: pod18 `calm-hawk-f6` destroy edildi (21m ~$0.09; `lium ps` boş;
  bakiye **$98.5648**). Pod19 `zesty-eagle-2a` / `atomzero-gates19` RUNNING:
  setup + SSH tünel + v372-v375 watcher kuruldu; bitince otomatik destroy.
  Pod17-18 koşuları: v360-v363 0/0/0/1, v364-v367 0/1/1/0, v368-v371 0/1/1/0.
- Disk: C: boş alan ~5.7GB. Streamft audit 37 ve Cava audit 52 (v368-v371)
  subagent'ları arka planda. BOINC kullanılmıyor.

## Son yapılanlar (son 10 madde)
- JEPA Round2 12/12 koşu tamam, aggregate **NO-GO** (G1 false; dense .4231/
  .1195); branch `64cd82c8`, main doc `c06681a6`; Round3 hazırlık subagent'ı.
- v368-v371 kapatıldı (`6d84d768`): v368 FAIL, v369 PASS, v370 PASS, v371 FAIL;
  fix'ler + 4 hidden dosya; targeted 77/31/60/44 passed; ledger 172/349.
- Pod18 destroy (21m ~$0.09, bakiye $98.5648, `lium ps` boş); pod19 açıldı,
  setup+tunnel+watcher kuruldu (v372-v375).
- Cava audit 53 v372-v375 paketlendi+validate ok x4 (`c94c1b5a`, base `bf076d37`).
- Cava audit 54 (v376-v379) başlatıldı.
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
1. Pod19 v372-v375 bitince destroy/`lium ps` boş/bakiye; sonuçları kapat
   (fix+hidden+RESULT+ledger+commit).
2. Streamft audit 38 gelince entegre et (mirror+patch+hidden+tüm streamft+RESULT+
   parent commit); Cava audit 54 (v376-v379) gelince paketle+validate.
3. JEPA Round3 subagent sonucu gelince 12 koşuyu RTX 3050'de başlat; aggregate
   sonrası dürüst sonuç yaz.
4. Yeni audit turları (Streamft 39, Cava 55) başlat; STATE/CONTINUE_HERE güncelle.
5. Full pytest'i son closure'lardan sonra yeniden koştur.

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
- v368-v371 koşu 0/1/1/0; targeted 77/31/60/44 passed; ledger 172/349.
- v360-v375 paketleri validate ok x4.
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
