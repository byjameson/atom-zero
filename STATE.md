# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 10:48.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + JEPA) kanıt disipliniyle
  sürekli geliştirmek; dalları birbirini besleyen döngüye sokmak. Audit79 kapandı:
  **2/4 PASS**, tally **219/454**; full pytest **koşuyor** (beklenen 6638). JEPA
  **Round7+Round8 PASS** (E3+E4 strict G2); **Round9 koşuyor** (E5, seeds 15-17,
  aux weight 2.0). Audit80 aday keşfi (subagent) sürüyor. Product wiring/Round6
  NO-GO; ürün iddiası yok; local-only repo, push yok.

## Mevcut durum
- Main (`agent/dev`) son commit: **`2f49e41a`** (audit79 closure: v476-v479
  2/4 PASS, tally 219/454, 4 fix + 4 hidden test + 4 RESULT + ledger).
  Öncesi: `6ab079fd` (STATE Round9 frozen/pods), `4bd65eac` (STATE/STORAGE
  Round8 arşiv), `a92e5ffe` (audit79 paketi v476-v479, validate ok x4, base
  `d6c853f5`), `d6c853f5`, `e8836ed3` (audit78 closure 2/4 PASS, 217/450),
  `19448952` (audit78 paketi), `7518cfed` (audit77 closure 3/4 PASS, 215/446).
- **Cava audit 79 (v476-v479) kapandı: 2/4 PASS** (wall 384.5s, completed;
  pod gates45 `atomzero-gates45`/`eager-eagle-e4` destroy 21m ~$0.09;
  balance **$94.1290337306166**; audit dir `...\v476_audit`; hidden 45
  (10/12/13/10); base fail 5/6/8/5 -> fixed tümü pass; mirror targeted
  44/126/20/151 = 341 base=fixed).
  - v476 **PASS** 68.6s (91.0s): `doc_ingest._HTMLBlocks.handle_data` skip
    check first; 2 calls/1 edit/diff18/errors none.
  - v477 **FAIL** 70.6s (95.9s): model filtered non-numeric scores + local
    normalized_entropy but left raw `sum()` overflow; repair `edit produced
    no change`; 3 calls/2 edits/diff21.
  - v478 **FAIL** 75.7s (100.7s): model added empty-batch + finite/numeric
    all() guard but empty inner vector `[[]]` passes (`all(())` True); repair
    `edit produced no change`; 4 calls/2 edits/diff20.
  - v479 **PASS** 63.8s (86.4s): model added `isinstance(counts, dict)` guard;
    2 calls/1 edit/diff13/errors none.
  - Reference fix'ler product'a uygulandı: `doc_ingest.py`, `answerability.py`,
    `ml_safety.py`, `briefing.py`; hidden testler
    `tests/test_doc_ingest_html_handle_data_skip_title_leak.py`,
    `tests/test_answerability_score_entropy_large_finite_overflow.py`,
    `tests/test_ml_safety_moderation_embed_nonfinite_validation.py`,
    `tests/test_briefing_weekly_report_line_task_counts_mapping.py`.
  - Main targeted (fix sonrası): 54/138/33/161 = **386 passed in 39.88s**.
  - **Full atom pytest audit79 closure sonrası koşuyor**
    (`tmp/full_tests_after_v479.log`, beklenen 6593+45=6638).
- **Cava audit 78 (v472-v475) 2/4 PASS** (hidden 42; targeted 338; ledger
  217/450; full pytest sonrası **6593 passed in 787.99s**) ve **audit 77
  (v468-v471) 3/4 PASS** (hidden 40; targeted 404 in 35.00s).
- **JEPA Round7 PASS** (`c0757500`; E3 seeds 9-11; G0-G4 true; strict G2
  +.1278/.1278; summary `f6227de7...`; arşiv 39 dosya). E3 tüketildi.
- **JEPA Round8 PASS** (`research/jepa-applied-round8` head **`b1d9a7d0`**;
  aux non-final weight 1.0; E4 `1932c8ea...`/canonical `0d3b9275...`; seeds 12-14;
  G0-G4 true; strict G2 arith **+.1398**, date **+.2527**, combined .1963;
  rolejepa .8028/.8870, rolece_final .6630/.6343, dense .7222/.6472,
  tokenlm .0546/.6852; extraction .9981/1.0; G4 rank 31.9462/energy .9200/
  cosine .0818; summary `405c6ece...`; pod destroy 10:00:18 (50m ~$0.21);
  Storage Box arşivi 39 dosya/158,676,957 bayt `ok:true` 10:06:02). E4 tüketildi.
- **JEPA Round9 frozen + koşuyor** (`research/jepa-applied-round9` commit
  **`d08a5330`**, parent `b1d9a7d0`; worktree `...\jepa_applied_round9_wt`).
  Tek frozen değişiklik vs Round8: aux non-final same-step JEPA loss weight
  **1.0 -> 2.0** (`jepa_aux_nonfinal_weight=2.0`):
  `jepa_r9 = (sum_valid m_t + 2.0 * sum_valid_nonfinal m_t) / N_valid_steps`
  (non-final ağırlık 3x, final 1x, unweighted payda; date 1-step Round8 ile
  bitwise aynı; padded hariç; shift yok).
  - E5 split `skills_v24_applied_round9_eval_v1`, seed `20261228`, 720 satır;
    E5 manifest SHA `77e60057...`, canonical `a4a8729a...`; E4 prompt-hash
    ref `0107f554...`; overlap tümü 0 (source/aug/legacy/E1-E4); contracts
    **11 passed in 60.89s**; seeds 15,16,17; strict G2 aynen.
  - İlk pod denemesi CRLF `start_round9.sh` (`sleep 2\r`) yüzünden driver
    başlamadan durdu; watcher podu 10:39:37 destroy etti (~$0.00; balance
    $94.16078227936659). Bundle LF'e çevrildi; yeni pod `atomzero-jepa9`
    (`lunar-shark-0e`, id `2a4a2a05-...`, 118.42.22.196:20310) 10:40:21'de
    açıldı; `CHECK_OK` 10:41:05, driver PID 1000 10:41:12; 10:46'da run=1
    (`rolece_dense` seed 15 bitti, `rolejepa_final` seed 15 step 6500/32000).
    Watcher `jepa9_watch.py`/`jepa9_watch.log`; bitince (~11:33) indirir, pod
    destroy, aggregate -> `...\jepa_applied_round9_wt\research\results\jepa_applied_round9_summary.json`.
- **Audit80 aday keşfi:** read-only subagent (`HEAD 2f49e41a`) çalışıyor;
  Audit79'dan kalan 4 aday (conversation_memory._tokens, chat_human._task_label,
  self_improve._load_signals, doc_memory.format_citation) + yeni tarama.
- **Round6 NO-GO**; product wiring NO-GO (`product/jepa-skill-fallback` @
  `01a261f8`/`8245a896`, default-off, merge yok); Streamft proaktif durdu;
  BOINC yok. Disk: C: ~127GB boş; tmp 10.25GB, checkpoints 51.2GB aday.

## Son yapılanlar (son 10 madde)
- Audit79 closure commit `2f49e41a`: 4 src fix, 4 hidden test, 4 RESULT,
  ledger 4 satır (tally 219/454); targeted 386 passed in 39.88s.
- Full atom pytest audit79 closure sonrası background başlatıldı
  (`tmp/full_tests_after_v479.log`, beklenen 6638).
- Audit79 gates45: 2/4 PASS (v476/v479 PASS, v477/v478 FAIL); wall 384.5s;
  pod destroy ~$0.09; balance $94.1290337306166.
- Audit80 aday keşfi read-only subagent başlatıldı (`HEAD 2f49e41a`).
- JEPA Round9 podu yeniden başlatıldı (CRLF fix sonrası): CHECK_OK 10:41:05,
  driver 10:41:12; 10:46'da 1/12 bitti, seed 15 rolejepa_final koşuyor.
- Round9 frozen commit `d08a5330` (aux weight 2.0, fresh E5, seeds 15-17);
  contracts 11 passed/60.89s; E5 manifest `77e60057...`/canonical `a4a8729a...`.
- STATE `6ab079fd`: Round9 frozen + pods; STATE/STORAGE `4bd65eac`: Round8
  arşiv doğrulandı (39 dosya, 158,676,957 bayt, `ok:true` 10:06:02); audit79
  paketi `a92e5ffe` (validate ok x4, mirror hidden 45, targeted 341).

## Sıradaki adımlar
1. Full pytest sonucunu (beklenen ~6638) `tmp/full_tests_after_v479.log`'dan
   doğrula, STATE'e işle; hata varsa fix.
2. Audit80 subagent çıktısını incele: 4 aday seç, `v480_audit` build
   (base `2f49e41a`), hidden/probe/reference patch + mirror,
   `make_package.py` v480-v483, validate x4, paket commit, gates46 Lium podu,
   sonuç + closure + full pytest.
3. JEPA Round9 12 koşuyu izle (`jepa9_watch.log`): bitince (~11:33) otomatik
   indirme+destroy+aggregate; sonucu `docs/JEPA_APPLIED_ROUND9.md` + summary
   commit `research/jepa-applied-round9` dalına kaydet; E5 tüketilir, tuning
   yok; Storage Box arşivi; sonuca göre sonraki JEPA dalı (E6 + seeds 18-20).
4. Product wiring için ayrı gate kapsamı/planı (feature default-off; PASS
   olmadan ürün iddiası yok).
5. Disk temizliği: eski JEPA temp worktree/artifact kopyaları (Round6/7/8/9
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
- Audit79: v476/v479 PASS, v477/v478 FAIL model kaynaklı (overflow fix
  eksik / empty inner vector `all(())`); gate kusuru değil; referans fix'ler
  yine uygulandı; task'lar tüketildi (tally 219/454).
- Audit80: kalan 4 doğrulanmış aday + yeni hata sınıfları taranacak; seçim
  sonra yapılacak; selector/slug çakışması 0 zorunlu.
- Round8 PASS (E4) sonrası Round9 tek değişiklik aux non-final weight 2.0;
  date loss değişmez; strict G2 aynen; E5 taze (E1-E4 dışlamalı); E3+E4 tüketildi.
- Product gate: E1 manifest/gate/helper SHA'ları donduruldu; G4 iki dürüst
  nedenle false -> **NO-GO**; feature default-off; product branch merge yok.
- Lium koşuları: gate'ler `cava_14b_server.py` 4-bit nf4 + SSH forward 18001;
  JEPA pod `tokenizers==0.23.3` pinli + `research/skill_v24_router.py` bundle'da;
  bash script'ler bundle'a LF yazılmalı (CRLF `sleep 2\r` hatası). Her batch
  sonrası pod rm, `lium ps` + balance doğrula.
- `data/` gitignored -> gate paketleri `git add -f`; ilgisiz untracked dosyalar
  stage edilmez. Subagent'lar parent modeli miras alır (model override yok).
- Storage Box = harici disk: unique kanıtları arşivle, gereksiz scratch'ı sil;
  sırlar dosyada, STATE'e yazılmaz. Streamft proaktif geliştirme durdu.

## Değişen dosyalar (son commit'ler)
- Audit79 closure (`2f49e41a`): `docs/RESULT_CAVA_AGENT_SELFMAINT_V476..V479.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`,
  `src/atomzero/{doc_ingest,answerability,ml_safety,briefing}.py`,
  4 hidden test dosyası (doc_ingest/answerability/ml_safety/briefing).
- Audit79 paketi (`a92e5ffe`): `data/cava_selfmaint_v476..v479/*`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V476..V479.md`.
- Round9 branch (`research/jepa-applied-round9` @ `d08a5330`):
  `docs/JEPA_APPLIED_ROUND9_PREREG.md`,
  `research/jepa_applied_round9_{eval.py,eval_manifest.json,e4_prompt_hashes.json,skill_fallback.py,aggregate.py}`,
  `tests/test_jepa_applied_round9_contracts.py`.
- Round8 branch (`research/jepa-applied-round8` @ `b1d9a7d0`):
  `docs/JEPA_APPLIED_ROUND8.md`, `research/results/jepa_applied_round8_summary.json`.
- Audit78 closure (`e8836ed3`) + paket (`19448952`): v472-v475.
- Audit77 closure (`7518cfed`) + paket (`4e5a8bfe`): v468-v471.
- STATE (`6ab079fd`, `4bd65eac`, `d6c853f5`), STORAGE doc, Round7/6/product.

## Test/doğrulama komutları ve son sonuçlar
- Audit79 targeted (main, fix sonrası): 54/138/33/161 = **386 passed in
  39.88s**; validate 4/4 ok (`base_passed: false`, `reference_passed: true`,
  base `d6c853f5`); mirror hidden 5F/5P->10P, 6F/6P->12P, 8F/5P->13P,
  5F/5P->10P; targeted base=fixed 44/126/20/151 = 341.
- Audit79 gate: 2/4 PASS, wall 384.5s; v476 PASS 68.6s, v477 FAIL 70.6s,
  v478 FAIL 75.7s, v479 PASS 63.8s; ledger 219/454.
- Full atom pytest audit79 closure sonrası: **koşuyor**
  (`tmp/full_tests_after_v479.log`); audit78 sonrası 6593 passed in 787.99s.
- Round9 contracts: **11 passed in 60.89s**; E5 manifest regen byte-identical
  `77e60057...` / canonical `a4a8729a...`; deterministic 0/720, route 0;
  overlaps all 0; E4 ref `0107f554...`.
- Round8 aggregate: G0-G4 true -> **PASS**; strict G2 gaps .1398/.2527/
  combined .1963; summary SHA `405c6ece...`; contracts 11 passed in 58.83s.
- Round7 aggregate: G0-G4 true -> PASS; strict G2 gaps .1278/.1278/.1278;
  summary SHA `f6227de7...`.
- Round6 aggregate: G0/G1/G3/G4 true, G2 false -> NO-GO.

## Bilinen hatalar/riskler
- Aktif pod: yalnız `atomzero-jepa9` (`lunar-shark-0e`, 118.42.22.196:20310,
  $0.25/h; 10:46'da 1/12; watcher destroy edecek). gates45 destroy edildi.
  Bakiye gates45 sonrası **$94.1290337306166** (jepa9 koşu harcaması dahil).
- İlk jepa9 podu (CRLF start script) 1m'de destroy (~$0.00); başarısız pod
  `da50f908` (Round8) da destroy edilmişti.
- Full pytest audit79 closure sonrası henüz tamamlanmadı; beklenen ~6638.
- Product gate **NO-GO**; feature default-off; main'e merge yok.
- Round6 **NO-GO**; Round7 **PASS** (E3); Round8 **PASS** (E4; arith s12
  +.0334 tek başına .10 altı, mean +.1398); E3+E4 tüketildi. Round9 E5 +
  seeds 15-17 koşuyor; sonuç belirsiz, tuning yok.
- Round8 arşivi doğrulandı; Round6/7/8 lokal artifact kopyaları cleanup adayı.
- Disk: C: ~127GB boş; tmp 10.25GB ve checkpoints 51.2GB temizlik/arşiv adayı.

## Açık sorular
- Full pytest audit79 closure sonrası kaç test? (beklenen 6638)
- Audit80 için hangi 4 aday seçilecek; v480-v483 pass oranı ne olur?
- Round9 (aux weight 2.0, E5, seeds 15-17) strict G2'yi geçer mi; arith seed
  varyansı azalır mı?
- E5 sonrası JEPA dalı: ağırlık ablasyonu mu, mimari/hedef değişikliği mi?
- Product wiring için yeni gate kapsamı ne olmalı ve ne zaman açılmalı?
- Eski `tmp/` adapter ve checkpoint dosyaları Storage Box'a mı taşınacak?
