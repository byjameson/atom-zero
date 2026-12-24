# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 07:56.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + JEPA) kanıt
  disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye sokmak.
  JEPA Round7 (same-step teacher, E3, seeds 9-11) koşuyor (8/12 bitti).
  Audit74 (v456-v459) kapandı: **3/4 PASS**, tally **209/434**. Audit75
  (v460-v463) paketi hazır, gates41 koşusu başlatılıyor. Product wiring ve
  Round6 NO-GO; ürün iddiası yok. Yerel-only repo: push/PR yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: **`d734089a`** (audit75 paketi
  v460-v463, validate ok x4, base `7b89a93e`). Öncesi: `e72bdd26` (audit74
  closure v456-v459: **3/4 PASS** v456/v458/v459 PASS, v457 FAIL, tally
  **209/434**, 3 fix + 4 RESULT + 41 hidden), `74441fd3` (audit74 paketi),
  `7b89a93e` (STATE full pytest 6433 + Audit75 adayları), `37e62333` (audit73
  closure 2/4 PASS, 206/430).
- **Cava audit 74 (v456-v459) kapandı: 3/4 PASS** (session wall 452.4s,
  `completed`; pod gates40 `swift-orbit-7a` destroy 17m ~$0.08; audit dir
  `...\v456_audit`; hidden 11/9/11/10 = **41**; base fail 5/4/5/6 -> fixed
  tümü pass; targeted 168/62/100/114, combined unique **373 passed in
  31.35s**).
  - v456 PASS 85.9s: `DocMemory.source_evidence` nonfinite limit/page;
    model iki except tuple'a OverflowError ekledi ama page clause/params
    satırlarını yanlışlıkla duplike etti (diff_lines 31, hidden 11 geçti);
    calls2, edit1; targeted 168; temiz reference fix uygulandı.
  - v457 FAIL 120.4s: `LocalRegistry.list` deep JSON manifest; model iki
    denemede de `empty region block` (diff 0); calls3, edits2; hidden 9
    (base 4F/5P); targeted 62; reference fix uygulandı.
  - v458 PASS 90.6s: `propose_plan` deep provider JSON; model try/except
    RecursionError -> ToolPlanError (calls2, edit1, diff16); hidden 11 (base
    5F/6P); targeted 100; reference fix uygulandı.
  - v459 PASS 61.7s: `_char_ngrams` None/falsy text; model
    `(str(text) if text else "").lower()` (calls2, edit1, diff13); hidden 10
    (base 6F/4P); targeted 114; reference fix uygulandı.
  - **Full atom pytest audit74 closure sonrası: 6433 passed in 804.53s
    (0:13:24)** (`tmp/full_tests_after_v459.log`, exit 0); önceki audit73
    sonrası 6392 passed in 752.89s, audit72 sonrası 6348.
- **Cava audit 75 (v460-v463) koşuda:** audit dir `...\v460_audit`, base
  `7b89a93e`, hidden 10/9/9/10 = **38**, base fail 5/4/4/5 -> fixed tümü
  pass; targeted 81/142/138/56, combined unique **417 passed** base=fixed;
  validate ok x4; paket `d734089a`; gates41 podu başlatıldı (setup/health
  ~9 dk; log `tmp\unattended_v460_463.log/.json`).
  - v460 `teacher_verification._payload` non-string unknown keys
    (`src/atomzero/teacher_verification.py:_payload:lines:312:315`):
    TypeError -> documented ValueError, stringified keys.
  - v461 `briefing._task_tags` None/False/0 tags
    (`...briefing.py:_task_tags:lines:114:115`): falsy tags skipped in tags,
    label and tag counts.
  - v462 `AgentSession._list_weekly_reports` nonfinite limit
    (`...agent_runtime.py:AgentSession._list_weekly_reports:lines:719:723`):
    inf/-inf OverflowError -> friendly error block.
  - v463 `drift.load_profile` deep JSON
    (`...drift.py:load_profile:lines:37:41`): RecursionError -> ValueError,
    CLI exit 2.
- **Audit76 adayları (kullanılmayan 4 aday):** adapter_candidates.
  _exact_match_rate huge-int OverflowError; DocMemory.chunks nonfinite limit
  OverflowError; improvement._read_json deep JSON RecursionError;
  numeric_router._money >4300-digit amount ValueError.
- **JEPA Round7 (same-step teacher, Candidate A) koşuda:** worktree
  `...\jepa_applied_round7_wt`, branch `research/jepa-applied-round7` commit
  **`14878c31`** (parent `131d0f45`); tek frozen değişiklik `jepa_target
  teacher_next -> teacher`; E3 manifest SHA `eb084975...`, canonical
  `96830c67...`; E2 prompt hashes `c841de75...`; seeds 9,10,11; strict G2
  aynen; contract 10 passed in 58.18s; params 1,725,952/1,791,872/1,725,952/
  1,330,304.
  - Pod `atomzero-jepa7` (RTX 4090, TTL 3h, `golden-comet-d9`): ilk iki deneme
    başarısız (tokenizers 1.0.0 API; eksik `skill_v24_router.py`) -> destroy
    (~$0.00); üçüncü deneme `tokenizers==0.23.3` + router ile `CHECK_OK`
    06:39:02, driver 06:39:04 başladı; 07:52'de **8/12 koşu bitti** (seed 10
    tamam), seed 11 `rolece_dense` ~15500/32000, alive=True. Watcher `jepa7_watch.py` / `jepa7_watch.log`
    her 60s; bitince artifact'ları `...\jepa_applied_round7_artifacts`'a
    indirir, pod destroy eder, aggregate çalıştırır
    (`...\jepa_applied_round7_wt\research\results\jepa_applied_round7_summary.json`).
  - Round6 (parent) kapandı: **NO-GO**; G0,G1,G3,G4 true, G2 false (arith gap
    -.0139, date +.1870, combined .0866); rolejepa_final .7139/.8185,
    rolece_final .7278/.6315, dense .7121/.6352, tokenlm .0546/.6880;
    doc+summary `131d0f45` (`docs/JEPA_APPLIED_ROUND6.md`).
- **Storage Box arşivi tamam** (`ARCHIVE_EXIT=0` 06:02:44): Round6 artifact
  39 dosya/158,605,357 bayt + product fresh artifact 52 dosya/186,044,946
  bayt -> `/atomzero-archive/2026-12-24`; lokal kopyalar silinmedi
  (`docs/STORAGE_2026-12-24.md`).
- **Product wiring final: NO-GO** (branch `product/jepa-skill-fallback` head
  `01a261f8`, doc+summary `8245a896`; G0-G3 true, G4 false; feature
  default-off, main'e merge edilmedi).
- Audit72 (v448-v451) 2/4 PASS, hidden 43, wall 536.2s, gates38 destroy 19m
  ~$0.07. Audit73 (v452-v455) 2/4 PASS, hidden 44, wall 427.9s, gates39
  destroy 17m ~$0.08. Round1-4 NO-GO; Round5 PASS; Streamft proaktif
  geliştirme duraklatıldı (`e9364c69`). C: **131 GB boş**; BOINC yok.

## Son yapılanlar (son 10 madde)
- Full atom pytest audit74 sonrası **6433 passed in 804.53s** (exit 0).
- Audit75 paketi `d734089a` (validate ok x4) + mirror testleri (38 hidden,
  targeted 417) + `v460_audit/REPORT.md`; gates41 podu başlatıldı.
- Audit74 closure `e72bdd26`: 3/4 PASS (v456/v458/v459), ledger 206/430 ->
  **209/434**, 3 fix + 4 RESULT + 4 hidden test dosyası.
- Audit74 gate: v456 PASS 85.9s, v457 FAIL (empty region block), v458 PASS
  90.6s, v459 PASS 61.7s; wall 452.4s; pod gates40 destroy (~$0.08).
- Audit74 targeted (main): 168/62/100/114, combined **373 passed**.
- Audit74 paketi `74441fd3` (validate ok x4) + mirror testleri (41 hidden,
  targeted 332) + `v456_audit/REPORT.md`.
- Round7 koşuyor: 8/12 koşu bitti, seed 11 `rolece_dense` ~15500/32000.
- Full atom pytest audit73 sonrası **6392 passed in 752.89s** (exit 0).
- Audit73 closure `37e62333`: 2/4 PASS (v452/v455), ledger 206/430.
- Storage Box arşivi tamam (Round6 + product fresh artifact; doğrulamalı).
- Round7 frozen `14878c31`; üçüncü pod `CHECK_OK` (tokenizers 0.23.3 +
  router) 06:39'da başladı.

## Sıradaki adımlar
1. Audit75 gate koşusunu izle (`tmp\unattended_v460_463.log`): bitince pod
   destroy doğrula (`lium ps`), v460-v463 sonuçlarını yaz; reference fix'leri
   main'e uygula, hidden testleri ayrı dosyalara kopyala, targeted + RESULT +
   ledger (209/434 -> 4 satır) + closure commit, ardından full pytest.
2. Round7 12 koşuyu izle (`jepa7_watch.log`; dakikada 1 status): hata olursa
   log/py-spy kontrol; bitince (~08:35) indirme+destroy+aggregate otomatik;
   sonucu `docs/JEPA_APPLIED_ROUND7.md` + summary commit (E3 tüketilir).
3. Round7 sonucuna göre JEPA sonraki dal (yeni prereg + taze E4 + taze seed)
   veya same-step iyileştirme kararı; sonuç ne olursa olsun dürüst kayıt.
4. Audit76: kalan 4 aday (_exact_match_rate, DocMemory.chunks,
   improvement._read_json, numeric_router._money) ile yeni audit dir
   `v464_audit` + paket v464-v467 + validate + Lium gate + closure.
5. Disk temizliği: eski JEPA temp worktree/artifact kopyaları, `tmp/` (~10.5GB)
   ve checkpoints non-keep-list (~37GB) adayları; unique olanları Storage Box'a.
6. STATE/CONTINUE_HERE güncel tut; ürün iddiası/ASI yok.

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen SHA yoksa ürün/yetenek iddiası
  yok. FAIL gate'lerde de referans fix ürüne uygulanır, hidden test ayrı
  dosyaya konur, RESULT/ledger güncellenir; PASS olsa da temiz reference fix
  uygulanır (v456 duplike model diff'i böyle temizlendi); task reuse yok.
  Frozen eval üzerinde tuning yasak; sonuçlar dürüst kaydedilir.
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
- Audit75 paketi (`d734089a`): `data/cava_selfmaint_v460..v463/*`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V460..V463.md`.
- Audit74 closure (`e72bdd26`): `docs/RESULT_CAVA_AGENT_SELFMAINT_V456..V459.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`,
  `src/atomzero/{doc_memory,experts,tool_planner}.py`,
  `tests/test_doc_memory_source_evidence_nonfinite_limit_page_overflow.py`,
  `tests/test_experts_list_deep_json_manifest_recursion.py`,
  `tests/test_tool_planner_propose_plan_deep_provider_json_recursion.py`,
  `tests/test_doc_memory_char_ngrams_none_text_coercion.py`.
- Audit74 paketi (`74441fd3`): `data/cava_selfmaint_v456..v459/*`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V456..V459.md`.
- Audit73 closure (`37e62333`) + paketi (`7433f1f4`): v452-v455 RESULT/fix/
  hidden ve `data/cava_selfmaint_v452..v455/*`.
- Round7 branch (`research/jepa-applied-round7` @ `14878c31`):
  `docs/JEPA_APPLIED_ROUND7_PREREG.md`,
  `research/jepa_applied_round7_{eval.py,eval_manifest.json,e2_prompt_hashes.json,skill_fallback.py,aggregate.py}`,
  `tests/test_jepa_applied_round7_contracts.py`.
- Round6 branch (`jepa-applied-round6` @ `131d0f45`); product branch
  (`product/jepa-skill-fallback` @ `01a261f8` / `8245a896`); STATE
  `7d5147e4`, `d51c7f9a`, `e35e92f3`; `docs/STORAGE_2026-12-24.md`.

## Test/doğrulama komutları ve son sonuçlar
- Audit74 targeted (main, fix sonrası): 168/62/100/114, combined unique
  **373 passed in 31.35s**; gate v456 PASS, v457 FAIL, v458 PASS, v459 PASS;
  hidden 11/9/11/10=41; ledger 209/434.
- Audit74 validate x4 ok (base `7d5147e4`); hidden base->fixed:
  5F/6P->11P, 4F/5P->9P, 5F/6P->11P, 6F/4P->10P; targeted 157/53/89/104,
  combined **332 passed** base=fixed.
- Full atom pytest audit74 closure sonrası: **6433 passed in 804.53s
  (0:13:24)**, exit 0 (`tmp/full_tests_after_v459.log`); audit73 sonrası
  6392 passed in 752.89s; audit72 sonrası 6348 passed.
- Audit75 validate x4 ok (base `7b89a93e`); hidden base->fixed:
  5F/5P->10P, 4F/5P->9P, 4F/5P->9P, 5F/5P->10P; targeted 81/142/138/56,
  combined **417 passed** base=fixed.
- Audit73 targeted (main): 160/85/82/126, combined **453 passed in 105.80s**;
  gate v452 PASS, v453 FAIL, v454 FAIL, v455 PASS; hidden 44.
- Round7 contracts: **10 passed in 58.18s**; E3 manifest `eb084975...`,
  canonical `96830c67...`; E2 prompt hashes `c841de75...`.
- Round6 aggregate: integrity_ok true, G0/G1/G3/G4 true, G2 false -> NO-GO.

## Bilinen hatalar/riskler
- Aktif podlar: `atomzero-jepa7` (`golden-comet-d9`, RTX 4090, ~$0.27 spent)
  ve `atomzero-gates41` (audit75 gate koşusu, setup aşamasında); ikisi de
  watcher/script tarafından destroy edilecek. Bakiye gates40 sonrası
  **$94.88496842766101**.
- Round7 pod ilk iki denemesi başarısızdı (tokenizers 1.0.0; eksik router) ve
  destroy edildi; üçüncü deneme çalışıyor.
- Audit75 gate sonuçları henüz yok; gates41 setup ~9 dk sürebilir (venv+pip).
- Product gate **NO-GO**; feature default-off; product branch CRLF-pinned
  helper SHA'ları LF checkout'ta kırılır; main'e merge yok.
- Round6 **NO-GO**; E2 tüketildi. Round7 strict arith gap >= .10 kapasite/veri
  sınırı olabilir; sonuç ne olursa olsun dürüstçe kaydedilecek, E3 tüketilecek.
- Storage Box arşivi doğrulandı; lokal artifact kopyaları hâlâ yerinde.
- Disk: C: 131GB boş; tmp ~10.5GB ve checkpoints ~37GB temizlik/arşiv adayı.

## Açık sorular
- Audit75 v460-v463'ten kaçı PASS olacak?
- Round7 same-step teacher E3'te strict G2'yi geçebilir mi?
- Audit76 kalan 4 adayla mı yoksa yeni taramayla mı yapılmalı?
- Round7 sonrası JEPA dalı: same-step iyileştirme mi, yeni hedef/mimari mi?
- Eski `tmp/` adapter ve checkpoint dosyaları Storage Box'a mı taşınacak?
