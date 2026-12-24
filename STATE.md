# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 08:35.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + JEPA) kanıt
  disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye sokmak.
  **JEPA Round7 kapandı: PASS** (G0-G4 true; strict G2 arith/date +.1278).
  Audit76 (v464-v467) kapandı: **0/4 PASS (4 FAIL)**, tally **212/442**.
  Product wiring ve Round6 NO-GO; ürün iddiası yok. Yerel-only repo: push/PR yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: **`811c5b68`** (audit76 closure v464-v467:
  0/4 PASS, tally **212/442**, 4 fix + 4 RESULT + 40 hidden). Öncesi:
  `93066f86` (STATE Round7 PASS), `fa2f770c` (STATE 6471), `9f167301`
  (audit76 paketi validate ok x4, base `ea18cf00`), `ea18cf00` (audit75 closure
  v460-v463: **3/4 PASS** v460/v461/v462 PASS, v463 FAIL, tally **212/438**),
  `d734089a` (audit75 paketi, base `7b89a93e`), `e72bdd26` (audit74 closure
  3/4 PASS, 209/434).
- **Cava audit 75 (v460-v463) kapandı: 3/4 PASS** (wall 392.5s, gates41
  destroy 11m ~$0.06, audit dir `...\v460_audit`; hidden 10/9/9/10 = 38;
  targeted 91/151/147/66, combined **455 passed**). v460 `_payload`
  non-string keys (PASS, 78.1s), v461 `_task_tags` None/falsy (PASS, 68.7s),
  v462 `_list_weekly_reports` nonfinite limit (PASS, 81.7s), v463
  `drift.load_profile` deep JSON (FAIL 70.3s; model `Path` satırını sildi ->
  NameError, repair no change).
- **Cava audit 76 (v464-v467) kapandı: 0/4 PASS (4 FAIL)** (wall 406.2s,
  `stopped_reason: too-many-failures`; pod gates42 `golden-eagle-1c` destroy
  15m ~$0.08; audit dir `...\v464_audit`; hidden 10/10/10/10 = **40**; base
  fail 6/4/5/6 -> fixed tümü pass; targeted 95/205/193/49, combined unique
  **542 passed in 30.37s**).
  - v464 FAIL 88.3s: `_exact_match_rate` huge-int; ilk edit bool/type guard'ı
    kaldırdı + `return number` duplike etti (diff 21), repair `edit produced
    no change`; hidden 10; targeted 95.
  - v465 FAIL 83.9s: `DocMemory.chunks` nonfinite limit; model
    `math.isfinite(limit)` ekledi, "2" string'i fallback 500'e düştü, repair
    `region block does not parse` (diff 18); hidden 10; targeted 205.
  - v466 FAIL 63.6s: `improvement._read_json` deep JSON; iki edit de `shape
    check failed: final return/raise removed` (diff 0); hidden 10;
    targeted 193.
  - v467 FAIL 71.6s: `numeric_router._money` >4300-digit; model `Decimal`'i
    modül dışında kullandı (NameError) + int/float integral yolu kaldırıldı,
    repair shape check failed (diff 18); hidden 10; targeted 49.
  - Tüm reference fix'ler uygulandı (4 fix + 4 RESULT + 4 hidden test dosyası).
  - Full atom pytest audit76 closure sonrası ÇALIŞIYOR
    (`tmp/full_tests_after_v467.log`, PID 55116, beklenen 6471+40=6511; önceki
    audit75 sonrası **6471 passed in 810.16s**, audit74 sonrası 6433).
- **JEPA Round7 (same-step teacher, Candidate A) kapandı: PASS** (branch
  `research/jepa-applied-round7`, head **`c0757500`** doc+summary; öncesi
  `14878c31` prereg/E3 freeze; parent `131d0f45`); E3 manifest `eb084975...`,
  canonical `96830c67...`; seeds 9,10,11; 12/12 koşu (driver 06:39:04-08:21:44
  ~1h43m); params 1,725,952/1,791,872/1,725,952/1,330,304.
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
    `atomzero-jepa7`/`golden-comet-d9` destroy 08:25:57 (1.8h ~$0.40).
    Storage Box arşivi tamam: `/atomzero-archive/2026-12-24/jepa_applied_round7_artifacts`
    (39 dosya, 158,651,873 bayt, `ok:true`, `ARCHIVE_EXIT=0` 08:31:36;
    `docs/STORAGE_2026-12-24.md`). İlk iki pod denemesi başarısız
    (tokenizers 1.0.0 API; eksik `skill_v24_router.py`) -> destroy (~$0.00);
    üçüncü deneme `tokenizers==0.23.3` + router ile `CHECK_OK`.
  - Round6 (parent) NO-GO (G2 false arith -.0139, date +.1870); Round5 PASS;
    product wiring NO-GO; Round7 PASS ürün/kanıt/ASI iddiası değildir.
- **Product wiring final: NO-GO** (branch `product/jepa-skill-fallback` @
  `01a261f8`/`8245a896`; feature default-off, main'e merge yok).
- Round1-4 NO-GO; Streamft proaktif geliştirme duraklatıldı (`e9364c69`);
  C: 131GB boş (eski audit mirror'ları 1.98GB silindi); BOINC yok.

## Son yapılanlar (son 10 madde)
- **JEPA Round7 PASS** (`c0757500`): G0-G4 true, strict G2 +.1278/+.1278;
  12/12 koşu; pod destroy (~$0.40); Storage Box arşivi tamam (39 dosya).
- Audit76 closure `811c5b68`: 0/4 PASS (4 FAIL), tally **212/442**, 4 fix +
  4 RESULT + 4 hidden test dosyası; targeted 95/205/193/49, combined
  **542 passed in 30.37s**.
- Audit76 gates42: v464 FAIL 88.3s, v465 FAIL 83.9s, v466 FAIL 63.6s, v467
  FAIL 71.6s; wall 406.2s `too-many-failures`; pod destroy (15m ~$0.08).
- Audit76 mirror testleri: 40 hidden, targeted 502, `v464_audit/REPORT.md`;
  paket `9f167301` validate ok x4 (base ea18cf00).
- Full atom pytest audit75 sonrası **6471 passed in 810.16s** (exit 0).
- Audit75 closure `ea18cf00`: 3/4 PASS (v460/v461/v462), ledger 209/434 ->
  **212/438**; gate wall 392.5s; gates41 destroy (11m ~$0.06).
- Audit75 targeted (main): 91/151/147/66, combined **455 passed**.
- Audit75 paketi `d734089a` (validate ok x4) + mirror testleri (38 hidden,
  targeted 417) + `v460_audit/REPORT.md`.
- Audit74 closure `e72bdd26`: 3/4 PASS (v456/v458/v459), ledger 209/434.
- Storage Box arşivi: Round6 + product fresh (06:02) ve Round7 (08:31) tamam.

## Sıradaki adımlar
1. Full pytest audit76 closure sonrası sonucu bekle
   (`tmp/full_tests_after_v467.log`, ~08:47); STATE'e işle + commit.
2. JEPA Round7 PASS sonrası sonraki dal kararı: yeni prereg + taze E4 eval +
   taze seedler (ör. depth extrapolation veya mimari/hedef iyileştirmesi);
   E3 tüketildi, üzerinde tuning yok. Önce kısa bir analiz/plan (subagent
   olabilir) yapıp tek değişiklikli branch tasarla.
3. Audit77 aday keşfi (yeni subagent taraması; tüm önceki selector/slug
   çakışmaları kontrol edilerek), yeni audit dir + paket + validate + Lium
   gate + closure + full pytest.
4. Product wiring için ayrı gate kapsamı/planı (feature default-off kalır;
   PASS olmadan ürün iddiası yok); Round7 PASS'ten ürün entegrasyonu çıkmaz.
5. Disk temizliği: eski JEPA temp worktree/artifact kopyaları, `tmp/` (~10.5GB)
   ve checkpoints non-keep-list (~37GB) adayları; unique olanları Storage Box'a.
6. STATE/CONTINUE_HERE güncel tut; ürün iddiası/ASI yok.

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen SHA yoksa ürün/yetenek iddiası
  yok. FAIL gate'lerde de referans fix ürüne uygulanır, hidden test ayrı
  dosyaya konur, RESULT/ledger güncellenir; PASS olsa da temiz reference fix
  uygulanır; task reuse yok. Frozen eval üzerinde tuning yasak; sonuçlar
  dürüst kaydedilir (audit76 0/4 FAIL olduğu gibi kaydedildi).
- Gate selector bölgesi sadece fonksiyon gövdesi; body-only selector + net
  contract. Adaylar önceki tüm selector'lara karşı tarandı (legacy `find:` dahil).
- Round7 tek frozen değişiklik `jepa_target=teacher` (same-step); strict G2
  (her iki aile >= .10) fresh E3'te geçti; E3 tüketildi. Round7 PASS yalnızca
  research gate sonucudur; ürün entegrasyonu ayrı product-wiring gate ister.
- Product gate: E1 manifest/gate/helper SHA'ları donduruldu; G4 iki dürüst
  nedenle false -> **NO-GO**; feature default-off; product branch merge yok.
- Lium koşuları: gate'ler `cava_14b_server.py` 4-bit nf4 + SSH forward 18001;
  JEPA pod `tokenizers==0.23.3` pinli + `research/skill_v24_router.py` bundle'da
  olmalı (template tokenizers 1.0.0 API uyumsuz). Her batch sonrası pod rm,
  `lium ps` + balance doğrula. Tüm podlar şu an kapalı.
- `data/` gitignored -> gate paketleri `git add -f`; ilgisiz untracked dosyalar
  stage edilmez. Subagent'lar parent modeli miras alır (model override yok).
- Storage Box = harici disk: unique kanıtları oraya arşivle, gereksiz scratch'ı
  sil; sırlar dosyada, STATE'e yazılmaz. Streamft proaktif geliştirme durdu.

## Değişen dosyalar (son commit'ler)
- Audit76 closure (`811c5b68`): `docs/RESULT_CAVA_AGENT_SELFMAINT_V464..V467.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`,
  `src/atomzero/{adapter_candidates,doc_memory,improvement,numeric_router}.py`,
  `tests/test_adapter_candidates_exact_match_rate_huge_int_overflow.py`,
  `tests/test_doc_memory_chunks_nonfinite_limit_overflow.py`,
  `tests/test_improvement_read_json_deep_json_recursion.py`,
  `tests/test_numeric_router_money_huge_amount_digit_limit.py`.
- Audit76 paketi (`9f167301`): `data/cava_selfmaint_v464..v467/*`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V464..V467.md`.
- Audit75 closure (`ea18cf00`) + paketi (`d734089a`): v460-v463 RESULT/fix/
  hidden ve `data/cava_selfmaint_v460..v463/*`.
- Round7 branch (`research/jepa-applied-round7` @ `c0757500`):
  `docs/JEPA_APPLIED_ROUND7.md`, `research/results/jepa_applied_round7_summary.json`,
  `docs/JEPA_APPLIED_ROUND7_PREREG.md`,
  `research/jepa_applied_round7_{eval.py,eval_manifest.json,e2_prompt_hashes.json,skill_fallback.py,aggregate.py}`,
  `tests/test_jepa_applied_round7_contracts.py`.
- Round6 branch (`jepa-applied-round6` @ `131d0f45`); product branch
  (`product/jepa-skill-fallback` @ `01a261f8` / `8245a896`); STATE
  `93066f86`, `fa2f770c`, `e10cbcb9`; `docs/STORAGE_2026-12-24.md`.

## Test/doğrulama komutları ve son sonuçlar
- Audit76 targeted (main, fix sonrası): 95/205/193/49, combined unique
  **542 passed in 30.37s**; gate v464-v467 tümü FAIL; hidden 40; ledger
  212/442.
- Audit76 validate x4 ok (base `ea18cf00`); hidden base->fixed:
  6F/4P->10P, 4F/6P->10P, 5F/5P->10P, 6F/4P->10P; targeted 85/195/183/39,
  combined **502 passed** base=fixed.
- Full atom pytest audit75 closure sonrası: **6471 passed in 810.16s
  (0:13:30)**, exit 0 (`tmp/full_tests_after_v463.log`); audit74 sonrası 6433;
  audit73 sonrası 6392. Audit76 closure sonrası çalışıyor
  (`tmp/full_tests_after_v467.log`, beklenen ~6511).
- Audit75 targeted (main, fix sonrası): 91/151/147/66, combined **455 passed
  in 55.72s**; gate v460/v461/v462 PASS, v463 FAIL; hidden 38; ledger 212/438.
- Round7 aggregate: integrity_ok true; G0-G4 **true -> PASS**; strict G2
  gaps arith .1278 / date .1278 / combined .1278; G3 gaps .7231/.1454/.4343;
  G4 rank 33.0861/energy .9234/cosine .0787; extraction 1.0/1.0; contracts
  10 passed in 58.18s; summary SHA `f6227de7...`.
- Round6 aggregate: integrity_ok true, G0/G1/G3/G4 true, G2 false -> NO-GO.

## Bilinen hatalar/riskler
- **Aktif pod yok** (`lium ps`: No active pods); bakiye gates42 sonrası
  **$94.5674705342277** (Round7 destroy ~$0.40, gates42 ~$0.08 dahil).
- Full pytest audit76 closure sonrası sonuç henüz yok; audit75 sonrası 6471.
- Audit76 0/4 FAIL: model hataları (guard kaldırma, math.isfinite yanlış
  tip, shape check, Decimal importu) — task'lar consumed; referans fix'ler
  üründe, hidden testler ayrı dosyalarda.
- Product gate **NO-GO**; feature default-off; product branch CRLF-pinned
  helper SHA'ları LF checkout'ta kırılır; main'e merge yok.
- Round6 **NO-GO**; Round7 **PASS** (strict G2 fresh E3) ancak ürün/ASI
  iddiası değil; E3 tüketildi, tuning yok; product wiring ayrı gate ister.
- Storage Box arşivi (Round6+product+Round7) doğrulandı; lokal artifact
  kopyaları hâlâ yerinde.
- Disk: C: 131GB boş; tmp ~10.5GB ve checkpoints ~37GB temizlik/arşiv adayı.

## Açık sorular
- Full pytest audit76 closure sonrası kaç passed verecek (beklenen ~6511)?
- Round7 PASS sonrası JEPA sonraki dal: depth extrapolation mı, mimari/hedef
  iyileştirmesi mi (taze E4 + taze seed ile)?
- Product wiring için yeni gate kapsamı ne olmalı ve ne zaman açılmalı?
- Audit77 için yeni aday taramasında hangi alanlara odaklanılmalı?
- Eski `tmp/` adapter ve checkpoint dosyaları Storage Box'a mı taşınacak?
