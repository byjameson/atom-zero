# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 06:57.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + JEPA) kanıt
  disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye sokmak.
  JEPA Round7 (same-step teacher, E3, seeds 9-11) koşuyor (1/12 koşu bitti).
  Audit73 (v452-v455) kapandı: **2/4 PASS**, tally **206/430**. Product wiring
  ve Round6 NO-GO; ürün iddiası yok. Yerel-only repo: push/PR yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: **`37e62333`** (audit73 closure
  v452-v455: **2/4 PASS** v452/v455 PASS, v453/v454 FAIL, tally **206/430**,
  4 fix + 4 RESULT + 44 hidden). Öncesi: `110995a3` (STATE), `7433f1f4`
  (audit73 paketi validate ok x4, base `e35e92f3`), `e35e92f3` (audit72 full
  pytest + Storage Box STATE), `3fc32605` (audit72 closure, 2/4 PASS, tally
  204/426).
- **Audit72 kapandı:** session wall 536.2s, pod gates38 destroy (19m ~$0.07).
  Hidden 12/11/10/10=43; targeted 226/59/111/194, combined unique 460 passed.
  **Full atom pytest audit72 sonrası: 6348 passed in 795.85s (0:13:15)**,
  exit 0 (`tmp/full_tests_after_v451.log`; önceki 6305, 6261).
- **Cava audit 73 (v452-v455) kapandı: 2/4 PASS** (session wall 427.9s,
  `completed`; gates39 pod destroy 17m ~$0.08; audit dir `...\v452_audit`).
  - v452 PASS 74.6s: `instruction_verifier._number` huge digit/`²`; model
    try/except (ValueError, TypeError) -> None (calls2, edit1, diff16);
    hidden 12 (base 7F/5P); targeted 160; fix uygulandı.
  - v453 FAIL 121.4s: `adapter_candidates._number` huge int OverflowError;
    model iki denemede de `empty region block` (diff 0); hidden 12 (base
    7F/5P); targeted 85; reference fix uygulandı.
  - v454 FAIL 80.9s: `self_improve._curriculum_command` unmatched quote;
    model ilk edit'i `isinstance` dalını bozdu, repair `edit produced no
    change` (calls3, edit2, diff25); hidden 11 (base 5F/6P); targeted 82;
    reference fix uygulandı.
  - v455 PASS 57.7s: `answerability.load_profile` deep JSON RecursionError;
    model try/except (JSONDecodeError, RecursionError) -> ValueError
    (calls2, edit1, diff18); hidden 9 (base 6F/3P); targeted 126; fix
    uygulandı.
  - Hidden toplam 44; targeted 160/85/82/126, combined unique **453 passed
    in 105.80s**; full pytest audit73 closure sonrası çalışıyor
    (`tmp/full_tests_after_v455.log`, beklenen ~6392).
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
    06:39:02, driver 06:39:04 başladı; 06:56'da **1/12 koşu bitti**
    (`rolece_dense s9`), `rolejepa_final s9` ~17750/32000, alive=True.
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
- Audit73 closure `37e62333`: 2/4 PASS (v452/v455), 4 fix + 4 RESULT + 4 hidden
  test dosyası, ledger 204/426 -> **206/430**.
- Audit73 gate sonucu: v452 PASS 74.6s, v453 FAIL (empty region block), v454
  FAIL (broken edit / no change), v455 PASS 57.7s; wall 427.9s; hidden 44,
  targeted 453 passed.
- Round7 koşuyor: 1/12 koşu bitti (`rolece_dense s9`), `rolejepa_final s9`
  ~17750/32000, alive=True.
- Round7 frozen `14878c31` (E3 `eb084975...` / canonical `96830c67...`);
  contract 10 passed in 58.18s; üçüncü pod `CHECK_OK` (tokenizers 0.23.3 +
  router) 06:39'da başladı.
- Storage Box arşivi tamam (Round6 + product fresh artifact; doğrulamalı).
- Full atom pytest audit72 sonrası **6348 passed in 795.85s** (exit 0);
  audit73 closure sonrası çalışıyor.
- Audit72 closure `3fc32605`: 2/4 PASS, tally 204/426.
- Round6 tamamlandı: NO-GO (G2 false); 12/12 koşu, pod destroy, doc `131d0f45`.
- Audit72 gate `atomzero-gates38`: 2/4 PASS, wall 536.2s, pod destroy.
- Eski audit mirror'ları temizlendi (1.98GB); C: 131GB boş.

## Sıradaki adımlar
1. Full pytest audit73 closure sonrası sonucu bekle (`tmp/full_tests_after_v455.log`,
   ~07:10); STATE'i güncelle + commit et.
2. Round7 12 koşuyu izle (`jepa7_watch.log`; dakikada 1 status): hata olursa
   log/py-spy kontrol; bitince (~2h, ~08:35) indirme+destroy+aggregate
   otomatik; sonucu `docs/JEPA_APPLIED_ROUND7.md` + summary commit ile kaydet
   (E3 tüketilir, tuning yok).
3. Round7 sonucuna göre JEPA sonraki dal (yeni prereg + taze E4 + taze seed)
   veya same-step iyileştirme kararı; E3 sonucu ne olursa olsun dürüst kayıt.
4. Audit74 aday keşfi (kalan adaylar: doc_memory.source_evidence nonfinite
   limit/page, experts.LocalRegistry.list deep JSON, tool_planner.propose_plan
   deep JSON, doc_memory._char_ngrams None text, diğer int() çağrıları);
   yeni audit dir + paket + validate + Lium gate.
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
- Audit73 closure (`37e62333`): `docs/RESULT_CAVA_AGENT_SELFMAINT_V452..V455.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`,
  `src/atomzero/{instruction_verifier,adapter_candidates,self_improve,answerability}.py`,
  `tests/test_instruction_verifier_number_oversized_digit_token.py`,
  `tests/test_adapter_candidates_number_huge_metric_overflow.py`,
  `tests/test_self_improve_curriculum_command_unmatched_quote.py`,
  `tests/test_answerability_load_profile_deep_json_recursion.py`.
- Audit73 paketi (`7433f1f4`): `data/cava_selfmaint_v452..v455/*`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V452..V455.md`.
- STATE + arşiv (`e35e92f3`, `110995a3`): `STATE.md`,
  `docs/STORAGE_2026-12-24.md`.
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
- Audit73 targeted (main, fix sonrası): group1 160 / group2 85 / group3 82 /
  group4 126; combined unique **453 passed in 105.80s**.
- Audit73 gate canlı: v452 PASS, v453 FAIL, v454 FAIL, v455 PASS; wall 427.9s;
  hidden 12/12/11/9=44; ledger 206/430.
- Audit73 validate x4 ok (base `e35e92f3`); base->fixed hidden:
  7F/5P->12P, 7F/5P->12P, 5F/6P->11P, 6F/3P->9P; targeted 409 base=fixed.
- Full atom pytest audit73 closure sonrası çalışıyor
  (`tmp/full_tests_after_v455.log`, beklenen ~6392); önceki: **6348 passed in
  795.85s**.
- Round7 contracts: **10 passed in 58.18s**; E3 manifest `eb084975...`,
  canonical `96830c67...`; E2 prompt hashes `c841de75...`.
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
- Full pytest audit73 closure sonrası kaç passed verecek (beklenen ~6392)?
- Round7 same-step teacher E3'te strict G2'yi geçebilir mi?
- Round7 sonrası JEPA dalı: same-step iyileştirme mi, yeni hedef/mimari mi?
- Audit74 için kalan adaylardan hangi 4'ü seçilecek?
- Eski `tmp/` adapter ve checkpoint dosyaları Storage Box'a mı taşınacak?
