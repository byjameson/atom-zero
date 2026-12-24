# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 14:57.

## Hedef
- Atom Zero'yu (gate'ler + agent tooling + JEPA) kanıt disipliniyle sürekli
  geliştirmek; dalları birbirini besleyen döngüye sokmak. **Audit82 kapandı:
  1/4 PASS, tally 224/466**; full pytest koşuyor (beklenen 6771). **Audit83
  aday keşfi subagent'ta.** JEPA **Round7+Round8 PASS**, Round9 NO-GO;
  **Round10 NO-GO** (doc `2496707b`), **Round11 design subagent'ta**.
  Compute Supporters (Hessian/Lium) README+GitHub+19 HF kartı+Pages canlı.
  Product wiring/Round6 NO-GO; ürün iddiası yok; aktif pod yok.

## Mevcut durum
- Main (`agent/dev`) HEAD: **`470c8ac2`** (audit82 closure v488-v491, 1/4 PASS,
  tally 224/466). Öncesi: `f7e98def` (STATE paket), `0f1e6951` (audit82
  paketi, validate ok x4, base `a80bbf1f`), `a80bbf1f` (STATE watcher),
  `cea2fbea` (STATE full pytest 6723), `99702a26` (audit81 closure).
- **Cava audit 82 (v488-v491) kapandı: 1/4 PASS** (wall 397.4s; pod gates48
  `cosmic-wolf-08`/lunar-wolf-1d destroy 28m ~$0.28; balance
  `$92.77430172324993`; hidden 12×4=48, base 5P/7F, 7P/5F, 5P/7F, 5P/7F ->
  fixed 12P hepsi; main targeted 175/185/78/138 = **576 passed in 33.78s**;
  ledger 224/466):
  - v488 FAIL 92.2s `doc_memory.format_citation` lines 579:581: model bool
    guard'ı atladı (`True` -> `(p. True)`), `.isdigit()` non-ASCII `"²"`
    ValueError / `"٢"` -> `(p. 2)`; repair invalid syntax; 3 calls, 2 edits,
    diff 16.
  - v489 FAIL 74.3s `briefing._pending_gaps` lines 1010:1014: model
    list/tuple+dict guard ekledi ama `except Exception` -> `(AttributeError,
    TypeError, ValueError)` daralttı; `gaps.list()` RuntimeError sızıyor;
    repair no change; 3 calls, 2 edits, diff 18.
  - v490 PASS 59.7s `web_research._Text.handle_data` lines 43:48: model
    `if not self._skip:` içine aldı; 2 calls, 1 edit, diff 24, hidden 12/12
    0.69s.
  - v491 FAIL 70.8s `conversation_memory._tokens` lines 162:162: ilk edit
    full function (shape reject), repair `unicodedata.normalize('NFKC',
    str(text))` lower/falsy yapmıyor; 2. repair no change; 4 calls, 2 edits,
    diff 16.
  - Fix'ler product'ta (`doc_memory.py`, `briefing.py`, `web_research.py`,
    `conversation_memory.py`) + 4 yeni test dosyası (`tests/test_doc_memory_
    format_citation_invalid_page.py`, `test_briefing_pending_gaps_malformed_
    store.py`, `test_web_research_html_handle_data_skip_title_leak.py`,
    `test_conversation_memory_tokens_turkish_dotted_i_nonstr.py`); RESULT
    V488..V491 + ledger 4 satır eklendi.
- **Full pytest closure sonrası koşuyor** (`tmp/full_tests_after_v491.log`,
  beklenen 6723 + 48 = 6771; ~15 dk). Bitince STATE güncelle.
- **Audit83 aday keşfi subagent'ta** (`ses_d5818a7d8ffe0MkqcQK4L24Vr0`, HEAD
  `470c8ac2`, read-only; 8-10 aday + 0 collision + reprodüksiyon).
- **JEPA Round10 NO-GO** (`research/jepa-applied-round10` head `2496707b`
  doc+summary, prereg `e223d4e4`, parent `b1d9a7d0`; summary SHA
  `1cb50ff3af2c65d8456fa7c0563c42e0cbb8ace8db609d1d0003bc13f5443283`).
  Tek değişiklik 3-layer predictor (131,712 param), aux weight 1.0, E6
  (`44098955...`/`4c790d6e...`), seeds 18-20. G0/G1/G3/G4 true; **G2 false**:
  arith gap **+.0278** (per seed +.0778/-.0112/+.0167), date gap **+.1666**
  (0.0/+.3222/+.1778), combined +.0972; ceiling yok. rolejepa .7491/.8259,
  rolece .7213/.6593, dense .7176/.5926, tokenlm .0555/.7398; G4 rank
  28.2985 energy .9147; G3 combined true (date vs tokenlm +.0861). Pod
  `atomzero-jepa10` destroy 14:50 (~$0.53); `lium ps` empty; artifact 39
  dosya/159,549,590 bayt; Storage Box arşivi koşuyor/doğrulanacak; E6 tüketildi.
- **JEPA Round11 design subagent'ta** (`ses_d58182564ffeDSVjRWk78zCb2S`,
  read-only): Round8 vs Round10 arith gap tanısı + Round11 single frozen
  change önerisi (fresh E7 + seeds 21-23).
- **Cava audit 81 (v484-v487) kapandı: 2/4 PASS** (wall 425.6s; hidden 41;
  main targeted 145/115/118/39 = **417 passed in 29.00s**; ledger 223/462;
  full pytest **6723 passed in 899.87s**). Packaged `e1daa2e7`, closure
  `99702a26`; v484/v485 PASS, v486/v487 FAIL.
- **Audit80 2/4 PASS** (221/458; wall 481.9s; hidden 44; targeted 747 in
  71.23s; full 6682); **Audit79 2/4** (219/454; 6638); **Audit78 2/4**
  (217/450; 6593); **Audit77 3/4** (404).
- **JEPA Round7+Round8 PASS**: R7 `c0757500` E3 strict G2 +.1278/.1278; R8
  `b1d9a7d0` E4 strict G2 arith +.1398/date +.2527, rolejepa .8028/.8870,
  rolece .6630/.6343, dense .7222/.6472, summary `405c6ece...`; arşiv ok.
  E3+E4 tüketildi.
- **JEPA Round9 NO-GO** (`cd7606d9`, prereg `d08a5330`; aux weight 2.0; E5,
  seeds 15-17): G2 false arith +.0435/date +.2185, combined .1310; summary
  `989af5e2...`; arşiv ok; E5 tüketildi.
- **Compute Supporters (Hessian + Lium):** README `51b9e85b`, GitHub
  `853937d2`, 19 HF kartı, gh-pages `9b8cf22c` canlı (`LIVE_OK` 12:33:52);
  linkler https://www.hessian.ai/ ve https://lium.io/.
- **Round6 NO-GO**; product wiring NO-GO (`product/jepa-skill-fallback` @
  `01a261f8`/`8245a896`, default-off, merge yok); Streamft durdu; BOINC yok.
  Disk: C: ~124GB boş; tmp 10.27GB, checkpoints 51.2GB arşiv/temizlik adayı.

## Son yapılanlar (son 10 madde)
- Audit82 gates48 1/4 PASS (v490 PASS; v488/v489/v491 FAIL; wall 397.4s);
  pod destroy ~$0.28; balance `$92.77430172324993`; `lium ps` empty.
- Audit82 closure `470c8ac2`: 4 fix + 4 hidden test + 4 RESULT + ledger
  (224/466); main targeted 576 passed in 33.78s; REPORT.md güncellendi.
- Full pytest closure sonrası başlatıldı (`tmp/full_tests_after_v491.log`).
- JEPA Round10 NO-GO (G0/G1/G3/G4 true, G2 false arith +.0278/date +.1666);
  doc+summary `2496707b`; pod destroy 14:50 (~$0.53); artifact 39 dosya
  159,549,590 bayt; Storage Box arşivi başlatıldı.
- Audit83 aday keşfi ve JEPA Round11 design subagent'ları başlatıldı.
- STATE audit82 paketi/gates48 commit `f7e98def` (195 satır).
- Audit82 paketi `0f1e6951` (v488-v491, validate ok x4, base a80bbf1f);
  gates48 eager-hawk-2d listede değildi, lunar-wolf-1d + preflight.
- Audit82 `v488_audit`: hidden 12×4 (base fail 7/5/7/7 -> fixed 12P);
  targeted 528 base=fixed; validate ok x4.
- Full pytest audit81 sonrası **6723 passed in 899.87s** (exit 0).
- Audit81 closure `99702a26` (2/4 PASS; ledger 223/462; targeted 417/29.00s).

## Sıradaki adımlar
1. Full pytest (`tmp/full_tests_after_v491.log`, ~6771) bitince doğrula ve
   STATE.md'yi commit et.
2. JEPA Round10 Storage Box arşiv doğrulaması (`archive_jepa10_2026-12-24.log`,
   `ok:true`) + main `docs/STORAGE_2026-12-24.md` Round10 girdisi; Round11
   design subagent sonucu → `research/jepa-applied-round11` worktree/prereg/
   fresh E7 + seeds 21-23 + contracts (Round8 2-layer baseline + single change)
   → Lium pod koşusu; E6 tüketildi, tuning yok.
3. Audit83 subagent sonucu gelince 10 adayı incele, 4 seç; `v492-v495`
   paket/validate/commit → gates49 podu (preflight kontrollü, iyi node).
4. Product wiring için ayrı gate kapsamı/planı (default-off; PASS olmadan
   ürün iddiası yok).
5. Disk temizliği: eski JEPA temp worktree/artifact kopyaları (Round6-10
   arşivli), `tmp/` (10.27GB), checkpoints (51.2GB) non-keep-list; unique
   kanıtları Storage Box'a arşivle.
6. STATE/CONTINUE_HERE güncel tut; ürün iddiası/ASI yok.

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen SHA yoksa ürün/yetenek iddiası
  yok. FAIL gate'lerde de referans fix ürüne uygulanır, hidden test ayrı
  dosyaya konur, RESULT/ledger güncellenir; PASS olsa da temiz reference fix
  uygulanır; task reuse yok. Frozen eval'de tuning yasak; sonuçlar dürüst.
- Gate selector bölgesi sadece fonksiyon gövdesi (def/decorator/class satırı
  yok); body-only selector + net contract. Adaylar önceki tüm selector'lara
  karşı tarandı (legacy `find:` dahil); `data/` gitignored -> `git add -f`.
- Audit82: 1/4 PASS (v490 HTML skip leak PASS; v488 invalid page, v489
  malformed gap store, v491 Turkish dotted I model FAIL); 4 farklı modül,
  0 çakışma; closure'da tüm reference fix'ler uygulandı. `proactive._as_local`
  adayı reddedildi (mevcut frozen offset testini bozuyordu), yerine
  `conversation_memory._tokens` seçildi.
- JEPA Round9 (aux weight 2.0) E5 NO-GO; Round10 (3-layer predictor) E6
  NO-GO (arith gap +.0278). Weight 1.0 + 2-layer predictor Round8 tabanı
  korunur; Round11 fresh E7 + seeds 21-23'te tek frozen değişiklikle arith
  seed-robustlığı hedeflenecek; E3-E6 tüketildi; strict G2 aynen (each-family
  ≥ .10 arith AND date; combined-only yetmez).
- Compute Supporters terimi resmî sponsor değil (Hessian, Lium); kullanıcı
  açık isteğiyle README/GitHub/HF/gh-pages güncellendi; yerel-only kod kuralı
  sürüyor (sadece onaylı tanıtım metinleri yayınlandı).
- Product gate: E1 SHA'ları donduruldu; G4 iki dürüst nedenle false ->
  **NO-GO**; feature default-off; product branch merge yok.
- Lium: gate podları için preflight (`preflight.json`) kullan; 217.164.125.5
  bozuk hostundan kaçın; eager-hawk-2d listede yok (`node_selection_failed`);
  JEPA pod `tokenizers==0.23.3` + `research/skill_v24_router.py`; bash LF;
  her batch sonrası pod rm, `lium ps` + balance doğrula. Uzun watcher'ları
  `Start-Process` detached başlat (1h shell timeout'u watcher'ı öldürüyor).
- Storage Box = harici disk: unique kanıtları arşivle, gereksiz scratch'ı sil;
  sırlar dosyada, STATE'e yazılmaz. Streamft proaktif geliştirme durdu.

## Değişen dosyalar (son commit'ler)
- Audit82 closure (`470c8ac2`):
  `src/atomzero/{doc_memory,briefing,web_research,conversation_memory}.py`,
  4 yeni `tests/test_*.py`, `docs/RESULT_CAVA_AGENT_SELFMAINT_V488..V491.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`.
- Audit82 paketi (`0f1e6951`): `data/cava_selfmaint_v488..v491/*`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V488..V491.md`.
- Round10 branch (`research/jepa-applied-round10` @ `2496707b`):
  `docs/JEPA_APPLIED_ROUND10.md`, `research/results/jepa_applied_round10_summary.json`;
  prereg `e223d4e4` + E4/E5 refs + contracts.
- Audit81 closure (`99702a26`) + paket (`e1daa2e7`); STATE `f7e98def`,
  `a80bbf1f`, `cea2fbea`, `757d82c3`, `717d3780`.
- Compute Supporters: `README.md` (`51b9e85b`), `site/index.html`,
  `site/styles.css` (`47b38343`; gh-pages `9b8cf22c`).
## Test/doğrulama komutları ve son sonuçlar
- Audit82 validate 4/4 ok (`base_passed:false`, `reference_passed:true`, base
  `a80bbf1f`); mirror hidden 5P/7F->12P, 7P/5F->12P, 5P/7F->12P, 5P/7F->12P;
  targeted 163/173/66/126 = **528 passed** base=fixed.
- Audit82 closure main targeted: doc_memory 175, briefing 185, web_research
  78, conversation_memory+cava_agent+priority 138; combined **576 passed in
  33.78s**; gate gates48 1/4 PASS wall 397.4s; ledger 224/466.
- Full pytest audit81 closure sonrası **6723 passed in 899.87s** (exit 0);
  Audit82 closure sonrası koşuyor (`tmp/full_tests_after_v491.log`, ~6771).
- Round10 aggregate: G0/G1/G3/G4 true, G2 false arith +.0278/date +.1666/
  combined +.0972; rolejepa .7491/.8259 vs rolece .7213/.6593; dense
  .7176/.5926; tokenlm .0555/.7398; summary `1cb50ff3...`; contracts 11 pass.
- Round9/8/7 aggregate: R9 NO-GO (.0435/.2185, `989af5e2...`); R8 PASS
  (.1398/.2527, `405c6ece...`); R7 PASS (.1278/.1278, `f6227de7...`).
- Round10 contracts **11 passed in 80.40s**; E6 `44098955...`/`4c790d6e...`;
  overlaps 0; predictor 131,712 params; rolejepa params 1,857,664.
- Compute Supporters doğrulama: HF 19/19 kart, GitHub README, Pages LIVE_OK.
## Bilinen hatalar/riskler
- Aktif pod yok (`lium ps` empty); son balance **$92.77430172324993**.
  gates48 lunar-wolf-1d $0.60/h ile 28 dk ~$0.28; jepa10 destroy ~$0.53.
- Host 217.164.125.5 bozuk model çıktısı verdi; eager-hawk-2d listede yok
  (`node_selection_failed`, pod yok); gates48 lunar-wolf-1d + preflight.
- Product gate **NO-GO**; feature default-off; main'e merge yok. Round8 PASS;
  Round9 NO-GO; Round10 NO-GO; Round11 prep; E3-E6 tüketildi; tuning yok.
- Round7/8/9 arşivleri doğrulandı; Round10 arşivi doğrulanacak; Round6-10
  lokal kopyalar cleanup adayı. Disk: C: ~124GB boş; tmp 10.27GB, checkpoints
  51.2GB arşiv/temizlik adayı.

## Açık sorular
- Audit82 closure full pytest kaç testle yeşil çıkacak (6771 bekleniyor)?
- Audit83 keşif subagent'ından hangi 4 aday seçilecek?
- Round11 için tek frozen değişiklik ne olmalı (arith seed-robustluk)?
- Product wiring için yeni gate kapsamı ne olmalı ve ne zaman açılmalı?
- Eski tmp/ ve checkpoints/ dosyaları Storage Box'a nasıl arşivlenip silinmeli?
