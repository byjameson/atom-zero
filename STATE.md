# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 02:38.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + Streamft + JEPA)
  kanıt disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye
  sokmak. JEPA applied gate PASS; ürün entegrasyonu ayrı product-wiring branch
  + pre-registered gate ile. Yerel-only repo: push/PR yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: **`e1647dbc`** (v436-v439 closure,
  **2/4 PASS**: v437/v439 PASS, v436/v438 FAIL, tally **197/414**, 4 fix + 4
  RESULT + 46 hidden test). Öncesi: `94fca59b` (audit69 paketi, validate ok x4,
  base `5850a22d`), `fafc19b0` (STATE 6164), `da3fc1c8` (v432-v435 closure,
  2/4 PASS, tally 195/412), `c6cb9dc4` (audit68 paketi).
- Full atom pytest v432-v435 closure sonrası: **6164 passed in 777.98s
  (0:12:57)** (`tmp/full_tests_after_v435.log`). Audit69 closure sonrası full
  suite henüz koşulmadı (product full suite öncelikli).
- **Cava audit 69 (v436-v439) kapandı: 2/4 PASS**, session wall 465.6s
  (`completed`), gates35 destroy (13m ~$0.07); `lium ps` yalnız jepaprod;
  bakiye **$96.3068**; ledger **197/414**.
  - v436 FAIL 160.7s: `briefing.undo_delete_task_tag` non-finite id overflow;
    model edit `region block does not parse: unterminated string literal`,
    diff 57, hidden fail; fix uygulandı; targeted 133 passed.
  - v437 PASS 62.2s: `scoreboard.parse_benchmark_summary` deep JSON recursion;
    model `except (JSONDecodeError, RecursionError)`, calls 2, edit 1, diff 13;
    targeted 101 passed.
  - v438 FAIL 79.1s: `improvement._gate_fields` method type validation; model
    non-string için farklı mesaj (`gate.method must be a string`) üretti, None/
    bool kontrol testleri düştü, repair `edit produced no change`; fix
    uygulandı; targeted 308 passed.
  - v439 PASS 72.1s: `skills.render_skill` negative `max_chars`; model
    `max_chars is not None and max_chars < 0 -> ""`, calls 2, edit 1, diff 13;
    targeted 118 passed.
  - Hidden 10/12/13/11=46; closure targeted 133/101/308/118=**660 passed**;
    audit dir `...\v436_audit` (REPORT.md).
- **JEPA Applied Round5: PASS (honest, frozen eval)**. Branch
  `research/jepa-applied-round5` head `d000d4f6`; G0-G4 true; dense
  .7241/.7231, rolejepa .8009/.8843, rolece_final .7334/.7444; G2 combined
  rule only (.1037; arith gap .0675); summary SHA `d52e18f3...`.
- **Product wiring branch `product/jepa-skill-fallback`** (worktree
  `...\jepa_product_wiring_wt`), **agent/dev merge `d87acef3`** (audit68/69
  fixleri + hidden testler dahil):
  - prereg `66ffbd63`; impl `d0f98e5d`; E1/gate freeze `504c9eb8` (E1 720 rows,
    seed 20261224, manifest SHA `be057b94...`, canonical `010aa4fb...`, zero
    overlap; gate SHA `124896be...`); export/score `693d3cb3`; evidence
    generator `91d36d7f`; main merge `0f5c7826` / `d87acef3`.
  - Product quick test grubu (eval+gate+export+score+evidence+skill_latent):
    **100 passed in 67.94s**. Product **full pytest çalışıyor** (PID 44948,
    `...\jepa_product_full_suite.log`); beklenen ~6.2k passed.
  - Evidence (`research/jepa_product_evidence.py`): testler 6 passed 43.03s;
    baseline (main) vs actual (product) probe hash'leri eşit (chat
    `4f82663b...`, format `aec8593c...`, guard `b28958ad...`); det 29/29
    router + holdout19-26 100/100 + 1000 deterministic probe iki tarafta eşit.
  - **Fresh seed 3,4,5 training** Lium pod `atomzero-jepaprod` /
    `cosmic-lion-e0` id `1135fbfa-8abe-46d3-a84a-9b075700da8e`, RTX 4090
    $0.32/h, TTL 2h, SSH `217.164.125.5:41514`; 02:36'da 7. koşu
    `rolece_dense s5` 9500/32000; 6 koşu bitti (seed 3 + seed 4 tamam), kalan 2
    koşu; tahmini bitiş ~03:05. Watcher `jepa_prod_train_watch.py` / log
    `jepa_prod_train_watch.log`; bitince artifact'ları
    `...\jepa_product_fresh_artifacts`'a indirir, pod'u açık bırakır →
    **derhal manuel destroy** (export/score lokal CPU'da yapılacak).
  - **Latency sapması:** prereg latency calibration'ı E1 freeze öncesi
    istiyor, yapılmadı; train-only ölçüm `calibrated_before_e1_freeze=false`
    kaydedilecek → G4 tasarım gereği fail, dürüst NO-GO bekleniyor.
- JEPA Round1-4 NO-GO; Round5 PASS. Streamft proaktif geliştirme duraklatıldı
  (`e9364c69`). Storage Box arşivi tamam (`ARCHIVE_OK`, `docs/STORAGE_2026-12-23.md`);
  C: ~131GB boş. BOINC yok.

## Son yapılanlar (son 10 madde)
- v436-v439 kapatıldı (`e1647dbc`): **2/4 PASS** (v437/v439), hidden 46,
  targeted 660, ledger **197/414**, gates35 destroy; 4 fix + 4 RESULT.
- Audit69 gates35 koşusu wall 465.6s; yalnız jepaprod podu kaldı; bakiye $96.3068.
- Audit69 paketi `94fca59b` (validate ok x4); STATE full suite 6164 `fafc19b0`.
- Product evidence generator `91d36d7f` (6 passed); baseline/actual probe ve
  det hash'leri eşit; product worktree `agent/dev` merge `d87acef3`; quick
  product tests 100 passed; product full suite başlatıldı.
- v432-v435 kapatıldı (`da3fc1c8`): 2/4 PASS (v433/v435), hidden 46, targeted
  483, ledger 195/412, gates34 destroy.
- Full atom pytest v432-v435 closure sonrası **6164 passed in 777.98s**.
- Audit68 gates34 koşusu: v432 FAIL, v433 PASS, v434 FAIL, v435 PASS; wall 605.7s.
- Export/score scriptleri `693d3cb3` (12 passed) + pod'a upload; fresh training
  başlatıldı (`CHECK_OK`, 01:24:30).
- Full pytest v428-v431 closure sonrası **6118 passed in 858.60s**;
  v428-v431 kapatıldı (`652c9edd`, 0/4, ledger 193/409).
- Product E1/gate freeze `504c9eb8` (82 passed); JEPA Round5 PASS branch
  `d000d4f6` + main doc `d6ca7cc2`.

## Sıradaki adımlar
1. Product full suite bitince (`...\jepa_product_full_suite.log`): sonucu
   doğrula, `full_suite` evidence JSON üret (command/returncode/passed/failed).
2. Training bitince (`jepa_prod_train_watch.log`): indirilen 9 run JSON +
   9 checkpoint + 3 teacher latent dosyasını doğrula; `atomzero-jepaprod`
   podunu **derhal destroy** et (`lium rm atomzero-jepaprod -y`; `lium ps` boş
   doğrula; balance kaydet).
3. Lokal CPU'da product worktree'de export:
   `python research/jepa_product_export.py --artifacts-dir <fresh_artifacts>
   --data-dir <main data>` → 6 exported artifact, manifest, expected SHAs,
   `export_parity.json` (rolejepa_final s3, 720 E0).
4. Aynı ortamda E1 scorer:
   `python research/jepa_product_score.py --artifacts-dir <fresh_artifacts>
   --data-dir <main data>` → `e1_runs/run_{model}_s{seed}.json` (9).
5. Evidence: `probes` baseline/actual ve `det` baseline/actual (main vs
   product; zaten temel dosyalar `...\ev_*` var, merge sonrası actual'ı
   yenile), `latency --artifact exported/rolejepa_final_s3.skill_latent.pt
   --tokenizer <data/chat_en_bpe8k.json> --data-dir <main data>` (truthful
   `calibrated_before_e1_freeze=false`), `assemble`; sonra
   `research/jepa_product_gate.py` CLI ile gate özeti üret; sonuç ne olursa
   olsun dürüstçe `docs/JEPA_PRODUCT_WIRING.md` +
   `research/results/jepa_product_gate_summary.json`'a yaz; product branch'e
   commit et; default-off kalır.
6. Audit70 (v440-v443): kalan untargeted adaylardan 4 seç, hidden+patch+mirror+
   probe+validate+paket+Lium+closure; audit69 sonrası full atom pytest.
7. Disk cleanup: adaylar (checkpoints ~51GB, tmp ~10.3GB, temp audit dirleri);
   gerekirse Storage Box arşivi; pod kontrolü (`lium ps` boş).
8. JEPA sonraki dal (subagent önerisi): Round6 `teacher_next` next-step latent
   hedefi (fresh E2 frozen eval, tek değişken) veya depth extrapolation;
   product gate sonucu belli olmadan başlatma.

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen SHA yoksa ürün/yetenek iddiası
  yok. FAIL gate'lerde de referans fix ürüne uygulanır, hidden test ayrı dosyaya
  konur, RESULT/ledger güncellenir; task reuse yok.
- Gate selector bölgesi sadece fonksiyon gövdesi olmalı; def/decorator satırı
  dahil edilirse strict-region reddi oluyor. Body-only selector + net contract.
- Frozen eval üzerinde tuning yasak; NO-GO/PASS olduğu gibi kaydedilir.
- JEPA Round5 PASS applied gate; ürün entegrasyonu ayrı product-wiring gate'e
  bağlı; Round5 checkpoint'leri indirilmedi → fresh seed 3,4,5 retrain/export
  (prereg addendum). G2 combined-rule kırılganlığı product gate'te ayrıca
  doğrulanacak. Default-off flag dışında ürün davranışı değişmemeli.
- Product G4 latency calibration E1 freeze öncesi yapılmadı; geriye dönük
  "yapıldı" denemez; `calibrated_before_e1_freeze=false` dürüst kayıt.
- Lium gate koşuları: aynı `cava_14b_server.py` 4-bit nf4, SSH forward
  18001->pod:8000; her batch sonrası pod derhal rm, `lium ps` doğrula.
- `data/` gitignored -> gate paketleri `git add -f`; ilgisiz untracked dosyalar
  stage edilmez. Subagent'lar parent OpenCode modelini miras alır (`model`
  parametresi verilmez).
- **Streamft geliştirmesi duraklatıldı** (2026-12-24): proaktif Streamft işi
  yok; yalnız Atom Zero ihtiyacı olursa dönülecek.

## Değişen dosyalar (son commit'ler)
- Atom closure (`e1647dbc`): `docs/RESULT_CAVA_AGENT_SELFMAINT_V436..V439.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`,
  `src/atomzero/{briefing,scoreboard,improvement,skills}.py`,
  `tests/test_{briefing_undo_delete_task_tag_nonfinite_id_overflow,scoreboard_parse_benchmark_summary_deep_json_recursion,improvement_gate_fields_method_type_validation,skills_render_skill_negative_max_chars}.py`.
- Audit69 paketi (`94fca59b`): `data/cava_selfmaint_v436..v439/*`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V436..V439.md`; kanıt `...\v436_audit\*`.
- Product branch (`product/jepa-skill-fallback` @ `d87acef3`):
  `docs/JEPA_PRODUCT_WIRING_PREREG*.md`, `src/atomzero/{skill_latent.py,chat_server.py}`,
  `tests/test_skill_latent.py`,
  `research/jepa_product_{eval,gate,export,score,evidence}.py`,
  `research/jepa_product_eval_manifest.json`,
  `research/jepa_applied_round{1,5}_*.py/json`,
  `tests/test_jepa_product_{eval,gate,export,score,evidence}.py`.
- Audit68 closure (`da3fc1c8`) + paket (`c6cb9dc4`); audit67 (`652c9edd`).

## Test/doğrulama komutları ve son sonuçlar
- Full atom pytest v432-v435 closure sonrası: **6164 passed in 777.98s**;
  audit69 closure sonrası full pytest bekliyor.
- Audit69 closure targeted: 133/101/308/118 = **660 passed**; hidden 46;
  ledger 197/414.
- Audit69 paket: hidden 10/12/13/11 (base 7/5/8/3 fail -> fixed all pass);
  targeted 113/88+1envF/295/107 = 603P+1F both mirrors; probes 4/4; validate x4.
- Product quick tests: 100 passed in 67.94s; evidence generator 6 passed
  43.03s; baseline/actual probe+det eşit.
- Audit68 closure targeted 123/216/57/87 = 483 passed; hidden 46;
  ledger 195/412; session wall 605.7s.
- Full pytest v428-v431 closure sonrası: **6118 passed in 858.60s**.

## Bilinen hatalar/riskler
- Aktif Lium podu: `atomzero-jepaprod` (9 fresh koşu; 6 bitti, 7. koşu
  `rolece_dense s5`; TTL ~03:18). Training bitince artifact indirildikten sonra
  **manuel destroy** şart; gates34/35 kapatıldı. Son bakiye $96.3068.
- Product full suite Windows HTTP/port flaky failure riski; çıkarsa log
  incelenip gerçek regresyon mu ortam mı ayrılmalı.
- Fresh training seed 3,4,5 sonuçları bilinmiyor; G2 kırılganlığı (Round5
  combined .1037, arith gap .0675) ve seed varyansı riski yüksek.
- Product G4 latency sapması (E1 freeze öncesi calibration yok) gate'i tasarım
  gereği NO-GO'a zorlayacak; bu gerçek sonuç olarak raporlanacak.
- Export/score scriptleri gerçek checkpoint'lerle henüz koşmadı; ilk çalıştırma
  hata verirse anchor/format farkı incelenmeli (scriptler testli).
- Gate modeli (14B 4-bit) v432-v439'da 4/8 PASS; sık hatalar: empty region
  block, region parse, edit no change, wrong error message, bool/float coercion.

## Açık sorular
- Fresh product training 9 koşu bitecek mi; export/parity/E1 scoring ve
  product gate G0-G4 (G4 sapması dahil) tam olarak ne verecek?
- Audit70 (v440-v443) için hangi 4 untargeted aday seçilmeli?
- Disk cleanup: checkpoints (~51GB) ve tmp (~10.3GB) arşiv/sil kararı?
