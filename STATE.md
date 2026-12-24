# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 15:40.

## Hedef
- Atom Zero'yu (gate'ler + agent tooling + JEPA) kanıt disipliniyle sürekli
  geliştirmek; dalları birbirini besleyen döngüye sokmak. **Audit82 kapandı:
  1/4 PASS, tally 224/466**; full pytest **6771 passed in 808.30s**.
  **Audit83 (v492-v495) paketi hazır (validate ok x4), gates49 koşuyor.**
  JEPA **Round7+Round8 PASS**, Round9/Round10 NO-GO; **Round11 koşuyor**
  (residual 2-layer predictor, E7, seeds 21-23). Compute Supporters
  (Hessian/Lium) README+GitHub+19 HF kartı+Pages canlı. Product wiring/Round6
  NO-GO; ürün iddiası yok.

## Mevcut durum
- Main (`agent/dev`) HEAD: **`cdc791ab`** (audit83 paketi v492-v495, validate
  ok x4, base `1fdb5deb`). Öncesi: `1fdb5deb` (STATE full pytest 6771),
  `5798757e` (STORAGE R10+STATE), `470c8ac2` (audit82 closure), `77d793d5`,
  `0f1e6951` (audit82 paketi), `f7e98def`.
- **Full pytest audit82 closure sonrası: 6771 passed in 808.30s (0:13:28)**,
  exit 0 (`tmp/full_tests_after_v491.log`; audit81 6723 + 48 yeni test).
- **Cava audit 82 (v488-v491) kapandı: 1/4 PASS** (wall 397.4s; pod gates48
  destroy 28m ~$0.28; main targeted 175/185/78/138 = **576 passed/33.78s**;
  ledger 224/466; closure `470c8ac2`): v488 FAIL (`doc_memory.format_citation`
  bool/digit guard + repair syntax), v489 FAIL (`briefing._pending_gaps` dar
  except), v490 PASS (`web_research._Text.handle_data` skip guard), v491 FAIL
  (`conversation_memory._tokens` NFKC). Fix'ler+4 test+4 RESULT+ledger;
  ayrıntı `docs/RESULT_...V488..V491.md`, `v488_audit/REPORT.md`.
- **Cava audit 83 (v492-v495) paketi hazır + gates49 koşuyor:** audit dir
  `...\v492_audit`; base `1fdb5deb`; hidden 12×4=**48** (base fail 5/6/6/7 ->
  fixed 12P); mirror targeted 23/182/68/54 = **327 passed** base=fixed;
  validate ok x4; paket `cdc791ab`; gates49 (`zesty-raven-1c`, preflight;
  eager-hawk-2d listede yok). v492 `temporal.assess_validity` 79:86, v493
  `improvement.record_decision` 762:765, v494 `self_improve._load_signals`
  721:724, v495 `doc_ingest._HTMLBlocks.finish` 154:158; 4 yeni modül.
- **JEPA Round10 NO-GO** (`research/jepa-applied-round10` head `2496707b`,
  prereg `e223d4e4`; summary `1cb50ff3...`): G0/G1/G3/G4 true; G2 false
  arith **+.0278**/date **+.1666**; rolejepa .7491/.8259, rolece .7213/.6593;
  39 artifact/159,549,590 bayt Storage Box `ok:true` 14:58:05; E6 tüketildi.
- **JEPA Round11 frozen + koşuyor** (`research/jepa-applied-round11` head
  `c7d090c5` pre-run fix; freeze `c2aa9237`; parent `2496707b`; worktree
  `...\jepa_applied_round11_wt`). Round8 2-layer predictor + **residual**
  `pred = h + jepa_predictor(h)` (65,920 param; aux 1.0; same-step teacher);
  E7 `skills_v24_applied_round11_eval_v1` seed 20261230, manifest
  `b9a4578e...`/canonical `5af45c2d...`; E6 ref `1defc75e...`; E7 ref
  `a4171ee8...`; seeds 21-23; contracts **13 passed/81.28s**; params
  rolece_dense/rolece_final 1,725,952; rolejepa_final 1,791,872; tokenlm
  1,330,304. İlk launch 15:32 `rolece_dense` seed21'de 7.5s'de residual
  guard bug'ı ile fail etti (E7 skorlanmadı, ~$0.01, pod destroy); pre-run
  fix `c7d090c5` guard'ı `use_latent and mode=="teacher"` yaptı + regression
  testi. Relaunch 15:38:10 pod `atomzero-jepa11` node `noble-matrix-49`
  ($0.28/h, 209.121.195.116:43599), CHECK_OK, driver PID 1004; seed21
  `rolece_dense` çalışıyor (15:42'de step 12250/32000); detached watcher
  PID 72312 (`jepa11_watch.log`); bitince aggregate -> `jepa_applied_round11_summary.json`.
- **Cava audit 81 2/4 PASS** (ledger 223/462; closure `99702a26`); **Audit80
  2/4** (221/458; full 6682); **Audit79 2/4** (219/454; 6638); **Audit78 2/4**
  (217/450; 6593); **Audit77 3/4** (404).
- **JEPA Round7+Round8 PASS**: R7 `c0757500` E3 strict G2 +.1278/.1278; R8
  `b1d9a7d0` E4 strict G2 arith +.1398/date +.2527 (summary `405c6ece...`);
  E3+E4 tüketildi. **Round9 NO-GO** (`cd7606d9`; weight 2.0, E5, seeds
  15-17; gaps +.0435/+.2185; summary `989af5e2...`); E5 tüketildi.
- **Compute Supporters (Hessian + Lium):** README `51b9e85b`, GitHub
  `853937d2`, 19 HF kartı, gh-pages `9b8cf22c` canlı; linkler
  https://www.hessian.ai/ ve https://lium.io/.
- **Round6 NO-GO**; product wiring NO-GO (`product/jepa-skill-fallback` @
  `01a261f8`/`8245a896`, default-off, merge yok); Streamft durdu; BOINC yok.
  Disk: eski audit mirror'ları silindi (3.75GB) -> C: ~127GB boş; tmp 10.27GB,
  checkpoints 51.2GB arşiv/temizlik adayı.

## Son yapılanlar (son 10 madde)
- Adaptive-memory-engine incelendi: `npm test` **73/73**, typecheck ok; 14
  test dosyası, OpenCode/Codex/DSH adapter + benchmark docs; inceleme
  `docs/ADAPTIVE_MEMORY_ENGINE_REVIEW.md` (Cava entegrasyon önerisi).
- Audit83 `v492_audit`: hidden 48 (base fail 5/6/6/7 -> fixed 12P); targeted
  23/182/68/54 = 327 base=fixed; validate ok x4; paket `cdc791ab`; gates49
  `zesty-raven-1c` ($0.30/h) preflight kontrollü başlatıldı (15:42 setup).
- JEPA Round11: pre-run fix `c7d090c5` (contracts 13P/81.28s); relaunch
  `atomzero-jepa11` noble-matrix-49 15:38:10; seed21 rolece_dense step
  12250/32000 (15:42).
- Audit82 closure `470c8ac2`: 1/4 PASS; targeted 576/33.78s; ledger 224/466;
  full pytest **6771 passed in 808.30s**; gates48 pod destroy ~$0.28.
- JEPA Round10 NO-GO; doc+summary `2496707b`; Storage Box arşivi `ok:true`
  14:58:05 (39 dosya/159,549,590 bayt); `docs/STORAGE_2026-12-24.md` güncel.
- JEPA Round11 tasarım/prep (residual 2-layer predictor, E7, seeds 21-23).
- Eski 25 `v*_audit` mirror/tar temizliği: 3.75GB boşaltıldı.
- STATE `77d793d5`, `1fdb5deb`, `5798757e` güncellemeleri.

## Sıradaki adımlar
1. gates49 sonucunu izle (`tmp\unattended_v492_495.log/.json`): bitince pod
   destroy + lium ps/balance; v492-v495 incele; fix'leri uygula, hidden
   testleri kopyala, targeted + RESULT V492..V495 + ledger + closure, full pytest.
2. JEPA Round11 izle (`jepa11_watch.log`; pod noble-matrix-49, ~1.5-2h):
   summary incele; `docs/JEPA_APPLIED_ROUND11.md` + summary commit; Storage
   Box arşivi; E7 tüket, tuning yok; sonuca göre Round12 planı (E8, seeds 24-26).
3. Audit83 closure sonrası Audit84 aday keşfi (read-only subagent) ve yeni
   cycle; Cava Agent memory entegrasyonu için ayrı pre-registered gate taslağı
   (`docs/ADAPTIVE_MEMORY_ENGINE_REVIEW.md` önerisi).
4. Product wiring için ayrı gate kapsamı/planı (default-off; PASS olmadan
   ürün iddiası yok); disk temizliği (JEPA R6-10 lokal kopyalar, tmp 10.27GB,
   checkpoints 51.2GB) Storage Box arşiv doğrulamalı.
5. STATE/CONTINUE_HERE güncel tut; ürün iddiası/ASI yok.

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen SHA yoksa ürün/yetenek iddiası
  yok. FAIL gate'lerde de referans fix ürüne uygulanır, hidden test ayrı
  dosyaya konur, RESULT/ledger güncellenir; PASS olsa da temiz reference fix
  uygulanır; task reuse yok. Frozen eval'de tuning yasak; sonuçlar dürüst.
- Gate selector bölgesi sadece fonksiyon gövdesi (def/decorator/class satırı
  yok); body-only selector + net contract. Adaylar önceki tüm selector'lara
  karşı tarandı (legacy `find:` dahil); `data/` gitignored -> `git add -f`.
- Audit82: 1/4 PASS (v490 PASS; v488/v489/v491 model FAIL); 4 farklı modül,
  0 çakışma; closure'da tüm reference fix'ler uygulandı. Audit83: 4 yeni modül
  (temporal/improvement/self_improve/doc_ingest), 0 çakışma; `proactive._as_local`
  reddedildi.
- JEPA Round9/10 NO-GO; Round8 (2-layer predictor, aux weight 1.0) taban
  korunur. Havuzlanmış R7-R10 arith gap ort. +.0847 (12 seed'den 4'ü >= .10)
  -> kırılgan. Round11 tek değişiklik: residual 2-layer predictor
  `pred = h + jepa_predictor(h)`; fresh E7 + seeds 21-23; strict G2 aynen
  (each-family >= .10 arith AND date; combined-only yetmez; ceiling .90).
  Pre-run fix sonrası tek attempt; E6/E7 tüketim kuralı; tuning yok.
- Compute Supporters terimi resmî sponsor değil (Hessian, Lium); kullanıcı
  açık isteğiyle README/GitHub/HF/gh-pages güncellendi; yerel-only kod kuralı
  sürüyor (sadece onaylı tanıtım metinleri yayınlandı).
- Product gate: E1 SHA'ları donduruldu; G4 iki dürüst nedenle false ->
  **NO-GO**; feature default-off; product branch merge yok.
- Lium: gate podları için preflight (`preflight.json`) kullan; 217.164.125.5
  bozuk hostundan kaçın; node seçimi sık değişiyor (eager-hawk-2d,
  lunar-comet-da listede yok -> `node_selection_failed`, pod yok); JEPA pod
  `tokenizers==0.23.3` + `research/skill_v24_router.py`; bash LF; her batch
  sonrası pod rm, `lium ps` + balance doğrula. Uzun watcher'ları
  `Start-Process` detached başlat (1h shell timeout'u watcher'ı öldürüyor).
- Storage Box = harici disk: unique kanıtları arşivle, gereksiz scratch'ı sil;
  sırlar dosyada, STATE'e yazılmaz. Streamft proaktif geliştirme durdu.

## Değişen dosyalar (son commit'ler)
- Adaptive memory engine review: `docs/ADAPTIVE_MEMORY_ENGINE_REVIEW.md`
  (yeni; `ai gelistir/agent kategori/adaptive-memory-engine` incelemesi).
- Audit83 paketi (`cdc791ab`): `data/cava_selfmaint_v492..v495/*`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V492..V495.md`.
- Audit82 closure (`470c8ac2`):
  `src/atomzero/{doc_memory,briefing,web_research,conversation_memory}.py`,
  4 yeni `tests/test_*.py`, `docs/RESULT_...V488..V491.md`, ledger.
- Audit82 paketi (`0f1e6951`): `data/cava_selfmaint_v488..v491/*`, prereg.
- Round11 branch (`research/jepa-applied-round11` @ `c7d090c5` freeze
  `c2aa9237`): `docs/JEPA_APPLIED_ROUND11_PREREG.md`,
  `research/jepa_applied_round11_{eval.py,eval_manifest.json,e6_prompt_hashes.json,e7_prompt_hashes.json,skill_fallback.py,aggregate.py}`,
  `tests/test_jepa_applied_round11_contracts.py`.
- Round10 branch (`research/jepa-applied-round10` @ `2496707b`):
  `docs/JEPA_APPLIED_ROUND10.md`, `research/results/jepa_applied_round10_summary.json`.
- STATE `1fdb5deb`, `5798757e`, `77d793d5`, `f7e98def`; STORAGE
  `docs/STORAGE_2026-12-24.md` (`5798757e`).

## Test/doğrulama komutları ve son sonuçlar
- Audit83 validate 4/4 ok (`base_passed:false`, `reference_passed:true`, base
  `1fdb5deb`); mirror hidden 7P/5F->12P, 6P/6F->12P, 6P/6F->12P, 5P/7F->12P;
  targeted 23/182/68/54 = **327 passed** base=fixed.
- Audit82 closure targeted doc_memory 175/briefing 185/web_research 78/
  conv+cava_agent+priority 138 = **576 passed in 33.78s**; gate gates48 1/4
  PASS wall 397.4s; ledger 224/466.
- Full pytest audit82 closure sonrası: **6771 passed in 808.30s (0:13:28)**
  (`tmp/full_tests_after_v491.log`, exit 0); audit81 sonrası 6723/899.87s.
- Round11 contracts **13 passed in 81.28s** (pre-run fix sonrası); E7
  `b9a4578e...`/`5af45c2d...`; E6 ref `1defc75e...`; E7 ref `a4171ee8...`;
  residual predictor 4 torch modülü/65,920 param; rolejepa 1,791,872;
  overlaps 0; deterministic audit 0/720.
- Round10 aggregate: G0/G1/G3/G4 true, G2 false arith +.0278/date +.1666/
  combined +.0972; summary `1cb50ff3...`; contracts 11 passed.
- Round9/8/7 aggregate: R9 NO-GO (.0435/.2185, `989af5e2...`); R8 PASS
  (.1398/.2527, `405c6ece...`); R7 PASS (.1278/.1278, `f6227de7...`).
- Compute Supporters doğrulama: HF 19/19 kart, GitHub README, Pages LIVE_OK.

## Bilinen hatalar/riskler
- Aktif podlar: `atomzero-jepa11` (noble-matrix-49, $0.28/h; seed21
  rolece_dense; watcher PID 72312) ve `atomzero-gates49` (zesty-raven-1c,
  $0.30/h, setup/koşu, preflight kontrollü). Son doğrulanan balance
  **$92.76712143218327** (yeni koşular hariç).
- Host 217.164.125.5 bozuk model çıktısı verdi; node seçimi oynak
  (`node_selection_failed`); gates48/49 ve jepa11 preflight/check_env ile
  doğrulandı.
- JEPA Round11 pre-run bug'ı (residual guard non-latent path) `c7d090c5` ile
  düzeltildi; ilk 15:32 denemesi 7.5s'de fail, E7 skorlanmadı (~$0.01);
  sonuç dokümanında dürüstçe raporlanmalı.
- Product gate **NO-GO**; feature default-off; main'e merge yok. Round8 PASS;
  Round9/10 NO-GO; Round11 koşuyor; E3-E7 durumu (E7 tüketilecek); tuning yok.
- Round7/8/9/10 arşivleri doğrulandı; Round6-10 lokal kopyalar cleanup adayı.
- Disk: C: ~127GB boş; tmp 10.27GB, checkpoints 51.2GB arşiv/temizlik adayı.

## Açık sorular
- Audit83 (v492-v495) gates49 koşusundan kaç PASS çıkacak?
- Round11 residual 2-layer predictor E7 + seeds 21-23'te strict G2'yi geçer mi;
  arith gap seed-robust ≥ .10 olur mu?
- Sonraki JEPA dalı (Round12, E8 + seeds 24-26) hangi değişiklikle ilerlemeli?
- Product wiring için yeni gate kapsamı ne olmalı ve ne zaman açılmalı?
- Disk cleanup (checkpoints 51.2GB, tmp 10.27GB) nasıl arşivlenip silinmeli?
