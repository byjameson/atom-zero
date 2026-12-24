# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 13:20.

## Hedef
- Atom Zero'yu (gate'ler + agent tooling + JEPA) kanıt disipliniyle sürekli
  geliştirmek; dalları birbirini besleyen döngüye sokmak. Audit80 kapandı:
  **2/4 PASS**, tally **221/458**; full pytest **6682 passed**. **Audit81
  (v484-v487) paketi hazır, gates47 koşuyor.** JEPA **Round7+Round8 PASS**,
  Round9 NO-GO; **Round10 frozen + koşuyor** (3-layer predictor, E6, seeds
  18-20). Compute Supporters (Hessian/Lium) README+GitHub+19 HF kartı+Pages
  canlı. Product wiring/Round6 NO-GO; ürün iddiası yok.

## Mevcut durum
- Main (`agent/dev`) HEAD: **`e1daa2e7`** (audit81 paketi v484-v487, validate
  ok x4, base `a3062f86`). Öncesi: `a3062f86` (STATE full pytest 6682),
  `e6a20a25` (STATE audit80), `8e49beca` (audit80 closure 2/4 PASS, 221/458),
  `47b38343` (site Compute Supporters), `3d6ffafc` (audit80 paketi),
  `2391250d` (full pytest 6638), `2f49e41a` (audit79 closure).
- **Cava audit 81 (v484-v487) paketi hazır + gates47 koşuyor:** audit dir
  `...\v484_audit`; base `a3062f86`; hidden 12/10/10/9 = 41 (base 6/6/5/4
  fail -> fixed pass); mirror targeted 133/105/108/30 = 376; validate ok x4;
  paket `e1daa2e7`; gates47 (`atomzero-gates47`, eager-hawk-2d, preflight)
  `tmp\unattended_v484_487.log/.json`; v484 safety._tokens, v485
  adapter_candidates._key_copy_rate, v486 chat_human._task_label, v487
  version_diff.diff_blocks. Sonuçlar bekleniyor.
- **Cava audit 80 (v480-v483) kapandı: 2/4 PASS** (wall 481.9s; pod gates46
  destroy ~$0.10; balance $93.65661672874995; hidden 44; mirror targeted 703;
  main targeted 173/163/249/162=747 in 71.23s; ledger 221/458). v480/v481
  FAIL (Evidence header; int(dim) coercion), v482/v483 PASS; fix'ler
  `briefing/doc_memory/instruction_verifier/numeric_router` + 4 hidden test.
  Full pytest **6682 passed in 922.10s**. İki bozuk-host gates46 denemesi
  (217.164.125.5, `!!!!!!!!`) 11:45/12:08 destroy (~$0.17), sayılmadı;
  eager-hawk-2d preflight `4`/`\n\nOK` doğrulandı.
- **Cava audit 79 (v476-v479) 2/4 PASS** (ledger 219/454; main targeted 386 in
  39.88s; full pytest 6638 in 800.08s); **audit 78 2/4 PASS** (217/450; full
  pytest 6593 in 787.99s); **audit 77 3/4 PASS** (hidden 40; targeted 404).
- **JEPA Round7+Round8 PASS**: R7 `c0757500` E3 strict G2 +.1278/.1278; R8
  `b1d9a7d0` E4 strict G2 arith +.1398/date +.2527, rolejepa .8028/.8870,
  rolece .6630/.6343, dense .7222/.6472, summary `405c6ece...`, Storage Box
  39 dosya `ok:true`. E3+E4 tüketildi.
- **JEPA Round9 NO-GO** (`research/jepa-applied-round9` head `cd7606d9`,
  prereg `d08a5330`; aux weight 2.0; E5 `77e60057...`/`a4a8729a...`; seeds
  15-17). G0/G1/G3/G4 true; G2 false: arith **+.0435**, date **+.2185**;
  combined .1310; rolejepa .7944/.8231, rolece .7509/.6046, dense .6769/.6472;
  summary `989af5e2...`; pod destroy 11:32:39 (~$0.22); Storage Box arşivi 39
  dosya/158,678,467 bayt `ok:true`. E5 tüketildi; weight 1.0 taban kaldı.
- **JEPA Round10 frozen + koşuyor** (`research/jepa-applied-round10` commit
  **`e223d4e4`**, parent `b1d9a7d0`; worktree `...\jepa_applied_round10_wt`).
  Tek değişiklik: `rolejepa_final` JEPA predictor 2->**3 katman** (131,712
  param; `jepa_predictor_layers=3`), aux weight 1.0 aynen; rolejepa params
  **1,857,664** (+65,792). E6 `skills_v24_applied_round10_eval_v1`, seed
  20261229; manifest `44098955...`/canonical `4c790d6e...`; E5 ref `3b61b875...`;
  seeds 18-20; contracts **11 passed/80.40s**. Pod `atomzero-jepa10` node
  `lunar-comet-da` ($0.30/h) 13:05:45 start, driver PID 949; 13:17'de seed18
  `rolejepa_final` step 3000 (node yavaş ~10dk/run; bitiş ~14:30-15:00).
  Watcher `jepa10_watch.py`/log; bitince indir+destroy+aggregate.
- **Compute Supporters (Hessian + Lium):** README `51b9e85b`, GitHub README
  `853937d2`, 19 HF kartı, gh-pages site `9b8cf22c` canlı (`LIVE_OK` 12:33:52);
  linkler https://www.hessian.ai/ ve https://lium.io/.
- **Audit81 aday keşfi tamamlandı:** 10 aday; 4'ü seçildi; yedek:
  doc_memory.format_citation, briefing._pending_gaps, conversation_memory._tokens, vb.
- **Round6 NO-GO**; product wiring NO-GO (`product/jepa-skill-fallback` @
  `01a261f8`/`8245a896`, default-off, merge yok); Streamft proaktif durdu;
  BOINC yok. Disk: C: ~127GB boş; tmp 10.25GB, checkpoints 51.2GB aday.

## Son yapılanlar (son 10 madde)
- Audit81 paketi `e1daa2e7` (v484-v487, validate ok x4, base a3062f86) +
  gates47 podu/koşusu başlatıldı (preflight kontrollü, eager-hawk-2d).
- Audit81 `v484_audit`: hidden 41 (12/10/10/9), mirror base->fixed tümü pass,
  targeted 133/105/108/30 = 376 base=fixed, probe'lar + REPORT.md kayıtlı.
- JEPA Round10 frozen `e223d4e4` (3-layer predictor, weight 1.0, fresh E6,
  seeds 18-20, contracts 11/80.40s) + jepa10 podu başlatıldı (lunar-comet-da).
- Compute Supporters (Hessian/Lium) tüm yüzeylere eklendi: README `51b9e85b`,
  GitHub README `853937d2`, 19 HF kartı, GitHub Pages gh-pages `9b8cf22c`
  canlı doğrulandı (local site `47b38343`).
- Audit80 closure `8e49beca`: 4 fix + 4 hidden test + 4 RESULT; ledger 221/458;
  main targeted 747 passed in 71.23s; full pytest **6682 passed in 922.10s**.
- Audit80 geçerli gates46 2/4 PASS (v480/v481 FAIL, v482/v483 PASS); wall
  481.9s; pod destroy ~$0.10; balance $93.65661672874995; aktif pod kalmadı.
- Audit80 iki bozuk-host denemesi geçersiz sayıldı/temizlendi (~$0.17).
- Audit80 paketi `3d6ffafc` (v480-v483, validate ok x4, base 2391250d) +
  `v480_audit` hidden 44, mirror targeted 703, REPORT güncellendi.
- JEPA Round9 NO-GO (G2 false; arith +.0435/date +.2185); doc+summary
  `cd7606d9`; pod destroy 11:32:39 (~$0.22); Storage Box arşivi doğrulandı
  (39 dosya, 158,678,467 bayt, `ok:true` 11:37:55).
- Audit79 closure `2f49e41a` 2/4 PASS (tally 219/454); full pytest 6638.

## Sıradaki adımlar
1. Audit81 gates47 koşusunu izle (`tmp\unattended_v484_487.log/.json`):
   bitince pod destroy + `lium ps`/balance doğrula, v484-v487 sonuçlarını
   incele; reference fix'leri main'e uygula, hidden testleri ayrı dosyalara
   kopyala, targeted + RESULT V484..V487 + ledger 4 satır + closure commit,
   ardından full pytest; `v484_audit/test_summary.json` -> REPORT.md.
2. JEPA Round10 koşusunu izle (`jepa10_watch.log`; node yavaş, ~14:30-15:00):
   bitince otomatik indirme+destroy+aggregate; sonucu
   `docs/JEPA_APPLIED_ROUND10.md` + summary commit
   `research/jepa-applied-round10`; E6 tüketilir, tuning yok; Storage Box
   arşivi; sonuca göre Round11 planı (E7 + seeds 21-23).
3. Audit82 aday keşfi için subagent (yedek adaylar + yeni tarama; HEAD closure
   commit sonrası).
4. Product wiring için ayrı gate kapsamı/planı (feature default-off; PASS
   olmadan ürün iddiası yok).
5. Disk temizliği: eski JEPA temp worktree/artifact kopyaları (Round6-10
   arşivli), `tmp/` (10.25GB), checkpoints (51.2GB) non-keep-list.
6. STATE/CONTINUE_HERE güncel tut; ürün iddiası/ASI yok.

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen SHA yoksa ürün/yetenek iddiası
  yok. FAIL gate'lerde de referans fix ürüne uygulanır, hidden test ayrı
  dosyaya konur, RESULT/ledger güncellenir; PASS olsa da temiz reference fix
  uygulanır; task reuse yok. Frozen eval'de tuning yasak; sonuçlar dürüst.
- Gate selector bölgesi sadece fonksiyon gövdesi; body-only selector + net
  contract. Adaylar önceki tüm selector'lara karşı tarandı (legacy `find:` dahil).
- Audit80: v480/v481 model hataları, v482/v483 PASS; bozuk-host gates46
  koşuları endpoint arızası (`!!!!!!!!`) nedeniyle geçersiz sayıldı.
- Audit81: safety semantik bypass, huge-int overflow, malformed tags, diff
  input validation; 4 farklı modül; selector/slug çakışması 0.
- JEPA Round9 (aux weight 2.0) E5'te G2 arith +.0435 ile NO-GO; weight 1.0
  tabanı korunmalı. Round10 3-layer predictor ile arith seed-robustlığını
  hedefliyor; E3+E4+E5 tüketildi; Round10'da weight 1.0 + predictor dışı her
  şey sabit; strict G2 aynen.
- Compute Supporters terimi resmî sponsor yerine kullanıldı (Hessian, Lium);
  kullanıcı açık isteğiyle README/GitHub/HF/gh-pages güncellendi; yerel-only
  kod kuralı sürüyor (sadece onaylı tanıtım metinleri yayınlandı).
- Product gate: E1 manifest/gate/helper SHA'ları donduruldu; G4 iki dürüst
  nedenle false -> **NO-GO**; feature default-off; product branch merge yok.
- Lium: gate podları için preflight kontrolü (`preflight.json`) kullan;
  217.164.125.5 bozuk çıktı hostu, mümkünse kaçın; JEPA pod
  `tokenizers==0.23.3` + `research/skill_v24_router.py`; bash script LF.
  Her batch sonrası pod rm, `lium ps` + balance doğrula.
- `data/` gitignored -> gate paketleri `git add -f`; ilgisiz untracked dosyalar
  stage edilmez. Subagent'lar parent modeli miras alır (model override yok).
- Storage Box = harici disk: unique kanıtları arşivle, gereksiz scratch'ı sil;
  sırlar dosyada, STATE'e yazılmaz. Streamft proaktif geliştirme durdu.

## Değişen dosyalar (son commit'ler)
- Audit81 paketi (`e1daa2e7`): `data/cava_selfmaint_v484..v487/*`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V484..V487.md`.
- Round10 branch (`research/jepa-applied-round10` @ `e223d4e4`):
  `docs/JEPA_APPLIED_ROUND10_PREREG.md`,
  `research/jepa_applied_round10_{eval.py,eval_manifest.json,e5_prompt_hashes.json,skill_fallback.py,aggregate.py}`,
  `tests/test_jepa_applied_round10_contracts.py`, copied E4/E5 helper refs.
- Compute Supporters: `README.md` (`51b9e85b`), `site/index.html`,
  `site/styles.css` (`47b38343`; gh-pages `9b8cf22c`).
- Audit80 closure (`8e49beca`) + paket (`3d6ffafc`): v480-v483.
- Round9 branch (`research/jepa-applied-round9` @ `cd7606d9`): v484? no,
  Round9 doc/summary/prereg (`d08a5330`).
- Round8 branch (`research/jepa-applied-round8` @ `b1d9a7d0`); Round7
  (`c0757500`); Audit79 closure (`2f49e41a`) + paket (`a92e5ffe`).
- STATE commit'leri: `a3062f86`, `e6a20a25`, `eda48d02`, `35ace61e`, `34c20b40`.

## Test/doğrulama komutları ve son sonuçlar
- Audit81 validate: 4/4 ok (`base_passed:false`, `reference_passed:true`, base
  `a3062f86`); mirror hidden 6F/6P->12P, 6F/4P->10P, 5F/5P->10P, 4F/5P->9P;
  targeted 133/105/108/30 = **376 passed** base=fixed.
- Full atom pytest audit80 closure sonrası: **6682 passed in 922.10s
  (0:15:22)** (`tmp/full_tests_after_v483.log`, exit 0); audit79 sonrası 6638.
- Audit80 targeted (main, fix sonrası): 173/163/249/162 = **747 passed in
  71.23s**; Audit80 gate 2/4 PASS, wall 481.9s, completed; ledger 221/458.
- Round10 contracts: **11 passed in 80.40s**; E6 manifest regen byte-identical
  `44098955...` / canonical `4c790d6e...`; deterministic 0/720, route 0;
  overlaps all 0; E5 ref `3b61b875...`; predictor 5-module Sequential
  131,712 params; rolejepa_final params 1,857,664.
- Round9 aggregate: G0/G1/G3/G4 true, G2 false -> NO-GO; strict G2 gaps
  arith .0435/date .2185/combined .1310; summary `989af5e2...`; E5 manifest
  `77e60057...`/canonical `a4a8729a...`.
- Round8 aggregate: G0-G4 true -> PASS; strict G2 gaps .1398/.2527/.1963;
  summary `405c6ece...`; contracts 11 passed/58.83s.
- Compute Supporters doğrulama: HF 19/19 kart (300m-base-ref README yok),
  GitHub README tail doğrulandı, GitHub Pages `LIVE_OK` 12:33:52.
- Round7 aggregate: G0-G4 true -> PASS; strict G2 .1278/.1278/.1278.
- Round6 aggregate: G0/G1/G3/G4 true, G2 false -> NO-GO.

## Bilinen hatalar/riskler
- Aktif podlar: `atomzero-jepa10` (node lunar-comet-da, $0.30/h; 13:17'de
  seed18 rolejepa_final; yavaş ~1.5-2h) ve `atomzero-gates47` (Audit81 gate
  koşusu, eager-hawk-2d); ikisi de script/watcher tarafından destroy edilecek.
  Bakiye son doğrulanan **$93.65661672874995** (yeni pod harcamaları hariç).
- Host 217.164.125.5 bozuk model çıktısı verdi; gates47 eager-hawk-2d
  preflight kontrolüyle başlatıldı.
- Product gate **NO-GO**; feature default-off; main'e merge yok.
- Round8 **PASS** (E4; arith +.1398); Round9 **NO-GO** (E5; G2 arith +.0435);
  Round10 koşuyor (3-layer predictor, E6, seeds 18-20; sonuç belirsiz).
  E3+E4+E5 tüketildi; tuning yok; Round6 NO-GO.
- Round7/8/9 arşivleri doğrulandı; Round6-9 lokal artifact kopyaları cleanup
  adayı.
- Disk: C: ~127GB boş; tmp 10.25GB ve checkpoints 51.2GB temizlik/arşiv adayı.

## Açık sorular
- Audit81 v484-v487'den kaçı PASS olacak; hangi model hataları görülecek?
- Round10 (3-layer JEPA predictor) E6 + seeds 18-20'de strict G2'yi geçer mi;
  arith gap seed-robust ≥ .10 olur mu?
- Sonraki JEPA dalı (E7 + seeds 21-23) hangi değişiklikle ilerlemeli?
- Product wiring için yeni gate kapsamı ne olmalı ve ne zaman açılmalı?
- Eski `tmp/` adapter ve checkpoint dosyaları Storage Box'a mı taşınacak?
