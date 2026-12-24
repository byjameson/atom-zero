# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 07:27.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + JEPA) kanıt
  disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye sokmak.
  JEPA Round7 (same-step teacher, E3, seeds 9-11) koşuyor (4/12 bitti);
  Audit74 (v456-v459) gate koşusu hazırlanıyor (gates40). Audit73 kapandı:
  **2/4 PASS**, tally **206/430**. Product wiring ve Round6 NO-GO; ürün
  iddiası yok. Yerel-only repo: push/PR yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: **`74441fd3`** (audit74 paketi v456-v459,
  validate ok x4, base `7d5147e4`). Öncesi: `7d5147e4` (STATE full pytest
  6392), `1805be7d` (STATE), `37e62333` (audit73 closure: **2/4 PASS**
  v452/v455 PASS, v453/v454 FAIL, tally **206/430**), `7433f1f4` (audit73
  paketi, base `e35e92f3`), `3fc32605` (audit72 closure, 2/4 PASS, 204/426).
- **Audit72/73 özeti:** audit72 (v448-v451) 2/4 PASS (v449/v450), hidden 43,
  wall 536.2s, gates38 destroy 19m ~$0.07, full pytest 6348 passed. Audit73
  (v452-v455) 2/4 PASS (v452/v455), hidden 44, targeted 160/85/82/126
  (combined 453), wall 427.9s, gates39 destroy 17m ~$0.08, **full atom pytest
  6392 passed in 752.89s (0:12:32)** (`tmp/full_tests_after_v455.log`).
- **Cava audit 74 (v456-v459) koşuda:** audit dir `...\v456_audit`, base
  `7d5147e4`, hidden 11/9/11/10 = **41**, base fail 5/4/5/6 -> fixed tümü
  pass; targeted 157/53/89/104, combined unique **332 passed** base=fixed;
  validate ok x4; paket `74441fd3`; gates40 podu başlatılıyor (setup/health
  ~9 dk; log `tmp\unattended_v456_459.log/.json`).
  - v456 `DocMemory.source_evidence` nonfinite limit/page
    (`src/atomzero/doc_memory.py:DocMemory.source_evidence:lines:1828:1839`):
    inf/-inf OverflowError -> documented ValueError.
  - v457 `LocalRegistry.list` deep JSON manifest
    (`...experts.py:LocalRegistry.list:lines:187:195`): deep JSON
    RecursionError -> malformed-manifest row, diğer satırlar sürer.
  - v458 `propose_plan` deep provider JSON
    (`...tool_planner.py:propose_plan:lines:182:187`): deep JSON
    RecursionError -> ToolPlanError.
  - v459 `_char_ngrams` None/falsy text
    (`...doc_memory.py:_char_ngrams:lines:83:83`): None/0/False ->
    empty/zero vector, similarity 0.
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
    06:39:02, driver 06:39:04 başladı; 07:20'de **4/12 koşu bitti** (seed 9
    tamam), seed 10 `rolece_dense` ~22250/32000, alive=True. Watcher
    `jepa7_watch.py` / `jepa7_watch.log` her 60s; bitince artifact'ları
    `...\jepa_applied_round7_artifacts`'a indirir, pod destroy eder, aggregate
    çalıştırır (`...\jepa_applied_round7_wt\research\results\jepa_applied_round7_summary.json`).
  - Round6 (parent) kapandı: **NO-GO**; G0,G1,G3,G4 true, G2 false (arith gap
    -.0139, date +.1870, combined .0866); rolejepa_final .7139/.8185,
    rolece_final .7278/.6315, dense .7121/.6352, tokenlm .0546/.6880;
    doc+summary `131d0f45` (`docs/JEPA_APPLIED_ROUND6.md`).
- **Storage Box arşivi tamam** (`ARCHIVE_EXIT=0` 06:02:44): Round6 artifact
  39 dosya/158,605,357 bayt + product fresh artifact 52 dosya/186,044,946
  bayt -> `/atomzero-archive/2026-12-24`; lokal kopyalar silinmedi
  (`docs/STORAGE_2026-12-24.md`).
- **Product wiring final: NO-GO** (branch `product/jepa-skill-fallback` head
  `01a261f8`, doc+summary `8245a896`; G0-G3 true, G4 false: full suite 1
  CRLF line-ending failure + latency calibration E1 freeze öncesi yok;
  feature default-off, main'e merge edilmedi).
- Round1-4 NO-GO; Round5 PASS; Streamft proaktif geliştirme duraklatıldı
  (`e9364c69`). Storage Box 2026-12-23 arşivi tamam; C: **131 GB boş**
  (16 eski audit mirror'ı silinerek 1.98GB kazanıldı); BOINC yok.

## Son yapılanlar (son 10 madde)
- Audit74 paketi `74441fd3` (validate ok x4) + mirror testleri tamam (41
  hidden, targeted 332, `v456_audit/REPORT.md`).
- Audit74 gates40 podu başlatıldı; setup/health bekleniyor.
- Round7 koşuyor: 4/12 koşu bitti (seed 9 tamam), seed 10 `rolece_dense`
  ~22250/32000, alive=True.
- Full atom pytest audit73 closure sonrası **6392 passed in 752.89s** (exit 0).
- Audit73 closure `37e62333`: 2/4 PASS (v452/v455), ledger 204/426 -> 206/430.
- Audit73 gate sonucu: v452 PASS 74.6s, v453 FAIL (empty region block), v454
  FAIL (broken edit / no change), v455 PASS 57.7s; wall 427.9s.
- Audit73 paketi `7433f1f4` (validate ok x4, base e35e92f3) + gates39 podu.
- Storage Box arşivi tamam (Round6 + product fresh artifact; doğrulamalı).
- Round7 frozen `14878c31` (E3 `eb084975...` / canonical `96830c67...`);
  contract 10 passed in 58.18s; üçüncü pod `CHECK_OK` 06:39'da başladı.
- Eski audit mirror'ları temizlendi (1.98GB); C: 131GB boş.

## Sıradaki adımlar
1. Audit74 gate koşusunu izle (`tmp\unattended_v456_459.log`): bitince pod
   destroy doğrula (`lium ps`), v456-v459 sonuçlarını yaz; reference fix'leri
   main'e uygula, hidden testleri ayrı dosyalara kopyala, targeted + RESULT +
   ledger (206/430 -> 4 satır) + closure commit, ardından full pytest.
2. Round7 12 koşuyu izle (`jepa7_watch.log`; dakikada 1 status): hata olursa
   log/py-spy kontrol; bitince (~08:35) indirme+destroy+aggregate otomatik;
   sonucu `docs/JEPA_APPLIED_ROUND7.md` + summary commit (E3 tüketilir).
3. Round7 sonucuna göre JEPA sonraki dal (yeni prereg + taze E4 + taze seed)
   veya same-step iyileştirme kararı; sonuç ne olursa olsun dürüst kayıt.
4. Audit75 aday keşfi (yeni subagent taraması; selector çakışması kontrolü).
5. Disk temizliği: eski JEPA temp worktree/artifact kopyaları, `tmp/` (~10.5GB)
   ve checkpoints non-keep-list (~37GB) adayları; unique olanları Storage Box'a.
6. STATE/CONTINUE_HERE güncel tut; ürün iddiası/ASI yok.

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen SHA yoksa ürün/yetenek iddiası
  yok. FAIL gate'lerde de referans fix ürüne uygulanır, hidden test ayrı
  dosyaya konur, RESULT/ledger güncellenir; PASS olsa da referans fix uygulanır;
  task reuse yok. Frozen eval üzerinde tuning yasak; sonuçlar dürüst kaydedilir.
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
- Audit74 paketi (`74441fd3`): `data/cava_selfmaint_v456..v459/*`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V456..V459.md`.
- Audit73 closure (`37e62333`): `docs/RESULT_CAVA_AGENT_SELFMAINT_V452..V455.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`,
  `src/atomzero/{instruction_verifier,adapter_candidates,self_improve,answerability}.py`,
  4 yeni hidden test dosyası.
- Audit73 paketi (`7433f1f4`): `data/cava_selfmaint_v452..v455/*`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V452..V455.md`.
- STATE + arşiv (`7d5147e4`, `1805be7d`, `e35e92f3`): `STATE.md`,
  `docs/STORAGE_2026-12-24.md`.
- Round7 branch (`research/jepa-applied-round7` @ `14878c31`):
  `docs/JEPA_APPLIED_ROUND7_PREREG.md`,
  `research/jepa_applied_round7_{eval.py,eval_manifest.json,e2_prompt_hashes.json,skill_fallback.py,aggregate.py}`,
  `tests/test_jepa_applied_round7_contracts.py`.
- Round6 branch (`research/jepa-applied-round6` @ `131d0f45`): doc+summary;
  `f9a5880a` prereg/E2 freeze. Product branch (`product/jepa-skill-fallback` @
  `01a261f8`): `8245a896` doc+summary; feature default-off, merge yok.

## Test/doğrulama komutları ve son sonuçlar
- Audit74 validate x4 ok (base `7d5147e4`); hidden base->fixed:
  5F/6P->11P, 4F/5P->9P, 5F/6P->11P, 6F/4P->10P; targeted 157/53/89/104,
  combined **332 passed** base=fixed.
- Audit73 targeted (main, fix sonrası): 160/85/82/126, combined **453 passed
  in 105.80s**; gate v452 PASS, v453 FAIL, v454 FAIL, v455 PASS; hidden 44;
  ledger 206/430.
- Full atom pytest audit73 closure sonrası: **6392 passed in 752.89s
  (0:12:32)**, exit 0 (`tmp/full_tests_after_v455.log`); audit72 sonrası 6348
  passed in 795.85s.
- Round7 contracts: **10 passed in 58.18s**; E3 manifest `eb084975...`,
  canonical `96830c67...`; E2 prompt hashes `c841de75...`.
- Round6 aggregate: integrity_ok true, G0/G1/G3/G4 true, G2 false -> NO-GO.

## Bilinen hatalar/riskler
- Aktif podlar: `atomzero-jepa7` (`golden-comet-d9`, ~$0.14 spent) ve
  `atomzero-gates40` (audit74 gate koşusu, setup/health aşamasında); ikisi de
  watcher/script tarafından destroy edilecek. Bakiye gates39 sonrası
  **$95.13222020102212**.
- Round7 pod ilk iki denemesi başarısızdı (tokenizers 1.0.0; eksik router) ve
  destroy edildi; üçüncü deneme çalışıyor (watcher hata olursa destroy eder).
- Audit74 gate sonuçları henüz yok; gates40 setup ~9 dk sürebilir (venv+pip).
- Product gate **NO-GO**; feature default-off; product branch CRLF-pinned
  helper SHA'ları LF checkout'ta kırılır; main'e merge yok.
- Round6 **NO-GO**; E2 tüketildi. Round7 strict arith gap >= .10 kapasite/veri
  sınırı olabilir; sonuç ne olursa olsun dürüstçe kaydedilecek, E3 tüketilecek.
- Storage Box arşivi doğrulandı; lokal artifact kopyaları hâlâ yerinde.
- Disk: C: 131GB boş; tmp ~10.5GB ve checkpoints ~37GB temizlik/arşiv adayı.

## Açık sorular
- Audit74 v456-v459'dan kaçı PASS olacak?
- Round7 same-step teacher E3'te strict G2'yi geçebilir mi?
- Round7 sonrası JEPA dalı: same-step iyileştirme mi, yeni hedef/mimari mi?
- Audit75 için yeni aday taraması nasıl genişletilmeli?
- Eski `tmp/` adapter ve checkpoint dosyaları Storage Box'a mı taşınacak?
