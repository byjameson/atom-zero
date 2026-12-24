# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 06:40.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + JEPA) kanıt
  disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye sokmak.
  JEPA Round7 (same-step teacher, E3, seeds 9-11) koşuyor; Audit73 gate'leri
  (v452-v455) koşuyor. Product wiring ve Round6 NO-GO; ürün iddiası yok.
  Yerel-only repo: push/PR yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: **`7433f1f4`** (audit73 paketi v452-v455,
  validate ok x4, base `e35e92f3`). Öncesi: `e35e92f3` (audit72 full pytest +
  Storage Box STATE), `3fc32605` (audit72 closure v448-v451, **2/4 PASS**:
  v449/v450 PASS, v448/v451 FAIL, tally **204/426**, 4 fix + 4 RESULT + 43
  hidden), `2d8e0197` (audit72 paketi).
- **Audit72 kapandı:** session wall 536.2s, pod gates38 destroy (19m ~$0.07).
  Hidden 12/11/10/10=43; targeted 226/59/111/194, combined unique 460 passed.
  **Full atom pytest audit72 sonrası: 6348 passed in 795.85s (0:13:15)**,
  exit 0 (`tmp/full_tests_after_v451.log`; önceki 6305, 6261).
- **Cava audit 73 (v452-v455) koşuda** (gates39 pod `golden-matrix-51`,
  RTX 4090, TTL 2h, ~$0.30/h; setup 06:34'te başladı, server health bekleniyor;
  log `tmp\unattended_v452_455.log/.json`). Audit dir `...\v452_audit`, base
  `e35e92f3`, hidden 12/12/11/9 = **44**, base fail 7/5/5/6 -> fixed tümü
  pass; targeted 148/73/71/117 (combined 409) base=fixed; validate ok x4.
  - v452 `instruction_verifier._number` oversized digit token
    (`src/atomzero/instruction_verifier.py:_number:lines:55:58`): huge
    digit/`²` int ValueError -> None (parse_check/select_answer unparsed).
  - v453 `adapter_candidates._number` huge int metric OverflowError
    (`...adapter_candidates.py:_number:lines:347:352`): `10**400` ->
    ValueError, evaluate_candidate invalid block.
  - v454 `self_improve._curriculum_command` unmatched quote
    (`...self_improve.py:_curriculum_command:lines:194:197`): shlex
    ValueError -> RunnerError / command_invalid block.
  - v455 `answerability.load_profile` deep JSON RecursionError
    (`...answerability.py:load_profile:lines:290:291`): deep JSON ->
    ValueError / invalid_profile gate.
  - Kalan Audit73 adayları (Audit74 için): doc_memory.source_evidence
    nonfinite limit/page, experts.LocalRegistry.list deep JSON,
    tool_planner.propose_plan deep JSON, doc_memory._char_ngrams None text,
    instruction_verifier diğer int() çağrıları.
- **JEPA Round7 (same-step teacher, Candidate A) koşuda:** worktree
  `...\jepa_applied_round7_wt`, branch `research/jepa-applied-round7` commit
  **`14878c31`** (parent `131d0f45`); tek frozen değişiklik `jepa_target
  teacher_next -> teacher` (same-step, Round1/Round5 yolu; trainer sadece
  `teacher` kabul eder); E3 manifest SHA `eb084975...`, canonical
  `96830c67...`; E2 prompt hashes SHA `c841de75...`; seeds 9,10,11; strict G2
  aynen; contract 10 passed in 58.18s; params 1,725,952/1,791,872/1,725,952/
  1,330,304.
  - Pod `atomzero-jepa7` (RTX 4090, TTL 3h): ilk iki deneme başarısız
    (tokenizers 1.0.0 API; eksik `skill_v24_router.py`) -> pod destroy
    (~$0.00); üçüncü deneme `tokenizers==0.23.3` + router ile `CHECK_OK`
    06:39:02, driver 06:39:04 başladı (alive=True, rolece_dense s9).
    Watcher `jepa7_watch.py` / `jepa7_watch.log` her 60s; bitince artifact'ları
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
- Round7 üçüncü pod denemesi `CHECK_OK` + driver başladı (`rolece_dense s9`).
- Audit73 paketi `7433f1f4` (validate ok x4) ve gates39 podu başlatıldı.
- Audit73 hidden/mirror tamam: 44 hidden, targeted 409, `v452_audit/REPORT.md`.
- Round7 frozen `14878c31` (E3 `eb084975...` / canonical `96830c67...`);
  contract 10 passed in 58.18s.
- Storage Box arşivi tamam (Round6 + product fresh artifact; doğrulamalı).
- Full atom pytest audit72 sonrası **6348 passed in 795.85s** (exit 0).
- Audit72 closure `3fc32605`: 2/4 PASS, tally 204/426.
- Round6 tamamlandı: NO-GO (G2 false); 12/12 koşu, pod destroy, doc `131d0f45`.
- Audit72 gate `atomzero-gates38`: 2/4 PASS, wall 536.2s, pod destroy.
- Eski audit mirror'ları temizlendi (1.98GB); C: 131GB boş.

## Sıradaki adımlar
1. Gates39 koşusunu izle (`tmp\unattended_v452_455.log`): bitince pod destroy
   doğrula (`lium ps`), v452-v455 sonuçlarını yaz; reference fix'leri main'e
   uygula, hidden testleri ayrı dosyalara kopyala, targeted + RESULT + ledger
   (204/426 -> 4 satır) + closure commit, ardından full pytest.
2. Round7 koşusunu izle (`jepa7_watch.log`; dakikada 1 status): hata olursa
   log/py-spy kontrol; bitince indirme+destroy+aggregate otomatik; sonucu
   `docs/JEPA_APPLIED_ROUND7.md` + summary commit ile kaydet (E3 tüketilir).
3. Audit73 closure sonrası STATE/full pytest güncelle; sonra Audit74 (kalan
   adaylardan 4'ü, yeni audit dir + paket + validate + Lium gate).
4. Round7 sonucuna göre JEPA sonraki dal (yeni prereg + taze E4 + taze seed).
5. Disk temizliği: eski JEPA temp worktree/artifact kopyaları, `tmp/` (~10.5GB)
   ve checkpoints non-keep-list (~37GB) adayları; unique olanları Storage Box'a.
6. STATE/CONTINUE_HERE güncel tut; ürün iddiası/ASI yok.

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen SHA yoksa ürün/yetenek iddiası
  yok. FAIL gate'lerde de referans fix ürüne uygulanır, hidden test ayrı
  dosyaya konur, RESULT/ledger güncellenir; PASS olsa da referans fix uygulanır
  (audit71 v445 deseni); task reuse yok.
- Gate selector bölgesi sadece fonksiyon gövdesi; body-only selector + net
  contract. Frozen eval üzerinde tuning yasak; sonuçlar olduğu gibi kaydedilir.
  Audit73 adayları önceki tüm selector'lara karşı tarandı (legacy `find:` dahil).
- Round7 tek frozen değişiklik `jepa_target=teacher`; Round6'nın aksine
  next-step kaydırma yok, date 1-step olduğundan Round5 same-step ile aynı
  semantik; strict G2 (her iki aile >= .10) aynen; E3 taze.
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
- Audit73 paketi (`7433f1f4`): `data/cava_selfmaint_v452..v455/*`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V452..V455.md`.
- STATE + arşiv (`e35e92f3`): `STATE.md`, `docs/STORAGE_2026-12-24.md`.
- Audit72 closure (`3fc32605`): `docs/RESULT_..._V448..V451.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`,
  `src/atomzero/{instruction_repair,claims,scoreboard,self_code_diff}.py`,
  4 yeni hidden test dosyası.
- Round7 branch (`research/jepa-applied-round7` @ `14878c31`):
  `docs/JEPA_APPLIED_ROUND7_PREREG.md`,
  `research/jepa_applied_round7_{eval.py,eval_manifest.json,e2_prompt_hashes.json,skill_fallback.py,aggregate.py}`,
  `tests/test_jepa_applied_round7_contracts.py`.
- Round6 branch (`research/jepa-applied-round6` @ `131d0f45`): doc+summary;
  `f9a5880a` prereg/E2 freeze.
- Product branch (`product/jepa-skill-fallback` @ `01a261f8`): `8245a896`
  `docs/JEPA_PRODUCT_WIRING.md` + `research/results/jepa_product_gate_summary.json`.

## Test/doğrulama komutları ve son sonuçlar
- Audit73 validate x4 ok (base `e35e92f3`, base_passed false, reference_passed
  true); hidden base->fixed: 5P/7F->12P, 5P/7F->12P, 6P/5F->11P, 3P/6F->9P;
  targeted 148/73/71/117, combined **409 passed** base=fixed.
- Round7 contracts: **10 passed in 58.18s**; E3 manifest `eb084975...`,
  canonical `96830c67...`; E2 prompt hashes `c841de75...`; regen byte-identical;
  overlap source/aug/legacy/E1/E2 = 0.
- Full atom pytest audit72 sonrası: **6348 passed in 795.85s (0:13:15)**.
- Audit72 closure targeted: 226/59/111/194, combined **460 passed in 77.68s**.
- Audit72 gate canlı: v448 FAIL, v449 PASS, v450 PASS, v451 FAIL; wall 536.2s;
  hidden 12/11/10/10=43.
- Round6 aggregate: integrity_ok true, G0/G1/G3/G4 true, G2 false -> NO-GO.

## Bilinen hatalar/riskler
- Round7 pod ilk iki denemesi başarısızdı (tokenizers 1.0.0; eksik router) ve
  destroy edildi; üçüncü deneme çalışıyor (watcher hata olursa destroy eder).
- Audit73 gate sonuçları henüz yok; gates39 setup ~9 dk sürebilir (venv+pip).
- Product gate **NO-GO**; feature default-off; product branch CRLF-pinned
  helper SHA'ları LF checkout'ta kırılır; main'e merge yok.
- Round6 **NO-GO** (arith gap -.0139, seed8 .5639); E2 tüketildi, tuning yok.
- Round7 strict arith gap >= .10 kapasite/veri sınırı olabilir; sonuç ne olursa
  olsun dürüstçe kaydedilecek, E3 tüketilecek.
- Storage Box arşivi doğrulandı; lokal artifact kopyaları hâlâ yerinde.
- Disk: C: 131GB boş; tmp ~10.5GB ve checkpoints ~37GB temizlik/arşiv adayı.

## Açık sorular
- Audit73 v452-v455'ten kaçı PASS olacak (compact region'lar; v452/v453/v455
  overflow/recursion, v454 exception wrapping)?
- Round7 same-step teacher E3'te strict G2'yi geçebilir mi?
- Round7 sonrası JEPA dalı: same-step iyileştirme mi, yeni hedef/mimari mi?
- Eski `tmp/` adapter ve checkpoint dosyaları Storage Box'a mı taşınacak?
