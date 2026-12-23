# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 01:50.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + Streamft + JEPA)
  kanıt disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye
  sokmak. JEPA applied gate PASS; ürün entegrasyonu ayrı product-wiring branch
  + pre-registered gate ile. Yerel-only repo: push/PR yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: **`c6cb9dc4`** (audit68 v432-v435
  paketi, validate ok x4, base `7993d5ee`). Öncesi: `7993d5ee` (STATE v431
  closure), `652c9edd` (v428-v431 closure, **0/4 PASS**, tally **193/409**),
  `8bd6ebfd` (v428-v431 paketi), `08c2feec` (v424-v427 closure, tally 193/405).
- Full atom pytest v428-v431 closure sonrası: **6118 passed in 858.60s
  (0:14:18)** (`tmp/full_tests_after_v431.log`). Önceki closure 6076 passed.
- Cava audit 68 (v432-v435) paketlendi ve Lium gates34 koşusu başlatıldı:
  - v432 `briefing_load_session_deep_json_recursion` (selector
    `briefing.py:load_session:lines:1497:1501`, hidden 10: base 4F/6P ->
    fixed 10P; targeted 113);
  - v433 `instruction_repair_int_value_overflow` (`_int_value:144:150`,
    hidden 12: base 8F/4P -> fixed 12P; targeted 190);
  - v434 `memory_extractor_init_max_items_validation`
    (`MemoryExtractor.__init__:112:113`, hidden 14: base 10F/4P -> fixed 14P;
    targeted 43);
  - v435 `weekly_reports_verify_nonfinite_size_overflow`
    (`WeeklyReportArchive.verify:332:335`, hidden 10: base 5F/5P -> fixed 10P;
    targeted 77); combined targeted 423 both; probes 4/4; audit dir
    `...\v432_audit` (REPORT.md).
  - Koşu: yeni pod `atomzero-gates34` (RTX 4090) + SSH forward 18001;
    `tmp/unattended_v432_435.json` / `.log`; bitince destroy edilecek.
- Cava audit 67 (v428-v431) kapanışı: 0/4 PASS, targeted 611, ledger
  193/409; gates33 destroy.
- **JEPA Applied Round5: PASS (honest, frozen eval)**. Branch
  `research/jepa-applied-round5` head `d000d4f6` (prereg `31c556c2`), main
  doc `d6ca7cc2`. G0-G4 all true; dense .7241/.7231, rolejepa .8009/.8843,
  rolece_final .7334/.7444, tokenlm .0408/.3268; G2 combined rule only
  (.1037; arith gap .0675); summary SHA `d52e18f3...`; local artifacts
  `...\jepa_applied_round5_artifacts` (12 JSON).
- Product wiring branch `product/jepa-skill-fallback` (worktree
  `...\jepa_product_wiring_wt`), main merged (`0f5c7826`):
  - prereg `66ffbd63` (`docs/JEPA_PRODUCT_WIRING_PREREG.md`);
  - impl `d0f98e5d`: `skill_latent.py`, default-off `chat_server.py` flag/hook,
    `tests/test_skill_latent.py` (66 passed; chat_server 67 passed);
  - E1/gate freeze `504c9eb8`: `research/jepa_product_eval.py` (E1 720 rows,
    seed 20261224, manifest SHA `be057b94...`, canonical `010aa4fb...`, zero
    overlap), `research/jepa_product_eval_manifest.json`,
    `research/jepa_product_gate.py` (SHA `124896be...`), tests
    `test_jepa_product_eval.py` + `test_jepa_product_gate.py` (16 passed; combined
    82 passed with skill_latent), `docs/JEPA_PRODUCT_WIRING_PREREG_ADDENDUM.md`.
  - **Fresh seed 3,4,5 training** Lium pod `atomzero-jepaprod` /
    `cosmic-lion-e0` id `1135fbfa-8abe-46d3-a84a-9b075700da8e`, RTX 4090
    $0.32/h, TTL 2h, SSH `217.164.125.5:41514`; hash checks `CHECK_OK`;
    driver 01:24:30'da başladı: 9 koşu (dense->rolejepa_final->rolece_final ×
    seed 3,4,5), tahmini ~55 dk (bitiş ~02:20). Watcher
    `jepa_prod_train_watch.py` / log `jepa_prod_train_watch.log`; bitince
    artifact'ları `...\jepa_product_fresh_artifacts`'a indirecek, pod'u
    export/score için açık bırakacak (sonra manuel destroy!).
  - Export/score scriptleri commit `693d3cb3`:
    `research/jepa_product_export.py`, `research/jepa_product_score.py`,
    `tests/test_jepa_product_export.py`, `tests/test_jepa_product_score.py`
    (12 passed); pod'a yüklendi. Gerçek fresh artifact'larla henüz koşmadı.
- JEPA Round1/2/3/4 NO-GO; Round5 PASS. Streamft proaktif geliştirme
  duraklatıldı (`e9364c69`). Storage Box arşivi tamam (`ARCHIVE_OK`, local
  scratch silindi, C: ~133.7GB boş, `docs/STORAGE_2026-12-23.md`). BOINC yok.

## Son yapılanlar (son 10 madde)
- Audit68 (v432-v435) paketi `c6cb9dc4` (validate ok x4); gates34 podu açıldı
  ve koşu başladı.
- Full atom pytest v431 closure sonrası: **6118 passed in 858.60s**.
- Export/score scriptleri `693d3cb3` (12 passed) + pod'a upload; fresh training
  `rolece_dense s3` tamamlandı, `rolejepa_final s3` 29500/32000.
- v428-v431 kapatıldı (`652c9edd`): 0/4 PASS, hidden 42, targeted 611,
  ledger 193/409, gates33 destroy.
- Product E1/gate freeze commit `504c9eb8`; tests 82 passed; main merge
  `0f5c7826`.
- Fresh seed 3,4,5 training pod `atomzero-jepaprod` açıldı, `CHECK_OK`,
  9 koşu 01:24:30'da başladı; watcher başlatıldı.
- Audit67 paketi (`8bd6ebfd`, validate x4) + gates33 koşusu (0/4).
- Product wiring impl `d0f98e5d` (66+67 test pass) + prereg `66ffbd63`.
- Audit66 kapanışı (`08c2feec`): 0/4 PASS, hidden 49, targeted 683,
  ledger 193/405, gates32 destroy; full pytest **6076 passed in 746.56s**.
- JEPA Round5 PASS branch `d000d4f6` + main doc `d6ca7cc2`; pod destroy;
  no active pods (o an).
- Full atom pytest v420-v423 closure sonrası: **6027 passed in 798.35s**.
- v420-v423 kapatıldı (`2a8aa9cd`): 2/4 PASS, hidden 43, targeted 244,
  ledger 193/401, gates31 destroy.
- Streamft proaktif geliştirme duraklatıldı (`e9364c69`).

## Sıradaki adımlar
1. Audit68 gates34 sonucu (`tmp/unattended_v432_435.json`): RESULT v432-v435
   yaz, referans fix'leri uygula, hidden testleri ayrı dosyalara kopyala,
   targeted suite'leri koş, ledger güncelle, commit; pod destroy + `lium ps`
   boş + balance doğrula.
2. Fresh seed 3,4,5 training bitince (`jepa_prod_train_watch.log`): indirilen
   checkpoint/run JSON'larını doğrula; export/score scriptleriyle
   `artifact_manifest.json` + `export_parity.json` (rolejepa_final seed3, E0
   720) + E1 run JSON'larını (3 model × seed3-5, prompt-only) üret; product
   gate CLI'yi G3/G4 evidence + pinned baselines + expected artifact SHAs ile
   çalıştır; PASS/NO-GO'yu dürüstçe kaydet; pod'u iş bitince destroy +
   `lium ps` boş + balance.
3. Product gate PASS olursa default-off flag/artifact SHA dokümantasyonu; ürün
   default'u değiştirmek ayrı karar. NO-GO ise dürüst kayıt, feature kapalı.
4. Product branch'i `agent/dev` son haliyle merge et; full product suite/gate
   testleri çalıştır.
5. Storage/disk: non-keep-list checkpoints (~37GB) ve atom-zero-clean/tmp
   (~10.3GB) review/archive; pod bırakma kontrolü (`lium ps` boş).
6. Audit69 (v436-v439): kalan untargeted adaylardan 4 seç ve aynı akışla ilerle.
7. Streaming/agent/JEPA sıradaki dal araştırmaları; STATE/CONTINUE_HERE güncel
   tut.

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen SHA yoksa ürün/yetenek iddiası
  yok. FAIL gate'lerde de referans fix ürüne uygulanır, hidden test ayrı dosyaya
  konur, RESULT/ledger güncellenir; task reuse yok.
- Gate selector bölgesi sadece fonksiyon gövdesi olmalı; def/decorator satırı
  dahil edilirse model edit'i strict-region tarafından reddediliyor.
- Frozen eval üzerinde tuning yasak; NO-GO/PASS olduğu gibi kaydedilir.
- JEPA Round5 PASS applied gate; ürün entegrasyonu ayrı product-wiring gate'e
  bağlı; Round5 checkpoint'leri indirilmedi -> fresh seed 3,4,5 retrain/export
  (prereg addendum). G2 combined-rule kırılganlığı product gate'te ayrıca
  doğrulanacak. Default-off flag dışında ürün davranışı değişmemeli.
- Lium gate koşuları: aynı `cava_14b_server.py` 4-bit nf4, SSH forward
  18001->pod:8000; her batch sonrası pod derhal rm, `lium ps` boş doğrula.
- `data/` gitignored -> gate paketleri `git add -f`; ilgisiz untracked dosyalar
  stage edilmez. Subagent'lar parent OpenCode modelini miras alır (`model`
  parametresi verilmez).
- **Streamft geliştirmesi duraklatıldı** (kullanıcı kararı, 2026-12-23):
  yalnız Atom Zero ihtiyacı olursa dönülecek; mevcut işler tamam.

## Değişen dosyalar (son commit'ler)
- Atom (`652c9edd`): `docs/RESULT_CAVA_AGENT_SELFMAINT_V428..V431.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`,
  `src/atomzero/{instruction_verifier,lora,self_code,briefing}.py`,
  4 yeni hidden test.
- Product branch (`product/jepa-skill-fallback` @ `693d3cb3`):
  `docs/JEPA_PRODUCT_WIRING_PREREG*.md`, `src/atomzero/{skill_latent.py,chat_server.py}`,
  `tests/test_skill_latent.py`, `research/jepa_product_{eval,gate,export,score}.py`,
  `research/jepa_product_eval_manifest.json`,
  `research/jepa_applied_round{1,5}_*.py/json`,
  `tests/test_jepa_product_{eval,gate,export,score}.py`.
- Audit68 (`c6cb9dc4`): `data/cava_selfmaint_v432..v435/{hidden,issues,reference_patch.py,run_gate.py}`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V432..V435.md`; audit kanıtı
  `...\v432_audit\*`.
- JEPA branch (`research/jepa-applied-round5` @ `d000d4f6`): Round5 PASS doc +
  summary + prereg/scripts/tests.
- Uncommitted docs: `STATE.md` (bu güncelleme).

## Test/doğrulama komutları ve son sonuçlar
- Full pytest v428-v431 closure sonrası: **6118 passed in 858.60s**;
  `tmp/full_tests_after_v431.log`.
- Audit68 paket: hidden 10/12/14/10 (base 4/8/10/5 fail -> fixed all pass);
  targeted 113/190/43/77 = 423 both mirrors; probe 4/4; validate x4 `ok`.
- Export/score scriptleri: 12 passed in 24.08s; product E1/gate tests 16
  passed; skill_latent 66 passed.
- Full pytest v424-v427 closure sonrası: **6076 passed in 746.56s**.
- Audit67 koşu 0/4 PASS; hidden 42; targeted 317/77/104/113=611; ledger
  193/409; session wall 512.2s; gates33 destroy ~$0.06.
- Product wiring: E1 manifest SHA `be057b94...`, canonical `010aa4fb...`;
  fresh training checks `CHECK_OK`.
- JEPA Round5 aggregate: PASS; G0-G4 true; dense .7241/.7231,
  rolejepa .8009/.8843, rolece_final .7334/.7444, tokenlm .0408/.3268;
  summary SHA `d52e18f3...`.

## Bilinen hatalar/riskler
- Aktif Lium podları: `cosmic-lion-e0` / `atomzero-jepaprod` ($0.32/h, TTL 2h
  ~03:18, spend cap $0.64) 9 fresh koşu için — watcher bitince indirir ama
  pod'u export/score için açık bırakır, iş bitince **manuel destroy**; yeni
  `atomzero-gates34` (audit68 koşusu, bitince komut destroy edecek).
- Fresh training seed 3,4,5 sonucu bilinmiyor; product gate G2 kırılganlığı
  (Round5 combined .1037, arith gap .0675) ve fresh seed varyansı riski yüksek.
- Export/score scriptleri gerçek fresh checkpoint/E0 run JSON'larıyla henüz
  koşmadı; E1 scoring, export parity, G3/G4 evidence ve pinned baselines gate
  PASS için eksiksiz üretilmeli; default-on/ürün iddiası yasak. CPU scoring
  süresi (9 checkpoint × 720 satır) henüz benchmark edilmedi.
- Gate modeli (14B 4-bit) v424-v431'de 0/8 PASS; sık hatalar: empty region
  block, region parse, edit no change, partial/wrong fix, bool/empty tuple/
  validation sırası. Body-only selector + net contract şart.
- Full testlerde Windows HTTP/port flaky ConnectionAbortedError görülebiliyor.
- Worktree'lerde LF'e çevrilen tracked dosyalar git'te M görünebilir.

## Açık sorular
- Fresh product training 9 koşu başarıyla bitecek mi; product gate PASS/NO-GO
  ne olacak? E1 scoring/export parity/G3/G4 evidence nasıl tamamlanacak?
- Disk cleanup: non-keep-list checkpoints (~37GB) ve atom-zero-clean/tmp
  (~10.3GB) archive/sil kararı.
