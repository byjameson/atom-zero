# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 09:50.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + JEPA) kanıt
  disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye sokmak.
  Audit78 kapandı: **2/4 PASS**, tally **217/450**. JEPA **Round7 PASS**;
  **Round8 koşuyor** (9/12, bitiş ~10:00; aux non-final same-step JEPA loss,
  E4, seeds 12-14). Product wiring ve Round6 NO-GO; ürün iddiası yok.
  Yerel-only repo: push/PR yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: **`e8836ed3`** (audit78 closure:
  2/4 PASS, tally 217/450, 4 fix + 4 hidden test + 4 RESULT + ledger).
  Öncesi: `1ee5570b` (STATE), `19448952` (audit78 paketi, validate ok x4,
  base `dc82e97b`), `7518cfed` (audit77 closure 3/4 PASS, 215/446),
  `4e5a8bfe` (audit77 paketi), `c0757500` (Round7 branch).
- **Cava audit 78 (v472-v475) kapandı: 2/4 PASS** (wall 468.9s, completed;
  pod gates44 `zesty-hawk-13` destroy 15m ~$0.06; audit dir `...\v472_audit`;
  hidden 11/11/10/10 = **42**; base fail 5/5/4/6 -> fixed tümü pass;
  targeted 47/78/105/108 = **338 passed in 104.55s**; ledger 217/450).
  - v472 FAIL 112.2s (`json.loads(raw, recursion_limit=1000)` TypeError;
    repair no change), v473 PASS 68.4s (RecursionError->RunnerError),
    v474 PASS 62.5s (RecursionError->ValueError), v475 FAIL 111.9s
    (full-function region block rejected + no change).
  - Reference fix'ler product'a uygulandı: `agent_bridge.py`,
    `agent_runner.py`, `adapter_candidates.py`, `chat_human.py`; hidden
    testler `tests/test_*_deep_json_recursion.py` + `..._turkish_dotted_i_fold.py`.
  - **Full atom pytest audit78 closure sonrası koşuyor**
    (`tmp/full_tests_after_v475.log`, beklenen 6551+42=6593); önceki
    audit77 sonrası 6551 passed in 808.13s.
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
- **JEPA Round8 (Candidate A) frozen + koşuda:** worktree
  `...\jepa_applied_round8_wt`, branch `research/jepa-applied-round8` commit
  **`2b4169d9`** (parent `c0757500`); tek frozen değişiklik: intermediate-step
  aux same-step JEPA loss, `jepa_aux_nonfinal_weight=1.0`:
  `jepa_r8 = (sum_valid m_t + sum_valid_nonfinal m_t) / N_valid_steps`
  (non-final valid 2x, final 1x, payda unweighted valid-step; date 1-step
  Round7 ile bitwise aynı; padded hariç; shift yok).
  - E4 manifest SHA `1932c8ea...`, canonical `0d3b9275...`; E3 hashes
    `ded231d2...`; seeds 12,13,14; strict G2 aynen; params
    1,725,952/1,791,872/1,725,952/1,330,304; contracts 11 passed in 58.83s.
  - Pod `atomzero-jepa8` (`cosmic-wolf-92`, 118.42.22.196:20310, RTX4090,
    $0.25/h) CHECK_OK 09:11:04, driver 09:11:08; 09:47'de **9/12 bitti**
    (seed 14 `rolejepa_final` koşuyor), alive=True, ~4-5 dk/koşu, bitiş ~10:00.
    Watcher `jepa8_watch.py`/`jepa8_watch.log`; bitince artifact'lar
    `...\jepa_applied_round8_artifacts`, pod destroy, aggregate ->
    `...\jepa_applied_round8_wt\research\results\jepa_applied_round8_summary.json`.
  - İlk pod da50f908 (105.30.48.146:20031) host SSH timeout -> destroy 09:09.
- **Round6 NO-GO** (G2 false arith -.0139/date +.1870), Round5 PASS,
  Round1-4 NO-GO; product wiring NO-GO (branch `product/jepa-skill-fallback`
  @ `01a261f8`/`8245a896`, default-off, merge yok). Streamft proaktif
  geliştirme duraklatıldı (`e9364c69`); BOINC yok.
- Disk: C: ~131GB boş; tmp ~10.5GB ve checkpoints ~37GB arşiv/temizlik adayı.

## Son yapılanlar (son 10 madde)
- Audit78 closure commit `e8836ed3`: 4 src fix, 4 hidden test dosyası,
  4 RESULT doc, ledger 4 satır (tally 217/450).
- Audit78 gate 2/4 PASS: v473/v474 PASS, v472/v475 FAIL; pod gates44
  destroy 15m ~$0.06; balance $94.29715029131103.
- Audit78 mirror: 42 hidden, targeted 47/78/105/108 (combined 338 passed),
  `v472_audit/REPORT.md`; reference fix'ler uygulandı ve targeted main'de 338.
- Full atom pytest audit78 closure sonrası background'da başlatıldı
  (`tmp/full_tests_after_v475.log`).
- JEPA Round8 9/12: seed 12/13 tamam, seed 14 `rolece_dense` tamam,
  `rolejepa_final` koşuyor (09:47).
- Audit79 aday keşfi read-only subagent başlatıldı (`HEAD 1ee5570b`).
- Audit78 paketi `19448952` (validate ok x4, base dc82e97b); gates44 podu
  09:28'de başlatıldı, setup 09:34, health OK, oturum 09:42 `completed`.
- Full atom pytest audit77 sonrası **6551 passed in 808.13s** (exit 0).
- JEPA Round8 frozen `2b4169d9` (E4 `1932c8ea...`/canonical `0d3b9275...`,
  contracts 11 passed) + pod başlatıldı.
- Audit77 closure `7518cfed`: 3/4 PASS, ledger 215/446; full pytest 6551.

## Sıradaki adımlar
1. Full pytest sonucunu (beklenen ~6593) `tmp/full_tests_after_v475.log`'dan
   doğrula, STATE'e işle; hata varsa fix.
2. JEPA Round8 12 koşuyu izle (dakikada 1 watcher): bitince (~10:00) otomatik
   indirme + destroy + aggregate; sonucu `docs/JEPA_APPLIED_ROUND8.md` + summary
   commit ile `research/jepa-applied-round8` dalına kaydet; E4 tüketilir, tuning
   yok; Storage Box arşivi (`/atomzero-archive/2026-12-24/jepa_applied_round8_artifacts`);
   sonuca göre sonraki JEPA dalı (E5 + seeds 15-17) veya same-step iyileştirme.
3. Audit79 subagent çıktısını incele: 4 aday seç, `v476_audit` build
   (base `e8836ed3`), hidden/probe/reference patch + mirror, `make_package.py`
   v476-v479, validate x4, paket commit, gates45 Lium podu, sonuç + closure
   + full pytest.
4. Product wiring için ayrı gate kapsamı/planı (feature default-off; PASS
   olmadan ürün iddiası yok).
5. Disk temizliği: eski JEPA temp worktree/artifact kopyaları, `tmp/` (~10.5GB)
   ve checkpoints non-keep-list (~37GB); unique olanları Storage Box'a.
6. STATE/CONTINUE_HERE güncel tut; ürün iddiası/ASI yok.

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen SHA yoksa ürün/yetenek iddiası
  yok. FAIL gate'lerde de referans fix ürüne uygulanır, hidden test ayrı
  dosyaya konur, RESULT/ledger güncellenir; PASS olsa da temiz reference fix
  uygulanır; task reuse yok. Frozen eval üzerinde tuning yasak; sonuçlar
  dürüst kaydedilir.
- Gate selector bölgesi sadece fonksiyon gövdesi; body-only selector + net
  contract. Adaylar önceki tüm selector'lara karşı tarandı (legacy `find:` dahil).
- Audit78: v472/v475 FAIL model hatası (geçersiz kwargs / full-function region
  block), gate kusuru değil; referans fix yine uygulandı; task'lar tüketildi.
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
- Audit78 closure (`e8836ed3`): `docs/RESULT_CAVA_AGENT_SELFMAINT_V472..V475.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`,
  `src/atomzero/{agent_bridge,agent_runner,adapter_candidates,chat_human}.py`,
  `tests/test_agent_bridge_load_plan_deep_json_recursion.py`,
  `tests/test_agent_runner_load_packet_deep_json_recursion.py`,
  `tests/test_adapter_candidates_load_json_deep_json_recursion.py`,
  `tests/test_chat_human_tokens_turkish_dotted_i_fold.py`.
- Audit78 paketi (`19448952`): `data/cava_selfmaint_v472..v475/*`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V472..V475.md`.
- Audit77 closure (`7518cfed`): RESULT V468..V471, ledger, 4 src fix, 4 hidden.
- Audit77 paketi (`4e5a8bfe`): `data/cava_selfmaint_v468..v471/*`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V468..V471.md`.
- Round8 branch (`research/jepa-applied-round8` @ `2b4169d9`):
  `docs/JEPA_APPLIED_ROUND8_PREREG.md`,
  `research/jepa_applied_round8_{eval.py,eval_manifest.json,e3_prompt_hashes.json,skill_fallback.py,aggregate.py}`,
  `tests/test_jepa_applied_round8_contracts.py`.
- Round7 branch (`research/jepa-applied-round7` @ `c0757500`):
  `docs/JEPA_APPLIED_ROUND7.md`, `research/results/jepa_applied_round7_summary.json`.
- Round6/product branch ve STATE commit'leri: `131d0f45`, `01a261f8`,
  `8245a896`, `15002cc8`, `e15a4119`, `c0c20c62`; `docs/STORAGE_2026-12-24.md`.

## Test/doğrulama komutları ve son sonuçlar
- Audit78 targeted (main, fix sonrası): 47/78/105/108 = **338 passed in
  104.55s**; hidden base->fixed: 5F/6P->11P, 5F/6P->11P, 4F/6P->10P,
  6F/4P->10P; combined targeted 296 base=fixed.
- Audit78 gate: 2/4 PASS, wall 468.9s, completed; v472 FAIL 112.2s,
  v473 PASS 68.4s, v474 PASS 62.5s, v475 FAIL 111.9s; ledger 217/450.
- Full atom pytest audit78 closure sonrası: **koşuyor** (`tmp/full_tests_after_v475.log`).
- Full atom pytest audit77 closure sonrası: **6551 passed in 808.13s
  (0:13:28)**; audit76 sonrası 6511; audit75 6471; audit74 6433; audit73 6392.
- Audit77 gate: 3/4 PASS, wall 433.5s; hidden 40; targeted 404 passed in 35.00s.
- Round8 contracts: **11 passed in 58.83s** (rerun 81.00s); E4 manifest
  `1932c8ea...`, canonical `0d3b9275...`; E3 hashes `ded231d2...`; regen
  byte-identical; overlaps all 0.
- Round7 aggregate: integrity_ok true; G0-G4 true -> PASS; strict G2 gaps
  arith .1278/date .1278/combined .1278; G3 .7231/.1454/.4343; G4 rank
  33.0861/energy .9234/cosine .0787; extraction 1.0/1.0; summary SHA
  `f6227de7...`.
- Round6 aggregate: integrity_ok true, G0/G1/G3/G4 true, G2 false -> NO-GO.

## Bilinen hatalar/riskler
- Aktif pod: yalnız `atomzero-jepa8` (`cosmic-wolf-92`, 118.42.22.196:20310,
  RTX 4090, $0.25/h; 9/12); gates44 destroy edildi. Bakiye gates44 sonrası
  **$94.29715029131103**.
- İlk jepa8 podu (`da50f908`) host SSH timeout yaptı, destroy 09:09 (~$0.04).
- Product gate **NO-GO**; feature default-off; product branch CRLF-pinned
  helper SHA'ları LF checkout'ta kırılır; main'e merge yok.
- Round6 **NO-GO**; Round7 **PASS** (strict G2 fresh E3); Round8 aux loss
  sonucu belirsiz (arith gap fragile ~+.06 pooled); E4 tüketilecek, tuning yok.
- Round8 artifact'ları henüz inmedi; Storage Box Round8 arşivi yok.
- Disk: C: ~131GB boş; tmp ~10.5GB ve checkpoints ~37GB temizlik/arşiv adayı.

## Açık sorular
- Audit78 full pytest sonucu kaç test? (beklenen 6593)
- Round8 (aux non-final same-step JEPA loss, E4, seeds 12-14) strict G2'yi
  geçebilir mi; arith gap kalıcı olarak ≥ .10'a taşınabilir mi?
- Round8 sonrası JEPA dalı: mimari/hedef değişikliği mi, daha fazla veri mi?
- Audit79 için hangi 4 aday seçilecek; v476-v479 pass oranı ne olur?
- Product wiring için yeni gate kapsamı ne olmalı ve ne zaman açılmalı?
- Eski `tmp/` adapter ve checkpoint dosyaları Storage Box'a mı taşınacak?
