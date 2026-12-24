# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 13:46.

## Hedef
- Atom Zero'yu (gate'ler + agent tooling + JEPA) kanıt disipliniyle sürekli
  geliştirmek; dalları birbirini besleyen döngüye sokmak. **Audit81 kapandı:
  2/4 PASS, tally 223/462**; full pytest koşuyor (beklenen ~6723). **Audit82
  aday keşfi subagent'ta.** JEPA **Round7+Round8 PASS**, Round9 NO-GO;
  **Round10 koşuyor** (3-layer predictor, E6, seeds 18-20). Compute Supporters
  (Hessian/Lium) README+GitHub+19 HF kartı+Pages canlı. Product wiring/Round6
  NO-GO; ürün iddiası yok.

## Mevcut durum
- Main (`agent/dev`) HEAD: **`99702a26`** (audit81 closure v484-v487; tally
  223/462). Öncesi: `757d82c3` (STATE), `e1daa2e7` (audit81 paketi),
  `a3062f86` (STATE full pytest 6682), `e6a20a25`, `8e49beca`, `3d6ffafc`.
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
    `version_diff.py`) + 4 yeni hidden test dosyası (`test_safety_tokens_`
  `uppercase_ascii_i_semantic_bypass.py`, `test_adapter_candidates_key_copy_`
  `rate_huge_int_overflow.py`, `test_chat_human_task_label_malformed_tags.py`,
  `test_version_diff_diff_blocks_input_types.py`); RESULT V484..V487 + ledger
  (`UNATTENDED_LOOP_2026-12-15.md`) 4 satır eklendi.
- **Full pytest closure sonrası koşuyor** (`tmp/full_tests_after_v487.log`,
  python PID 69592, shell `sh_2a7a4259c0016JOsXUsXMeZX93`; 13:41 başladı,
  13:45'te %8; önceki 6682 + 41 ≈ 6723 bekleniyor). Bitince STATE güncelle.
- **Audit82 keşfi subagent'ta** (`ses_d585b89e3ffek4x4NRSZAO1Wiq`, HEAD
  `99702a26`); yedek adaylar doc_memory.format_citation, briefing._pending_gaps,
  doc_memory.add_blocks_result, conversation_memory._tokens,
  self_improve._load_signals, briefing.search_tasks + yeni tarama.
- **JEPA Round10 frozen + koşuyor** (`research/jepa-applied-round10` commit
  `e223d4e4`, parent `b1d9a7d0`; worktree `...\jepa_applied_round10_wt`).
  Tek değişiklik: `rolejepa_final` JEPA predictor 2->**3 katman** (131,712
  param; `jepa_predictor_layers=3`), aux weight 1.0 aynen; rolejepa params
  1,857,664 (+65,792). E6 `skills_v24_applied_round10_eval_v1`, seed
  20261229; manifest `44098955...`/canonical `4c790d6e...`; E5 ref
  `3b61b875...`; seeds 18-20; contracts 11 passed/80.40s. Pod
  `atomzero-jepa10` node `lunar-comet-da` ($0.30/h) 13:05:45 start, driver
  PID 949; 13:45'te seed19 `rolece_dense` 20000/32000 (node yavaş; bitiş
  ~14:45-15:15). Watcher `jepa10_watch.py/log`; bitince indir+destroy+aggregate
  -> `research/results/jepa_applied_round10_summary.json`.
- **Cava audit 80 (v480-v483) kapandı: 2/4 PASS** (wall 481.9s; hidden 44;
  mirror targeted 703; main targeted 747 in 71.23s; ledger 221/458; full
  pytest 6682 in 922.10s). v480/v481 FAIL, v482/v483 PASS; bozuk-host gates46
  denemeleri (217.164.125.5, `!!!!!!!!`) sayılmadı (~$0.17).
- **Audit79 2/4 PASS** (219/454; targeted 386; full 6638); **Audit78 2/4 PASS** (217/450; full 6593); **Audit77 3/4 PASS** (targeted 404).
- **JEPA Round7+Round8 PASS**: R7 `c0757500` E3 strict G2 +.1278/.1278; R8
  `b1d9a7d0` E4 strict G2 arith +.1398/date +.2527, rolejepa .8028/.8870,
  rolece .6630/.6343, dense .7222/.6472, summary `405c6ece...`, arşiv
  `ok:true`. E3+E4 tüketildi.
- **JEPA Round9 NO-GO** (`research/jepa-applied-round9` head `cd7606d9`,
  prereg `d08a5330`; aux weight 2.0; E5 `77e60057...`/`a4a8729a...`; seeds
  15-17). G0/G1/G3/G4 true; G2 false: arith **+.0435** (+.0639/+.0694/-.0028),
  date **+.2185**; combined .1310; rolejepa .7944/.8231, rolece .7509/.6046,
  dense .6769/.6472; summary `989af5e2...`; pod destroy 11:32:39 (~$0.22);
  Storage Box arşivi 39 dosya/158,678,467 bayt `ok:true` 11:37:55; E5 tüketildi.
- **Compute Supporters (Hessian + Lium):** README `51b9e85b`, GitHub `853937d2`,
  19 HF kartı, gh-pages `9b8cf22c` canlı (`LIVE_OK` 12:33:52; local `47b38343`);
  linkler https://www.hessian.ai/ ve https://lium.io/.
- **Round6 NO-GO**; product wiring NO-GO (`product/jepa-skill-fallback` @
  `01a261f8`/`8245a896`, default-off, merge yok); Streamft proaktif durdu;
  BOINC yok. Disk: C: ~127GB boş; tmp 10.25GB, checkpoints 51.2GB aday.

## Son yapılanlar (son 10 madde)
- Audit81 gates47 2/4 PASS (v484/v485 PASS, v486/v487 FAIL; wall 425.6s); pod
  `atomzero-gates47`/`gentle-hawk-ae` destroy (~$0.09), balance
  `$93.41709583799994`.
- Audit81 closure `99702a26`: 4 fix + 4 hidden test + 4 RESULT + ledger
  (223/462); main targeted 417 passed in 29.00s; REPORT.md güncellendi.
- Full pytest closure sonrası başlatıldı (`tmp/full_tests_after_v487.log`);
  Audit82 aday keşfi subagent başlatıldı (HEAD `99702a26`).
- STATE audit81/gates47/Round10 commit `757d82c3` (199 satır).
- JEPA Round10 frozen `e223d4e4` + pod `atomzero-jepa10` başlatıldı
  (`lunar-comet-da`); 13:42'de seed19 rolece_dense 10000/32000.
- Compute Supporters (Hessian/Lium) tüm yüzeylere eklendi: README, GitHub
  README, 19 HF kartı, GitHub Pages canlı doğrulandı.
- Audit80 closure `8e49beca`: ledger 221/458; targeted 747 in 71.23s; full
  pytest 6682 in 922.10s.
- JEPA Round9 NO-GO (G2 arith +.0435/date +.2185); pod destroy (~$0.22);
  Storage Box arşivi doğrulandı; Round8 PASS closure+arşiv tamamlandı.

## Sıradaki adımlar
1. Full pytest (`tmp/full_tests_after_v487.log`, ~6723 beklenen) bitince
   doğrula ve STATE.md'yi commit et.
2. Audit82 subagent sonucu gelince 10 adayı incele, 4 seç; `v488_audit`
   oluştur (base `99702a26`; hidden/probe/reference patch, mirror testler,
   `make_package.py` v488-v491, validate x4), paket commit, gates48 podu
   preflight kontrollü iyi node'da başlat (217.164.125.5'ten kaçın).
3. JEPA Round10 izle (`jepa10_watch.log`; ~14:45-15:15): bitince summary
   incele; `docs/JEPA_APPLIED_ROUND10.md` + summary commit; Storage Box arşivi;
   E6 tüket, tuning yok; Round11 planı (E7 + seeds 21-23).
4. Full pytest yeşilse STATE/ledger tutarlılığını kontrol et; sıradaki audit
   cycle'a devam. Product wiring için ayrı gate kapsamı/planı (default-off;
   PASS olmadan ürün iddiası yok).
5. Disk temizliği: eski JEPA temp worktree/artifact kopyaları (Round6-10
   arşivli), `tmp/` (10.25GB), checkpoints (51.2GB) non-keep-list; unique
   kanıtları Storage Box'a arşivle.
6. STATE/CONTINUE_HERE güncel tut; ürün iddiası/ASI yok.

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
- Audit81 closure (`99702a26`): `src/atomzero/{safety,adapter_candidates,chat_human,version_diff}.py`,
  4 yeni `tests/test_*.py`, `docs/RESULT_CAVA_AGENT_SELFMAINT_V484..V487.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`.
- STATE (`757d82c3`); Audit81 paketi (`e1daa2e7`): `data/cava_selfmaint_v484..v487/*`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V484..V487.md`.
- Round10 branch (`research/jepa-applied-round10` @ `e223d4e4`):
  `docs/JEPA_APPLIED_ROUND10_PREREG.md`, `research/jepa_applied_round10_*`,
  `tests/test_jepa_applied_round10_contracts.py`, E4/E5 helper refs.
- Compute Supporters: `README.md` (`51b9e85b`), `site/index.html`,
  `site/styles.css` (`47b38343`; gh-pages `9b8cf22c`).

## Test/doğrulama komutları ve son sonuçlar
- Audit81 closure targeted: safety 145, adapter_candidates 115, chat_human
  118, version_diff 39; combined **417 passed in 29.00s**. Validate: 4/4 ok
  (base `a3062f86`), mirror hidden 6F/6P->12P, 6F/4P->10P, 5F/5P->10P,
  4F/5P->9P, targeted 376 base=fixed.
- Audit81 gate (gates47): **2/4 PASS**, wall 425.6s, completed, pod destroy
  ~$0.09; RESULT V484..V487 + ledger 223/462.
- Full pytest audit81 closure sonrası: **koşuyor**
  (`tmp/full_tests_after_v487.log`); audit80 closure sonrası 6682 passed in
  922.10s; audit79 sonrası 6638; audit78 sonrası 6593.
- Audit80 targeted (main): 173/163/249/162 = **747 passed in 71.23s**; gate
  2/4 PASS, wall 481.9s.
- Round10 contracts **11 passed in 80.40s**; E6 manifest `44098955...`/
  canonical `4c790d6e...`; overlaps all 0; E5 ref `3b61b875...`; predictor
  5-module Sequential 131,712 params; rolejepa_final params 1,857,664.
- Round9 aggregate: G2 false arith .0435/date .2185/combined .1310; summary
  `989af5e2...`; E5 manifest `77e60057...`/canonical `a4a8729a...`; Round8
  PASS strict G2 .1398/.2527/.1963 (`405c6ece...`); Round7 PASS
  .1278/.1278/.1278; Round6 NO-GO.
- Compute Supporters doğrulama: HF 19/19 kart, GitHub README tail, GitHub
  Pages `LIVE_OK` 12:33:52.

## Bilinen hatalar/riskler
- Aktif pod: `atomzero-jepa10` (node lunar-comet-da, $0.30/h; 13:42'de
  seed19 rolece_dense 10000/32000; yavaş, bitiş tahmini ~14:45-15:15).
  Gates47 destroy edildi (`lium ps` 1 aktif pod gösteriyor). Bakiye son
  doğrulanan **$93.41709583799994** (jepa10 harcaması hariç).
- Host 217.164.125.5 bozuk model çıktısı verdi; gates47 eager-hawk-2d
  preflight kontrolüyle başlatıldı; gates48'de de preflight kullan.
- Product gate **NO-GO**; feature default-off; main'e merge yok.
- Round8 **PASS** (E4; arith +.1398); Round9 **NO-GO** (E5; G2 arith +.0435);
  Round10 koşuyor (3-layer predictor, E6, seeds 18-20; sonuç belirsiz).
  E3+E4+E5 tüketildi; tuning yok; Round6 NO-GO.
- Round7/8/9 arşivleri doğrulandı; Round6-10 lokal kopyalar cleanup adayı.
- Disk: C: ~127GB boş; tmp 10.25GB, checkpoints 51.2GB arşiv/temizlik adayı.

## Açık sorular
- Audit81 full pytest kaç test ile yeşil çıkacak (~6723 bekleniyor)?
- Audit82 aday keşfinden hangi 4 aday seçilecek; model kaçını PASS edecek?
- Round10 (3-layer JEPA predictor) E6 + seeds 18-20'de strict G2'yi geçer mi;
  arith gap seed-robust ≥ .10 olur mu?
- Sonraki JEPA dalı (E7 + seeds 21-23) hangi değişiklikle ilerlemeli?
- Product wiring için yeni gate kapsamı ne olmalı ve ne zaman açılmalı?
