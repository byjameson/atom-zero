# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 02:21.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + Streamft + JEPA)
  kanıt disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye
  sokmak. JEPA applied gate PASS; ürün entegrasyonu ayrı product-wiring branch
  + pre-registered gate ile. Yerel-only repo: push/PR yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: **`94fca59b`** (audit69 v436-v439
  paketi, validate ok x4, base `5850a22d`). Öncesi: `5850a22d` (STATE audit68
  closure), `da3fc1c8` (v432-v435 closure, **2/4 PASS**, tally **195/412**),
  `c6cb9dc4` (audit68 paketi). Not: audit69 closure henüz commit edilmedi.
- Full atom pytest v432-v435 closure sonrası: **6164 passed in 777.98s
  (0:12:57)** (`tmp/full_tests_after_v435.log`). Önceki closure 6118 passed.
- Cava audit 69 (v436-v439) paketlendi ve Lium gates35 koşusu başlatıldı
  (02:19:06 pod up; `...\gates35_setup.log`; sonuç `tmp/unattended_v436_439.*`):
  - v436 `briefing_undo_delete_task_tag_nonfinite_id_overflow` (selector
    `briefing.py:undo_delete_task_tag:lines:510:528`, hidden 10: base 7F/3P ->
    fixed 10P; targeted 113);
  - v437 `scoreboard_parse_benchmark_summary_deep_json_recursion`
    (`parse_benchmark_summary:119:122`, hidden 12: base 5F/7P -> fixed 12P;
    targeted 88 + 1 env fail (mirror not git repo; base=fixed));
  - v438 `improvement_gate_fields_method_type_validation` (`_gate_fields:815:817`,
    hidden 13: base 8F/5P -> fixed 13P; targeted 295);
  - v439 `skills_render_skill_negative_max_chars` (`render_skill:171:171`,
    hidden 11: base 3F/8P -> fixed 11P; targeted 107); combined targeted 603P
    +1 env F both; probes 4/4; audit dir `...\v436_audit` (REPORT.md).
- Cava audit 68 (v432-v435) koşuldu/kapandı: **2/4 PASS**, wall 605.7s
  (`completed`), gates34 destroy (16m ~$0.08); yalnız jepaprod podu kaldı;
  bakiye ~$96.51; ledger **195/412**.
  - v432 FAIL 174.7s: `briefing.load_session` deep JSON recursion; iki edit
    `ValueError: empty region block`, diff 0, hidden 4F/6P (10); fix uygulandı.
  - v433 PASS 81.3s: `instruction_repair._int_value` overflow; model diff
    `int(float(value))` + OverflowError (calls 2, edit 1); hidden 12P; fix
    uygulandı.
  - v434 FAIL 126.8s: `MemoryExtractor.__init__` max_items validation; model
    önce `int(max_items)` sonra bool kontrolü yaptı (bool/float/string kabul),
    repair `edit produced no change`; hidden 14 (10F/4P); fix uygulandı.
  - v435 PASS 75.5s: `WeeklyReportArchive.verify` non-finite size overflow;
    model tam `OverflowError` ekledi (calls 2, edit 1); hidden 10P; fix
    uygulandı.
  - Hidden 10/12/14/10=46; closure targeted 123/216/57/87=**483 passed**;
    audit dir `...\v432_audit` (REPORT.md).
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
    seed 3,4,5); 4 koşu bitti (seed 3 + `rolece_dense s4`), 02:19'da 5. koşu
    `rolejepa_final s4` 25000/32000; kalan 4 koşu, tahmini bitiş ~03:05-03:15.
    Watcher
    `jepa_prod_train_watch.py` / log `jepa_prod_train_watch.log`; bitince
    artifact'ları `...\jepa_product_fresh_artifacts`'a indirecek, pod'u
    export/score için açık bırakacak (sonra manuel destroy!).
  - Export/score scriptleri commit `693d3cb3`:
    `research/jepa_product_export.py`, `research/jepa_product_score.py`,
    `tests/test_jepa_product_export.py`, `tests/test_jepa_product_score.py`
    (12 passed); pod'a yüklendi. Gerçek fresh artifact'larla henüz koşmadı.
  - Evidence üreteci commit `91d36d7f` (product branch):
    `research/jepa_product_evidence.py` (`probes|det|latency|assemble`),
    `tests/test_jepa_product_evidence.py` (6 passed in 43.03s); baseline
    (main) vs actual (product) probe hash'leri eşit: chat `4f82663b...`,
    format `aec8593c...`, guard `b28958ad...`; route_probes 9.
  - **Latency sapması:** calibration E1 freeze öncesi yapılmadı; ölçüm
    train-only yapılıp `calibrated_before_e1_freeze=false` kaydedilecek.
- JEPA Round1/2/3/4 NO-GO; Round5 PASS. Streamft proaktif geliştirme
  duraklatıldı (`e9364c69`). Storage Box arşivi tamam (`ARCHIVE_OK`, local
  scratch silindi, C: ~133.7GB boş, `docs/STORAGE_2026-12-23.md`). BOINC yok.

## Son yapılanlar (son 10 madde)
- Audit69 (v436-v439) paketi `94fca59b` (validate ok x4, base `5850a22d`);
  gates35 podu açıldı (02:19), koşu başladı.
- Full atom pytest v432-v435 closure sonrası: **6164 passed in 777.98s**.
- Product evidence generator `91d36d7f` (6 passed); baseline vs product probe
  hash'leri eşit (chat/format/guard/route 9).
- v432-v435 kapatıldı (`da3fc1c8`): **2/4 PASS** (v433/v435), hidden 46,
  targeted 483, ledger **195/412**, gates34 destroy; full pytest başlatıldı.
- Audit68 gates34 koşusu: v432 FAIL (empty region), v433 PASS, v434 FAIL
  (bool/float coercion), v435 PASS; wall 605.7s; jepaprod podu kaldı.
- Audit68 paketi `c6cb9dc4`; STATE 6118 `5b721891`.
- Export/score scriptleri `693d3cb3` (12 passed) + pod'a upload; fresh training
  4 koşuyu bitirdi, 5. koşu seed 4 `rolejepa_final`.
- v428-v431 kapatıldı (`652c9edd`): 0/4 PASS, hidden 42, targeted 611,
  ledger 193/409, gates33 destroy.
- Product E1/gate freeze commit `504c9eb8`; tests 82 passed; main merge
  `0f5c7826`.
- Fresh seed 3,4,5 training pod `atomzero-jepaprod` açıldı, `CHECK_OK`,
  9 koşu 01:24:30'da başladı; watcher başlatıldı.

## Sıradaki adımlar
1. Audit69 gates35 sonucu (`tmp/unattended_v436_439.*`): RESULT v436-v439 yaz,
   referans fix'leri uygula, hidden testleri ayrı dosyalara kopyala, targeted
   suite'leri koş, ledger güncelle, closure commit et; pod destroy + `lium ps`
   boş + balance doğrula.
2. Product worktree'e `agent/dev` son halini (audit69 closure dahil) merge et;
   product branch full suite koş (CPU boşken), `full_suite` evidence JSON üret.
3. Fresh seed 3,4,5 training bitince (`jepa_prod_train_watch.log`): artifact'ları
   doğrula, `atomzero-jepaprod` podunu **derhal destroy** et; export + E1 scoring
   lokal CPU'da çalıştır; evidence (probes baseline/actual, det, latency
   `calibrated_before_e1_freeze=false`, full suite) assemble; gate CLI çalıştır;
   PASS/NO-GO'yu `docs/JEPA_PRODUCT_WIRING.md` +
   `research/results/jepa_product_gate_summary.json`'a yaz; default-off kalır.
4. Product branch'i main'e merge et (gerekirse) ve STATE güncelle.
5. Audit70 (v440-v443): kalan untargeted adaylardan 4 seç, aynı akış.
6. Disk cleanup: temp audit dizileri/checkpoint adayları review; gerekirse
   Storage Box arşivi; C: ~131GB boş.
7. JEPA sonraki dal (subagent önerisi): Round6 `teacher_next` next-step latent
   hedefi (fresh E2 frozen eval, tek değişken) veya keşifsel depth extrapolation;
   product gate sonucu belli olmadan başlatma.
8. STATE/CONTINUE_HERE güncel tut.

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
- Product branch (`product/jepa-skill-fallback` @ `91d36d7f`):
  `docs/JEPA_PRODUCT_WIRING_PREREG*.md`, `src/atomzero/{skill_latent.py,chat_server.py}`,
  `tests/test_skill_latent.py`, `research/jepa_product_{eval,gate,export,score,evidence}.py`,
  `research/jepa_product_eval_manifest.json`,
  `research/jepa_applied_round{1,5}_*.py/json`,
  `tests/test_jepa_product_{eval,gate,export,score,evidence}.py`.
- Atom closure (`da3fc1c8`): `docs/RESULT_CAVA_AGENT_SELFMAINT_V432..V435.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`,
  `src/atomzero/{briefing,instruction_repair,memory_extractor,weekly_reports}.py`,
  4 yeni hidden test.
- Audit69 paketi (`94fca59b`): `data/cava_selfmaint_v436..v439/{hidden,issues,reference_patch.py,run_gate.py}`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V436..V439.md`; audit kanıtı
  `...\v436_audit\*`.
- Audit68 paketi (`c6cb9dc4`): `data/cava_selfmaint_v432..v435/{hidden,issues,reference_patch.py,run_gate.py}`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V432..V435.md`; audit kanıtı
  `...\v432_audit\*`.
- JEPA branch (`research/jepa-applied-round5` @ `d000d4f6`): Round5 PASS doc +
  summary + prereg/scripts/tests.
- Uncommitted docs: `STATE.md` (bu güncelleme).

## Test/doğrulama komutları ve son sonuçlar
- Full pytest v432-v435 closure sonrası: **6164 passed in 777.98s**;
  `tmp/full_tests_after_v435.log`.
- Audit69 paket: hidden 10/12/13/11 (base 7/5/8/3 fail -> fixed all pass);
  targeted 113/88+1envF/295/107 = 603P+1F both mirrors; probes 4/4; validate x4.
- Evidence generator: `test_jepa_product_evidence.py` 6 passed in 43.03s;
  baseline/actual probe hash'leri eşit.
- Audit68 kapanış: **2/4 PASS** (v433/v435), hidden 46, targeted
  123/216/57/87=**483 passed**; ledger **195/412**; session wall 605.7s;
  gates34 destroy (16m ~$0.08).
- Audit68 paket: hidden 10/12/14/10 (base 4/8/10/5 fail -> fixed all pass);
  targeted 113/190/43/77 = 423 both mirrors; probe 4/4; validate x4 `ok`.
- Export/score scriptleri: 12 passed in 24.08s; product E1/gate tests 16
  passed; skill_latent 66 passed; E1 manifest verify local 2.8s; E0 720 rows
  0.4s.
- Product route gate (main ve product wt): 29/29 router, holdout17-26 100/100.
- Full pytest v424-v427 closure sonrası: **6076 passed in 746.56s**.
- JEPA Round5 aggregate: PASS; G0-G4 true; dense .7241/.7231,
  rolejepa .8009/.8843, rolece_final .7334/.7444, tokenlm .0408/.3268;
  summary SHA `d52e18f3...`.

## Bilinen hatalar/riskler
- Aktif Lium podları: `atomzero-jepaprod` (9 fresh koşu; 4 bitti, 5. sürüyor,
  TTL ~03:18) ve `atomzero-gates35` (audit69 koşusu, bitince komut destroy
  edecek). Training bitince `jepaprod` **manuel destroy** (artifact indirildikten
  sonra; export/score lokal CPU'da yapılacak). Son bakiye ~$96.5.
- Fresh training seed 3,4,5 sonucu bilinmiyor; product gate G2 kırılganlığı
  (Round5 combined .1037, arith gap .0675) ve fresh seed varyansı riski yüksek.
- **Product gate G4 protokol sapması:** prereg latency calibration'ı E1
  freeze'den önce istiyor; yapılmadı. Ölçüm şimdi train-only yapılıp
  `calibrated_before_e1_freeze=false` kaydedilecek → G4 tasarım gereği fail;
  dürüst sonuç büyük olasılıkla NO-GO. Bu, G1/G2 sonuçlarından bağımsız
  kaydedilmeli; threshold/E1 değiştirilmeyecek.
- Export/score scriptleri gerçek fresh checkpoint/E0 run JSON'larıyla henüz
  koşmadı; E1 scoring, export parity, G3/G4 evidence ve pinned baselines
  eksiksiz üretilmeli; default-on/ürün iddiası yasak. CPU scoring süresi
  (9 checkpoint × 720 satır) lokal CPU'da ölçülecek.
- Gate modeli (14B 4-bit) v432-v435'te 2/4 PASS (v433/v435); v428-v431 0/4;
  sık hatalar: empty region block, region parse, edit no change, partial/wrong
  fix, bool/float coercion. Body-only selector + net contract şart.
- Full testlerde Windows HTTP/port flaky ConnectionAbortedError görülebiliyor.
- Worktree'lerde LF'e çevrilen tracked dosyalar git'te M görünebilir.

## Açık sorular
- Audit69 (v436-v439) kaç PASS verecek? Gates35 sonucu ve closure.
- Fresh product training 9 koşu bitecek mi; product gate G0-G4 sonuçları ne
  olacak? G4 latency sapması gate'i NO-GO'ya zorlayacak; G1/G2/G3 ne verir?
- Disk cleanup: non-keep-list checkpoints (~51GB ölçüldü) ve atom-zero-clean/tmp
  (~10.3GB) archive/sil kararı (C: ~131GB boş).
