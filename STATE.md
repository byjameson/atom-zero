# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-23 21:08.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + Streamft + JEPA)
  kanıt disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye
  sokmak. JEPA ayrı applied branch + gate PASS etmeden `src/atomzero` değişmez.
  Yerel-only repo: push/PR/paylaşım yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: `0f676202` (JEPA Round4 design doc;
  not frozen). Önceki: `81a7de3d` (STATE), `a82195ee` (v408-v411 audit-62
  paketi, validate ok x4, base `f5163c74`), `29042cf1` (JEPA Round3 diagnosis).
- Full suite v404-v407 closure sonrası: **5852 passed in 861.50s**
  (`tmp/full_tests_after_v407.log`, exit 0, 0 failed).
- Parent repo (streamft) son commit: `17b665b` (audit 45: 34 hidden passed; tüm
  streamft **1679 passed** in 206.56s; RESULT_STREAMFT_AUDIT45 atom doc
  `73a002f2`). Önceki `d483636` audit 44; audit45 öncesi full 1645.
- Cava audit 61 (v404-v407) koşuldu ve kapatıldı (`57cd4f04`), **2/4 PASS**:
  v404 PASS 72.5s, v405 FAIL 66.6s (SyntaxError), v406 FAIL 98.4s, v407 PASS
  64.9s; hidden 51; session wall 419.0s. Body-only selector strict-region
  reddini çözdü.
- Cava audit 62 (v408-v411) paketlendi (`a82195ee`, base `f5163c74`):
  - v408 `doc_memory_extractive_summary_nonfinite_max_sentences` (region 468:471)
  - v409 `copy_tool_main_text_file_unicode_error` (region 491:491)
  - v410 `freshness_main_oversized_int_json` (region 296:296)
  - v411 `knowledge_gaps_load_oversized_int_json` (region 52:56)
  - hidden 43 test (11/10/11/11): base 20 failed/23 passed -> fixed 43 passed;
    targeted 337 passed (93/133/35/76); probe 4/4; fresh_apply == fixed
    (92 src); validate ok x4. Pod28 setup sürüyor; koşu henüz yapılmadı.
- Parent repo (streamft) son commit: `d483636` (audit 44: 37 hidden passed;
  tüm streamft **1645 passed** in 206.83s; RESULT_STREAMFT_AUDIT44 atom doc).
  Audit 43 öncesi `264a675`; audit 43 tüm streamft 1608 passed.
- Cava audit 60 (v400-v403) koşuldu ve kapatıldı (`3036fa57`): v400/v401/v402/v403
  FAIL (82.8s/81.8s/66.4s/60.2s). Hepsi selector region `def`/decorator satırını
  içerdiği için strict region semantiği reddetti (`lines region outside
  function` / `region block must contain statements, not a full
  function/class`); diff 0. Ders: audit 61'de selector body-only (def hariç).
- Lium: pod27 `golden-orbit-b0` destroy edildi (21m ~$0.09, $0.25/h; bakiye
  **$97.75479355796105**). Pod28 `calm-comet-27` (id
  `863efd23-08e7-461b-abf5-50f874975197`, $0.25/h, SSH
  `105.30.48.146:20031`) açıldı (21:05); `server.py`/`setup.sh` yüklendi,
  setup arka planda (pip/HF). v408-v411 koşusu setup bitince başlayacak;
  sonrasında derhal destroy edilecek.
- JEPA Round1/2/3: **hepsi NO-GO**; Round3 (`research/jepa-applied-round3`
  head `36121ec9`, main doc `77d7eb0a`): 12/12 koşu bitti, G0/G2/G3/G4 true,
  **G1 false** (dense arith .6602 >= .50, date .3408 < .50). Modeller
  (arith/date): dense .6602/.3408, rolejepa .6870/.4333, rolece .4472/.4472,
  tokenlm .0324/.0389. G2 yalnız combined gap .1130 ile geçti (date farkı
  -.0139); frozen eval SHA `1d54792e...` korundu; `src/atomzero` dokunulmadı.
- JEPA Round3 diagnosis (`docs/JEPA_APPLIED_ROUND3_DIAGNOSIS.md`, `29042cf1`,
  temp `jepa_round4_diag.py/json`, frozen eval yüklenmedi): dense dev arith
  .625-.672 / date .297-.400; aug_fit arith .733-.800 / date .425-.558;
  date hatalarının %57-68'i same_month_wrong_day -> underfitting, capacity/
  optimization ana kaldıraç.
- JEPA Round4 design (`docs/JEPA_ROUND4_DESIGN_2026-12-23.md`, `0f676202`, henüz
  frozen değil): önerilen C1b `dim=128, steps=16000`, aynı veri/eval/gates;
  tahmini 9.1-10.2h 12 koşu; G1 hâlâ riskli, G2 kırılgan.
- Disk temizliği 2026-12-23: C: boş ~118.5GB; scratch_corpus_v6 Storage Box
  upload aktif (son ölçüm 20:06: remote `tokens.bin` 7.4/12.0GB; log buffered);
  `ARCHIVE_OK` sonrası lokal silinecek. BOINC yok.

## Son yapılanlar (son 10 madde)
- JEPA Round3 non-gating train/dev diagnosis (`29042cf1`): dense underfit
  (aug_fit arith .733-.800/date .425-.558), dev date hatalarının %57-68'i
  same_month_wrong_day; frozen eval yüklenmedi; Round4 prereg yönü capacity/steps.
- Cava audit 62 (v408-v411) üretildi/paketlendi: hidden 43, base 20 fail -> 43
  pass, targeted 337, probe 4/4, fresh apply eşleşti; validate ok x4
  (`a82195ee`, base `f5163c74`); pod28 setup sürüyor.
- Full suite v404-v407 closure sonrası: **5852 passed in 861.50s** (exit 0).
- Streamft audit 45 entegre (`17b665b`): spiking_watch state decode, disk_quant
  `_head_dim` overflow, checkpoint sidecar decode; hidden 34; probe 3/3;
  targeted 282; tüm streamft **1679 passed** in 206.56s; RESULT doc `73a002f2`.
- v404-v407 kapatıldı (`57cd4f04`): **2/4 PASS** (v404/v407 PASS, v405/v406
  FAIL); hidden 51; targeted 102/163/240/218; ledger **186/385**; pod27 destroy $0.09.
- Full suite v400-v403 closure sonrası: **5801 passed in 752.69s** (exit 0).
- Subagent fix (`39c67733`): AGENTS/STATE; subagent'lar parent OpenCode
  modelini miras alıyor; smoke test `SUBAGENT_OK`.
- Cava audit 61 (v404-v407) üretildi/paketlendi: hidden 51, base 28 fail -> 51
  pass, targeted 542, probe 4/4; validate ok x4 (`65905179`).
- v400-v403 kapatıldı (`3036fa57`): 4 FAIL (0/0/0/0); hidden 53; targeted
  205/80/76/93; ledger 184/381; pod26 destroy $0.10.
- Streamft audit 44 entegre (`d483636`): hidden 37; tüm streamft 1645 passed.

## Sıradaki adımlar
1. Pod28 setup bitince SSH tüneli + `unattended_loop.py` ile v408-v411 koştur;
   bitince pod destroy + `lium ps` boş + bakiye; 4 gate'i kapat (fix+hidden+
   RESULT+ledger+commit); full pytest sonucunu STATE'e işle.
2. Streamft audit 46: subagent aday raporu gelince 3 deterministic defect seç,
   hidden+patch yaz, mirror doğrula, parent'a explicit-path entegre et, atom
   RESULT doc + commit.
3. JEPA Round4: design subagent önerisi + mevcut diagnosis sonuçlarına göre
   prereg yaz (capacity/steps; frozen eval SHA aynı), branch aç, 12 koşu planla.
4. Cava audit 63 (v412-v415): 4 yeni untargeted defect; body-only selector;
   paketle+validate+commit.
5. Disk temizliği: scratch_corpus_v6 upload doğrulaması (ARCHIVE_OK) + rapor
   (`docs/STORAGE_2026-12-23.md`); checkpoints/tmp arşiv adaylarını gözden geçir.
6. STATE/CONTINUE_HERE güncelle; pod açık kalmasın (`lium ps` boş).

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen SHA yoksa ürün/yetenek iddiası
  yok. FAIL gate'lerde de referans fix ürüne uygulanır, hidden test ayrı dosyaya
  konur, RESULT/ledger güncellenir; task reuse yok.
- Gate selector bölgesi sadece fonksiyon gövdesi olmalı; def/decorator/staticmethod
  satırları dahil edilirse model edit'i strict-region tarafından reddediliyor.
- Frozen eval üzerinde tuning yasak; NO-GO olduğu gibi kaydedilir.
- Lium gate koşuları: aynı `cava_14b_server.py` 4-bit nf4, SSH forward
  18001->pod:8000; her batch sonrası pod derhal rm, `lium ps` boş doğrula.
- `data/` gitignored -> gate paketleri `git add -f`; ilgisiz untracked dosyalar
  (kaggle/*, research/results/*, docs/drafts/*, dist_*) stage edilmez.
- Subagent modeli: parent OpenCode oturum modelini miras alir; `subagent`
  çağrılarında `model` parametresi verilmez (şu an `opencode-go/deepseek-v4.1-flash`).
  Eski `opendesign/deepseek-v4.1-flash-1214` override'i kaldırıldı.

## Değişen dosyalar (son commit'ler)
- Atom: `STATE.md`, `AGENTS.md`, `docs/JEPA_APPLIED_ROUND3*.md`,
  `docs/JEPA_ROUND4_DESIGN_2026-12-23.md`,
  `docs/RESULT_CAVA_AGENT_SELFMAINT_V400..V407.md`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V404..V411.md`,
  `docs/RESULT_STREAMFT_AUDIT44/45_2026-12-23.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`, `data/cava_selfmaint_v408..v411/*`,
  `src/atomzero/{briefing,priority,scoreboard,research_queue}.py`, yeni
  `tests/test_*`.
- Parent: `streamft/{spiking_watch,disk_quant_store,checkpoint}.py`,
  `tests/test_streamft_audit45_*.py` (`17b665b`).
- JEPA branch: `docs/JEPA_APPLIED_ROUND3.md`,
  `research/results/jepa_applied_round3_summary.json` (`36121ec9`).

## Test/doğrulama komutları ve son sonuçlar
- Full pytest v404-v407 sonrası: **5852 passed in 861.50s** (0 failed).
- Full pytest v400-v403 sonrası: **5801 passed in 752.69s** (0 failed).
- Streamft audit 45: hidden 34 passed; tüm streamft **1679 passed** in 206.56s.
- Streamft audit 44: hidden 37 passed; tüm streamft **1645 passed** in 206.83s.
- v408-v411 audit: hidden base 20 fail/23 pass -> fixed 43 passed; targeted
  337 passed; probes 4/4; validate ok x4 (`a82195ee`).
- v404-v407 koşu 2/4 PASS (v404, v407); hidden 51; targeted 102/163/240/218;
  ledger 186/385; pod27 wall 419.0s.
- v404-v407 audit: hidden base 28 fail/23 pass -> fixed 51 passed; targeted
  542 passed; probes 4/4; validate ok x4 (`65905179`).
- v400-v403 koşu 0/0/0/0; hidden 53; targeted 205/80/76/93; ledger 184/381.
- JEPA Round3 aggregate: NO-GO, G1 false; dense .6602/.3408, rolejepa
  .6870/.4333, rolece .4472/.4472, tokenlm .0324/.0389.

## Bilinen hatalar/riskler
- Gate modeli (14B 4-bit) v404-v407'de 2/4 PASS aldı (v405 SyntaxError, v406
  hatalı kısmi edit); body-only selector kuralı korunmalı.
- JEPA G1 (dense anchor >= .50 iki ailede) 3 turdur geçilemedi (date .3408);
  Round3 diagnosis underfitting gösteriyor; Round4 prereg gerekli.
- Lium pod28 açık ($0.25/h, TTL 2h, setup sürüyor); iş bitince derhal destroy
  edilmeli; bakiye $97.7548.
- Disk C: ~118.5GB boş; scratch_corpus_v6 upload aktif (son ölçüm 20:06: remote
  `tokens.bin` 7.4/12.0GB; log buffered); ARCHIVE_OK sonrası lokal silinecek
  (`tmp/archive_scratch_v6_2026-12-23.log`).
- JEPA Round3 branch worktree'sinde manifest görünürde M kalıyor (SHA doğru
  `aa30e93...`); commit edilmedi, dosyaya dokunma.

## Açık sorular
- JEPA Round4'te G1 için yalnız train-only veri/step stratejisi mi, yoksa
  model/architecture değişikliği mi pre-register edilmeli?
- Disk cleanup: non-keep-list checkpoints (~37GB) ve atom-zero-clean/tmp
  (~10.3GB) adayları için archive/sil kararı.
