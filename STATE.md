# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 08:29.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + JEPA) kanıt
  disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye sokmak.
  **JEPA Round7 (same-step teacher, E3, seeds 9-11) kapandı: PASS**
  (G0-G4 true; strict G2 arith/date +.1278). Audit75 (v460-v463) kapandı:
  **3/4 PASS**, tally **212/438**. Audit76 (v464-v467) gates42 koşuyor
  (ilk 3 gate FAIL; 4. gate sürüyor). Product wiring ve Round6 NO-GO; ürün
  iddiası yok. Yerel-only repo: push/PR yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: **`9f167301`** (audit76 paketi
  v464-v467, validate ok x4, base `ea18cf00`). Öncesi: `ea18cf00` (audit75
  closure v460-v463: **3/4 PASS** v460/v461/v462 PASS, v463 FAIL, tally
  **212/438**, 3 fix + 4 RESULT + 38 hidden), `d734089a` (audit75 paketi),
  `e72bdd26` (audit74 closure 3/4 PASS, 209/434).
- **Cava audit 75 (v460-v463) kapandı: 3/4 PASS** (session wall 392.5s,
  `completed`; pod gates41 `lunar-comet-3d` destroy 11m ~$0.06; audit dir
  `...\v460_audit`; hidden 10/9/9/10 = **38**; base fail 5/4/4/5 -> fixed
  tümü pass; targeted 91/151/147/66, combined unique **455 passed in
  55.72s**).
  - v460 PASS 78.1s (`_payload` non-string keys, `sorted(str(key)...)`),
    v461 PASS 68.7s (`_task_tags` filter `if value and str(value).strip()`),
    v462 PASS 81.7s (`_list_weekly_reports` OverflowError eklendi), v463
    FAIL 70.3s (`drift.load_profile`; model `Path` satırını sildi ->
    NameError, repair no change); hidden 10/9/9/10, targeted 91/151/147/66,
    combined 455 passed; referans fix'ler uygulandı.
  - **Full atom pytest audit75 closure sonrası: 6471 passed in 810.16s
    (0:13:30)** (`tmp/full_tests_after_v463.log`, exit 0); önceki audit74
    sonrası 6433 passed, audit73 sonrası 6392.
- **Cava audit 76 (v464-v467) koşuda/hazır:** audit dir `...\v464_audit`,
  base `ea18cf00`, hidden 10/10/10/10 = **40**, base fail 6/4/5/6 -> fixed
  tümü pass; targeted 85/195/183/39, combined unique **502 passed**
  base=fixed; validate ok x4; paket `9f167301`; gates42 koşuyor (pod
  `golden-eagle-1c`, health OK 08:21:51; ilk 3 gate FAIL, 4. gate sürüyor;
  log `tmp\unattended_v464_467.log/.json`).
  - Adaylar: v464 `_exact_match_rate` huge-int OverflowError; v465
    `DocMemory.chunks` nonfinite limit; v466 `improvement._read_json` deep
    JSON; v467 `numeric_router._money` >4300-digit amount ValueError.
- **JEPA Round7 (same-step teacher, Candidate A) kapandı: PASS** (branch
  `research/jepa-applied-round7`, head **`c0757500`** doc+summary; öncesi
  `14878c31` prereg/E3 freeze; parent `131d0f45`); E3 manifest `eb084975...`,
  canonical `96830c67...`; seeds 9,10,11; 12/12 koşu tamamlandı (driver
  06:39:04-08:21:44, ~1h43m); params 1,725,952/1,791,872/1,725,952/1,330,304.
  - **G0 true, G1 true, G2 true, G3 true, G4 true → PASS**;
    `round7_strict_g2: true`, each_family_rule true, combined_rule true,
    ceiling yok. rolejepa_final arith **.7722** (.7500/.7972/.7694), date
    **.8806** (.8750/.8417/.9250), extraction 1.0/1.0; rolece_final
    .6444/.7528; rolece_dense .6713/.7305; tokenlm .0491/.7352. G2 gaps
    arith **+.1278**, date **+.1278**, combined .1278; G3 gaps .7231/.1454/
    combined .4343; G4 rank 33.0861/energy .9234/cosine .0787.
  - Summary `...\jepa_applied_round7_wt\research\results\jepa_applied_round7_summary.json`
    SHA `f6227de7...`; doc `docs/JEPA_APPLIED_ROUND7.md` (`c0757500`).
    Artifact'lar `...\jepa_applied_round7_artifacts` (39 dosya 151.3MB); pod
    `atomzero-jepa7`/`golden-comet-d9` destroy 08:25:57 (1.8h ~$0.40);
    Storage Box arşivi `/atomzero-archive/2026-12-24/jepa_applied_round7_artifacts`
    arka planda (`archive_jepa7_2026-12-24.log`). İlk iki pod denemesi
    başarısız (tokenizers 1.0.0 API; eksik `skill_v24_router.py`) -> destroy
    (~$0.00), hiç koşu tamamlamadı; üçüncü deneme `tokenizers==0.23.3` +
    router ile `CHECK_OK`.
  - Round6 (parent) kapandı: **NO-GO** (G2 false arith -.0139, date +.1870);
    Round5 PASS; product wiring NO-GO; Round7 PASS ürün/ASI iddiası değildir.
- **Round1-4 NO-GO, Round5 PASS, Round6 NO-GO; product wiring NO-GO**
  (branch `product/jepa-skill-fallback` @ `01a261f8`/`8245a896`; feature
  default-off, merge yok). Storage Box arşivi tamam (`ARCHIVE_EXIT=0`,
  `/atomzero-archive/2026-12-24`: Round6 39 dosya + product fresh 52 dosya;
  `docs/STORAGE_2026-12-24.md`). Streamft proaktif geliştirme duraklatıldı
  (`e9364c69`); C: 131GB boş; BOINC yok.

## Son yapılanlar (son 10 madde)
- **JEPA Round7 PASS**: G0-G4 true, strict G2 +.1278/+.1278; 12/12 koşu;
  pod destroy (~$0.40); doc `c0757500`; Storage Box arşivi arka planda.
- Round7 aggregate: rolejepa_final .7722/.8806, rolece_final .6444/.7528,
  dense .6713/.7305, tokenlm .0491/.7352; extraction 1.0/1.0; G4 rank
  33.0861/energy .9234/cosine .0787.
- Full atom pytest audit75 sonrası **6471 passed in 810.16s** (exit 0).
- Audit76 mirror testleri: 40 hidden, targeted 502, `v464_audit/REPORT.md`;
  gates42 koşuyor (ilk 3 gate FAIL, 4. gate sürüyor).
- Audit75 closure `ea18cf00`: 3/4 PASS (v460/v461/v462), ledger 209/434 ->
  **212/438**, 3 fix + 4 RESULT + 4 hidden test dosyası.
- Audit75 gate: v460 PASS 78.1s, v461 PASS 68.7s, v462 PASS 81.7s, v463 FAIL
  (removed Path line/NameError); wall 392.5s; gates41 destroy (~$0.06).
- Audit75 targeted (main): 91/151/147/66, combined **455 passed**.
- Audit75 paketi `d734089a` (validate ok x4) + mirror testleri (38 hidden,
  targeted 417) + `v460_audit/REPORT.md`.
- Audit76 paketi `9f167301` (validate ok x4, base ea18cf00) + mirror testleri
  (40 hidden, targeted 502, `v464_audit/REPORT.md`) + gates42 podu başlatıldı.
- Full atom pytest audit74 sonrası **6433 passed in 804.53s** (exit 0).
- Audit76 aday dosyaları (`v464_audit`) + base archive hazır; hidden testler
  base üzerinde doğrulandı.
- Audit74 closure `e72bdd26`: 3/4 PASS (v456/v458/v459), ledger 209/434.
- Round7 koşuyor: 10/12 koşu bitti, `rolece_final s11` ~10000/32000.
- Audit76 gates42 koşuyor; ilk 3 gate FAIL (detaylar closure'da).

## Sıradaki adımlar
1. Audit76 gates42 koşusunu izle (`tmp\unattended_v464_467.log`): bitince
   pod destroy/balance doğrula, sonuçları yaz, reference fix'leri uygula,
   hidden testleri ayrı dosyalara kopyala, targeted + RESULT + ledger
   (212/438 -> 4 satır) + closure commit, ardından full pytest.
2. Round7 sonucu (`c0757500`) ve Storage Box arşivini doğrula; JEPA sonraki
   dalı seç (yeni prereg + taze E4 + taze seed) veya same-step iyileştirme
   kararı; E3 tüketildi, üzerinde tuning yok.
3. Audit77 aday keşfi (yeni subagent taraması; selector/slug çakışma kontrolü).
4. Disk temizliği: eski JEPA temp worktree/artifact kopyaları, `tmp/` (~10.5GB)
   ve checkpoints non-keep-list (~37GB) adayları; unique olanları Storage Box'a.
5. STATE/CONTINUE_HERE güncel tut; ürün iddiası/ASI yok.

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen SHA yoksa ürün/yetenek iddiası
  yok. FAIL gate'lerde de referans fix ürüne uygulanır, hidden test ayrı
  dosyaya konur, RESULT/ledger güncellenir; PASS olsa da temiz reference fix
  uygulanır; task reuse yok. Frozen eval üzerinde tuning yasak; sonuçlar
  dürüst kaydedilir.
- Gate selector bölgesi sadece fonksiyon gövdesi; body-only selector + net
  contract. Adaylar önceki tüm selector'lara karşı tarandı (legacy `find:` dahil).
- Round7 tek frozen değişiklik `jepa_target=teacher`; next-step kaydırma yok;
  strict G2 (her iki aile >= .10) aynen; E3 taze; E2 tüketildi.
- Product gate: E1 manifest/gate/helper SHA'ları donduruldu; G4 iki dürüst
  nedenle false -> **NO-GO**; feature default-off; product branch merge yok.
- Lium koşuları: gate'ler `cava_14b_server.py` 4-bit nf4 + SSH forward 18001;
  JEPA pod `tokenizers==0.23.3` pinli + `research/skill_v24_router.py` bundle'da
  olmalı (template tokenizers 1.0.0 API uyumsuz). Her batch sonrası pod rm,
  `lium ps` + balance doğrula.
- `data/` gitignored -> gate paketleri `git add -f`; ilgisiz untracked dosyalar
  stage edilmez. Subagent'lar parent modeli miras alır (model override yok).
- Storage Box = harici disk: unique kanıtları oraya arşivle, gereksiz scratch'ı
  sil; sırlar dosyada, STATE'e yazılmaz. Streamft proaktif geliştirme durdu.

## Değişen dosyalar (son commit'ler)
- Audit76 paketi (`9f167301`): `data/cava_selfmaint_v464..v467/*`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V464..V467.md`.
- Audit75 closure (`ea18cf00`): `docs/RESULT_CAVA_AGENT_SELFMAINT_V460..V463.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`,
  `src/atomzero/{teacher_verification,briefing,agent_runtime,drift}.py`,
  `tests/test_teacher_verification_payload_nonstring_keys.py`,
  `tests/test_briefing_task_tags_none_metadata_coercion.py`,
  `tests/test_agent_runtime_list_weekly_reports_nonfinite_limit_overflow.py`,
  `tests/test_drift_load_profile_deep_json_recursion.py`.
- Audit75 paketi (`d734089a`): `data/cava_selfmaint_v460..v463/*`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V460..V463.md`.
- Audit74 closure (`e72bdd26`) + paketi (`74441fd3`): v456-v459 RESULT/fix/
  hidden ve `data/cava_selfmaint_v456..v459/*`.
- Round7 branch (`research/jepa-applied-round7` @ `c0757500`):
  `docs/JEPA_APPLIED_ROUND7.md`, `research/results/jepa_applied_round7_summary.json`,
  `docs/JEPA_APPLIED_ROUND7_PREREG.md`,
  `research/jepa_applied_round7_{eval.py,eval_manifest.json,e2_prompt_hashes.json,skill_fallback.py,aggregate.py}`,
  `tests/test_jepa_applied_round7_contracts.py`.
- Round6 branch (`jepa-applied-round6` @ `131d0f45`); product branch
  (`product/jepa-skill-fallback` @ `01a261f8` / `8245a896`); STATE
  `fa2f770c`, `e10cbcb9`, `42181871`; `docs/STORAGE_2026-12-24.md`.

## Test/doğrulama komutları ve son sonuçlar
- Audit75 targeted (main, fix sonrası): 91/151/147/66, combined **455 passed
  in 55.72s**; gate v460/v461/v462 PASS, v463 FAIL; hidden 10/9/9/10=38;
  ledger 212/438.
- Audit75 validate x4 ok (base `7b89a93e`); hidden base->fixed:
  5F/5P->10P, 4F/5P->9P, 4F/5P->9P, 5F/5P->10P; targeted 81/142/138/56,
  combined **417 passed** base=fixed.
- Full atom pytest audit75 closure sonrası: **6471 passed in 810.16s
  (0:13:30)**, exit 0 (`tmp/full_tests_after_v463.log`); audit74 sonrası
  **6433 passed in 804.53s (0:13:24)**; audit73 sonrası 6392; audit72 6348.
- Audit76 validate x4 ok (base `ea18cf00`); hidden base->fixed:
  6F/4P->10P, 4F/6P->10P, 5F/5P->10P, 6F/4P->10P; targeted 85/195/183/39,
  combined **502 passed** base=fixed.
- Round7 aggregate: integrity_ok true; gates G0/G1/G2/G3/G4 **true** ->
  **PASS**; strict G2 gaps arith .1278 / date .1278 / combined .1278; G3
  gaps .7231/.1454/.4343; G4 rank 33.0861/energy .9234/cosine .0787;
  extraction 1.0/1.0. Contracts: 10 passed in 58.18s; E3 manifest
  `eb084975...`, canonical `96830c67...`; summary SHA `f6227de7...`.
- Round6 aggregate: integrity_ok true, G0/G1/G3/G4 true, G2 false -> NO-GO.

## Bilinen hatalar/riskler
- Aktif pod: yalnız `atomzero-gates42` (`golden-eagle-1c`, RTX 4090,
  audit76 gate koşusu; script destroy edecek). Bakiye Round7 pod destroy
  sonrası **$94.58221383331103** (gates42 harcaması hariç).
- gates42 ilk 3 gate FAIL görünüyor (v464/v465/v466); sonuçlar closure'da
  dürüstçe kaydedilecek; model hataları task reuse değil, consumed.
- Full atom pytest audit75 sonrası 6471 passed; audit76 closure sonrası
  yeniden koşulacak.
- Product gate **NO-GO**; feature default-off; product branch CRLF-pinned
  helper SHA'ları LF checkout'ta kırılır; main'e merge yok.
- Round6 **NO-GO**; Round7 **PASS** (strict G2 fresh E3) ancak ürün/ASI
  iddiası değil; E3 tüketildi, tuning yok; product wiring ayrı gate ister.
- Storage Box arşivi (Round6+product) doğrulandı; Round7 arşivi sürüyor;
  lokal artifact kopyaları hâlâ yerinde.
- Disk: C: 131GB boş; tmp ~10.5GB ve checkpoints ~37GB temizlik/arşiv adayı.

## Açık sorular
- Audit76 v464-v467'den 4. gate (v467) ve closure sonucu ne olacak?
- Round7 PASS sonrası JEPA sonraki dal: depth extrapolation mı, mimari/hedef
  iyileştirmesi mi (taze E4 + taze seed ile)?
- Product wiring için yeni gate ne zaman ve hangi kapsamla açılmalı?
- Audit77 için yeni aday taraması nasıl genişletilmeli?
- Eski `tmp/` adapter ve checkpoint dosyaları Storage Box'a mı taşınacak?
