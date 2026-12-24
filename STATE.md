# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 03:18.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + JEPA) kanıt
  disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye sokmak.
  JEPA applied gate PASS; ürün entegrasyonu ayrı product-wiring branch +
  pre-registered gate ile. Yerel-only repo: push/PR yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: **`4de097a8`** (v440-v443 closure,
  **2/4 PASS**: v440/v443 PASS, v441/v442 FAIL, tally **199/418**, 4 fix + 4
  RESULT + 51 hidden test). Öncesi: `5b9cd092` (audit70 paketi, validate ok x4,
  base `617d09df`), `e1647dbc` (v436-v439 closure, 2/4, tally 197/414),
  `94fca59b` (audit69 paketi).
- **Cava audit 70 (v440-v443) kapandı: 2/4 PASS**, session wall 411.9s
  (`completed`), gates36 destroy (10m ~$0.05); audit dir `...\v440_audit`.
  - v440 PASS 79.5s: `AnswerabilityGate.probability` non-finite feature;
    model `math.isfinite` inline fix (calls2, edit1, diff13); targeted 117.
  - v441 FAIL 93.7s: `defect_scan.scan_paths` UTF-8 BOM; empty region block
    x2, diff 0; targeted 47.
  - v442 FAIL 74.7s: `escalation._read_json` deep JSON; model
    `(JSONDecodeError, RecursionError)` ekledi ama `exc.msg` kullandı →
    RecursionError'da AttributeError; repair `edit produced no change`;
    targeted 120.
  - v443 PASS 55.5s: `CavaAgent.memory_answer` non-string text; model erken
    `isinstance(text, str)` guard (calls2, edit1, diff13); targeted 43.
  - Hidden 13/11/14/13=51; closure targeted 117/47/120/43=**327 passed**.
- Full atom pytest v432-v435 closure sonrası: **6164 passed in 777.98s**;
  audit69/70 closure sonrası full suite henüz koşulmadı.
- **JEPA product wiring (worktree `...\jepa_product_wiring_wt`, branch
  `product/jepa-skill-fallback`):**
  - Head **`01a261f8`** (`agent/dev` audit70 closure merge); öncesi `d87acef3`
    (audit69 merge), `91d36d7f` (evidence), `693d3cb3` (export/score),
    `504c9eb8` (E1/gate freeze), `d0f98e5d` (impl), `66ffbd63` (prereg).
  - **Fresh seeds 3,4,5 training tamamlandı (9/9 koşu, 03:08)**: Lium pod
    `atomzero-jepaprod` artifact'ları indirildi (30 dosya / 135.09MB,
    `...\jepa_product_fresh_artifacts`), pod **destroy edildi** (1.9h ~$0.61);
    `lium ps`: **No active pods**; bakiye **$96.026598**.
  - **Export + parity (lokal CPU, 16s):** 6 artifact
    `exported/{rolejepa_final,rolece_final}_s{3,4,5}.skill_latent.pt`;
    `artifact_manifest.json` SHA `9c16149...`; `expected_artifact_shas.json`;
    `export_parity.json`: rolejepa_final s3 vs 720 E0 satırı **720/720**
    identical (keys/shapes/tokens/final answers true; artifact SHA
    `ad4f2591...`; source checkpoint `3ddc291f...`).
  - **E1 scoring (lokal CPU, 33s):** 9 `e1_runs/run_{model}_s{seed}.json`;
    E1 canonical `010aa4fb...`, manifest `be057b94...`.
    - rolece_dense exact: arith .7222/.7833/.7556 (ort .7537), date
      .6778/.6000/.6694 (ort .6491); extraction .9991/.9935.
    - rolejepa_final exact: arith .7833/.8278/.7972 (ort .8028), date
      .8556/.9472/.8333 (ort .8787); extraction .9972/.9963; fallback
      .0028/.0037.
    - rolece_final exact: arith .7611/.7056/.6361 (ort .7009), date
      .7083/.6583/.6417 (ort .6694).
    - **G1 true**; **G2 true** (her iki aile gap >= .10: arith .1019, date
      .2093; combined .1555; shipped seed3 gap arith .0222, date .1473;
      ceiling tetiklenmedi; her iki kural da true).
  - **G3 evidence true** (assemble): strict parser 5 kategori tümü rejected;
    fallback invocation 0; deterministic tools 1000 probe byte-identical
    (29/29 router, holdout19-26 100/100); pinned baselines chat/format/guard
    true; invalid output 5 kategori returned_none + model path preserved; no
    network/socket/subprocess 0 violation; default-off loads nothing.
  - **G4 false** (provisional gate): full_suite önceki koşu 6309 passed,
    **1 failed** (test_skill_v24_gate: worktree CRLF `skill_acquisition_v24.py`
    hash vs LF audit fixture; line-ending portability, kod regresyonu değil);
    latency ölçümü median **0.3362ms**, p95 **0.5041ms** (caps içinde) ama
    `calibrated_before_e1_freeze=false` (protokol sapması; E1 freeze öncesi
    calibration yapılmadı). Default-off probes 883/883 identical.
  - **Gate sonucu (provisional): status/outcome NO-GO; G0,G1,G2,G3 true;
    G4 false**; problems: full_suite returncode/failed + latency not calibrated
    before E1 freeze. Final product full suite (audit70 merge sonrası) PID
    23936, log `...\jepa_product_full_suite_final.log`, beklenen ~6360 passed
    + aynı 1 line-ending failure; bitince full_suite.json güncellenip
    assemble/gate yeniden koşulacak.
  - `docs/JEPA_PRODUCT_WIRING.md` ve product commit henüz yazılmadı; feature
    **default-off** kalıyor, ürün iddiası yok.
- JEPA Round1-4 NO-GO; Round5 PASS. Streamft proaktif geliştirme duraklatıldı
  (`e9364c69`). Storage Box arşivi tamam (`ARCHIVE_OK`); C: ~131GB boş. BOINC yok.

## Son yapılanlar (son 10 madde)
- v440-v443 kapatıldı (`4de097a8`): 2/4 PASS (v440/v443), hidden 51, targeted
  327, ledger 199/418, gates36 destroy; 4 fix + 4 RESULT.
- Audit70 paketi `5b9cd092` (validate x4, base `617d09df`); gates36 koşusu
  wall 411.9s; `lium ps` boş; bakiye $96.0266.
- Fresh training 9/9 tamamlandı; artifact'lar indirildi (30 dosya 135MB);
  jepaprod pod destroy; export+parity 720/720; E1 scoring 9 run; G0-G3 true,
  G4 false → provisional NO-GO; final product full suite çalışıyor.
- Product worktree `agent/dev` merge `01a261f8` (audit70 closure dahil);
  product full suite önceki koşu 6309 passed/1 failed (line-ending testi).
- v436-v439 kapatıldı (`e1647dbc`): 2/4 PASS (v437/v439), hidden 46, targeted
  660, ledger 197/414, gates35 destroy; audit69 paketi `94fca59b`.
- Product evidence `91d36d7f` (6 passed); aday/actual probe+det hash'leri eşit.
- Full atom pytest v432-v435 closure sonrası **6164 passed in 777.98s**.
- v432-v435 kapatıldı (`da3fc1c8`): 2/4 PASS (v433/v435), hidden 46, targeted
  483, ledger 195/412, gates34 destroy.
- Export/score scriptleri `693d3cb3` (12 passed); E1/gate freeze `504c9eb8`.
- JEPA Round5 PASS branch `d000d4f6` + main doc `d6ca7cc2`.

## Sıradaki adımlar
1. Final product full suite bitince (`...\jepa_product_full_suite_final.log`):
   `full_suite.json`'u gerçek passed/failed/returncode ile güncelle; `assemble`
   ve `jepa_product_gate.py` CLI'yi yeniden koş; `jepa_product_gate_summary.json`
   final olsun.
2. `docs/JEPA_PRODUCT_WIRING.md` yaz (NO-GO, G0-G3 true, G4 false nedenleri,
   E1 tablosu, export/parity SHA'ları, latency sapması, full suite line-ending
   sorunu, default-off, claims none); product branch'e commit et (explicit
   paths: docs + research/results summary; data/robocopy değişikliklerini
   stage etme); gerekirse main'e merge et.
3. Audit70 closure sonrası full atom pytest koş (`tmp/full_tests_after_v443.log`),
   sonucu STATE'e işle.
4. Product artifacts/evidence'ı Storage Box'a arşivle veya lokalde tut kararı;
   disk temizliği (checkpoints ~51GB, tmp ~10.3GB).
5. Audit71 (v444-v447): yeni untargeted adaylardan 4 seç, aynı akış.
6. JEPA sonraki dal (subagent önerisi): Round6 `teacher_next` next-step latent
   hedefi (fresh E2 frozen eval, tek değişken) veya depth extrapolation; ayrı
   prereg ile başlat.
7. STATE/CONTINUE_HERE güncel tut.

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen SHA yoksa ürün/yetenek iddiası
  yok. FAIL gate'lerde de referans fix ürüne uygulanır, hidden test ayrı dosyaya
  konur, RESULT/ledger güncellenir; task reuse yok.
- Gate selector bölgesi sadece fonksiyon gövdesi; body-only selector + net
  contract. Frozen eval üzerinde tuning yasak; sonuçlar olduğu gibi kaydedilir.
- JEPA product gate: E1 manifest/gate/helper SHA'ları addendumla dondu; E1
  skorları açıldıktan sonra threshold/seed/prompt değişmez. G4'te latency
  calibration E1 freeze öncesi yapılmadı → `calibrated_before_e1_freeze=false`
  dürüst kayıt; full suite'teki 1 failure worktree CRLF vs LF audit fixture
  kaynaklı; ikisi de düzeltilmedi/ gizlenmedi → outcome **NO-GO**. Feature
  default-off kalır; PASS olmadan default açma ve ürün iddiası yok.
- Product worktree data sync: robocopy main data → wt data (tracked data
  dosyalarında line-ending/untracked değişiklikler oluşabilir; commit'lerde
  explicit path kullan, data stage etme). Product branch helper SHA'ları CRLF
  hash'lerine pinli; bu worktree'de scorer/gate çalışır, LF temiz checkout'ta
  `verify_helper_shas` kırılır (bilinen portability borcu).
- Lium gate koşuları: aynı `cava_14b_server.py` 4-bit nf4, SSH forward
  18001; her batch sonrası pod derhal rm, `lium ps` doğrula. Tüm podlar kapalı.
- `data/` gitignored -> gate paketleri `git add -f`; ilgisiz untracked dosyalar
  stage edilmez. Subagent'lar parent OpenCode modelini miras alır.
- **Streamft geliştirmesi duraklatıldı** (2026-12-24).

## Değişen dosyalar (son commit'ler)
- Atom closure (`4de097a8`): `docs/RESULT_CAVA_AGENT_SELFMAINT_V440..V443.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`,
  `src/atomzero/{answerability,defect_scan,escalation,cava_agent}.py`,
  4 yeni hidden test.
- Audit70 paketi (`5b9cd092`): `data/cava_selfmaint_v440..v443/*`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V440..V443.md`; kanıt `...\v440_audit\*`.
- Product branch (`product/jepa-skill-fallback` @ `01a261f8`):
  `docs/JEPA_PRODUCT_WIRING_PREREG*.md`, `src/atomzero/{skill_latent.py,chat_server.py}`,
  `tests/test_skill_latent.py`,
  `research/jepa_product_{eval,gate,export,score,evidence}.py`,
  `research/jepa_product_eval_manifest.json`,
  `research/jepa_applied_round{1,5}_*.py/json`,
  `tests/test_jepa_product_{eval,gate,export,score,evidence}.py`;
  yeni eklenecek: `docs/JEPA_PRODUCT_WIRING.md`,
  `research/results/jepa_product_gate_summary.json`.
- Önceki: audit69 closure `e1647dbc`, paket `94fca59b`; audit68 closure
  `da3fc1c8`, paket `c6cb9dc4`.

## Test/doğrulama komutları ve son sonuçlar
- Audit70 closure targeted: 117/47/120/43 = **327 passed**; hidden 51;
  ledger 199/418; session wall 411.9s.
- Audit70 paket: hidden 13/11/14/13 (base 8/8/7/6 fail -> fixed all pass);
  targeted 104/36/106/30 = 276 both mirrors; probes 4/4; validate x4.
- Product export: 6 artifact; manifest SHA `9c16149...`; parity 720/720.
- Product E1: 9 run; G1/G2 true (metrics yukarıda); scoring 33s CPU.
- Product evidence assemble: G3 true; G4 default_off 883/883; latency
  0.3362/0.5041 ms caps içinde ama calibrated_before_e1_freeze=false.
- Provisional gate: **NO-GO**, G0-G3 true, G4 false.
- Full atom pytest v432-v435 closure sonrası: **6164 passed in 777.98s**.
- Audit69 closure targeted 133/101/308/118 = 660 passed; hidden 46; ledger 197/414.
- Audit68 closure targeted 483 passed; hidden 46; ledger 195/412.

## Bilinen hatalar/riskler
- Product full suite: 1 line-ending failure (`test_skill_v24_gate`) — CRLF
  worktree helper hash vs LF audit fixture; product branch frozen helper SHA
  pinleri CRLF'e bağımlı; LF checkout'ta `verify_helper_shas` kırılır. Frozen
  dosyalar değiştirilmedi; gate bu yüzden G4 false.
- Product G4 latency calibration E1 freeze öncesi yapılmadı (protokol sapması);
  geriye dönük düzeltilemez; NO-GO nedeni.
- Product branch smoke tests Windows'ta HTTP/port flaky olabilir; final full
  suite sonucu log'dan doğrulanacak.
- Aktif Lium podu yok; tüm podlar destroy edildi; bakiye $96.0266.
- Disk: checkpoints ~51GB, tmp ~10.3GB, temp audit dirleri; C: ~131GB boş.

## Açık sorular
- Final product full suite tam olarak kaç passed/failed verecek?
- Product artifacts/evidence Storage Box'a arşivlenecek mi?
- Audit71 (v444-v447) adayları ve JEPA Round6 önceliği ne olacak?
