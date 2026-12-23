# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-23 16:05.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + Streamft + JEPA)
  kanıt disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye
  sokmak. JEPA ayrı applied branch + gate PASS etmeden `src/atomzero` değişmez.
  Yerel-only repo: push/PR/paylaşım yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: `a7dcdebe` (v392-v395 paket, validate ok
  x4, base `80600378`). Gate tally: **183/369** (v388 FAIL, v389 PASS,
  v390 PASS, v391 PASS); pod24 açılıyor (v392-v395); Cava audit 59
  (v396-v399) arka planda.
- Parent repo (streamft) son commit: `d81947e` (audit 42: 35 hidden passed;
  tüm streamft **1565 passed** in 266s; ilk koşuda 1 geçici socket hatası).
  RESULT_STREAMFT_AUDIT42 atom doc. Streamft audit 43 arka planda.
- Full suite (v375 closure sonrası): **5499 passed in 903s**
  (`tmp/full_tests_after_v375.log`).
- JEPA Round1: **NO-GO** (G1/G2/G3 false; dense .124/.017, ezber).
  `docs/JEPA_APPLIED_ROUND1.md`, branch `e218204b`.
- JEPA Round2 (`research/jepa-applied-round2` head `64cd82c8`, main doc
  `c06681a6`): **NO-GO** — G0 true, **G1 false** (dense arith .4231, date
  .1195; eşik >=.50), G2/G3/G4 true. Modeller: dense .4231/.1195,
  rolejepa .3944/.1907, rolece .1972/.1065, tokenlm .0120/.0102.
- JEPA Round3 (`research/jepa-applied-round3` head `5ef73a49`, worktree
  `jepa_applied_round3_wt`): train-only 10k arith + 10k date (balanced,
  genişletilmiş), steps 8000, aynı model/threshold/frozen eval. 12 koşu RTX
  3050'de background (`jepa_applied_round3_artifacts`); şu an seed 0
  rolejepa_final ~5500/8000. Tahmini bitiş ~19:00-20:00.
- Lium: pod23 `noble-raven-9a` destroy edildi (22m ~$0.09; `lium ps` boş;
  bakiye **$98.1037**). v388-v391 koşusu 0/1/1/1. Pod17-23 koşuları:
  0/0/0/1, 0/1/1/0, 0/1/1/0, 1/1/1/0, 0/1/0/0, 1/0/0/0, 1/1/0/1, 0/1/1/1.
- Cava audit 58 (v392-v395) arka planda. Disk temizliği 2026-12-23: C: boş
  alan ~4.6GB -> >100GB (Qwen2.5 modelleri + büyük HF cache repoları silindi;
  scratch_corpus_v6 Storage Box'a arka planda yükleniyor). BOINC yok.

## Son yapılanlar (son 10 madde)
- Cava audit 58 tamamlandı; v392-v395 paketlendi + validate ok x4 (`a7dcdebe`,
  base `80600378`); pod24 açılıyor; Cava audit 59 başlatıldı.
- v388-v391 kapatıldı (`3a978e1b`): v388 FAIL, v389 PASS, v390 PASS, v391 PASS;
  4 fix + 4 hidden dosya; targeted 52/106/79/91 passed; ledger 183/369.
- Pod23 destroy (22m ~$0.09, bakiye $98.1037, `lium ps` boş); v388-v391 koşusu
  tamamlandı (3/4).
- Cava audit 57 tamamlandı; v388-v391 paketlendi + validate ok x4 (`08160be6`,
  base `726700d2`); pod23 açıldı; Cava audit 58 başlatıldı.
- v384-v387 kapatıldı (`726700d2`): v384 PASS, v385 PASS, v386 FAIL, v387 PASS;
  4 fix + 4 hidden dosya; targeted 56/111/71/29 passed; ledger 180/365.
- Pod22 destroy (24m ~$0.10, bakiye $98.1924, `lium ps` boş); v384-v387 koşusu
  tamamlandı (3/4).
- Disk temizliği: Qwen2.5-* (~73GB) + büyük HF cache repoları (~23GB) silindi;
  pip cache, eski JEPA worktree'leri, tamamlanmış audit temp'leri temizlendi;
  scratch_corpus_v6 Storage Box'a arka planda yükleniyor (doğrulama sonrası
  lokal silinecek).
- Streamft audit 42 entegre (`d81947e`, 35 hidden, tüm streamft 1565 passed);
  Streamft audit 43 başlatıldı.
- Streamft audit 41 entegre (`1fee271`, 35 hidden, tüm streamft 1530 passed).
- Streamft audit 40 entegre (`6bc70fc`, 36 hidden, tüm streamft 1495 passed).
- Cava audit 57 (v388-v391) başlatıldı.
- Streamft audit 39 entegre (`ad693cb`, 29 hidden, tüm streamft 1459 passed).
- Streamft audit 38 entegre (`a29b033`, 55 hidden, tüm streamft 1430 passed).
- v380-v383 kapatıldı (`56765dac`): 1/0/0/0; targeted 18/28/23/37 passed;
  ledger 177/361.
- Cava audit 56 v384-v387 paketlendi+validate ok x4 (`94ed0d65`, base `5ac01406`).
- Tam pytest (v375 sonrası): 5499 passed in 903s.

## Sıradaki adımlar
1. Pod24 açılınca setup+tünel+watcher kur, v392-v395 koştur; bitince destroy +
   `lium ps` boş + bakiye; sonuçları kapat (fix+hidden+RESULT+ledger+commit).
2. Cava audit 59 (v396-v399) gelince paketle+validate+commit; sıradaki audit 60.
3. Streamft audit 43 gelince entegre et (patch+hidden+test+RESULT+commit);
   yeni Streamft audit turu başlat.
4. JEPA Round3 12 koşu bitince aggregate; sonucu dürüstçe yaz (branch + main doc).
5. Disk temizliği: scratch_corpus_v6 upload doğrulaması + rapor
   (`docs/STORAGE_2026-12-23.md`); eski checkpoint/tmp adaylarını gözden geçir.
6. Full pytest'i son closure'lardan sonra yeniden koştur; STATE/CONTINUE_HERE
   güncelle.

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen SHA yoksa ürün/yetenek iddiası
  yok. FAIL gate'lerde de referans fix ürüne uygulanır, hidden test ayrı dosyaya
  konur, RESULT/ledger güncellenir; task reuse yok.
- Frozen eval üzerinde tuning yasak; NO-GO olduğu gibi kaydedilir.
- Lium gate koşuları: aynı `cava_14b_server.py` 4-bit nf4, SSH forward
  18001->pod:8000; her batch sonrası pod derhal rm, `lium ps` boş doğrula.
- `data/` gitignored -> gate paketleri `git add -f`; ilgisiz untracked dosyalar
  (kaggle/*, research/results/*, docs/drafts/*, dist_*) stage edilmez.
- Subagent modeli: `opendesign/deepseek-v4.1-flash-1214`.

## Değişen dosyalar (son commit'ler)
- Atom: `STATE.md`, `docs/RESULT_CAVA_AGENT_SELFMAINT_V360..V387.md`,
  `docs/RESULT_STREAMFT_AUDIT38/39_2026-12-23.md`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V360..V387.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`, `src/atomzero/*`, yeni hidden testler.
- Parent: `streamft/*.py`, `tests/test_streamft_audit36..39_*.py`
  (`e4a5ab0`, `e66acf9`, `a29b033`, `ad693cb`).
- JEPA branch: `docs/JEPA_APPLIED_ROUND{1,2,3}*.md`, Round1/2 results.

## Test/doğrulama komutları ve son sonuçlar
- Streamft: audit 42 hidden 35 passed; tüm streamft **1565 passed** in 265.67s.
- v360-v363 koşu 0/0/0/1; targeted 57/31/87/25 passed.
- v364-v367 koşu 0/1/1/0; targeted 39/64/67/29 passed.
- v368-v371 koşu 0/1/1/0; targeted 77/31/60/44 passed.
- v372-v375 koşu 1/1/1/0; targeted 69/43/56/40 passed.
- v376-v379 koşu 0/1/0/0; targeted 45/26/17/15 passed.
- v380-v383 koşu 1/0/0/0; targeted 18/28/23/37 passed; ledger 177/361.
- v384-v387 koşu 1/1/0/1; targeted 56/111/71/29 passed; ledger 180/365.
- v388-v391 koşu 0/1/1/1; targeted 52/106/79/91 passed; ledger 183/369.
- v360-v391 paketleri validate ok x4.
- Applied Round2: aggregate NO-GO (G1 false: dense .4231/.1195; G0/G2/G3/G4 true).
- Full suite: **5499 passed in 903.12s** (v375 closure sonrası, 0 failed).

## Bilinen hatalar/riskler
- JEPA G1 (dense anchor >= .50 iki ailede) Round1/2'de geçilemedi; Round3
  daha geniş train-only veri + 8000 step ile test ediyor.
- Disk C: ~4.6GB boş; büyük işler öncesi izle (HF cache 24.7GB,
  scratch_corpus_v6 11.2GB aday).
- Lium GPU bulunurluğu değişken; pod açık kaldıkça ücret işler, bitince kapat.
- JEPA Round3 toplam ~4 saat sürebilir; log PowerShell stderr satırlarıyla
  biraz gürültülü.

## Açık sorular
- Round3 G1'i geçerse uygulama/product_eval wrapper'ı ayrı prereg ile mi
  yapılmalı? (Frozen eval dışında product_eval ayrı değerlendirme.)
- Diskteki HF cache / scratch_corpus_v6 için storage box'a taşıma planı.
