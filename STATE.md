# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 12:36.

## Hedef
- Atom Zero'yu (gate'ler + agent tooling + JEPA) kanıt disipliniyle sürekli geliştirmek;
  dalları birbirini besleyen döngüye sokmak. Audit80 kapandı: **2/4 PASS**, tally
  **221/458**; full pytest koşuyor (beklenen 6682). JEPA **Round7+Round8 PASS**,
  **Round9 NO-GO** (E5 tüketildi). Audit81 keşfi sürüyor; Compute Supporters
  (README, GitHub, 19 HF kartı, Pages) tamam/canlı. Product/Round6 NO-GO; iddia yok.

## Mevcut durum
- Main (`agent/dev`) son commit: **`8e49beca`** (audit80 closure v480-v483:
  2/4 PASS, tally 221/458, 4 fix + 4 hidden test + 4 RESULT + ledger).
  Öncesi: `47b38343` (site), `51b9e85b`/`4d1f2830` (README), `3d6ffafc`
  (audit80 paketi, validate ok x4, base `2391250d`), `2391250d` (full pytest
  6638), `2f49e41a` (audit79 closure), `e8836ed3` (audit78), `7518cfed` (audit77).
- **Cava audit 80 (v480-v483) kapandı: 2/4 PASS** (wall 481.9s, completed;
  geçerli pod gates46 `atomzero-gates46`/`brave-matrix-a3`, node eager-hawk-2d,
  105.30.48.146:20010, $0.27/h; destroy 22m ~$0.10; balance
  **$93.65661672874995**; audit dir `...\v480_audit`; hidden 44 (12/10/11/11);
  base fail 6/5/6/5 -> fixed pass; mirror targeted 161/153/238/151 = 703).
  - v480 FAIL 104.5s: model left `lines.append("\nEvidence:")` before context
    validation -> malformed truthy contexts emitted header; 4 calls/1 edit/diff22.
  - v481 FAIL 90.2s: `dim=int(dim)` coercion accepted 2.5/"8"/True; repair
    `edit produced no change`; 4 calls/2 edits/diff17.
  - v482 PASS 54.3s: `_arithmetic(low)` wrapped in try/except (ValueError,
    OverflowError) -> None; 2 calls/1 edit/diff16.
  - v483 PASS 89.5s: `try: iter(messages) except (TypeError, ValueError):
    return []`; 2 calls/1 edit/diff15.
  - Reference fix'ler uygulandı (`briefing.py`, `doc_memory.py`,
    `instruction_verifier.py`, `numeric_router.py`) + 4 hidden test dosyası.
  - Main targeted (fix sonrası): 173/163/249/162 = **747 passed in 71.23s**.
  - **Full atom pytest audit80 closure sonrası koşuyor**
    (`tmp/full_tests_after_v483.log`, beklenen 6638+44=6682).
  - **İki geçersiz gates46 denemesi (host 217.164.125.5):** bozuk sunucu çıktısı
    (`!!!!!!!!`, diff_lines=0 parse hataları) -> podlar 11:45/12:08 destroy
    (~$0.17), sonuçlar silindi, ledger'a sayılmadı. Node eager-hawk-2d preflight
    `{"text":" 4"}` / `"\n\nOK"` doğrulandı.
- **Cava audit 79 (v476-v479) 2/4 PASS** (ledger 219/454; main targeted 386 in
  39.88s; full pytest 6638 in 800.08s); **audit 78 2/4 PASS** (217/450; full
  pytest 6593 in 787.99s); **audit 77 3/4 PASS** (hidden 40; targeted 404).
- **JEPA Round7+Round8 PASS**: R7 `c0757500` E3 strict G2 +.1278/.1278; R8
  `b1d9a7d0` E4 strict G2 arith +.1398/date +.2527, rolejepa .8028/.8870,
  rolece .6630/.6343, dense .7222/.6472, summary `405c6ece...`, Storage Box
  39 dosya `ok:true`. E3+E4 tüketildi.
- **JEPA Round9 NO-GO** (`research/jepa-applied-round9` head **`cd7606d9`**,
  prereg `d08a5330`; aux non-final weight 2.0; E5 `77e60057...`/canonical
  `a4a8729a...`; seeds 15-17; contracts 11 passed/60.89s).
  - G0/G1/G3/G4 true; **G2 false**: arith **+.0435** (s15 +.0639/s16 +.0694/
    s17 -.0028), date **+.2185**; combined .1310; ceiling yok -> NO-GO.
  - rolejepa .7944/.8231, rolece .7509/.6046, dense .6769/.6472, tokenlm
    .0537/.7130; extraction .9972/.9972; G4 rank 31.4785/energy .9082/cosine
    .0939; summary `989af5e2...`; pod destroy 11:32:39 (52m ~$0.22).
  - Storage Box arşivi 39 dosya/158,678,467 bayt `ok:true` 11:37:55; E5
    tüketildi; weight 1.0 (Round8) doğrulanmış taban kaldı.
- **Compute Supporters (Hessian + Lium):** yerel README `51b9e85b`, GitHub
  README `853937d2`, 19 HF Atom Zero kartı (`300m-base-ref` README yok),
  GitHub Pages site commit `47b38343` / gh-pages `9b8cf22c` canlı doğrulandı;
  başlık `## Compute Supporters`, linkler https://www.hessian.ai/ ve
  https://lium.io/.
- **Audit81 aday keşfi:** read-only subagent (`HEAD 8e49beca`) çalışıyor;
  Audit80 yedek adayları (chat_human._task_label, conversation_memory._tokens,
  self_improve._load_signals, doc_memory.format_citation, briefing._pending_gaps,
  version_diff.diff_blocks) + yeni tarama.
- **Round6 NO-GO**; product wiring NO-GO (`product/jepa-skill-fallback` @
  `01a261f8`/`8245a896`, default-off, merge yok); Streamft proaktif durdu;
  BOINC yok. Disk: C: ~127GB boş; tmp 10.25GB, checkpoints 51.2GB aday.

## Son yapılanlar (son 10 madde)
- Compute Supporters (Hessian/Lium) eklendi: README `51b9e85b`, GitHub README
  `853937d2`, 19 HF kartı, GitHub Pages gh-pages `9b8cf22c` canlı doğrulandı.
- Audit80 closure commit `8e49beca`: 4 fix + 4 hidden test + 4 RESULT, ledger
  221/458; main targeted 747 passed in 71.23s.
- Full atom pytest audit80 closure sonrası background başlatıldı
  (`tmp/full_tests_after_v483.log`, beklenen 6682).
- Audit80 geçerli gates46 2/4 PASS (v480/v481 FAIL, v482/v483 PASS); wall
  481.9s; pod destroy ~$0.10; balance $93.65661672874995; aktif pod yok.
- Audit80 ilk 2 gates46 denemesi bozuk host (217.164.125.5) yüzünden geçersiz
  sayıldı, podlar kapatıldı, sonuçlar silindi (~$0.17).
- Audit80 paketi `3d6ffafc` (v480-v483, validate ok x4, base 2391250d) +
  `v480_audit` hidden 44, mirror targeted 703, `REPORT.md` güncellendi.
- JEPA Round9 **NO-GO** (G2 false; arith +.0435/date +.2185); doc+summary
  `cd7606d9`; pod destroy 11:32:39 (~$0.22); Storage Box arşivi doğrulandı
  (39 dosya, 158,678,467 bayt, `ok:true` 11:37:55).
- Audit79 closure `2f49e41a`: 2/4 PASS, tally 219/454; targeted 386 in 39.88s;
  full pytest **6638 passed in 800.08s**.
- Round9 frozen `d08a5330` (aux weight 2.0, fresh E5, seeds 15-17); contracts
  11 passed/60.89s; E5 manifest `77e60057...`/canonical `a4a8729a...`.

## Sıradaki adımlar
1. Full pytest sonucunu (beklenen ~6682) `tmp/full_tests_after_v483.log`'dan
   doğrula, STATE'e işle; hata varsa fix.
2. Audit81 subagent çıktısını incele: 4 aday seç, `v484_audit` build
   (base `8e49beca`), hidden/probe/reference patch + mirror,
   `make_package.py` v484-v487, validate x4, paket commit, gates47 podu
   (kanıtlanmış node: 105.30.48.146 / eager-hawk-2d), closure + full pytest.
3. JEPA Round10 planı: E5 tüketildi, weight 1.0 doğrulanmış taban; taze E6 +
   seeds 18-20 ile mimari/hedef değişikliği (ağırlık artırma değil) prereg.
4. Product wiring için ayrı gate kapsamı/planı (feature default-off; PASS
   olmadan ürün iddiası yok).
5. Disk temizliği: eski JEPA temp worktree/artifact kopyaları (Round6-9
   arşivli), `tmp/` (10.25GB) ve checkpoints (51.2GB) non-keep-list.
6. STATE/CONTINUE_HERE güncel tut; ürün iddiası/ASI yok.

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen SHA yoksa ürün/yetenek iddiası
  yok. FAIL gate'lerde de referans fix ürüne uygulanır, hidden test ayrı
  dosyaya konur, RESULT/ledger güncellenir; PASS olsa da temiz reference fix
  uygulanır; task reuse yok. Frozen eval üzerinde tuning yasak; sonuçlar
  dürüst kaydedilir.
- Gate selector bölgesi sadece fonksiyon gövdesi; body-only selector + net
  contract. Adaylar önceki tüm selector'lara karşı tarandı (legacy `find:` dahil).
- Audit80: v480 (Evidence header kaldı) ve v481 (int(dim) coercion) model
  hataları; v482/v483 PASS. İki bozuk-host gates46 koşusu endpoint arızası
  (preflight `!!!!!!!!`) nedeniyle geçersiz sayıldı, sonuçları ledger'a
  sayılmadı; geçerli koşu preflight `4`/`\n\nOK` doğrulandı.
- Audit81: kalan doğrulanmış adaylar + yeni hata sınıfları taranacak; seçim
  sonra yapılacak; selector/slug çakışması 0 zorunlu.
- JEPA Round9 (aux weight 2.0) E5'te strict G2'yi geçemedi (arith +.0435);
  weight 1.0 tabanı korunacak; Round10 taze E6 + seeds 18-20 ile yeni
  mimari/hedef değişikliği denemeli; E3+E4+E5 tüketildi.
- Compute Supporters terimi resmî sponsor yerine kullanıldı (Hessian, Lium);
  kullanıcı açık isteğiyle README/GitHub/HF/gh-pages güncellendi; yerel-only
  kod kuralı sürüyor (sadece onaylı tanıtım metinleri yayınlandı).
- Product gate: E1 manifest/gate/helper SHA'ları donduruldu; G4 iki dürüst
  nedenle false -> **NO-GO**; feature default-off; product branch merge yok.
- Lium koşuları: gate'ler `cava_14b_server.py` 4-bit nf4 + SSH forward 18001;
  JEPA pod `tokenizers==0.23.3` pinli + `research/skill_v24_router.py` bundle'da;
  bash script'ler bundle'a LF yazılmalı; node 217.164.125.5 bozuk çıktı verdi,
  tercih edilmemeli. Her batch sonrası pod rm, `lium ps` + balance doğrula.
- `data/` gitignored -> gate paketleri `git add -f`; ilgisiz untracked dosyalar
  stage edilmez. Subagent'lar parent modeli miras alır (model override yok).
- Storage Box = harici disk: unique kanıtları arşivle, gereksiz scratch'ı sil;
  sırlar dosyada, STATE'e yazılmaz. Streamft proaktif geliştirme durdu.

## Değişen dosyalar (son commit'ler)
- Audit80 closure (`8e49beca`): `docs/RESULT_CAVA_AGENT_SELFMAINT_V480..V483.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`,
  `src/atomzero/{briefing,doc_memory,instruction_verifier,numeric_router}.py`,
  4 hidden test dosyası (briefing_render_plan, doc_memory_embed_text,
  instruction_verifier_parse_number, numeric_router_turns).
- README (`51b9e85b`, `4d1f2830`): Compute Supporters; site (`47b38343`,
  gh-pages `9b8cf22c`): `site/index.html`, `site/styles.css`.
- Audit80 paketi (`3d6ffafc`): `data/cava_selfmaint_v480..v483/*`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V480..V483.md`.
- Round9 branch (`research/jepa-applied-round9` @ `cd7606d9`):
  `docs/JEPA_APPLIED_ROUND9.md`, `research/results/jepa_applied_round9_summary.json`;
  öncesi `d08a5330`: prereg/scripts/E5 manifest/E4 hash ref/contracts.
- Round8 branch (`research/jepa-applied-round8` @ `b1d9a7d0`), Round7 (`c0757500`).
- Audit79 closure (`2f49e41a`) + paket (`a92e5ffe`): v476-v479.
- Audit78 closure (`e8836ed3`) + paket (`19448952`): v472-v475.
- STATE/STORAGE commit'leri `2391250d`, `34c20b40`, `35ace61e`, `4bd65eac`.

## Test/doğrulama komutları ve son sonuçlar
- Audit80 targeted (main, fix sonrası): 173/163/249/162 = **747 passed in
  71.23s**; validate 4/4 ok (base `2391250d`); mirror hidden 6F/6P->12P,
  5F/5P->10P, 6F/5P->11P, 5F/6P->11P; targeted base=fixed 703 in 67.12s.
- Audit80 gate: 2/4 PASS, wall 481.9s, completed; v480 FAIL 104.5s, v481 FAIL
  90.2s, v482 PASS 54.3s, v483 PASS 89.5s; ledger 221/458.
- Full atom pytest audit80 closure sonrası: **koşuyor**
  (`tmp/full_tests_after_v483.log`); audit79 sonrası 6638 passed in 800.08s.
- Compute Supporters doğrulama: HF 19/19 kart (300m-base-ref README yok),
  GitHub README tail doğrulandı, GitHub Pages `LIVE_OK` 12:33:52.
- Round9 aggregate: G0/G1/G3/G4 true, G2 false -> **NO-GO**; strict G2 gaps
  arith .0435/date .2185/combined .1310; summary SHA `989af5e2...`;
  contracts 11 passed in 60.89s; E5 manifest `77e60057...`/canonical `a4a8729a...`.
- Round8 aggregate: G0-G4 true -> PASS; strict G2 gaps .1398/.2527/.1963;
  summary `405c6ece...`; contracts 11 passed in 58.83s.
- Round7 aggregate: G0-G4 true -> PASS; strict G2 gaps .1278/.1278/.1278;
  summary `f6227de7...`.
- Round6 aggregate: G0/G1/G3/G4 true, G2 false -> NO-GO.

## Bilinen hatalar/riskler
- Aktif pod yok (`lium ps` boş); balance **$93.65661672874995** (gates46
  geçerli koşu ~$0.10 ve önceki bozuk-host denemeleri ~$0.17 dahil).
- Host 217.164.125.5 iki kez bozuk model çıktısı üretti (`!!!!!!!!`); gates46
  geçerli koşusu node eager-hawk-2d / 105.30.48.146 üzerinde yapıldı. Gelecek
  gate podları için preflight kontrolü (`preflight.json`) kullanılmalı.
- Full pytest audit80 closure sonrası henüz tamamlanmadı; beklenen ~6682.
- Product gate **NO-GO**; feature default-off; main'e merge yok.
- Round8 **PASS** (E4; arith gap +.1398); Round9 **NO-GO** (E5; G2 false
  arith +.0435/date +.2185; weight 2.0 doğrulanmadı); E3+E4+E5 tüketildi;
  tuning yok; Round6 NO-GO.
- Round7/8/9 arşivleri doğrulandı; Round6/7/8/9 lokal artifact kopyaları
  cleanup adayı.
- Disk: C: ~127GB boş; tmp 10.25GB ve checkpoints 51.2GB temizlik/arşiv adayı.

## Açık sorular
- Full pytest audit80 closure sonrası kaç test? (beklenen 6682)
- Audit81 için hangi 4 aday seçilecek; v484-v487 pass oranı ne olur?
- E6 + seeds 18-20 ile Round10 JEPA dalı hangi mimari/hedef değişikliğiyle
  arith gap'i seed-robust ≥ .10 yapar?
- Product wiring için yeni gate kapsamı ne olmalı ve ne zaman açılmalı?
- Eski `tmp/` adapter ve checkpoint dosyaları Storage Box'a mı taşınacak?
