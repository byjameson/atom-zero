# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 09:31.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + JEPA) kanıt
  disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye sokmak.
  **JEPA Round7 PASS**, **Round8 koşuyor** (aux non-final same-step JEPA loss,
  E4, seeds 12-14; 4/12). Audit77 kapandı: **3/4 PASS**, tally **215/446**.
  Audit78 (v472-v475) paketi hazır, gates44 koşuyor. Product wiring ve Round6
  NO-GO; ürün iddiası yok. Yerel-only repo: push/PR yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: **`19448952`** (audit78 paketi
  v472-v475, validate ok x4, base `dc82e97b`). Öncesi: `7518cfed` (audit77
  closure 3/4 PASS, tally 215/446), `4e5a8bfe` (audit77 paketi), `dc82e97b`
  (STATE audit77), `15002cc8` (STATE Round8), `e15a4119` (STATE 6511),
  `811c5b68` (audit76 closure 0/4 PASS, 212/442), `c0757500` (Round7 branch).
- **Cava audit 77 (v468-v471) kapandı: 3/4 PASS** (wall 433.5s, completed;
  pod gates43 `noble-eagle-ec` destroy 14m ~$0.05; audit dir `...\v468_audit`;
  hidden 9/11/10/10 = **40**; base fail 4/6/5/5 -> fixed tümü pass; targeted
  197/100/38/69, combined unique **404 passed in 35.00s**).
  - v468/469/470 PASS (91.5/78.4/70.1s: import_jsonl source, collect_evidence
    BOM+deep JSON, curiosity_items nonfinite limit), v471 FAIL 90.9s
    (`_normalized` dotted I; full-function region block); targeted 404.
  - **Full atom pytest audit77 closure sonrası: 6551 passed in 808.13s
    (0:13:28)** (`tmp/full_tests_after_v471.log`, exit 0); önceki 6511.
- **Cava audit 78 (v472-v475) koşuda/hazır:** audit dir `...\v472_audit`,
  base `dc82e97b`, hidden 11/11/10/10 = **42**, base fail 5/5/4/6 -> fixed
  tümü pass; validate ok x4; paket `19448952`; gates44 podu başlatıldı
  (setup/health; log `tmp\unattended_v472_475.log/.json`); mirror run_tests
  sürüyor (`v472_audit/test_summary.json`).
  - v472 `agent_bridge._load_plan`, v473 `agent_runner._load_packet`, v474
    `adapter_candidates._load_json` deep JSON; v475 `chat_human._tokens`
    Turkish dotted I + non-str.
- **JEPA Round7 (same-step teacher) kapandı: PASS** (branch head `c0757500`);
  fresh E3 seeds 9-11; G0-G4 true; strict G2 gaps arith +.1278, date +.1278,
  combined .1278; rolejepa_final .7722/.8806, rolece_final .6444/.7528,
  dense .6713/.7305, tokenlm .0491/.7352; extraction 1.0/1.0; G4 rank
  33.0861/energy .9234/cosine .0787; summary SHA `f6227de7...`; pod destroy
  08:25:57 (1.8h ~$0.40); Storage Box arşivi tamam (39 dosya, 158,651,873
  bayt, `ARCHIVE_EXIT=0` 08:31:36). E3 tüketildi.
- **JEPA Round8 (Candidate A) frozen + koşuda:** worktree
  `...\jepa_applied_round8_wt`, branch `research/jepa-applied-round8` commit
  **`2b4169d9`** (parent `c0757500`); tek frozen değişiklik: intermediate-step
  aux same-step JEPA loss, `jepa_aux_nonfinal_weight=1.0`:
  `jepa_r8 = (sum_valid m_t + sum_valid_nonfinal m_t) / N_valid_steps`
  (non-final valid 2x, final 1x, payda unweighted valid-step; date 1-step
  Round7 ile bitwise aynı; padded hariç; shift yok).
  - E4 manifest SHA `1932c8ea7fd5935607ba566c3cae2ce93ee6976e08fd28bd5840a53909253738`,
    canonical `0d3b92755010744492c09267fb5f1fd4d500d982e79e5d2e8e1a2b29eedaf008`;
    E3 hashes `ded231d2...`; seeds 12,13,14; strict G2 aynen; params
    1,725,952/1,791,872/1,725,952/1,330,304; contracts **11 passed in 58.83s**
    (rerun 81.00s); E4 regen byte-identical, zero overlap source/aug/E1-3.
  - İlk pod da50f908 (105.30.48.146:20031) host SSH timeout (audit unknown)
    -> destroy 09:09 (~$0.04). Yeni pod 2ec80ad3 (118.42.22.196:20310,
    cosmic-wolf-92, $0.25/h) CHECK_OK 09:11:04, driver 09:11:08; 09:26'da
    **4/12 bitti** (seed 12 tamam), seed 13 rolece_dense; alive=True,
    ~4-5 dk/koşu (bitiş ~10:00); watcher -> artifacts + aggregate.
- **Round6 NO-GO** (G2 false arith -.0139/date +.1870), Round5 PASS, Round1-4
  NO-GO; product wiring NO-GO (branch `product/jepa-skill-fallback` @
  `01a261f8`/`8245a896`, feature default-off, merge yok). Storage Box arşivi
  Round6+product+Round7 tamam (`docs/STORAGE_2026-12-24.md`). Streamft
  proaktif geliştirme duraklatıldı (`e9364c69`); C: 131GB boş; BOINC yok.

## Son yapılanlar (son 10 madde)
- Full atom pytest audit77 sonrası **6551 passed in 808.13s** (exit 0).
- Audit78 paketi `19448952` (validate ok x4, base dc82e97b) + gates44 podu
  başlatıldı; hidden base testleri doğrulandı (42 hidden).
- Audit77 closure `7518cfed`: 3/4 PASS (v468/v469/v470), ledger 212/442 ->
  **215/446**, 3 fix + 4 RESULT + 4 hidden test dosyası; targeted 404.
- Audit77 gates43: v468/v469/v470 PASS, v471 FAIL; wall 433.5s; destroy ($0.05).
- JEPA Round8 koşuyor: 4/12 koşu bitti (seed 12 tamam), seed 13
  `rolece_dense`; yeni pod 118.42.22.196:20310 stable.
- JEPA Round8 pod host sorunu: ilk pod erişilemez oldu -> destroy (~$0.04);
  yeni pod `CHECK_OK` 09:11:04, driver 09:11:08 (~4-5 dk/koşu).
- JEPA Round8 frozen `2b4169d9` (E4 `1932c8ea...`/canonical `0d3b9275...`,
  contracts 11 passed) + pod başlatıldı.
- Audit77 mirror: 40 hidden, targeted 364, `v468_audit/REPORT.md`; paket
  `4e5a8bfe` validate ok x4 (base e15a4119).
- Full atom pytest audit76 sonrası **6511 passed in 800.97s** (exit 0).
- JEPA Round7 PASS (`c0757500`): G0-G4 true, strict G2 +.1278/+.1278;
  12/12 koşu; pod destroy (~$0.40); Storage Box arşivi tamam (39 dosya).

## Sıradaki adımlar
1. Audit78 gates44 koşusunu izle (`tmp\unattended_v472_475.log`): bitince
   pod destroy/balance doğrula, sonuçları yaz, reference fix'leri uygula,
   hidden testleri ayrı dosyalara kopyala, targeted + RESULT + ledger
   (215/446 -> 4 satır) + closure commit, ardından full pytest; mirror
   `v472_audit/test_summary.json` sonucunu REPORT.md'ye işle.
2. JEPA Round8 12 koşuyu izle (`jepa8_watch.log`; dakikada 1 status): bitince
   (~10:00) otomatik indirme+destroy+aggregate; sonucu
   `docs/JEPA_APPLIED_ROUND8.md` + summary commit ile kaydet; E4 tüketilir,
   tuning yok; sonuca göre sonraki JEPA dalı (E5) veya same-step iyileştirme.
3. Audit79 aday keşfi (yeni subagent taraması; tüm önceki selector/slug
   çakışmaları kontrol edilerek), yeni audit dir + paket + validate + Lium
   gate + closure + full pytest.
4. Product wiring için ayrı gate kapsamı/planı (feature default-off; PASS
   olmadan ürün iddiası yok).
5. Disk temizliği: eski JEPA temp worktree/artifact kopyaları, `tmp/` (~10.5GB)
   ve checkpoints non-keep-list (~37GB) adayları; unique olanları Storage Box'a.
6. STATE/CONTINUE_HERE güncel tut; ürün iddiası/ASI yok.

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen SHA yoksa ürün/yetenek iddiası
  yok. FAIL gate'lerde de referans fix ürüne uygulanır, hidden test ayrı
  dosyaya konur, RESULT/ledger güncellenir; PASS olsa da temiz reference fix
  uygulanır; task reuse yok. Frozen eval üzerinde tuning yasak; sonuçlar
  dürüst kaydedilir.
- Gate selector bölgesi sadece fonksiyon gövdesi; body-only selector + net
  contract. Adaylar önceki tüm selector'lara karşı tarandı (legacy `find:` dahil).
- Round7 PASS (same-step teacher, E3) sonrası Round8 tek değişiklik aux
  non-final same-step JEPA weight 1.0; date loss değişmez; strict G2 aynen;
  E4 taze; E3 tüketildi.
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
- Audit78 paketi (`19448952`): `data/cava_selfmaint_v472..v475/*`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V472..V475.md`.
- Audit77 closure (`7518cfed`): `docs/RESULT_CAVA_AGENT_SELFMAINT_V468..V471.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`,
  `src/atomzero/{doc_memory,aisc_spec,curiosity,claims}.py`,
  `tests/test_doc_memory_import_jsonl_falsy_source_coercion.py`,
  `tests/test_aisc_spec_collect_evidence_bom_deep_json_recursion.py`,
  `tests/test_curiosity_items_nonfinite_limit_overflow.py`,
  `tests/test_claims_normalized_turkish_dotted_i_fold.py`.
- Audit77 paketi (`4e5a8bfe`): `data/cava_selfmaint_v468..v471/*`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V468..V471.md`.
- Round8 branch (`research/jepa-applied-round8` @ `2b4169d9`):
  `docs/JEPA_APPLIED_ROUND8_PREREG.md`,
  `research/jepa_applied_round8_{eval.py,eval_manifest.json,e3_prompt_hashes.json,skill_fallback.py,aggregate.py}`,
  `tests/test_jepa_applied_round8_contracts.py`.
- Audit76 closure (`811c5b68`) + paketi (`9f167301`): v464-v467 RESULT/fix/
  hidden ve `data/cava_selfmaint_v464..v467/*`.
- Round7 branch (`research/jepa-applied-round7` @ `c0757500`):
  `docs/JEPA_APPLIED_ROUND7.md`, `research/results/jepa_applied_round7_summary.json`,
  `docs/JEPA_APPLIED_ROUND7_PREREG.md`, round7 scripts/tests.
- Round6 branch (`jepa-applied-round6` @ `131d0f45`); product branch
  (`product/jepa-skill-fallback` @ `01a261f8`/`8245a896`); STATE
  `15002cc8`, `e15a4119`, `c0c20c62`; `docs/STORAGE_2026-12-24.md`.

## Test/doğrulama komutları ve son sonuçlar
- Audit77 targeted (main, fix sonrası): 197/100/38/69, combined unique
  **404 passed in 35.00s**; gate v468/v469/v470 PASS, v471 FAIL; hidden
  9/11/10/10=40; ledger 215/446.
- Audit77 validate x4 ok (base `e15a4119`); hidden base->fixed:
  4F/5P->9P, 6F/5P->11P, 5F/5P->10P, 5F/5P->10P; targeted 188/89/28/59,
  combined **364 passed** base=fixed.
- Full atom pytest audit77 closure sonrası: **6551 passed in 808.13s
  (0:13:28)**, exit 0 (`tmp/full_tests_after_v471.log`); audit76 sonrası
  **6511 passed in 800.97s**; audit75 sonrası 6471; audit74 6433; audit73 6392.
- Audit78 validate x4 ok (base `dc82e97b`); hidden base->fixed:
  5F/6P->11P, 5F/6P->11P, 4F/6P->10P, 6F/4P->10P; mirror run_tests sürüyor.
- Round8 contracts: **11 passed in 58.83s** (rerun 81.00s); E4 manifest
  `1932c8ea...`, canonical `0d3b9275...`; E3 hashes `ded231d2...`; regen
  byte-identical; overlaps all 0.
- Round7 aggregate: integrity_ok true; G0-G4 true -> PASS; strict G2 gaps
  arith .1278/date .1278/combined .1278; G3 .7231/.1454/.4343; G4 rank
  33.0861/energy .9234/cosine .0787; extraction 1.0/1.0; summary SHA
  `f6227de7...`; contracts 10 passed in 58.18s.
- Audit76 targeted (main): 95/205/193/49, combined 542 passed in 30.37s;
  gate 0/4 PASS; hidden 40; ledger 212/442.
- Round6 aggregate: integrity_ok true, G0/G1/G3/G4 true, G2 false -> NO-GO.

## Bilinen hatalar/riskler
- Aktif podlar: `atomzero-jepa8` (`cosmic-wolf-92`, 118.42.22.196:20310,
  RTX 4090, $0.25/h; driver 09:11:08, 4/12) ve `atomzero-gates44` (Audit78
  gate koşusu, setup/health); ikisi de watcher/script tarafından destroy
  edilecek. Bakiye gates43 sonrası **$94.4814558511027** (yeni pod harcamaları
  hariç).
- İlk jepa8 podu (`da50f908`, 105.30.48.146:20031) host SSH timeout yaptı,
  `lium audit` "unknown" kaydetti; 09:09'da destroy edildi (~$0.04) ve yeni
  podla Round8 baştan başladı.
- Audit78 gate sonuçları henüz yok; gates44 setup ~5-9 dk sürebilir.
- Product gate **NO-GO**; feature default-off; product branch CRLF-pinned
  helper SHA'ları LF checkout'ta kırılır; main'e merge yok.
- Round6 **NO-GO**; Round7 **PASS** (strict G2 fresh E3); Round8 aux loss
  sonucu belirsiz (arith gap fragile ~+.06 pooled); E4 tüketilecek, tuning yok.
- Storage Box arşivi (Round6+product+Round7) doğrulandı; lokal artifact
  kopyaları hâlâ yerinde (Round8 artifact'ları henüz yok).
- Disk: C: 131GB boş; tmp ~10.5GB ve checkpoints ~37GB temizlik/arşiv adayı.

## Açık sorular
- Audit78 v472-v475'ten kaçı PASS olacak?
- Round8 (aux non-final same-step JEPA loss, E4, seeds 12-14) strict G2'yi
  geçebilir mi; arith gap kalıcı olarak ≥ .10'a taşınabilir mi?
- Round8 sonrası JEPA dalı: mimari/hedef değişikliği mi, daha fazla veri mi?
- Product wiring için yeni gate kapsamı ne olmalı ve ne zaman açılmalı?
- Eski `tmp/` adapter ve checkpoint dosyaları Storage Box'a mı taşınacak?
