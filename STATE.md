# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 08:15.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + JEPA) kanıt
  disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye sokmak.
  JEPA Round7 (same-step teacher, E3, seeds 9-11) koşuyor (10/12 bitti).
  Audit75 (v460-v463) kapandı: **3/4 PASS**, tally **212/438**. Audit76
  (v464-v467) paketi hazır, gates42 koşusu başlatılıyor. Product wiring ve
  Round6 NO-GO; ürün iddiası yok. Yerel-only repo: push/PR yok.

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
  - v460 PASS 78.1s: `_payload` non-string keys; bir edit parse hatası
    reddedildi, model `sorted(str(key) for key in set(data) - INPUT_KEYS)`
    uyguladı (calls3, edit1, diff13); hidden 10; targeted 91.
  - v461 PASS 68.7s: `_task_tags` None/falsy; model filtre
    `if value and str(value).strip()` (calls3, edit1, diff13); hidden 9;
    targeted 151.
  - v462 PASS 81.7s: `_list_weekly_reports` nonfinite limit; model
    OverflowError ekledi (calls2, edit1, diff13); hidden 9; targeted 147.
  - v463 FAIL 70.3s: `drift.load_profile` deep JSON; model `target = Path(path)`
    satırını silip tanımsız `target` kullandı (NameError), repair
    `edit produced no change` (calls3, edits2, diff17); hidden 10; targeted
    66; reference fix uygulandı.
  - Full atom pytest audit75 closure sonrası ÇALIŞIYOR
    (`tmp/full_tests_after_v463.log`, PID 14852, beklenen ~6471; önceki
    audit74 sonrası **6433 passed in 804.53s**).
- **Cava audit 76 (v464-v467) koşuda/hazır:** audit dir `...\v464_audit`,
  base `ea18cf00`, hidden 10/10/10/10 = **40**, base fail 6/4/5/6 -> fixed
  tümü pass; targeted 85/195/183/39, combined unique **502 passed**
  base=fixed; validate ok x4; paket `9f167301`; gates42 podu başlatıldı
  (setup/health ~5-9 dk; log `tmp\unattended_v464_467.log/.json`).
  - v464 `adapter_candidates._exact_match_rate` huge-int OverflowError
    (`...adapter_candidates.py:_exact_match_rate:lines:364:368`).
  - v465 `DocMemory.chunks` nonfinite limit OverflowError
    (`...doc_memory.py:DocMemory.chunks:lines:1769:1772`).
  - v466 `improvement._read_json` deep JSON RecursionError
    (`...improvement.py:_read_json:lines:975:977`).
  - v467 `numeric_router._money` >4300-digit amount ValueError
    (`...numeric_router.py:_money:lines:91:93`).
- **JEPA Round7 (same-step teacher, Candidate A) koşuda:** worktree
  `...\jepa_applied_round7_wt`, branch `research/jepa-applied-round7` commit
  **`14878c31`** (parent `131d0f45`); tek frozen değişiklik `jepa_target
  teacher_next -> teacher`; E3 manifest SHA `eb084975...`, canonical
  `96830c67...`; E2 prompt hashes `c841de75...`; seeds 9,10,11; strict G2
  aynen; contract 10 passed in 58.18s; params 1,725,952/1,791,872/1,725,952/
  1,330,304.
  - Pod `atomzero-jepa7` (RTX 4090, TTL 3h, `golden-comet-d9`): ilk iki deneme
    başarısız (tokenizers 1.0.0 API; eksik `skill_v24_router.py`) -> destroy;
    üçüncü deneme `tokenizers==0.23.3` + router ile `CHECK_OK` 06:39:02,
    driver 06:39:04 başladı; 08:12'de **10/12 koşu bitti** (seed 11
    `rolece_dense`/`rolejepa_final` bitti), `rolece_final s11`
    ~10000/32000, alive=True. Watcher `jepa7_watch.py` / `jepa7_watch.log`
    her 60s; bitince artifact'ları `...\jepa_applied_round7_artifacts`'a
    indirir, pod destroy eder, aggregate çalıştırır
    (`...\jepa_applied_round7_wt\research\results\jepa_applied_round7_summary.json`).
  - Round6 (parent) kapandı: **NO-GO**; G0,G1,G3,G4 true, G2 false (arith gap
    -.0139, date +.1870, combined .0866); rolejepa_final .7139/.8185,
    rolece_final .7278/.6315, dense .7121/.6352, tokenlm .0546/.6880;
    doc+summary `131d0f45` (`docs/JEPA_APPLIED_ROUND6.md`).
- **Round1-4 NO-GO, Round5 PASS, Round6 NO-GO; product wiring NO-GO**
  (branch `product/jepa-skill-fallback` @ `01a261f8`/`8245a896`; feature
  default-off, merge yok). Storage Box arşivi tamam (`ARCHIVE_EXIT=0`,
  `/atomzero-archive/2026-12-24`: Round6 39 dosya + product fresh 52 dosya;
  `docs/STORAGE_2026-12-24.md`). Streamft proaktif geliştirme duraklatıldı
  (`e9364c69`); C: 131GB boş; BOINC yok.

## Son yapılanlar (son 10 madde)
- Audit75 closure `ea18cf00`: 3/4 PASS (v460/v461/v462), ledger 209/434 ->
  **212/438**, 3 fix + 4 RESULT + 4 hidden test dosyası.
- Audit75 gate: v460 PASS 78.1s, v461 PASS 68.7s, v462 PASS 81.7s, v463 FAIL
  (removed Path line/NameError); wall 392.5s; gates41 destroy (~$0.06).
- Audit75 targeted (main): 91/151/147/66, combined **455 passed**.
- Audit75 paketi `d734089a` (validate ok x4) + mirror testleri (38 hidden,
  targeted 417) + `v460_audit/REPORT.md`.
- Full atom pytest audit74 sonrası **6433 passed in 804.53s** (exit 0).
- Audit76 paketi `9f167301` (validate ok x4, base ea18cf00) + mirror testleri
  (40 hidden, targeted 502, `v464_audit/REPORT.md`) + gates42 podu başlatıldı.
- Audit76 aday dosyaları (`v464_audit`) + base archive hazır; hidden testler
  base üzerinde doğrulandı.
- Audit74 closure `e72bdd26`: 3/4 PASS (v456/v458/v459), ledger 209/434.
- Round7 koşuyor: 10/12 koşu bitti, `rolece_final s11` ~10000/32000.
- Audit76 aday keşfi (kalan 4 aday) + `v464_audit/REPORT.md` (run_tests
  sonrası yazılacak) + gates42.

## Sıradaki adımlar
1. Full pytest audit75 closure sonrası sonucu (`tmp/full_tests_after_v463.log`,
   ~08:22) STATE'e işle + commit.
2. Audit76 gates42 koşusunu izle (`tmp\unattended_v464_467.log`): bitince
   pod destroy/balance doğrula, sonuçları yaz, reference fix'leri uygula,
   hidden testleri ayrı dosyalara kopyala, targeted + RESULT + ledger
   (212/438 -> 4 satır) + closure commit, ardından full pytest.
3. Round7 12 koşuyu izle (`jepa7_watch.log`): bitince (~08:25-08:30) otomatik
   indirme+destroy+aggregate; sonucu `docs/JEPA_APPLIED_ROUND7.md` + summary
   commit ile kaydet (E3 tüketilir, tuning yok).
4. Round7 sonucuna göre JEPA sonraki dal (yeni prereg + taze E4 + taze seed)
   veya same-step iyileştirme kararı; sonuç ne olursa olsun dürüst kayıt.
5. Audit77 aday keşfi (yeni subagent taraması; selector/slug çakışma kontrolü).
6. Disk temizliği: eski JEPA temp worktree/artifact kopyaları, `tmp/` (~10.5GB)
   ve checkpoints non-keep-list (~37GB) adayları; unique olanları Storage Box'a.
7. STATE/CONTINUE_HERE güncel tut; ürün iddiası/ASI yok.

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
- Round7 branch (`research/jepa-applied-round7` @ `14878c31`):
  `docs/JEPA_APPLIED_ROUND7_PREREG.md`,
  `research/jepa_applied_round7_{eval.py,eval_manifest.json,e2_prompt_hashes.json,skill_fallback.py,aggregate.py}`,
  `tests/test_jepa_applied_round7_contracts.py`.
- Round6 branch (`jepa-applied-round6` @ `131d0f45`); product branch
  (`product/jepa-skill-fallback` @ `01a261f8` / `8245a896`); STATE
  `42181871`, `b7efe235`, `7d5147e4`; `docs/STORAGE_2026-12-24.md`.

## Test/doğrulama komutları ve son sonuçlar
- Audit75 targeted (main, fix sonrası): 91/151/147/66, combined **455 passed
  in 55.72s**; gate v460/v461/v462 PASS, v463 FAIL; hidden 10/9/9/10=38;
  ledger 212/438.
- Audit75 validate x4 ok (base `7b89a93e`); hidden base->fixed:
  5F/5P->10P, 4F/5P->9P, 4F/5P->9P, 5F/5P->10P; targeted 81/142/138/56,
  combined **417 passed** base=fixed.
- Full atom pytest audit75 closure sonrası çalışıyor
  (`tmp/full_tests_after_v463.log`, beklenen ~6471); önceki audit74 sonrası
  **6433 passed in 804.53s (0:13:24)**; audit73 sonrası 6392; audit72 6348.
- Audit76 validate x4 ok (base `ea18cf00`); hidden base->fixed:
  6F/4P->10P, 4F/6P->10P, 5F/5P->10P, 6F/4P->10P; targeted 85/195/183/39,
  combined **502 passed** base=fixed.
- Round7 contracts: **10 passed in 58.18s**; E3 manifest `eb084975...`,
  canonical `96830c67...`; E2 prompt hashes `c841de75...`.
- Round6 aggregate: integrity_ok true, G0/G1/G3/G4 true, G2 false -> NO-GO.

## Bilinen hatalar/riskler
- Aktif podlar: `atomzero-jepa7` (`golden-comet-d9`, RTX 4090, ~$0.32 spent)
  ve `atomzero-gates42` (audit76 gate koşusu, setup aşamasında); ikisi de
  watcher/script tarafından destroy edilecek. Bakiye gates41 sonrası
  **$94.73420064624992**.
- gates41 podu destroy edildi (11m ~$0.06); `lium ps` yalnız jepa7'yi gösteriyor.
- Full pytest audit75 sonucu henüz yok; audit74 sonrası 6433 idi.
- Round7 pod ilk iki denemesi başarısızdı (tokenizers 1.0.0; eksik router).
- Product gate **NO-GO**; feature default-off; product branch CRLF-pinned
  helper SHA'ları LF checkout'ta kırılır; main'e merge yok.
- Round6 **NO-GO**; E2 tüketildi. Round7 strict arith gap >= .10 kapasite/veri
  sınırı olabilir; sonuç ne olursa olsun dürüstçe kaydedilecek, E3 tüketilecek.
- Storage Box arşivi doğrulandı; lokal artifact kopyaları hâlâ yerinde.
- Disk: C: 131GB boş; tmp ~10.5GB ve checkpoints ~37GB temizlik/arşiv adayı.

## Açık sorular
- Audit76 v464-v467'den kaçı PASS olacak?
- Full pytest audit75 closure sonrası kaç passed verecek (beklenen ~6471)?
- Round7 same-step teacher E3'te strict G2'yi geçebilir mi?
- Round7 sonrası JEPA dalı: same-step iyileştirme mi, yeni hedef/mimari mi?
- Audit77 için yeni aday taraması nasıl genişletilmeli?
- Eski `tmp/` adapter ve checkpoint dosyaları Storage Box'a mı taşınacak?
