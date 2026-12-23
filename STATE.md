# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-23 20:07.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + Streamft + JEPA)
  kanıt disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye
  sokmak. JEPA ayrı applied branch + gate PASS etmeden `src/atomzero` değişmez.
  Yerel-only repo: push/PR/paylaşım yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: `65905179` (v404-v407 audit-61 paketi,
  validate ok x4, base `f0edd412`). Önceki: `f0edd412` (STATE), `3036fa57`
  (v400-v403 kapatıldı: hepsi FAIL; 4 fix + 4 hidden; hidden 53; targeted
  205/80/76/93; gate tally **184/381**). Önceki: `a2a1d130` (Streamft audit44
  doc), `38531dbd` (STATE), `8aa7a0d8` (v400-v403 paket), `77d7eb0a` (JEPA doc).
- Full suite v400-v403 closure sonrası: **5801 passed in 752.69s**
  (`tmp/full_tests_after_v403.log`, exit 0, 0 failed).
- Cava audit 61 (v404-v407) paketlendi (`65905179`, base `f0edd412`):
  - v404 `briefing_tag_audit_event_line_non_list_task_ids` (region 574:574)
  - v405 `priority_tags_json_value_error_fallback` (region 48:48)
  - v406 `scoreboard_validate_nonstring_entry_keys` (region 227:229)
  - v407 `research_queue_next_id_oversized_stored_id` (region 129:134)
  - hidden 51 test (12/13/13/13): base 28 failed/23 passed -> fixed 51 passed;
    targeted 542 passed (90/150/227/205); probe 4/4; fresh_apply == fixed
    (92 src); selector bölgeleri body-only; `gate_loop --validate` ok x4.
  - Henüz pod koşusu yapılmadı.
- Parent repo (streamft) son commit: `d483636` (audit 44: 37 hidden passed;
  tüm streamft **1645 passed** in 206.83s; RESULT_STREAMFT_AUDIT44 atom doc).
  Audit 43 öncesi `264a675`; audit 43 tüm streamft 1608 passed.
- Cava audit 60 (v400-v403) koşuldu ve kapatıldı (`3036fa57`): v400/v401/v402/v403
  FAIL (82.8s/81.8s/66.4s/60.2s). Hepsi selector region `def`/decorator satırını
  içerdiği için strict region semantiği reddetti (`lines region outside
  function` / `region block must contain statements, not a full
  function/class`); diff 0. Ders: audit 61'de selector body-only (def hariç).
- Lium: pod26 `brave-hawk-7a` destroy edildi (23m ~$0.10, $0.25/h; bakiye
  **$97.84032384296104**). Pod27 `golden-orbit-b0` (id
  `213bced0-5c60-40c1-abc3-e17528576b6c`, $0.25/h, SSH `105.30.48.146:20031`)
  açıldı (20:05); `server.py`/`setup.sh` yüklendi, setup arka planda (pip/HF
  indirme). v404-v407 koşusu setup bitince başlayacak; sonrasında destroy.
  v400-v403 koşusu 0/4 PASS, wall 394.8s
  (`tmp/unattended_v400_403.json`, stopped_reason too-many-failures).
- JEPA Round1/2/3: **hepsi NO-GO**; Round3 (`research/jepa-applied-round3`
  head `36121ec9`, main doc `77d7eb0a`): 12/12 koşu bitti, G0/G2/G3/G4 true,
  **G1 false** (dense arith .6602 >= .50, date .3408 < .50). Modeller
  (arith/date): dense .6602/.3408, rolejepa .6870/.4333, rolece .4472/.4472,
  tokenlm .0324/.0389. G2 yalnız combined gap .1130 ile geçti (date farkı
  -.0139); frozen eval SHA `1d54792e...` korundu; `src/atomzero` dokunulmadı.
- Disk temizliği 2026-12-23: C: boş ~118.6GB; scratch_corpus_v6 Storage Box
  upload aktif: remote `tokens.bin` 7,400,325,120 / 12,000,007,500 byte
  (20:06), `manifest.json` 1743 byte; log tamponlu 0 byte; `ARCHIVE_OK`
  doğrulaması sonrası lokal kopya silinecek. BOINC yok.

## Son yapılanlar (son 10 madde)
- Full suite v400-v403 closure sonrası: **5801 passed in 752.69s**
  (`tmp/full_tests_after_v403.log`, exit 0, 0 failed).
- Cava audit 61 (v404-v407) üretildi/paketlendi: hidden 51, base 28 fail -> 51
  pass, targeted 542, probe 4/4, fresh apply eşleşti; validate ok x4
  (`65905179`, base `f0edd412`); selector body-only.
- v400-v403 kapatıldı (`3036fa57`): 4 FAIL (0/0/0/0); 4 fix + 4 hidden dosya;
  hidden 53; targeted 205/80/76/93; ledger **184/381**; pod26 destroy $0.10.
- Streamft audit 44 entegre (`d483636`): serve nonfinite max_tokens, verify
  triggers file decode/ValueError, adapter sidecar decoding; hidden 37; probe
  3/3; targeted 188; tüm streamft **1645 passed** in 206.83s; RESULT doc
  `a2a1d130`.
- JEPA Round3 12/12 bitti + aggregate NO-GO (G1 dense date .3408); branch doc +
  summary `36121ec9`, main doc `77d7eb0a`.
- Cava audit 60 (v400-v403) üretildi: hidden 53, base 29 fail -> fixed 53 pass,
  targeted 401, probe 4/4, fresh apply eşleşti; paket+validate ok x4 (`8aa7a0d8`,
  base `dbc1a90f`).
- Streamft audit 43 entegre (`264a675`): checkpoint nonfinite alanlar,
  lm_resume bytes overflow, autotune config validation; hidden 43; probe 12/12;
  targeted 430; tüm streamft **1608 passed** in 144.65s; RESULT doc `dbc1a90f`.
- v396-v399 kapatıldı (`621dfcb1`): v398 PASS, v396/v397/v399 FAIL; hidden 46;
  targeted 63/106/90/65; ledger 184/377; full suite 5748 passed 816.81s.
- Streamft audit 42 entegre (`d81947e`, 35 hidden, tüm streamft 1565 passed).
- Disk temizliği: Qwen2.5-* (~73GB) + HF cache (~23GB) + pip cache + eski JEPA
  temp'leri + eski audit temp'leri silindi; scratch_corpus_v6 upload sürüyor.

## Sıradaki adımlar
1. Pod aç (Lium RTX 4090), setup + SSH forward, `unattended_loop.py` ile
   v404-v407 koştur; bitince pod destroy + `lium ps` boş + bakiye; 4 gate'i
   kapat (fix+hidden+RESULT+ledger+commit); sonra full pytest sonucunu STATE'e işle.
2. Streamft audit 45: 3 yeni deterministic defect üret, hidden+patch, mirror
   doğrula, parent'a explicit-path entegre et, atom RESULT doc + commit.
3. Cava audit 62 (v408-v411): 4 yeni untargeted deterministic defect üret;
   selector body-only kuralına uy; paketle+validate+commit.
4. JEPA Round4: G1 dense date için train-only/dev hata analizi (frozen eval'a
   dokunmadan), yeni prereg, aynı eval SHA ile koş.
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
- Atom: `STATE.md`, `docs/JEPA_APPLIED_ROUND3.md`,
  `docs/RESULT_CAVA_AGENT_SELFMAINT_V396..V403.md`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V400..V403.md`,
  `docs/RESULT_STREAMFT_AUDIT43/44_2026-12-23.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`, `data/cava_selfmaint_v400..v403/*`,
  `src/atomzero/{knowledge_graph,instruction_verifier,briefing,weekly_reports,
  research_queue,knowledge_gaps,experts}.py`, yeni `tests/test_*`.
- Parent: `streamft/{serve,verify,adapter}.py`,
  `tests/test_streamft_audit44_*.py` (`d483636`).
- JEPA branch: `docs/JEPA_APPLIED_ROUND3.md`,
  `research/results/jepa_applied_round3_summary.json` (`36121ec9`).

## Test/doğrulama komutları ve son sonuçlar
- Full pytest v400-v403 sonrası: **5801 passed in 752.69s** (0 failed).
- Full pytest v396-v399 sonrası: **5748 passed in 816.81s** (0 failed).
- Streamft audit 44: hidden 37 passed; tüm streamft **1645 passed** in 206.83s.
- Streamft audit 43: hidden 43 passed; tüm streamft **1608 passed** in 144.65s.
- v404-v407 audit: hidden base 28 fail/23 pass -> fixed 51 passed; targeted
  542 passed; probes 4/4; validate ok x4 (`65905179`).
- v400-v403 koşu 0/0/0/0; hidden 53; targeted 205/80/76/93; ledger 184/381.
- v396-v399 koşu 1/4 PASS (v398); hidden 46; targeted 63/106/90/65;
  ledger 184/377; pod25 wall 430.7s.
- v400-v403 audit: hidden base 29 fail/24 pass -> fixed 53 passed; targeted
  401 passed; probes 4/4; validate ok x4 (`8aa7a0d8`).
- JEPA Round3 aggregate: NO-GO, G1 false; dense .6602/.3408, rolejepa
  .6870/.4333, rolece .4472/.4472, tokenlm .0324/.0389.

## Bilinen hatalar/riskler
- Gate modeli (14B 4-bit) son 2 turda 0/8 PASS; v400-v403'te region seçimi
  nedeniyle hiç edit denemesi uygulanamadı; audit 61'de body-only selector şart.
- JEPA G1 (dense anchor >= .50 iki ailede) 3 turdur geçilemedi (date .3408);
  Round4 prereg gerekli; rolejepa date rolece_final'in altında (-.0139).
- Subagent'lar artık parent OpenCode modelini miras alıyor (model parametresi
  verilmiyor); eski OpenDesign `insufficient_balance` engeli kalktı, audit'ler
  gerektiğinde subagent ile paralelleştirilebilir.
- Disk C: ~118.6GB boş; scratch_corpus_v6 upload aktif (remote `tokens.bin`
  7.4/12.0GB at 20:06; log 0 byte buffered); ARCHIVE_OK sonrası lokal silinecek
  (`tmp/archive_scratch_v6_2026-12-23.log`).
- Lium pod27 açık ($0.25/h, TTL 2h); v404-v407 koşusu watcher ile sürüyor;
  iş bitince derhal destroy edilmeli; bakiye $97.8403.
- JEPA Round3 branch worktree'sinde manifest görünürde M kalıyor (SHA doğru
  `aa30e93...`); commit edilmedi, dosyaya dokunma.
- Tüm streamft hidden testleri yeni test dosyalarıyla büyüyor; tam suite ~3-4 dk.

## Açık sorular
- JEPA Round4'te G1 için yalnız train-only veri/step stratejisi mi, yoksa
  model/architecture değişikliği mi pre-register edilmeli?
- Disk cleanup: non-keep-list checkpoints (~37GB) ve atom-zero-clean/tmp
  (~10.3GB) adayları için archive/sil kararı.
