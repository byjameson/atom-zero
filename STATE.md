# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 14:22.

## Hedef
- Atom Zero'yu (gate'ler + agent tooling + JEPA) kanıt disipliniyle sürekli
  geliştirmek; dalları birbirini besleyen döngüye sokmak. **Audit81 kapandı:
  2/4 PASS, tally 223/462**; full pytest **6723 passed in 899.87s**. **Audit82
  (v488-v491) paketi hazır (validate ok x4), gates48 koşuyor.** JEPA
  **Round7+Round8 PASS**, Round9 NO-GO; **Round10 koşuyor** (3-layer predictor,
  E6, seeds 18-20). Compute Supporters (Hessian/Lium) README+GitHub+19 HF
  kartı+Pages canlı. Product wiring/Round6 NO-GO; ürün iddiası yok.

## Mevcut durum
- Main (`agent/dev`) HEAD: **`0f1e6951`** (audit82 paketi v488-v491, validate
  ok x4, base `a80bbf1f`). Öncesi: `a80bbf1f` (STATE jepa watcher), `cea2fbea`
  (STATE full pytest 6723), `99702a26` (audit81 closure), `e1daa2e7`.
- **Cava audit 81 (v484-v487) kapandı: 2/4 PASS** (wall 425.6s; pod gates47
  destroy ~$0.09; balance `$93.41709583799994`; hidden 41 = 12/10/10/9; base
  fail 6/6/5/4; mirror targeted 376; main targeted 145/115/118/39 = **417
  passed in 29.00s**; ledger 223/462):
  - v484 PASS 82.1s `safety._tokens` ASCII I semantik bypass (model I/İ->i;
    3 calls, 1 edit, diff 13, errors `ValueError: edit produced no change`);
    v485 PASS 53.4s `adapter_candidates._key_copy_rate` huge-int overflow
    (model `try/except (ValueError, OverflowError): return None`; 2 calls,
    1 edit, diff 16, errors yok).
  - v486 FAIL 104.5s `chat_human._task_label` malformed tags (model sadece
    `except (ValueError, TypeError)`, dict/bytes sızıyor, 2 repair invalid
    syntax; 4 calls, 2 edits, diff 13); v487 FAIL 82.4s
    `version_diff.diff_blocks` input types (2x `empty region block`; 3 calls,
    2 edits, diff 0).
  - Fix'ler product'ta (`safety.py`, `adapter_candidates.py`, `chat_human.py`,
    `version_diff.py`) + 4 yeni hidden test dosyası (tests/test_safety_tokens_
    uppercase_ascii_i_semantic_bypass.py, ..._adapter_candidates_key_copy_rate_
    huge_int_overflow.py, ..._chat_human_task_label_malformed_tags.py,
    ..._version_diff_diff_blocks_input_types.py); RESULT V484..V487 + ledger
    (`UNATTENDED_LOOP_2026-12-15.md`) 4 satır eklendi.
- **Full pytest closure sonrası: 6723 passed in 899.87s (0:14:59)**, exit 0
  (`tmp/full_tests_after_v487.log`; audit80 6682 + 41 yeni test).
- **Cava audit 82 (v488-v491) paketi hazır + gates48 koşuyor:** audit dir
  `...\v488_audit`; base `a80bbf1f`; hidden 12/12/12/12 = **48** (base
  fail 7/5/7/7 -> fixed tümü 12 pass); targeted 163/173/66/126 = **528 passed**
  base=fixed; validate ok x4; paket `0f1e6951`; gates48 (`lunar-wolf-1d`,
  preflight kontrollü; önce eager-hawk-2d `node_selection_failed`, pod yok).
  - v488 `doc_memory.format_citation` lines 579:581 (invalid page literal)
  - v489 `briefing._pending_gaps` lines 1010:1014 (malformed gap store)
  - v490 `web_research._Text.handle_data` lines 43:48 (skip leak into title)
  - v491 `conversation_memory._tokens` lines 162:162 (dotted İ + non-str)
  - `proactive._as_local` adayı reddedildi: düzeltme mevcut frozen offset
    testini (aşırı ISO string -> None) bozuyordu; yerine aday 4 seçildi.
- **JEPA Round10 frozen + koşuyor** (`research/jepa-applied-round10` commit
  `e223d4e4`, parent `b1d9a7d0`; worktree `...\jepa_applied_round10_wt`).
  Tek değişiklik: `rolejepa_final` JEPA predictor 2->**3 katman** (131,712
  param; `jepa_predictor_layers=3`), aux weight 1.0 aynen; rolejepa params
  1,857,664 (+65,792). E6 `skills_v24_applied_round10_eval_v1`, seed
  20261229; manifest `44098955...`/canonical `4c790d6e...`; E5 ref
  `3b61b875...`; seeds 18-20; contracts 11 passed/80.40s. Pod
  `atomzero-jepa10` node `lunar-comet-da` ($0.30/h) 13:05:45 start, driver
  PID 949; 14:20'de seed20 `rolece_dense` 23750/32000 (seed19 tamam, 8 run
  tamam; bitiş ~14:45-15:00). Watcher `jepa10_watch.py` 14:05'te detached
  yeniden başlatıldı (PID 64432; 1h shell timeout'u öldürmüştü, pod sağlam);
  bitince indir+destroy+aggregate -> `jepa_applied_round10_summary.json`.
- **Cava audit 80 (v480-v483) kapandı: 2/4 PASS** (wall 481.9s; hidden 44;
  targeted 703; main targeted 747 in 71.23s; ledger 221/458; full pytest 6682).
  v480/v481 FAIL, v482/v483 PASS; bozuk-host gates46 (`!!!!!!!!`) sayılmadı.
- **Audit79 2/4 PASS** (219/454; targeted 386; full 6638); **Audit78 2/4 PASS** (217/450; full 6593); **Audit77 3/4 PASS** (targeted 404).
- **JEPA Round7+Round8 PASS**: R7 `c0757500` E3 strict G2 +.1278/.1278; R8
  `b1d9a7d0` E4 strict G2 arith +.1398/date +.2527, summary `405c6ece...`,
  arşiv `ok:true`. E3+E4 tüketildi.
- **JEPA Round9 NO-GO** (`research/jepa-applied-round9` head `cd7606d9`,
  prereg `d08a5330`; aux weight 2.0; E5 `77e60057...`/`a4a8729a...`; seeds
  15-17). G0/G1/G3/G4 true; G2 false: arith **+.0435** (+.0639/+.0694/-.0028),
  date **+.2185**; combined .1310; summary `989af5e2...`; pod destroy 11:32:39
  (~$0.22); Storage Box arşivi 39 dosya `ok:true`; E5 tüketildi.
- **Compute Supporters (Hessian + Lium):** README `51b9e85b`, GitHub `853937d2`,
  19 HF kartı, gh-pages `9b8cf22c` canlı (`LIVE_OK` 12:33:52; local `47b38343`);
  linkler https://www.hessian.ai/ ve https://lium.io/.
- **Round6 NO-GO**; product wiring NO-GO (`product/jepa-skill-fallback` @
  `01a261f8`/`8245a896`, default-off, merge yok); Streamft durdu; BOINC yok.
  Disk: C: ~124GB boş; tmp 10.27GB, checkpoints 51.2GB aday.

## Son yapılanlar (son 10 madde)
- Audit82 `v488_audit`: hidden 12×4=48 (base fail 7/5/7/7 -> fixed 12 pass);
  targeted 163/173/66/126 = 528 base=fixed; validate ok x4; paket `0f1e6951`.
- gates48: eager-hawk-2d listede değil (`node_selection_failed`, pod yok);
  `lunar-wolf-1d` ile preflight kontrollü başlatıldı (14:22).
- Audit82 keşfi tamamlandı: 10 aday; 4 seçildi; proactive._as_local
  reddedildi (frozen offset testiyle çelişiyor), conversation_memory seçildi.
- Full pytest closure sonrası **6723 passed in 899.87s** (exit 0); STATE
  `cea2fbea` + `a80bbf1f` (jepa watcher restart detached PID 64432).
- Audit81 gates47 2/4 PASS (v484/v485 PASS, v486/v487 FAIL; wall 425.6s);
  pod destroy ~$0.09, balance `$93.41709583799994`; closure `99702a26`
  (4 fix + 4 hidden test + 4 RESULT + ledger 223/462; targeted 417/29.00s).
- JEPA Round10 frozen `e223d4e4` + pod `atomzero-jepa10` başlatıldı; 14:20'de
  seed20 rolece_dense 23750/32000 (seed19 tamam, 8/12 run).
- Compute Supporters (Hessian/Lium) tüm yüzeylere eklendi ve doğrulandı.
- Audit80 closure `8e49beca`: ledger 221/458; targeted 747; full pytest 6682.
- JEPA Round9 NO-GO (G2 arith +.0435/date +.2185); Storage Box arşivi ok.

## Sıradaki adımlar
1. gates48 (`lunar-wolf-1d`, preflight kontrollü) sonucunu izle
   (`tmp\unattended_v488_491.log/.json`): bitince pod destroy + lium ps/balance
   doğrula; v488-v491 incele; fix'leri uygula, hidden testleri ayrı dosyalara
   kopyala, targeted + RESULT V488..V491 + ledger + closure commit, full pytest.
2. JEPA Round10 izle (`jepa10_watch.log`; bitiş ~14:45-15:00): summary incele;
   `docs/JEPA_APPLIED_ROUND10.md` + summary commit; Storage Box arşivi; E6
   tüket, tuning yok; Round11 planı (E7 + seeds 21-23).
3. Product wiring için ayrı gate kapsamı/planı (default-off; PASS olmadan
   ürün iddiası yok); STATE/ledger tutarlılığı.
4. Disk temizliği: eski JEPA temp worktree/artifact kopyaları (Round6-10
   arşivli), `tmp/` (10.25GB), checkpoints (51.2GB) non-keep-list; unique
   kanıtları Storage Box'a arşivle.
5. STATE/CONTINUE_HERE güncel tut; ürün iddiası/ASI yok.

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen SHA yoksa ürün/yetenek iddiası
  yok. FAIL gate'lerde de referans fix ürüne uygulanır, hidden test ayrı
  dosyaya konur, RESULT/ledger güncellenir; PASS olsa da temiz reference fix
  uygulanır; task reuse yok. Frozen eval'de tuning yasak; sonuçlar dürüst.
- Gate selector bölgesi sadece fonksiyon gövdesi (def/decorator/class satırı
  yok); body-only selector + net contract. Adaylar önceki tüm selector'lara
  karşı tarandı (legacy `find:` dahil).
- Audit81: 2/4 PASS (v484 safety semantik bypass, v485 huge-int overflow
  PASS; v486 malformed tags, v487 diff input validation FAIL) 4 modül, 0
  çakışma; Audit80: v480/v481 model hataları, v482/v483 PASS, bozuk-host
  gates46 koşuları (`!!!!!!!!`) geçersiz.
- JEPA Round9 (aux weight 2.0) E5'te G2 arith +.0435 ile NO-GO; weight 1.0
  tabanı korunmalı. Round10 3-layer predictor ile arith seed-robustlığını
  hedefliyor; E3+E4+E5 tüketildi; weight 1.0 + predictor dışı sabit.
- Compute Supporters terimi resmî sponsor değil (Hessian, Lium); kullanıcı
  açık isteğiyle README/GitHub/HF/gh-pages güncellendi; yerel-only kod kuralı
  sürüyor (sadece onaylı tanıtım metinleri yayınlandı).
- Product gate: E1 SHA'ları donduruldu; G4 iki dürüst nedenle false ->
  **NO-GO**; feature default-off; product branch merge yok.
- Lium: gate podları için preflight (`preflight.json`) kullan; 217.164.125.5
  bozuk hostundan kaçın; JEPA pod `tokenizers==0.23.3` +
  `research/skill_v24_router.py`; bash script LF; her batch sonrası pod rm,
  `lium ps` + balance doğrula.
- `data/` gitignored -> gate paketleri `git add -f`; ilgisiz untracked dosya
  stage edilmez; subagent'lar parent modeli miras alır (override yok).
- Storage Box = harici disk: unique kanıtları arşivle, gereksiz scratch'ı sil;
  sırlar dosyada, STATE'e yazılmaz. Streamft proaktif geliştirme durdu.

## Değişen dosyalar (son commit'ler)
- Audit82 paketi (`0f1e6951`): `data/cava_selfmaint_v488..v491/*`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V488..V491.md`.
- Audit81 closure (`99702a26`): `src/atomzero/{safety,adapter_candidates,chat_human,version_diff}.py`,
  4 yeni `tests/test_*.py`, `docs/RESULT_...V484..V487.md`, ledger.
  STATE `a80bbf1f`, `cea2fbea`, `757d82c3`, `717d3780`.
- Audit81 paketi (`e1daa2e7`): `data/cava_selfmaint_v484..v487/*`, prereg.
- Round10 branch (`research/jepa-applied-round10` @ `e223d4e4`):
  `docs/JEPA_APPLIED_ROUND10_PREREG.md`, `research/jepa_applied_round10_*`,
  `tests/test_jepa_applied_round10_contracts.py`, E4/E5 helper refs.
- Compute Supporters: `README.md` (`51b9e85b`), `site/index.html`,
  `site/styles.css` (`47b38343`; gh-pages `9b8cf22c`).

## Test/doğrulama komutları ve son sonuçlar
- Audit82 validate 4/4 ok (`base_passed:false`, `reference_passed:true`, base
  `a80bbf1f`); mirror hidden 5P/7F->12P, 7P/5F->12P, 5P/7F->12P, 5P/7F->12P;
  targeted 163/173/66/126 = **528 passed** base=fixed.
- Audit81 closure targeted: safety 145, adapter_candidates 115, chat_human
  118, version_diff 39; combined **417 passed in 29.00s**; gate gates47 2/4
  PASS wall 425.6s (~$0.09); ledger 223/462.
- Full pytest audit81 closure sonrası: **6723 passed in 899.87s (0:14:59)**
  (`tmp/full_tests_after_v487.log`, exit 0); audit80 6682 in 922.10s.
- Audit80 targeted 173/163/249/162 = **747 passed in 71.23s**; gate 2/4 PASS.
- Round10 contracts **11 passed in 80.40s**; E6 manifest `44098955...`/
  `4c790d6e...`; overlaps 0; predictor 131,712 params; rolejepa 1,857,664.
- Round9/8/7 aggregate: R9 NO-GO G2 arith .0435/date .2185 (`989af5e2...`);
  R8 PASS .1398/.2527/.1963 (`405c6ece...`); R7 PASS .1278/.1278/.1278.
- Compute Supporters doğrulama: HF 19/19 kart, GitHub README, Pages LIVE_OK.

## Bilinen hatalar/riskler
- Aktif podlar: `atomzero-jepa10` (lunar-comet-da, $0.30/h; 14:20'de seed20
  rolece_dense 23750/32000, bitiş ~14:45-15:00; detached watcher PID 64432) ve
  `atomzero-gates48` (lunar-wolf-1d, setup/koşu, preflight kontrollü).
- Uzun watcher'ları `Start-Process` detached başlat; 1h shell timeout'u
  watcher'ı öldürüyor (remote driver devam eder).
- Host 217.164.125.5 bozuk model çıktısı verdi; eager-hawk-2d listede yok
  (`node_selection_failed`, pod yok); gates48 lunar-wolf-1d + preflight.
- Product gate **NO-GO**; feature default-off; main'e merge yok. Round8 PASS;
  Round9 NO-GO; Round10 koşuyor (E6, seeds 18-20); E3-E5 tüketildi; tuning yok.
- Round7/8/9 arşivleri doğrulandı; Round6-10 lokal kopyalar cleanup adayı.
- Disk: C: ~124GB boş; tmp 10.27GB, checkpoints 51.2GB arşiv/temizlik adayı.

## Açık sorular
- Audit82 (v488-v491) gates48 koşusundan kaç PASS çıkacak; model hangi
  hataları yapacak?
- Round10 (3-layer JEPA predictor) E6 + seeds 18-20'de strict G2'yi geçer mi;
  arith gap seed-robust ≥ .10 olur mu?
- Sonraki JEPA dalı (E7 + seeds 21-23) hangi değişiklikle ilerlemeli?
- Product wiring için yeni gate kapsamı ne olmalı ve ne zaman açılmalı?
