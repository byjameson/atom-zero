# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 10:40.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + JEPA) kanıt disipliniyle
  sürekli geliştirmek; dalları birbirini besleyen döngüye sokmak. Audit78 kapandı:
  **2/4 PASS**, tally **217/450**; full pytest **6593 passed**. JEPA **Round7+Round8
  PASS** (E3+E4 strict G2); **Round9 frozen (`d08a5330`) + pod koşuyor** (E5, seeds
  15-17, aux weight 2.0). **Audit79 (v476-v479) gates45 koşuyor.** Product wiring/
  Round6 NO-GO; ürün iddiası yok; local-only repo, push yok.

## Mevcut durum
- Main (`agent/dev`) son commit: **`4bd65eac`** (STATE/STORAGE Round8 arşiv +
  audit79 paketi/gates45). Öncesi: `a92e5ffe` (audit79 paketi v476-v479, validate
  ok x4, base `d6c853f5`), `d6c853f5` (STATE full pytest 6593), `e8836ed3`
  (audit78 closure 2/4 PASS, 217/450), `1ee5570b` (STATE), `19448952` (audit78
  paketi), `7518cfed` (audit77 closure), `c0757500` (Round7 branch).
- **Cava audit 79 (v476-v479):** audit dir `...\v476_audit`; base `d6c853f5`;
  hidden 10/12/13/10 = **45** (base fail 5/6/8/5 -> fixed tümü pass); targeted
  44/126/20/151 = **341 passed** base=fixed; validate ok x4; paket `a92e5ffe`.
  gates45 pod (`atomzero-gates45` / `eager-eagle-e4`, 105.30.48.146:20031,
  RTX4090): health OK 10:36:34; oturum `tmp\unattended_v476_479.log/.json`
  koşuyor; script pod destroy + ps/balance doğrulayacak.
  - v476 `doc_ingest._HTMLBlocks.handle_data` skip-title leak (144:151)
  - v477 `answerability._score_entropy` large finite overflow (112:118)
  - v478 `ml_safety.ModerationHead._embed` non-finite validation (70:73)
  - v479 `briefing._weekly_report_line` malformed task_counts (1519:1519)
- **Cava audit 78 (v472-v475) kapandı: 2/4 PASS** (wall 468.9s; pod gates44
  destroy 15m ~$0.06; hidden 42; targeted 47/78/105/108 = 338 passed; ledger
  217/450). v472/v475 FAIL model hatası, v473/v474 PASS; 4 fix + 4 hidden test
  product'a uygulandı (`e8836ed3`).
  - **Full atom pytest audit78 closure sonrası: 6593 passed in 787.99s
    (0:13:07)** (`tmp/full_tests_after_v475.log`, exit 0).
- **Cava audit 77 (v468-v471) kapandı: 3/4 PASS** (wall 433.5s; hidden 40;
  targeted 197/100/38/69 = 404 in 35.00s).
- **JEPA Round7 PASS** (`c0757500`; E3 seeds 9-11; G0-G4 true; strict G2
  gaps arith +.1278/date +.1278; summary SHA `f6227de7...`; Storage Box arşivi
  tamam 39 dosya/158,651,873 bayt). E3 tüketildi.
- **JEPA Round8 PASS** (`research/jepa-applied-round8` head **`b1d9a7d0`**,
  parent `2b4169d9`; worktree `...\jepa_applied_round8_wt`). Tek değişiklik:
  intermediate-step aux same-step JEPA loss `jepa_aux_nonfinal_weight=1.0`.
  E4 manifest `1932c8ea...`, canonical `0d3b9275...`; seeds 12-14.
  - G0-G4 true; strict G2 gaps arith **+.1398**, date **+.2527**, combined
    .1963; ceiling yok; rolejepa_final .8028/.8870, rolece_final .6630/.6343,
    dense .7222/.6472, tokenlm .0546/.6852; extraction .9981/1.0; G4 rank
    31.9462/energy .9200/cosine .0818; summary SHA `405c6ece...`.
  - 12/12 koşu driver 09:11:08-09:56:30; pod destroy 10:00:18 (50m ~$0.21);
    balance $94.21646094311659. Storage Box arşivi doğrulandı:
    `/atomzero-archive/2026-12-24/jepa_applied_round8_artifacts` 39 dosya
    158,676,957 bayt `ok:true` 10:06:02; STORAGE doc güncellendi; lokal kopya
    duruyor. E4 tüketildi.
- **JEPA Round9 frozen + koşuyor** (`research/jepa-applied-round9` commit
  **`d08a5330`**, parent `b1d9a7d0`; worktree `...\jepa_applied_round9_wt`).
  Tek frozen değişiklik vs Round8: aux non-final same-step JEPA loss weight
  **1.0 -> 2.0** (`jepa_aux_nonfinal_weight=2.0`):
  `jepa_r9 = (sum_valid m_t + 2.0 * sum_valid_nonfinal m_t) / N_valid_steps`
  (non-final ağırlık 3x, final 1x, unweighted payda; date 1-step Round8 ile
  bitwise aynı; padded hariç; shift yok).
  - E5 split `skills_v24_applied_round9_eval_v1`, seed `20261228`, 720 satır;
    E5 manifest SHA `77e60057...`, canonical `a4a8729a...`; E4 prompt-hash
    referansı `jepa_applied_round9_e4_prompt_hashes.json` SHA `0107f554...`;
    overlap tümü 0 (source/aug/legacy/E1-E4).
  - Seeds **15,16,17**; strict G2 aynen; params unchanged; contracts **11
    passed in 60.89s**; frozen file SHAs prereg'de.
  - Pod `atomzero-jepa9` (script `run_jepa9.ps1` background; bundle `jepa9.tar`
    5.58MB, `jepa9_bundle/`; watcher `jepa9_watch.py`/`jepa9_watch.log`)
    başlatıldı; 12 koşu ~50 dk sürecek; bitince indirir, pod destroy, aggregate
    -> `...\jepa_applied_round9_wt\research\results\jepa_applied_round9_summary.json`.
- **Audit79 aday keşfi tamamlandı:** 8 adaydan 4'ü seçildi; yedek:
  conversation_memory._tokens, chat_human._task_label,
  self_improve._load_signals, doc_memory.format_citation.
- **Round6 NO-GO**; product wiring NO-GO (`product/jepa-skill-fallback` @
  `01a261f8`/`8245a896`, default-off, merge yok); Streamft proaktif durdu;
  BOINC yok. Disk: C: ~127GB boş; tmp 10.25GB, checkpoints 51.2GB aday.

## Son yapılanlar (son 10 madde)
- Round9 frozen commit `d08a5330` (aux weight 2.0, fresh E5, seeds 15-17,
  contracts 11 passed/60.89s) + jepa9 podu ve watcher başlatıldı.
- Audit79 gates45 health OK 10:36:34; gate oturumu koşuyor (`v476-v479`).
- Round9 E5 eval/ref üretildi ve doğrulandı: manifest `77e60057...`,
  canonical `a4a8729a...`, E4 ref `0107f554...`, overlap 0.
- STATE/STORAGE `4bd65eac`: Round8 arşivi doğrulandı (39 dosya, 158,676,957
  bayt, `ok:true` 10:06:02); STATE 200 satır.
- Audit79 paketi `a92e5ffe` (validate ok x4, mirror hidden 45, targeted 341).
- Round8 doc+summary `b1d9a7d0`; pod destroy 10:00:18 (~$0.21); balance
  $94.21646094311659.
- Full atom pytest audit78 closure sonrası **6593 passed in 787.99s**.
- Audit78 closure `e8836ed3`: 4 fix + 4 hidden test + 4 RESULT; ledger 217/450.
- JEPA Round8 PASS: G0-G4 true, strict G2 arith +.1398/date +.2527.
- Audit78 gate 2/4 PASS; pod gates44 destroy 15m ~$0.06.

## Sıradaki adımlar
1. Audit79 gates45 koşusunu izle (`tmp\unattended_v476_479.log/.json`):
   bitince pod destroy + `lium ps`/balance doğrula, v476-v479 sonuçlarını
   incele; reference fix'leri main'e uygula, hidden testleri ayrı dosyalara
   kopyala, targeted + RESULT V476..V479 + ledger 4 satır + closure commit,
   ardından full pytest; `v476_audit/test_summary.json` -> REPORT.md.
2. JEPA Round9 12 koşuyu izle (`jepa9_watch.log`, dakikada 1 status): bitince
   (~11:35) otomatik indirme+destroy+aggregate; sonucu
   `docs/JEPA_APPLIED_ROUND9.md` + summary commit `research/jepa-applied-round9`
   dalına kaydet; E5 tüketilir, tuning yok; Storage Box arşivi; E5 sonucuna göre
   sonraki JEPA dalı (taze E6 + seeds 18-20 veya iyileştirme).
3. Closure sonrası STATE güncelle; sonraki audit (Audit80) için yeni aday
   keşfi (kalan 4 aday + yeni tarama).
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
  (doc_ingest, answerability, ml_safety, briefing); selector/slug çakışması 0;
  yeni hata sınıfları tercih edildi.
- Audit78: v472/v475 FAIL model hatası (geçersiz kwargs / full-function region
  block), gate kusuru değil; referans fix yine uygulandı; task'lar tüketildi.
- Round8 PASS (E4) sonrası Round9 tek değişiklik aux non-final weight 2.0;
  date loss değişmez; strict G2 aynen; E5 taze (E1-E4 dışlamalı); E3+E4 tüketildi.
- Product gate: E1 manifest/gate/helper SHA'ları donduruldu; G4 iki dürüst
  nedenle false -> **NO-GO**; feature default-off; product branch merge yok.
- Lium koşuları: gate'ler `cava_14b_server.py` 4-bit nf4 + SSH forward 18001;
  JEPA pod `tokenizers==0.23.3` pinli + `research/skill_v24_router.py` bundle'da.
  Her batch sonrası pod rm, `lium ps` + balance doğrula.
- `data/` gitignored -> gate paketleri `git add -f`; ilgisiz untracked dosyalar
  stage edilmez. Subagent'lar parent modeli miras alır (model override yok).
- Storage Box = harici disk: unique kanıtları arşivle, gereksiz scratch'ı sil;
  sırlar dosyada, STATE'e yazılmaz. Streamft proaktif geliştirme durdu.

## Değişen dosyalar (son commit'ler)
- Round9 branch (`research/jepa-applied-round9` @ `d08a5330`):
  `docs/JEPA_APPLIED_ROUND9_PREREG.md`,
  `research/jepa_applied_round9_{eval.py,eval_manifest.json,e4_prompt_hashes.json,skill_fallback.py,aggregate.py}`,
  `tests/test_jepa_applied_round9_contracts.py`.
- Audit79 paketi (`a92e5ffe`): `data/cava_selfmaint_v476..v479/*`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V476..V479.md`.
- STATE/STORAGE (`4bd65eac`): `STATE.md`, `docs/STORAGE_2026-12-24.md`.
- Round8 branch (`research/jepa-applied-round8` @ `b1d9a7d0`):
  `docs/JEPA_APPLIED_ROUND8.md`, `research/results/jepa_applied_round8_summary.json`;
  öncesi `2b4169d9`: prereg + round8 eval/fallback/aggregate/contracts.
- Audit78 closure (`e8836ed3`) + paket (`19448952`): v472-v475.
- Audit77 closure (`7518cfed`) + paket (`4e5a8bfe`): v468-v471.
- Round7 (`c0757500`), Round6 (`131d0f45`), product (`01a261f8`/`8245a896`).

## Test/doğrulama komutları ve son sonuçlar
- Round9 contracts: **11 passed in 60.89s**; E5 manifest regen byte-identical
  `77e60057...` / canonical `a4a8729a...`; deterministic 0/720 handled,
  0 route mismatches; overlaps all 0.
- Audit79 validate: 4/4 ok (`base_passed: false`, `reference_passed: true`,
  base `d6c853f5`); mirror hidden base->fixed 5F/5P->10P, 6F/6P->12P,
  8F/5P->13P, 5F/5P->10P; targeted 44/126/20/151 = 341 base=fixed.
- Full atom pytest audit78 closure sonrası: **6593 passed in 787.99s
  (0:13:07)** (`tmp/full_tests_after_v475.log`, exit 0); audit77 sonrası 6551;
  audit76 6511; audit75 6471; audit74 6433; audit73 6392.
- Audit78 targeted (main, fix sonrası): 47/78/105/108 = **338 passed in
  104.55s**; Audit77: 404 passed in 35.00s; hidden 40.
- Audit78 gate: 2/4 PASS, wall 468.9s; v472 FAIL 112.2s, v473 PASS 68.4s,
  v474 PASS 62.5s, v475 FAIL 111.9s; ledger 217/450.
- Round8 aggregate: G0-G4 true -> **PASS**; strict G2 gaps .1398/.2527/
  combined .1963; summary SHA `405c6ece...`; contracts 11 passed in 58.83s.
- Round7 aggregate: G0-G4 true -> PASS; strict G2 gaps .1278/.1278/.1278;
  summary SHA `f6227de7...`.
- Round6 aggregate: G0/G1/G3/G4 true, G2 false -> NO-GO.

## Bilinen hatalar/riskler
- Aktif podlar: `atomzero-gates45` (Audit79 gate koşusu; script destroy edecek)
  ve `atomzero-jepa9` (Round9, watcher destroy edecek); ikisi de bitince
  `lium ps` boş + balance doğrulanacak. Önceki bakiye **$94.21646094311659**.
- Product gate **NO-GO**; feature default-off; product branch CRLF-pinned
  helper SHA'ları LF checkout'ta kırılır; main'e merge yok.
- Round6 **NO-GO**; Round7 **PASS** (E3); Round8 **PASS** (E4; arith s12
  +.0334 tek başına .10 altı, mean +.1398); E3+E4 tüketildi. Round9 E5 +
  seeds 15-17 koşuyor; sonuç belirsiz, tuning yok.
- Round8 arşivi doğrulandı; Round6/7/8 lokal artifact kopyaları cleanup adayı.
- Disk: C: ~127GB boş; tmp 10.25GB ve checkpoints 51.2GB temizlik/arşiv adayı.

## Açık sorular
- Audit79 v476-v479'dan kaçı PASS olacak? Hangi model hataları görülecek?
- Round9 (aux weight 2.0, E5, seeds 15-17) strict G2'yi geçer mi; arith seed
  varyansı azalır mı?
- E5 sonrası JEPA dalı: ağırlık ablasyonu mu, mimari/hedef değişikliği mi?
- Product wiring için yeni gate kapsamı ne olmalı ve ne zaman açılmalı?
- Eski `tmp/` adapter ve checkpoint dosyaları Storage Box'a mı taşınacak?
