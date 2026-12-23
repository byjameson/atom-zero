# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-23 19:26.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + Streamft + JEPA)
  kanıt disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye
  sokmak. JEPA ayrı applied branch + gate PASS etmeden `src/atomzero` değişmez.
  Yerel-only repo: push/PR/paylaşım yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: `8aa7a0d8` (v400-v403 paket, validate ok
  x4, base `dbc1a90f`). Önceki: `77d7eb0a` (JEPA Round3 doc sync), `dbc1a90f`
  (Streamft audit43 doc + STATE), `621dfcb1` (v396-v399 closure). Gate tally:
  **184/377** (v396-v399: v398 PASS, diğer 3 FAIL).
- Full suite (v396-v399 closure sonrası): **5748 passed in 816.81s**
  (`tmp/full_tests_after_v399.log`, exit 0, 0 failed).
- Parent repo (streamft) son commit: `264a675` (audit 43: 43 hidden passed; tüm
  streamft **1608 passed** in 144.65s; RESULT_STREAMFT_AUDIT43 atom doc).
  Audit 42 öncesi `d81947e`.
- Cava audit 60 (v400-v403) tamamlandı ve paketlendi (`8aa7a0d8`):
  - v400 `research_queue_page_row_nonfinite_chunks` (`_page_row` lines 57:66)
  - v401 `weekly_reports_next_id_oversized_stored_id` (`WeeklyReportArchive._next_id` lines 89:96)
  - v402 `knowledge_gaps_next_id_oversized_stored_id` (`KnowledgeGapStore._next_id` lines 81:87)
  - v403 `experts_registry_get_oversized_int_json` (`LocalRegistry.get` lines 202:215)
  - hidden 53 test (15/12/13/13): base 29 failed/24 passed -> fixed 53 passed;
    targeted 401 passed (190/68/63/80); probe 4/4 DEFECT_PRESENT -> FIXED;
    fresh_apply == fixed (92 src files); `gate_loop --validate` ok x4.
- Lium: pod25 destroy edilmişti (13m ~$0.07; bakiye **$97.9343**). Pod26
  `brave-hawk-7a` (id `242aa685-360d-42a9-b4e5-de36ed7352b0`, $0.25/h, spot
  South Africa, SSH `105.30.48.146:20031`) açıldı (19:24); `server.py` ve
  `setup.sh` yüklendi, setup arka planda (pip/model indirme). v400-v403 koşusu
  ve sonrasında destroy bekliyor. v396-v399 koşusu 1/4 PASS (wall 430.7s).
- JEPA Round1: **NO-GO** (`docs/JEPA_APPLIED_ROUND1.md`, branch `e218204b`).
- JEPA Round2 (`research/jepa-applied-round2` head `64cd82c8`, main doc
  `c06681a6`): **NO-GO** — G0 true, G1 false (dense .4231/.1195), G2/G3/G4 true.
- JEPA Round3 (`research/jepa-applied-round3` head `36121ec9`, main doc
  `77d7eb0a`, worktree `jepa_applied_round3_wt`): 12/12 koşu bitti (19:14:43),
  **NO-GO** — G0 true, **G1 false** (dense arith .6602 >= .50, date .3408 < .50),
  G2 true (combined gap .1130; each-family false date -.0139), G3 true
  (combined .5245), G4 true (rank 11.9466, energy .8915, cosine .1080).
  Modeller (arith/date): rolejepa .6870/.4333, rolece .4472/.4472, dense
  .6602/.3408, tokenlm .0324/.0389. Frozen eval SHA `1d54792e...` korundu.
- Disk temizliği 2026-12-23: C: boş ~118.12GB; scratch_corpus_v6 Storage Box'a
  yükleme sürüyor (log hâlâ 0 byte, `tokens.bin` tamamlanınca satır basılıyor);
  doğrulama sonrası lokal silinecek. BOINC yok.

## Son yapılanlar (son 10 madde)
- JEPA Round3 12/12 bitti + aggregate NO-GO (G1 dense date .3408); branch doc +
  summary `36121ec9`, main doc `77d7eb0a`; `src/atomzero` dokunulmadı.
- Cava audit 60 (v400-v403) üretildi: hidden 53, base 29 fail -> fixed 53 pass,
  targeted 401, probe 4/4, fresh apply eşleşti; paket+validate ok x4 (`8aa7a0d8`,
  base `dbc1a90f`); pod26 açıldı (setup sürüyor).
- Full suite v396-v399 closure sonrası: **5748 passed in 816.81s**
  (`tmp/full_tests_after_v399.log`).
- Streamft audit 43 entegre (`264a675`): checkpoint nonfinite alanlar,
  lm_resume bytes overflow, autotune config validation; hidden 43; probe 12/12;
  targeted 430; tüm streamft **1608 passed** in 144.65s; RESULT doc `dbc1a90f`.
- v396-v399 kapatıldı (`621dfcb1`): v398 PASS, v396/v397/v399 FAIL; 4 fix +
  4 hidden dosya; hidden 46; targeted 63/106/90/65; ledger **184/377**.
- Pod25 destroy (13m ~$0.07, bakiye $97.9343, `lium ps` boş); koşu 1/4 PASS
  (`tmp/unattended_v396_399.json`, wall 430.7s).
- Streamft audit 42 entegre (`d81947e`, 35 hidden, tüm streamft 1565 passed).
- v392-v395 kapatıldı (`69fd98de`): hepsi FAIL (0/0/0/0); ledger 183/373.
- v388-v391 kapatıldı (`3a978e1b`): 3/4 PASS; targeted 52/106/79/91; ledger 183/369.
- Disk temizliği: Qwen2.5-* (~73GB) + büyük HF cache repoları (~23GB) silindi;
  scratch_corpus_v6 Storage Box'a arka planda yükleniyor.

## Sıradaki adımlar
1. Pod26 setup bitince SSH tüneli (18001->8000) + `unattended_loop.py` watcher
   ile v400-v403 koştur (`--threshold 0 --max-failures 4`); bitince pod destroy
   + `lium ps` boş + bakiye; 4 gate'i kapat (fix+hidden+RESULT+ledger+commit).
2. Streamft audit 44: yeni 3 deterministic defect üret (subagent bakiye engeli
   sürüyor), hidden+patch yaz, mirror doğrula, parent'a explicit-path entegre et,
   atom RESULT doc + commit.
3. Cava audit 61 (v404-v407): 4 yeni untargeted deterministic defect üret,
   paketle + validate ok x4 + commit; pod26 dersi (empty region / syntax) için
   korteks netleştir.
4. JEPA Round4: G1 dense date anchor için train-only tanı (eval'e dokunmadan),
   yeni prereg yaz; frozen eval aynı SHA ile koş.
5. Disk temizliği: scratch_corpus_v6 upload doğrulaması (ARCHIVE_OK) + rapor
   (`docs/STORAGE_2026-12-23.md`); eski checkpoint/tmp adaylarını gözden geçir.
6. STATE/CONTINUE_HERE güncelle; pod26'yi kapatmayı unutma.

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
- Atom: `STATE.md`, `docs/JEPA_APPLIED_ROUND3.md`,
  `docs/RESULT_CAVA_AGENT_SELFMAINT_V396..V399.md`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V400..V403.md`,
  `docs/RESULT_STREAMFT_AUDIT43_2026-12-23.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`, `data/cava_selfmaint_v400..v403/*`,
  `src/atomzero/{knowledge_graph,instruction_verifier,briefing,weekly_reports}.py`,
  `tests/test_*` (v396-v399 hidden dosyaları).
- Parent: `streamft/{checkpoint,lm_resume,autotune}.py`,
  `tests/test_streamft_audit43_*.py` (`264a675`).
- JEPA branch: `docs/JEPA_APPLIED_ROUND3.md`,
  `research/results/jepa_applied_round3_summary.json` (`36121ec9`).

## Test/doğrulama komutları ve son sonuçlar
- Full pytest v396-v399 sonrası: **5748 passed in 816.81s** (0 failed).
- Streamft audit 43: hidden 43 passed; tüm streamft **1608 passed** in 144.65s.
- Streamft audit 42: hidden 35 passed; tüm streamft 1565 passed in 265.67s.
- v392-v395 koşu 0/0/0/0; hidden 45; targeted 55/38/27/32; ledger 183/373.
- v396-v399 koşu 1/4 PASS (v398); hidden 46; targeted 63/106/90/65;
  ledger 184/377; pod25 wall 430.7s.
- v400-v403 audit: hidden base 29 fail/24 pass -> fixed 53 passed; targeted
  401 passed; probes 4/4; validate ok x4 (`8aa7a0d8`).
- JEPA Round3 aggregate: NO-GO, G1 false; dense .6602/.3408, rolejepa
  .6870/.4333, rolece .4472/.4472, tokenlm .0324/.0389.

## Bilinen hatalar/riskler
- JEPA G1 (dense anchor >= .50 iki ailede) 3 turdur geçilemedi (arith .6602
  geçti, date .3408 kaldı); Round4 prereg gerekli.
- Subagent provider `opendesign/deepseek-v4.1-flash-1214` bakiye hatası
  (`insufficient_balance`) -> audit'ler doğrudan (lead agent) deterministik.
- Disk C: ~118.12GB boş; scratch_corpus_v6 upload log hâlâ 0 byte (`tokens.bin`
  tamamlanınca satır basılıyor); ARCHIVE_OK sonrası lokal silinecek
  (`tmp/archive_scratch_v6_2026-12-23.log`).
- Lium pod26 açık ($0.25/h, TTL 2h); iş bitince derhal destroy edilmeli.
- JEPA Round3 branch worktree'sinde manifest görünürde M kalıyor (SHA doğru
  `aa30e93...`); commit edilmedi, dosyaya dokunma.
- Gate modeli (14B 4-bit) sık hata yapıyor: son 3 turda 1/4, 0/4; gate'ler
  yine de kanıt olarak dürüstçe kaydediliyor.

## Açık sorular
- JEPA Round4'te G1 için yalnız train-only veri/step stratejisi mi, yoksa
  model/architecture değişikliği mi pre-register edilmeli?
- Disk cleanup: non-keep-list checkpoints (~37GB) ve atom-zero-clean/tmp
  (~10.3GB) adayları için archive/sil kararı.
