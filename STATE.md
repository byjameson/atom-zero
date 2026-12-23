# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-23 20:45.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + Streamft + JEPA)
  kanıt disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye
  sokmak. JEPA ayrı applied branch + gate PASS etmeden `src/atomzero` değişmez.
  Yerel-only repo: push/PR/paylaşım yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: `29042cf1` (JEPA Round3 non-gating
  train/dev diagnosis doc). Önceki: `6ca82679` (STATE), `73a002f2` (Streamft
  audit45 doc), `3717f16c` (STATE), `57cd4f04` (v404-v407 kapatıldı: v404/v407
  PASS, v405/v406 FAIL; hidden 51; targeted 102/163/240/218; gate tally
  **186/385**).
- Full suite v404-v407 closure sonrası: **5852 passed in 861.50s**
  (`tmp/full_tests_after_v407.log`, exit 0, 0 failed).
- Parent repo (streamft) son commit: `17b665b` (audit 45: 34 hidden passed; tüm
  streamft **1679 passed** in 206.56s; RESULT_STREAMFT_AUDIT45 atom doc
  `73a002f2`). Önceki `d483636` audit 44; audit45 öncesi full 1645.
- Cava audit 61 (v404-v407) koşuldu ve kapatıldı (`57cd4f04`), **2/4 PASS**:
  - v404 `briefing_tag_audit_event_line_non_list_task_ids` PASS 72.5s (20-line diff)
  - v405 `priority_tags_json_value_error_fallback` FAIL 66.6s (SyntaxError line 48)
  - v406 `scoreboard_validate_nonstring_entry_keys` FAIL 98.4s (partial diff return None)
  - v407 `research_queue_next_id_oversized_stored_id` PASS 64.9s (18-line diff)
  - Body-only selector bölgeleri strict-region reddini çözdü; session wall
    419.0s, stopped_reason completed, pass_rate 0.5.
- Parent repo (streamft) son commit: `d483636` (audit 44: 37 hidden passed;
  tüm streamft **1645 passed** in 206.83s; RESULT_STREAMFT_AUDIT44 atom doc).
  Audit 43 öncesi `264a675`; audit 43 tüm streamft 1608 passed.
- Cava audit 60 (v400-v403) koşuldu ve kapatıldı (`3036fa57`): v400/v401/v402/v403
  FAIL (82.8s/81.8s/66.4s/60.2s). Hepsi selector region `def`/decorator satırını
  içerdiği için strict region semantiği reddetti (`lines region outside
  function` / `region block must contain statements, not a full
  function/class`); diff 0. Ders: audit 61'de selector body-only (def hariç).
- Lium: pod27 `golden-orbit-b0` destroy edildi (21m ~$0.09, $0.25/h; `lium ps`
  boş; bakiye **$97.75479355796105**). Pod26 `brave-hawk-7a` destroy edilmişti
  (23m ~$0.10; bakiye $97.84032384296104). v404-v407 koşusu 2/4 PASS, wall
  419.0s (`tmp/unattended_v404_407.json`, stopped_reason completed).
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
  optimization ana kaldıraç; Round4 prereg gerekli.
- Disk temizliği 2026-12-23: C: boş ~118.5GB; scratch_corpus_v6 Storage Box
  upload aktif (son ölçüm 20:06: remote `tokens.bin` 7.4/12.0GB; log buffered);
  `ARCHIVE_OK` sonrası lokal silinecek. BOINC yok.

## Son yapılanlar (son 10 madde)
- Full suite v404-v407 closure sonrası: **5852 passed in 861.50s** (exit 0).
- Streamft audit 45 entegre (`17b665b`): spiking_watch state decode, disk_quant
  `_head_dim` overflow, checkpoint sidecar decode; hidden 34; probe 3/3;
  targeted 282; tüm streamft **1679 passed** in 206.56s; RESULT doc `73a002f2`.
- v404-v407 kapatıldı (`57cd4f04`): **2/4 PASS** (v404/v407 PASS, v405/v406
  FAIL); 4 fix + 4 hidden; hidden 51; targeted 102/163/240/218; ledger
  **186/385**; pod27 destroy $0.09.
- Full suite v400-v403 closure sonrası: **5801 passed in 752.69s** (exit 0).
- Subagent fix (`39c67733`): AGENTS/STATE güncellendi; subagent'lar parent
  OpenCode modelini miras alıyor; smoke test `SUBAGENT_OK` döndü.
- Cava audit 61 (v404-v407) üretildi/paketlendi: hidden 51, base 28 fail -> 51
  pass, targeted 542, probe 4/4, fresh apply eşleşti; validate ok x4
  (`65905179`, base `f0edd412`); body-only selector.
- v400-v403 kapatıldı (`3036fa57`): 4 FAIL (0/0/0/0); hidden 53; targeted
  205/80/76/93; ledger 184/381; pod26 destroy $0.10.
- Streamft audit 44 entegre (`d483636`): serve nonfinite max_tokens, verify
  triggers file decode/ValueError, adapter sidecar decoding; hidden 37; probe
  3/3; targeted 188; tüm streamft **1645 passed** in 206.83s.
- JEPA Round3 12/12 bitti + aggregate NO-GO (G1 dense date .3408); branch doc +
  summary `36121ec9`, main doc `77d7eb0a`; non-gating train/dev diagnosis
  `29042cf1` (underfitting, day-precision errors).
- Disk temizliği: Qwen2.5-* (~73GB) + HF cache (~23GB) + pip cache + eski JEPA
  temp'leri + eski audit temp'leri silindi; scratch_corpus_v6 upload sürüyor.

## Sıradaki adımlar
1. Cava audit 62 (v408-v411): subagent aday raporları gelince 4 untargeted
   deterministic defect seç; body-only selector; hidden+patch mirror doğrula;
   paketle + validate x4 + commit; yeni pod koşusu.
2. JEPA Round4: diagnosis sonuçlarına göre (underfitting -> capacity/steps)
   prereg yaz; aynı frozen eval SHA ve train-only augmentation ile 12 koşu.
3. Streamft audit 46: 3 yeni deterministic defect üret, hidden+patch, mirror
   doğrula, parent'a explicit-path entegre et, atom RESULT doc + commit.
4. Disk temizliği: scratch_corpus_v6 upload doğrulaması (ARCHIVE_OK) + rapor
   (`docs/STORAGE_2026-12-23.md`); checkpoints/tmp arşiv adaylarını gözden geçir.
5. STATE/CONTINUE_HERE güncelle; pod açık kalmasın (`lium ps` boş).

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
  `docs/RESULT_CAVA_AGENT_SELFMAINT_V400..V407.md`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V404..V407.md`,
  `docs/RESULT_STREAMFT_AUDIT44/45_2026-12-23.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`, `data/cava_selfmaint_v404..v407/*`,
  `src/atomzero/{briefing,priority,scoreboard,research_queue}.py`, yeni
  `tests/test_*`.
- Parent: `streamft/{spiking_watch,disk_quant_store,checkpoint}.py`,
  `tests/test_streamft_audit45_*.py` (`17b665b`); önceki audit44 `d483636`.
- JEPA branch: `docs/JEPA_APPLIED_ROUND3.md`,
  `research/results/jepa_applied_round3_summary.json` (`36121ec9`).

## Test/doğrulama komutları ve son sonuçlar
- Full pytest v404-v407 sonrası: **5852 passed in 861.50s** (0 failed).
- Full pytest v400-v403 sonrası: **5801 passed in 752.69s** (0 failed).
- Streamft audit 45: hidden 34 passed; tüm streamft **1679 passed** in 206.56s.
- Streamft audit 44: hidden 37 passed; tüm streamft **1645 passed** in 206.83s.
- v404-v407 koşu 2/4 PASS (v404, v407); hidden 51; targeted 102/163/240/218;
  ledger 186/385; pod27 wall 419.0s.
- v404-v407 audit: hidden base 28 fail/23 pass -> fixed 51 passed; targeted
  542 passed; probes 4/4; validate ok x4 (`65905179`).
- v400-v403 koşu 0/0/0/0; hidden 53; targeted 205/80/76/93; ledger 184/381.
- JEPA Round3 aggregate: NO-GO, G1 false; dense .6602/.3408, rolejepa
  .6870/.4333, rolece .4472/.4472, tokenlm .0324/.0389.

## Bilinen hatalar/riskler
- Gate modeli (14B 4-bit) v404-v407'de body-only selector ile 2/4 PASS aldı;
  v405 SyntaxError, v406 hatalı kısmi edit (`return None`) yaptı; body-only
  kuralı korunmalı.
- JEPA G1 (dense anchor >= .50 iki ailede) 3 turdur geçilemedi (date .3408);
  Round4 prereg gerekli; rolejepa date rolece_final'in altında (-.0139).
- Subagent'lar artık parent OpenCode modelini miras alıyor (model parametresi
  verilmiyor); eski OpenDesign `insufficient_balance` engeli kalktı, audit'ler
  gerektiğinde subagent ile paralelleştirilebilir.
- Disk C: ~118.6GB boş; scratch_corpus_v6 upload aktif (remote `tokens.bin`
  ~7.4/12.0GB at 20:06; log buffered); ARCHIVE_OK sonrası lokal silinecek
  (`tmp/archive_scratch_v6_2026-12-23.log`).
- JEPA Round3 branch worktree'sinde manifest görünürde M kalıyor (SHA doğru
  `aa30e93...`); commit edilmedi, dosyaya dokunma.
- Tüm streamft hidden testleri yeni test dosyalarıyla büyüyor; tam suite ~3-4 dk.

## Açık sorular
- JEPA Round4'te G1 için yalnız train-only veri/step stratejisi mi, yoksa
  model/architecture değişikliği mi pre-register edilmeli?
- Disk cleanup: non-keep-list checkpoints (~37GB) ve atom-zero-clean/tmp
  (~10.3GB) adayları için archive/sil kararı.
