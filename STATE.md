# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 10:24.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + JEPA) kanıt disipliniyle
  sürekli geliştirmek; dalları birbirini besleyen döngüye sokmak. Audit78 kapandı:
  **2/4 PASS**, tally **217/450**; full pytest **6593 passed**; JEPA **Round7+Round8
  PASS** (E3+E4 strict G2); Round8 arşivi tamam; **Audit79 paketi hazır, gates45
  koşuyor.** Product wiring/Round6 NO-GO; ürün iddiası yok; local-only repo, push yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: **`a92e5ffe`** (audit79 paketi
  v476-v479, validate ok x4, base `d6c853f5`). Öncesi: `d6c853f5` (STATE
  audit78 closure + full pytest 6593), `e8836ed3` (audit78 closure 2/4 PASS,
  217/450), `1ee5570b` (STATE), `19448952` (audit78 paketi), `7518cfed`
  (audit77 closure), `c0757500` (Round7 branch).
- **Cava audit 79 (v476-v479) paketi hazır + gates45 koşuyor:**
  audit dir `...\v476_audit`; base `d6c853f5`; hidden 10/12/13/10 = **45**
  (base fail 5/6/8/5 -> fixed tümü pass); targeted 44/126/20/151 =
  **341 passed** base=fixed; validate ok x4; paket commit `a92e5ffe`;
  gates45 script background'da (`tmp\unattended_v476_479.log/.json`,
  pod/health/run/destroy; ~15 dk).
  - v476 `doc_ingest._HTMLBlocks.handle_data` skip-title leak (lines 144:151)
  - v477 `answerability._score_entropy` large finite overflow (112:118)
  - v478 `ml_safety.ModerationHead._embed` non-finite validation (70:73)
  - v479 `briefing._weekly_report_line` malformed task_counts (1519:1519)
- **Cava audit 78 (v472-v475) kapandı: 2/4 PASS** (wall 468.9s, completed;
  pod gates44 destroy 15m ~$0.06; audit dir `...\v472_audit`; hidden 42;
  base fail 5/5/4/6 -> fixed tümü pass; targeted 47/78/105/108 = **338
  passed in 104.55s**; ledger 217/450). v472/v475 FAIL model hatası,
  v473/v474 PASS; 4 reference fix + 4 hidden test product'a uygulandı.
  - **Full atom pytest audit78 closure sonrası: 6593 passed in 787.99s
    (0:13:07)** (`tmp/full_tests_after_v475.log`, exit 0); önceki audit77
    sonrası 6551 passed in 808.13s.
- **Cava audit 77 (v468-v471) kapandı: 3/4 PASS** (wall 433.5s; pod gates43
  destroy 14m ~$0.05; hidden 40; targeted 197/100/38/69 = 404 in 35.00s;
  v468/469/470 PASS, v471 FAIL dotted I).
- **JEPA Round7 (same-step teacher) kapandı: PASS** (`c0757500`; fresh E3
  seeds 9-11; G0-G4 true; strict G2 gaps arith +.1278, date +.1278,
  combined .1278; rolejepa_final .7722/.8806, rolece_final .6444/.7528,
  dense .6713/.7305, tokenlm .0491/.7352; extraction 1.0/1.0; G4 rank
  33.0861/energy .9234/cosine .0787; summary SHA `f6227de7...`; pod destroy
  08:25:57 ~$0.40; Storage Box arşivi tamam 39 dosya, 158,651,873 bayt).
  E3 tüketildi.
- **JEPA Round8 (Candidate A) kapandı: PASS** (branch `research/jepa-applied-round8`
  head **`b1d9a7d0`** doc+summary, parent `2b4169d9`; worktree
  `...\jepa_applied_round8_wt`). Tek frozen değişiklik: intermediate-step aux
  same-step JEPA loss `jepa_aux_nonfinal_weight=1.0`:
  `jepa_r8 = (sum_valid m_t + sum_valid_nonfinal m_t) / N_valid_steps`
  (non-final valid 2x, final 1x, unweighted payda; date 1-step Round7 ile
  bitwise aynı; padded hariç; shift yok).
  - E4 manifest SHA `1932c8ea...`, canonical `0d3b9275...`; E3 hashes
    `ded231d2...`; seeds 12,13,14; strict G2 aynen; params
    1,725,952/1,791,872/1,725,952/1,330,304; contracts 11 passed in 58.83s.
  - Aggregate: G0-G4 true; strict G2 gaps arith **+.1398**, date **+.2527**,
    combined .1963; ceiling yok; rolejepa_final .8028/.8870, rolece_final
    .6630/.6343, dense .7222/.6472, tokenlm .0546/.6852; extraction
    .9981/1.0; G4 rank 31.9462/energy .9200/cosine .0818; summary SHA
    `405c6ece...`; 12/12 koşu, driver 09:11:08-09:56:30; pod destroy 10:00:18
    (50m ~$0.21), `lium ps` boş; balance **$94.21646094311659**.
  - Storage Box arşivi doğrulandı: `/atomzero-archive/2026-12-24/jepa_applied_round8_artifacts`,
    39 dosya, 158,676,957 bayt, `ok: true`, `ARCHIVE_EXIT=0` 10:06:02; lokal kopya
    duruyor; `docs/STORAGE_2026-12-24.md` Round8 bölümü eklendi.
- **Audit79 aday keşfi tamamlandı:** subagent 8 aday verdi; 4'ü seçildi
  (yukarıda); yedek: conversation_memory._tokens, chat_human._task_label,
  self_improve._load_signals, doc_memory.format_citation.
- **Round6 NO-GO** (G2 false arith -.0139/date +.1870), Round5 PASS,
  Round1-4 NO-GO; product wiring NO-GO (branch `product/jepa-skill-fallback`
  @ `01a261f8`/`8245a896`, default-off, merge yok). Streamft proaktif
  geliştirme duraklatıldı (`e9364c69`); BOINC yok.
- Disk: C: ~127GB boş; tmp 10.25GB, checkpoints 51.2GB arşiv/temizlik adayı.

## Son yapılanlar (son 10 madde)
- Audit79 paketi `a92e5ffe` (v476-v479, validate ok x4, base d6c853f5) +
  gates45 podu/koşusu başlatıldı (log `tmp\unattended_v476_479.log`).
- Audit79 audit dir `v476_audit`: hidden 45 (10/12/13/10), mirror base->fixed
  tümü pass, targeted 341 base=fixed, probe base/fixed kayıtlı.
- Audit79 aday seçimi: doc_ingest skip-title, answerability entropy, ml_safety embed, briefing task_counts.
- Round8 Storage Box arşivi tamam+doğrulandı (39 dosya, 158,676,957 bayt,
  `ok:true` 10:06:02); STORAGE doc güncellendi.
- Round8 doc+summary commit `b1d9a7d0`; pod destroy 10:00:18 (~$0.21);
  balance $94.21646094311659.
- Full atom pytest audit78 closure sonrası **6593 passed in 787.99s** (exit 0).
- Audit78 closure commit `e8836ed3`: 4 src fix, 4 hidden test, 4 RESULT,
  ledger 217/450; STATE `d6c853f5`.
- JEPA Round8 **PASS**: G0-G4 true, strict G2 arith +.1398/date +.2527.
- Audit78 gate 2/4 PASS (v473/v474 PASS, v472/v475 FAIL); pod gates44
  destroy 15m ~$0.06.
- Audit78 mirror: 42 hidden, targeted 338 passed; `v472_audit/REPORT.md`.

## Sıradaki adımlar
1. Audit79 gates45 koşusunu izle (`tmp\unattended_v476_479.log/.json`):
   bitince pod destroy + `lium ps`/balance doğrula, v476-v479 sonuçlarını
   incele; reference fix'leri main'e uygula, hidden testleri ayrı dosyalara
   kopyala, targeted + RESULT V476..V479 + ledger 4 satır + closure commit,
   ardından full pytest; `v476_audit/test_summary.json` -> REPORT.md.
2. Closure sonrası STATE güncelle; sonraki audit (Audit80) için yeni aday
   keşfi (kalan 4 aday + yeni tarama).
3. Sonraki JEPA dalı: E4 tüketildi, tuning yok; taze E5 + seeds 15-17 ile
   yeni prereg (mimari/hedef iyileştirmesi; arith seed varyansını azaltma).
4. Product wiring için ayrı gate kapsamı/planı (feature default-off; PASS
   olmadan ürün iddiası yok).
5. Disk temizliği: eski JEPA temp worktree/artifact kopyaları (Round6/7/8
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
- Audit79 adayları 8 doğrulanmış arasından seçildi: 4 farklı modül
  (doc_ingest, answerability, ml_safety, briefing); önceki selector/slug
  çakışması 0; tekrar eden deep-JSON/dotted-I kalıpları yerine yeni hata
  sınıfları tercih edildi.
- Audit78: v472/v475 FAIL model hatası (geçersiz kwargs / full-function region
  block), gate kusuru değil; referans fix yine uygulandı; task'lar tüketildi.
- Round7 PASS (same-step teacher, E3) sonrası Round8 tek değişiklik aux
  non-final same-step JEPA weight 1.0; date loss değişmez; strict G2 aynen;
  E4 taze; E3 tüketildi; Round8 PASS (E4) ile same-step teacher iki taze
  split'te strict G2 geçti; E4 de tüketildi.
- Product gate: E1 manifest/gate/helper SHA'ları donduruldu; G4 iki dürüst
  nedenle false -> **NO-GO**; feature default-off; product branch merge yok.
- Lium koşuları: gate'ler `cava_14b_server.py` 4-bit nf4 + SSH forward 18001;
  JEPA pod `tokenizers==0.23.3` pinli + `research/skill_v24_router.py` bundle'da
  olmalı. Her batch sonrası pod rm, `lium ps` + balance doğrula.
- `data/` gitignored -> gate paketleri `git add -f`; ilgisiz untracked dosyalar
  stage edilmez. Subagent'lar parent modeli miras alır (model override yok).
- Storage Box = harici disk: unique kanıtları oraya arşivle, gereksiz scratch'ı
  sil; sırlar dosyada, STATE'e yazılmaz. Streamft proaktif geliştirme durdu.

## Değişen dosyalar (son commit'ler)
- Audit79 paketi (`a92e5ffe`): `data/cava_selfmaint_v476..v479/*`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V476..V479.md`.
- STATE/STORAGE (`d6c853f5` ve sonrası): `STATE.md`,
  `docs/STORAGE_2026-12-24.md` (Round8 arşiv bölümü eklendi).
- Round8 branch (`research/jepa-applied-round8` @ `b1d9a7d0`):
  `docs/JEPA_APPLIED_ROUND8.md`, `research/results/jepa_applied_round8_summary.json`;
  öncesi `2b4169d9`: `docs/JEPA_APPLIED_ROUND8_PREREG.md`,
  `research/jepa_applied_round8_{eval.py,eval_manifest.json,e3_prompt_hashes.json,skill_fallback.py,aggregate.py}`,
  `tests/test_jepa_applied_round8_contracts.py`.
- Audit78 closure (`e8836ed3`): `docs/RESULT_CAVA_AGENT_SELFMAINT_V472..V475.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`,
  `src/atomzero/{agent_bridge,agent_runner,adapter_candidates,chat_human}.py`,
  4 hidden test dosyası.
- Audit78 paketi (`19448952`): `data/cava_selfmaint_v472..v475/*`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V472..V475.md`.
- Round7 branch (`research/jepa-applied-round7` @ `c0757500`):
  `docs/JEPA_APPLIED_ROUND7.md`, `research/results/jepa_applied_round7_summary.json`.
- Round6/product/STATE commit'leri: `131d0f45`, `01a261f8`, `8245a896`,
  `15002cc8`, `e15a4119`, `c0c20c62`; `docs/STORAGE_2026-12-24.md`.

## Test/doğrulama komutları ve son sonuçlar
- Audit79 validate: 4/4 ok (`base_passed: false`, `reference_passed: true`,
  base `d6c853f5`); mirror hidden base->fixed 5F/5P->10P, 6F/6P->12P,
  8F/5P->13P, 5F/5P->10P; targeted 44/126/20/151 = 341 base=fixed.
- Full atom pytest audit78 closure sonrası: **6593 passed in 787.99s
  (0:13:07)** (`tmp/full_tests_after_v475.log`, exit 0); audit77 sonrası 6551;
  audit76 6511; audit75 6471; audit74 6433; audit73 6392.
- Audit78 targeted (main, fix sonrası): 47/78/105/108 = **338 passed in
  104.55s**; hidden base->fixed 5F/6P->11P, 5F/6P->11P, 4F/6P->10P,
  6F/4P->10P; combined targeted 296 base=fixed.
- Audit78 gate: 2/4 PASS, wall 468.9s, completed; v472 FAIL 112.2s,
  v473 PASS 68.4s, v474 PASS 62.5s, v475 FAIL 111.9s; ledger 217/450.
- Audit77 gate: 3/4 PASS, wall 433.5s; hidden 40; targeted 404 passed in 35.00s.
- Round8 aggregate: integrity_ok true; G0-G4 true -> **PASS**; strict G2 gaps
  arith .1398/date .2527/combined .1963; G3 .7482/.2018/.475; G4 rank
  31.9462/energy .9200/cosine .0818; extraction .9981/1.0; summary SHA
  `405c6ece...`; contracts 11 passed in 58.83s (rerun 81.00s).
- Round7 aggregate: integrity_ok true; G0-G4 true -> PASS; strict G2 gaps
  arith .1278/date .1278/combined .1278; summary SHA `f6227de7...`.
- Round6 aggregate: integrity_ok true, G0/G1/G3/G4 true, G2 false -> NO-GO.

## Bilinen hatalar/riskler
- Aktif pod: gates45 (Audit79 gate koşusu; script health/run/destroy yapacak).
  Önceki Round8 sonrası bakiye **$94.21646094311659**; gates45 harcaması
  ~$0.06-0.08 beklenir; koşu sonrası `lium ps` boş + balance doğrulanacak.
- Product gate **NO-GO**; feature default-off; product branch CRLF-pinned
  helper SHA'ları LF checkout'ta kırılır; main'e merge yok.
- Round6 **NO-GO**; Round7 **PASS** (E3); Round8 **PASS** (E4; seed-mean arith
  +.1398, s12 tek başına +.0334; date tüm seed'ler >= .10); E3+E4 tüketildi,
  tuning yok; yeni JEPA dalı taze E5 + seeds 15-17 ister.
- Round8 arşivi doğrulandı; lokal artifact kopyaları (Round6/7/8) hâlâ
  diskte, cleanup adayı.
- Disk: C: ~127GB boş; tmp 10.25GB ve checkpoints 51.2GB temizlik/arşiv adayı.

## Açık sorular
- Audit79 v476-v479'dan kaçı PASS olacak? Hangi model hataları görülecek?
- Sonraki JEPA dalı hangi tek değişiklikle E5 + seeds 15-17'de strict G2'yi
  korur/güçlendirir (arith seed varyansını azaltmak öncelik)?
- Product wiring için yeni gate kapsamı ne olmalı ve ne zaman açılmalı?
- Eski `tmp/` adapter ve checkpoint dosyaları Storage Box'a mı taşınacak?
- Round6/7/8 lokal artifact kopyaları arşiv doğrulandıktan sonra silinsin mi?
