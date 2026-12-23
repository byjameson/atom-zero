# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-23 18:27.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + Streamft + JEPA)
  kanıt disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye
  sokmak. JEPA ayrı applied branch + gate PASS etmeden `src/atomzero` değişmez.
  Yerel-only repo: push/PR/paylaşım yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: `621dfcb1` (v396-v399 kapatıldı:
  v398 PASS, v396/v397/v399 FAIL; hidden 46; targeted 63/106/90/65; gate tally
  **184/377**). Önceki: `567f1f23` (STATE), `7295380a` (v396-v399 paket, base
  `69fd98de`). Cava audit 59 tamamlandı; sıradaki audit 60 (v400-v403).
- Parent repo (streamft) son commit: `264a675` (audit 43: 43 hidden passed; tüm
  streamft **1608 passed** in 144.65s; RESULT_STREAMFT_AUDIT43 atom doc).
  Audit 42 öncesi `d81947e`. Audit 43 doğrudan (subagent
  `insufficient_balance`) tamamlandı.
- Full suite (v395 closure sonrası): **5702 passed in 889.52s**
  (`tmp/full_tests_after_v395.log`, 0 failed); v396-v399 sonrası henüz koşulmadı.
- JEPA Round1: **NO-GO** (G1/G2/G3 false; dense .124/.017, ezber).
  `docs/JEPA_APPLIED_ROUND1.md`, branch `e218204b`.
- JEPA Round2 (`research/jepa-applied-round2` head `64cd82c8`, main doc
  `c06681a6`): **NO-GO** — G0 true, **G1 false** (dense arith .4231, date
  .1195; eşik >=.50), G2/G3/G4 true. Modeller: dense .4231/.1195,
  rolejepa .3944/.1907, rolece .1972/.1065, tokenlm .0120/.0102.
- JEPA Round3 (`research/jepa-applied-round3` head `5ef73a49`, worktree
  `jepa_applied_round3_wt`): train-only 10k arith + 10k date (balanced,
  genişletilmiş), steps 8000, aynı model/threshold/frozen eval. 12 koşu RTX
  3050'de background (`jepa_applied_round3_artifacts`); 9/12 bitti (18:27),
  kalan 3 (rolece_dense s2, rolece_final s2, tokenlm s2). Şimdilik:
  rolece_dense mean .6602/.3408; rolece_final .4347/.4597; rolejepa_final
  .7014/.4653; tokenlm .0334/.0417.
- Lium: pod25 `eager-eagle-78` destroy edildi (13m ~$0.07, $0.32/h; `lium ps`
  boş; bakiye **$97.9343**). v396-v399 koşusu **1/4 PASS** (wall 430.7s):
  v396 FAIL 101.5s empty region; v397 FAIL 90.0s empty region; v398 PASS
  57.8s (13-line diff); v399 FAIL 53.4s SyntaxError. Pod17-25: 0/0/0/1,
  0/1/1/0, 0/1/1/0, 1/1/1/0, 0/1/0/0, 1/0/0/0, 1/1/0/1, 0/1/1/1, 0/0/0/0, 1/0/0/1.
- Disk temizliği 2026-12-23: C: boş alan ~118.37GB; scratch_corpus_v6 Storage
  Box'a yükleme sürüyor (log hâlâ boş, `tokens.bin` ~50 dk); doğrulama sonrası
  lokal silinecek. BOINC yok.

## Son yapılanlar (son 10 madde)
- v396-v399 kapatıldı (`621dfcb1`): v398 PASS, diğer 3 FAIL; 4 fix + 4 hidden
  dosya; hidden 46 passed; targeted 63/106/90/65 passed; ledger **184/377**.
- Pod25 destroy (13m ~$0.07, bakiye $97.9343, `lium ps` boş); koşu 1/4 PASS
  (`tmp/unattended_v396_399.json`, wall 430.7s).
- Streamft audit 43 entegre (`264a675`): 3 fix (checkpoint nonfinite alanlar,
  lm_resume bytes overflow, autotune config validation); hidden 43 passed;
  base→fixed 25 fail→43 pass; probe 12/12; targeted 430; tüm streamft
  **1608 passed** in 144.65s; RESULT_STREAMFT_AUDIT43 atom doc + commit.
- JEPA Round3 9/12 tamamlandı (rolece_dense s2, rolece_final s2, tokenlm s2
  çalışıyor); aggregate bitince.
- Cava audit 59 tamamlandı; v396-v399 paketlendi + validate ok x4 (`7295380a`,
  base `69fd98de`); pod25 açıldı (18:03).
- v392-v395 kapatıldı (`69fd98de`): hepsi FAIL (0/0/0/0); 4 fix + 4 hidden
  dosya; hidden 45 passed; targeted 55/38/27/32 passed; ledger 183/373.
- v388-v391 kapatıldı (`3a978e1b`): v388 FAIL, v389 PASS, v390 PASS, v391 PASS;
  4 fix + 4 hidden dosya; targeted 52/106/79/91 passed; ledger 183/369.
- Pod23 destroy (22m ~$0.09, bakiye $98.1037, `lium ps` boş); v388-v391 koşusu
  tamamlandı (3/4).
- Disk temizliği: Qwen2.5-* (~73GB) + büyük HF cache repoları (~23GB) silindi;
  scratch_corpus_v6 Storage Box'a arka planda yükleniyor (doğrulama sonrası
  lokal silinecek).
- Streamft audit 43 entegre (`264a675`): 3 fix (checkpoint nonfinite,
  lm_resume bytes overflow, autotune config validation), hidden 43 passed;
  base→fixed 25 fail→43 pass; probe 12/12; targeted 430; tüm streamft
  **1608 passed** in 144.65s; atom RESULT doc yazıldı.
- Streamft audit 42 entegre (`d81947e`, 35 hidden, tüm streamft 1565 passed).

## Sıradaki adımlar
1. Streamft audit 44: yeni 3 deterministic defect üret (subagent bakiye
   engeli sürüyor), hidden+patch yaz, mirror doğrula, parent'a entegre et;
   atom RESULT doc + commit.
2. Cava audit 60 (v400-v403) üret+paketle+validate+commit (subagent bakiye
   engeli sürerse doğrudan deterministik audit).
3. JEPA Round3 12/12 bitince aggregate (`jepa_applied_round3_wt`); sonucu
   dürüstçe yaz (branch + main `docs/JEPA_APPLIED_ROUND3.md` + STATE).
4. v396-v399 sonrası full pytest (`python -m pytest -q`); sonucu STATE'e işle.
5. Disk temizliği: scratch_corpus_v6 upload doğrulaması (ARCHIVE_OK) + rapor
   (`docs/STORAGE_2026-12-23.md`); eski checkpoint/tmp adaylarını gözden geçir.
6. STATE/CONTINUE_HERE güncelle; sıradaki gate turu için pod aç/kapat.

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
- Parent: `streamft/*.py`, `tests/test_streamft_audit36..43_*.py`
  (`1fee271`, `d81947e`, `264a675`).
- JEPA branch: `docs/JEPA_APPLIED_ROUND{1,2,3}*.md`, Round1/2 results.

## Test/doğrulama komutları ve son sonuçlar
- Streamft audit 43 hidden 43 passed; tüm streamft **1608 passed** in 144.65s.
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
- v396-v399 koşu 1/4 PASS (v398 PASS); hidden 46 passed; targeted
  63/106/90/65 passed; ledger 184/377 (`621dfcb1`).
- v360-v399 paketleri validate ok x4 (v396-v399 base `69fd98de`).
- Applied Round2: aggregate NO-GO (G1 false: dense .4231/.1195; G0/G2/G3/G4 true).
- Full suite: **5702 passed in 889.52s** (v395 closure sonrası, 0 failed).

## Bilinen hatalar/riskler
- JEPA G1 (dense anchor >= .50 iki ailede) Round1/2'de geçilemedi; Round3
  daha geniş train-only veri + 8000 step ile test ediyor.
- Subagent provider `opendesign/deepseek-v4.1-flash-1214` bakiye hatası
  (`insufficient_balance`) -> Cava audit 60 / Streamft audit 43 subagent ile
  başlatılamıyor; doğrudan (lead agent) deterministik audit yapılıyor.
- Disk C: ~118.37GB boş; scratch_corpus_v6 upload log hâlâ boş (tokens.bin
  tamamlanınca satır basılıyor); ARCHIVE_OK sonrası lokal silinecek
  (`tmp/archive_scratch_v6_2026-12-23.log`).
- Lium GPU bulunurluğu değişken; pod açık kaldıkça ücret işler, bitince kapat.
- JEPA Round3 3 koşu kaldı (~19:30-20:00 tahmini); aggregate bekleniyor.

## Açık sorular
- Round3 G1'i geçerse uygulama/product_eval wrapper'ı ayrı prereg ile mi
  yapılmalı? (Frozen eval dışında product_eval ayrı değerlendirme.)
- Disk cleanup: non-keep-list checkpoints (~37GB) ve atom-zero-clean/tmp
  (~10.3GB) adayları için archive/sil kararı.
