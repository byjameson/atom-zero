# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 16:07.

## Hedef
- Atom Zero'yu (gate'ler + agent tooling + JEPA) kanıt disipliniyle sürekli
  geliştirmek; dalları birbirini besleyen döngüye sokmak. **Audit83 kapandı:
  3/4 PASS, tally 227/470**; full pytest koşuyor (beklenen 6819). **Cava
  Agent memory branch'i:** prereg+baseline `61ffd450`, Python
  archive/compiler/compact entegrasyonu subagent'ta. JEPA **Round7+Round8
  PASS**, Round9/10 NO-GO; **Round11 koşuyor** (residual 2-layer predictor,
  E7, seeds 21-23). Compute Supporters (Hessian/Lium) README+GitHub+19 HF
  kartı+Pages canlı. Adaptive-memory-engine incelemesi `docs/ADAPTIVE_MEMORY_ENGINE_REVIEW.md`.
  Product wiring/Round6 NO-GO; ürün iddiası yok.

## Mevcut durum
- Main (`agent/dev`) HEAD: **`65d80f60`** (audit83 closure v492-v495, 3/4 PASS,
  tally 227/470). Öncesi: `df433097` (memory review+STATE), `cdc791ab`
  (audit83 paketi, validate ok x4, base `1fdb5deb`), `1fdb5deb` (full pytest
  6771), `5798757e`, `470c8ac2` (audit82 closure).
- **Cava audit 83 (v492-v495) kapandı: 3/4 PASS** (wall 428.8s; pod gates49
  `noble-fox-9c`/zesty-raven-1c destroy 22m ~$0.11; hidden 12×4=48; main
  targeted 35/194/80/66 = **375 passed in 99.23s**; ledger 227/470; closure
  `65d80f60`): v492 PASS 90.8s `temporal.assess_validity` (inverted window
  ValueError), v493 PASS 69.3s `improvement.record_decision` (verify_ledger
  existing ledger), v494 PASS 78.8s `self_improve._load_signals` (deep JSON
  RecursionError -> RunnerError), v495 FAIL 84.3s
  `doc_ingest._HTMLBlocks.finish` (`self._commit_heading()` undefined;
  hidden 3P/9F, repair no change). Fix'ler+4 test+4 RESULT+ledger; ayrıntı
  `docs/RESULT_CAVA_AGENT_SELFMAINT_V492..V495.md`, `v492_audit/REPORT.md`.
- **Cava Agent memory branch (yeni):** `research/cava-agent-memory-v1`
  worktree `...\cava_agent_memory_wt` head `61ffd450` (base `df433097`):
  prereg `docs/PREREG_CAVA_AGENT_MEMORY_V1.md`, frozen `agent_memory_eval.py`
  + manifest + baseline (`agent_memory_v1_baseline.json`), contracts 8P.
  Baseline: tool-output recovery 1/3, context 2940 tok vs flat 94739;
  compaction fact 4/7; archive retrieval yok. Integration subagent'ı
  `memory_engine` archive/compiler/`compact` uyguluyor; gate PASS yoksa iddia yok.
- **Full pytest audit83 closure sonrası koşuyor**
  (`tmp/full_tests_after_v495.log`, beklenen 6771+48=6819; ~14 dk).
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
  `a4171ee8...`; seeds 21-23; contracts **13P/81.28s**; params 1,725,952 /
  rolejepa 1,791,872 / tokenlm 1,330,304. İlk launch 15:32 seed21'de 7.5s'de
  residual-guard bug'ı ile fail (E7 skorlanmadı, ~$0.01); pre-run fix guard'ı
  `use_latent and mode=="teacher"` yaptı + regression testi. Relaunch 15:38:10
  pod `atomzero-jepa11` noble-matrix-49 ($0.28/h, 209.121.195.116:43599),
  CHECK_OK; 16:06'da seed21 `rolece_final` 15000/32000 (runs=2; bitiş ~17:20).
  Watcher PID 72312 (`jepa11_watch.log`); bitince aggregate ->
  `jepa_applied_round11_summary.json`.
- **Cava audit 82 (v488-v491) 1/4 PASS** (closure `470c8ac2`; targeted
  576/33.78s; ledger 224/466): v490 PASS; v488/v489/v491 FAIL. Audit81 2/4
  (`99702a26`; 223/462); Audit80 2/4 (221/458; full 6682); Audit79 2/4
  (219/454; 6638); Audit78 2/4 (217/450; 6593); Audit77 3/4 (404).
- **JEPA Round7+Round8 PASS**: R7 `c0757500` E3 strict G2 +.1278/.1278; R8
  `b1d9a7d0` E4 strict G2 arith +.1398/date +.2527 (summary `405c6ece...`);
  E3+E4 tüketildi. **Round9 NO-GO** (`cd7606d9`; weight 2.0, E5, seeds
  15-17; gaps +.0435/+.2185; summary `989af5e2...`); E5 tüketildi.
- **Adaptive-memory-engine review:** `docs/ADAPTIVE_MEMORY_ENGINE_REVIEW.md`
  (`df433097`): master `55d3d53`; `npm test` **73/73**, typecheck ok;
  OpenCode/Codex/DSH adapter; archive/compiler/compaction/journal; kanıtlar
  koşullu üstünlük; Cava'ya Python portu + frozen memory gate önerisi.
- **Compute Supporters (Hessian + Lium):** README `51b9e85b`, GitHub
  `853937d2`, 19 HF kartı, gh-pages `9b8cf22c` canlı; linkler
  https://www.hessian.ai/ ve https://lium.io/.
- **Round6 NO-GO**; product wiring NO-GO (`product/jepa-skill-fallback` @
  `01a261f8`/`8245a896`, default-off, merge yok); Streamft durdu; BOINC yok.
  Disk: eski audit mirror'ları silindi (3.75GB) -> C: ~127GB boş; tmp 10.27GB,
  checkpoints 51.2GB arşiv/temizlik adayı.

## Son yapılanlar (son 10 madde)
- Adaptive-memory-engine incelendi (`npm test` 73/73, typecheck ok) +
  `docs/ADAPTIVE_MEMORY_ENGINE_REVIEW.md` (`df433097`); Cava Agent memory V1
  prereg+baseline donduruldu (`61ffd450`, worktree cava_agent_memory_wt);
  integration subagent'ı archive/context-compiler/compact uyguluyor.
- Audit83 gates49 **3/4 PASS** (v492/v493/v494 PASS, v495 FAIL; wall 428.8s);
  pod destroy ~$0.11; balance `$92.54910193965549`; closure `65d80f60`
  (4 fix+4 hidden test+4 RESULT+ledger 227/470); main targeted 375/99.23s;
  full pytest başlatıldı.
- JEPA Round11 relaunch `c7d090c5` (contracts 13P/81.28s) on noble-matrix-49;
  16:06'da seed21 rolece_final 15000/32000 (first 15:32 launch 7.5s'de
  residual-guard bug'ı ile fail, E7 skorlanmadı ~$0.01).
- JEPA Round10 NO-GO; doc+summary `2496707b`; Storage Box arşivi `ok:true`
  14:58:05 (39 dosya/159,549,590 bayt); `docs/STORAGE_2026-12-24.md` güncel.
- Audit82 closure `470c8ac2`: 1/4 PASS; ledger 224/466; full pytest **6771
  passed in 808.30s** (exit 0); Audit83 keşfi 10->4 aday, 0 collision, paket
  `cdc791ab` (validate ok x4); eski 25 audit mirror temizliği 3.75GB.

## Sıradaki adımlar
1. Full pytest (`tmp/full_tests_after_v495.log`, ~6819) bitince doğrula ve
   STATE.md'yi commit et.
2. Cava Agent memory integration sonucu: frozen integrated eval + gate
   PASS/NO-GO (`docs/RESULT_CAVA_AGENT_MEMORY_V1.md`, branch
   `research/cava-agent-memory-v1`); PASS yoksa verimlilik iddiası yok.
3. JEPA Round11 izle (`jepa11_watch.log`; bitiş ~17:20): summary +
   `docs/JEPA_APPLIED_ROUND11.md` commit; Storage Box arşivi; E7 tüket,
   tuning yok; sonuca göre Round12 planı (E8 + seeds 24-26).
4. Audit83 closure sonrası Audit84 aday keşfi (read-only subagent) + yeni
   cycle; product wiring için ayrı gate kapsamı (default-off; PASS yoksa
   iddia yok); disk temizliği (JEPA R6-10 kopyalar, tmp 10.27GB,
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
- Audit82 1/4 PASS; Audit83 3/4 PASS (v492-v494 PASS; v495 model undefined
  `_commit_heading` çağırdı). Closure'da tüm reference fix'ler uygulandı.
- Cava Agent memory: adaptive-memory-engine doğrudan Python ürününe bağımlılık
  yapılmaz; önce frozen Agent Memory Gate V1 (baseline vs integrated; long
  tool-output archive recovery + token ≤60%/50%, compaction 7/7 fact ≤1200
  char, cross-session recall, short-control ≤10% overhead), sonra Python
  portu. PASS yoksa verimlilik iddiası yok.
- JEPA Round9/10 NO-GO; Round8 (2-layer predictor, aux weight 1.0) taban
  korunur. Round11 tek değişiklik: residual 2-layer predictor
  `pred = h + jepa_predictor(h)`; fresh E7 + seeds 21-23; strict G2 aynen
  (each-family >= .10 arith AND date; combined-only yetmez; ceiling .90).
  Pre-run fix sonrası tek attempt; E6/E7 tüketim kuralı; tuning yok.
- Compute Supporters terimi resmî sponsor değil (Hessian, Lium); kullanıcı
  açık isteğiyle README/GitHub/HF/gh-pages güncellendi; yerel-only kod kuralı
  sürüyor.
- Product gate: E1 SHA'ları donduruldu; G4 iki dürüst nedenle false ->
  **NO-GO**; feature default-off; product branch merge yok.
- Lium: gate podları için preflight (`preflight.json`) kullan; 217.164.125.5
  bozuk hostundan kaçın; node seçimi oynak (`node_selection_failed`);
  JEPA pod `tokenizers==0.23.3` + `research/skill_v24_router.py`; bash LF;
  her batch sonrası pod rm, `lium ps` + balance doğrula. Uzun watcher'ları
  `Start-Process` detached başlat (1h shell timeout'u watcher'ı öldürüyor).
- Storage Box = harici disk: unique kanıtları arşivle, gereksiz scratch'ı sil;
  sırlar dosyada, STATE'e yazılmaz. Streamft proaktif geliştirme durdu.

## Değişen dosyalar (son commit'ler)
- Audit83 closure (`65d80f60`): `src/atomzero/{temporal,improvement,self_improve,doc_ingest}.py`,
  4 yeni `tests/test_*.py`, `docs/RESULT_CAVA_AGENT_SELFMAINT_V492..V495.md`, ledger.
- Adaptive memory review + STATE (`df433097`): `docs/ADAPTIVE_MEMORY_ENGINE_REVIEW.md`.
- Audit83 paketi (`cdc791ab`): `data/cava_selfmaint_v492..v495/*`, prereg.
- Cava Agent memory branch (`research/cava-agent-memory-v1` @ `61ffd450`):
  `docs/PREREG_CAVA_AGENT_MEMORY_V1.md`, `research/agent_memory_eval.py`,
  manifest/fixtures/baseline JSON, `tests/test_agent_memory_eval_v1_contracts.py`.
- Round11 branch (`research/jepa-applied-round11` @ `c7d090c5`): prereg,
  E7 eval/manifest/refs, skill_fallback/aggregate, contracts; Round10 @ `2496707b`.

## Test/doğrulama komutları ve son sonuçlar
- Audit83 validate 4/4 ok (base `1fdb5deb`); mirror hidden 7P/5F->12P,
  6P/6F->12P, 6P/6F->12P, 5P/7F->12P; mirror targeted 23/182/68/54 = 327
  base=fixed.
- Audit83 closure main targeted: temporal 35, improvement 194, self_improve
  80, doc_ingest 66 = **375 passed in 99.23s**; gate gates49 3/4 PASS wall
  428.8s; ledger 227/470.
- Full pytest audit82 closure sonrası **6771 passed in 808.30s (0:13:28)**
  exit 0; audit83 closure sonrası koşuyor (`tmp/full_tests_after_v495.log`,
  ~6819 bekleniyor).
- Adaptive-memory-engine: `npm test` 73/73 pass (~24s), `npm run typecheck`
  exit 0; OpenCode E2E 32/32+18/18+17/17+13/13+27/27 (repo docs).
- Cava Agent memory V1 baseline: contracts 8P; cava+conversation 58P (all 6
  files + contract 113P); eval determinism verified; baseline frozen.
- Round11 contracts **13 passed in 81.28s**; E7 `b9a4578e...`/`5af45c2d...`;
  E6 ref `1defc75e...`; E7 ref `a4171ee8...`; residual 65,920 param;
  rolejepa 1,791,872.
- Round10 aggregate: G0/G1/G3/G4 true, G2 false arith +.0278/date +.1666;
  summary `1cb50ff3...`; Round9 NO-GO (.0435/.2185); Round8 PASS
  (.1398/.2527); Round7 PASS (.1278/.1278).
- Compute Supporters doğrulama: HF 19/19 kart, GitHub README, Pages LIVE_OK.

## Bilinen hatalar/riskler
- Aktif pod: `atomzero-jepa11` (noble-matrix-49, $0.28/h; 16:06'da seed21
  rolece_final 15000/32000; watcher PID 72312); son doğrulanan balance
  **$92.54910193965549** (gates49 destroy sonrası; jepa11 harcaması hariç).
- Host 217.164.125.5 bozuk model çıktısı verdi; node seçimi oynak
  (`node_selection_failed`); gate/pod başlatmalarında preflight/check_env var.
- JEPA Round11 pre-run bug'ı (residual guard non-latent path) `c7d090c5` ile
  düzeltildi; ilk 15:32 denemesi 7.5s'de fail, E7 skorlanmadı (~$0.01);
  sonuç dokümanında dürüstçe raporlanacak.
- Cava memory integrated arm henüz yok/çalışıyor; gate PASS olmadan verimlilik
  iddiası yok. Subagent frozen eval dosyalarını değiştirmemeli.
- Product gate **NO-GO**; feature default-off; main'e merge yok. Round8 PASS;
  Round9/10 NO-GO; Round11 koşuyor; E3-E6 tüketildi, E7 tüketilecek; tuning yok.
- Round7/8/9/10 arşivleri doğrulandı; Round6-10 lokal kopyalar cleanup adayı.
- Disk: C: ~127GB boş; tmp 10.27GB, checkpoints 51.2GB arşiv/temizlik adayı.

## Açık sorular
- Full pytest (~6819) yeşil mi; Cava memory gate PASS mı NO-GO mu?
- Round11 strict G2'yi geçer mi; Round12 (E8, seeds 24-26) ve Audit84 ne olsun?
- Product wiring gate kapsamı ve disk cleanup (checkpoints/tmp) nasıl?
