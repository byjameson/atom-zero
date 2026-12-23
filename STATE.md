# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-23 17:55.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + Streamft + JEPA)
  kanıt disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye
  sokmak. JEPA ayrı applied branch + gate PASS etmeden `src/atomzero` değişmez.
  Yerel-only repo: push/PR/paylaşım yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: `7295380a` (v396-v399 paket, validate ok
  x4, base `69fd98de`). Gate tally: **183/373** (v392-v395 hepsi FAIL);
  v392-v395 kapatıldı (`69fd98de`); pod25 açılıyor (v396-v399); Cava audit 59
  tamamlandı (v396-v399 paketlendi).
- Parent repo (streamft) son commit: `d81947e` (audit 42: 35 hidden passed;
  tüm streamft **1565 passed** in 266s; ilk koşuda 1 geçici socket hatası).
  RESULT_STREAMFT_AUDIT42 atom doc. Streamft audit 43 arka planda.
- Full suite (v395 closure sonrası, 18:01): **5702 passed in 889.52s**
  (`tmp/full_tests_after_v395.log`, 0 failed).
- JEPA Round1: **NO-GO** (G1/G2/G3 false; dense .124/.017, ezber).
  `docs/JEPA_APPLIED_ROUND1.md`, branch `e218204b`.
- JEPA Round2 (`research/jepa-applied-round2` head `64cd82c8`, main doc
  `c06681a6`): **NO-GO** — G0 true, **G1 false** (dense arith .4231, date
  .1195; eşik >=.50), G2/G3/G4 true. Modeller: dense .4231/.1195,
  rolejepa .3944/.1907, rolece .1972/.1065, tokenlm .0120/.0102.
- JEPA Round3 (`research/jepa-applied-round3` head `5ef73a49`, worktree
  `jepa_applied_round3_wt`): train-only 10k arith + 10k date (balanced,
  genişletilmiş), steps 8000, aynı model/threshold/frozen eval. 12 koşu RTX
  3050'de background (`jepa_applied_round3_artifacts`); 6/12 bitti (17:43),
  rolejepa_final s0 .7028/.4806, s1 .7000/.4500; rolece_final s1 çalışıyor.
  Tahmini bitiş ~19:30-20:00.
- Lium: pod24 `gentle-hawk-d4` destroy edildi (25m ~$0.10; `lium ps` boş;
  bakiye **$98.0023**). v392-v395 koşusu 0/0/0/0 (edit hata / yanlış fix).
  Pod17-24 koşuları: 0/0/0/1, 0/1/1/0, 0/1/1/0, 1/1/1/0, 0/1/0/0, 1/0/0/0,
  1/1/0/1, 0/1/1/1, 0/0/0/0. Pod25 açılıyor (v396-v399).
- Disk temizliği 2026-12-23: C: boş alan ~4.6GB -> 118.85GB (Qwen2.5
  modelleri + büyük HF cache repoları silindi; scratch_corpus_v6 Storage Box'a
  arka planda yükleniyor; doğrulama sonrası lokal silinecek). BOINC yok.

## Son yapılanlar (son 10 madde)
- Cava audit 59 tamamlandı; v396-v399 paketlendi + validate ok x4 (`7295380a`,
  base `69fd98de`); pod25 açılıyor.
- v392-v395 kapatıldı (`69fd98de`): hepsi FAIL (0/0/0/0); 4 fix + 4 hidden
  dosya; hidden 45 passed; targeted 55/38/27/32 passed; ledger 183/373.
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
  Streamft audit 43 subagent bakiye hatası nedeniyle başlayamadı.
- Streamft audit 41 entegre (`1fee271`, 35 hidden, tüm streamft 1530 passed).
- Full pytest v395 closure sonrası arka planda (`tmp/full_tests_after_v395.log`).

## Sıradaki adımlar
1. Pod25 açılınca setup+tünel+watcher kur, v396-v399 koştur; bitince destroy +
   `lium ps` boş + bakiye; sonuçları kapat (fix+hidden+RESULT+ledger+commit).
2. Cava audit 60 (v400-v403) üret+paketle+validate+commit (subagent bakiye
   engeli sürerse doğrudan deterministik audit).
3. Streamft audit 43 (3 yeni defect) üret+entegre et; RESULT+commit; sıradaki tur.
4. JEPA Round3 12 koşu bitince aggregate; sonucu dürüstçe yaz (branch + main doc).
5. Disk temizliği: scratch_corpus_v6 upload doğrulaması + rapor
   (`docs/STORAGE_2026-12-23.md`); eski checkpoint/tmp adaylarını gözden geçir.
6. Full pytest sonucunu STATE'e işle; STATE/CONTINUE_HERE güncelle.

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
- Atom: `STATE.md`, `docs/RESULT_CAVA_AGENT_SELFMAINT_V360..V395.md`,
  `docs/RESULT_STREAMFT_AUDIT41/42_2026-12-23.md`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V360..V399.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`, `src/atomzero/*`, yeni hidden testler.
- Parent: `streamft/*.py`, `tests/test_streamft_audit36..42_*.py`
  (`1fee271`, `d81947e`).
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
- v392-v395 koşu 0/0/0/0; hidden 45 passed; targeted 55/38/27/32 passed;
  ledger 183/373.
- v360-v399 paketleri validate ok x4 (v396-v399 base `69fd98de`).
- Applied Round2: aggregate NO-GO (G1 false: dense .4231/.1195; G0/G2/G3/G4 true).
- Full suite: **5702 passed in 889.52s** (v395 closure sonrası, 0 failed).

## Bilinen hatalar/riskler
- JEPA G1 (dense anchor >= .50 iki ailede) Round1/2'de geçilemedi; Round3
  daha geniş train-only veri + 8000 step ile test ediyor.
- Subagent provider `opendesign/deepseek-v4.1-flash-1214` bakiye hatası
  (`insufficient_balance`) -> Cava audit 60 / Streamft audit 43 subagent ile
  başlatılamıyor; doğrudan (lead agent) deterministik audit yapılabilir.
- Disk C: ~118.85GB boş; scratch_corpus_v6 upload doğrulanınca lokal silinecek
  (`tmp/archive_scratch_v6_2026-12-23.log` ARCHIVE_OK).
- Lium GPU bulunurluğu değişken; pod açık kaldıkça ücret işler, bitince kapat.
- JEPA Round3 toplam ~4 saat sürebilir; log PowerShell stderr satırlarıyla
  biraz gürültülü.

## Açık sorular
- Round3 G1'i geçerse uygulama/product_eval wrapper'ı ayrı prereg ile mi
  yapılmalı? (Frozen eval dışında product_eval ayrı değerlendirme.)
- Disk cleanup: non-keep-list checkpoints (~37GB) ve atom-zero-clean/tmp
  (~10.3GB) adayları için archive/sil kararı.
