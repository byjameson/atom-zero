# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 16:07.

## Hedef
- Atom Zero'yu (gate'ler + agent tooling + JEPA) kanıt disipliniyle sürekli
  geliştirmek; dalları birbirini besleyen döngüye sokmak. **Audit83 kapandı:
  3/4 PASS, tally 227/470**; full pytest **6819 passed in 834.02s**; **Cava
  Agent Memory V1 PASS, main'e merge `754d2de9`**; memory merge full pytest
  koşuyor (beklenen 6835). JEPA **Round7+Round8 PASS**, Round9/10 NO-GO;
  **Round11 koşuyor** (residual 2-layer predictor, E7, seeds 21-23). Compute
  Supporters (Hessian/Lium) README+GitHub+19 HF kartı+Pages canlı.
  Adaptive-memory-engine incelemesi `docs/ADAPTIVE_MEMORY_ENGINE_REVIEW.md`.
  Product wiring/Round6 NO-GO; ürün iddiası yok.

## Mevcut durum
- Main (`agent/dev`) HEAD: **`754d2de9`** (merge Cava Agent Memory V1, gate
  PASS). Öncesi: `65d80f60` (audit83 closure, 3/4 PASS, tally 227/470),
  `809bcef0` (STATE), `df433097` (memory review+STATE), `cdc791ab` (audit83
  paketi), `1fdb5deb` (full pytest 6771), `470c8ac2` (audit82 closure).
- **Cava audit 83 (v492-v495) kapandı: 3/4 PASS** (wall 428.8s; pod gates49
  destroy 22m ~$0.11; hidden 12×4=48; main targeted 35/194/80/66 = **375
  passed in 99.23s**; ledger 227/470; closure `65d80f60`): v492
  `temporal.assess_validity` PASS, v493 `improvement.record_decision` PASS,
  v494 `self_improve._load_signals` PASS, v495 `doc_ingest._HTMLBlocks.finish`
  FAIL (undefined `_commit_heading`; hidden 3P/9F). Fix+test+RESULT+ledger;
  ayrıntı `docs/RESULT_CAVA_AGENT_SELFMAINT_V492..V495.md`, `v492_audit/REPORT.md`.
- **Cava Agent Memory V1 PASS + main'e merge `754d2de9`:** branch
  `research/cava-agent-memory-v1` impl `3c723b80`/result `1d062d4a` (prereg+
  baseline `61ffd450`). Opt-in `ConversationMemory(memory_engine=False)`
  default: `archive_entries`, deterministic refs, `retrieve_archive`,
  `compact`, archive-note context, CavaAgent delegates. Frozen gate PASS:
  A recovery 3/3 (baseline 1/3), context 607 vs 2940 tok (0.2065 ≤ .60),
  prompt 676 vs 94739 (.0071 ≤ .50); B 742 char/186 tok, 7/7 fact, 3 refs,
  deterministic reopen; C typed+archive recall true; D 16 tok delta 0.
  Frozen eval/manifest/fixtures/baseline/prereg unchanged; yalnız eski
  "contract unavailable" testi güncellendi (RESULT doc'ta kayıtlı). Main'de
  121 Cava/memory test passed/24.24s; eval recheck PASS.
- **Full pytest:** audit83 closure sonrası **6819 passed in 834.02s
  (0:13:54)** exit 0; memory merge sonrası koşuyor
  (`tmp/full_tests_after_memory_v1.log`, beklenen 6835).
- **JEPA Round10 NO-GO** (`research/jepa-applied-round10` head `2496707b`,
  prereg `e223d4e4`; summary `1cb50ff3...`): G0/G1/G3/G4 true; G2 false
  arith **+.0278**/date **+.1666**; rolejepa .7491/.8259, rolece .7213/.6593;
  39 artifact/159,549,590 bayt Storage Box `ok:true` 14:58:05; E6 tüketildi.
- **JEPA Round11 frozen + koşuyor** (`research/jepa-applied-round11` head
  `c7d090c5` pre-run fix; freeze `c2aa9237`; parent `2496707b`). Round8
  2-layer predictor + **residual** `pred = h + jepa_predictor(h)` (65,920
  param; aux 1.0; same-step teacher); E7 seed 20261230, manifest
  `b9a4578e...`/canonical `5af45c2d...`; E6 ref `1defc75e...`; E7 ref
  `a4171ee8...`; seeds 21-23; contracts **13P/81.28s**; params 1,725,952 /
  rolejepa 1,791,872 / tokenlm 1,330,304. İlk launch 15:32 seed21'de 7.5s'de
  residual-guard bug'ı ile fail (E7 skorlanmadı, ~$0.01); pre-run fix
  `use_latent and mode=="teacher"` + regression testi. Pod `atomzero-jepa11`
  noble-matrix-49 ($0.28/h, 209.121.195.116:43599), CHECK_OK; watcher PID
  72312 (`jepa11_watch.log`); bitince aggregate -> `jepa_applied_round11_summary.json`.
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
- Cava Agent Memory V1 **PASS** (branch `1d062d4a`; impl `3c723b80`): opt-in
  archive/context-compiler/compact; 121 test; frozen eval PASS; main'e merge
  `754d2de9`; memory merge full pytest başlatıldı.
- Audit83 full pytest **6819 passed in 834.02s (0:13:54)** exit 0.
- Audit83 gates49 **3/4 PASS** (v492/v493/v494 PASS, v495 FAIL; wall 428.8s);
  pod destroy ~$0.11; balance `$92.54910193965549`; closure `65d80f60`
  (4 fix+4 hidden test+4 RESULT+ledger 227/470); main targeted 375/99.23s.
- JEPA Round11 relaunch `c7d090c5` (contracts 13P/81.28s) on noble-matrix-49;
  16:06'da seed21 rolece_final 15000/32000 (first 15:32 launch 7.5s'de
  residual-guard bug'ı ile fail, E7 skorlanmadı ~$0.01).
- Adaptive-memory-engine incelendi (`npm test` 73/73, typecheck ok) +
  `docs/ADAPTIVE_MEMORY_ENGINE_REVIEW.md` (`df433097`); Cava Agent memory V1
  prereg+baseline donduruldu (`61ffd450`, worktree cava_agent_memory_wt).
- JEPA Round10 NO-GO; doc+summary `2496707b`; Storage Box arşivi `ok:true`
  14:58:05 (39 dosya/159,549,590 bayt); `docs/STORAGE_2026-12-24.md` güncel.
- Audit82 closure `470c8ac2`: 1/4 PASS; ledger 224/466; full pytest **6771
  passed in 808.30s** (exit 0); Audit83 keşfi 10->4 aday, paket `cdc791ab`
  (validate ok x4); Audit84 read-only keşfi başlatıldı (HEAD `809bcef0`);
  eski 25 audit mirror temizliği 3.75GB.

## Sıradaki adımlar
1. Memory merge full pytest (`tmp/full_tests_after_memory_v1.log`, ~6835)
   bitince doğrula ve STATE.md'yi commit et.
2. Audit84 subagent sonucu gelince 4 aday seç; `v496-v499` paket/validate/
   commit -> gates50 podu (preflight kontrollü, iyi node).
3. Cava Agent Memory V2 tasarımı + JEPA Round11 izle (`jepa11_watch.log`;
   bitiş ~17:20): summary + `docs/JEPA_APPLIED_ROUND11.md` commit; Storage
   Box arşivi; E7 tüket, tuning yok; Round12 planı (E8 + seeds 24-26).
4. Product wiring gate kapsamı (default-off; PASS yoksa iddia yok) + disk
   temizliği (JEPA R6-10, tmp 10.27GB, checkpoints 51.2GB) Storage Box arşivli;
   STATE/CONTINUE_HERE güncel; ürün iddiası/ASI yok.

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
- Cava Agent Memory V1: adaptive-memory-engine doğrudan bağımlılık değil;
  opt-in Python portu (`memory_engine=False` default) frozen gate ile **PASS**
  (A recovery 3/3, context −79.4%, prompt −99.3%; B 7/7 fact/186 tok,
  deterministic; C typed+archive recall; D delta 0); main'e merge edildi;
  dar/sentetik CPU-only sonuç, ürün iddiası değil; V2 için yeni prereg gerekir.
- JEPA Round9/10 NO-GO; Round8 (2-layer predictor, aux weight 1.0) taban
  korunur. Round11 tek değişiklik: residual 2-layer predictor
  `pred = h + jepa_predictor(h)`; fresh E7 + seeds 21-23; strict G2 aynen
  (each-family >= .10 arith AND date; combined-only yetmez; ceiling .90).
  Pre-run fix sonrası tek attempt; E6/E7 tüketim kuralı; tuning yok.
- Compute Supporters terimi resmî sponsor değil (Hessian, Lium); kullanıcı
  isteğiyle README/GitHub/HF/gh-pages güncellendi; yerel-only kod kuralı sürüyor.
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
- Cava Agent Memory V1 merge (`754d2de9`): `src/atomzero/conversation_memory.py`,
  `src/atomzero/cava_agent.py`, `tests/test_agent_memory_archive.py`,
  `tests/test_agent_memory_eval_v1_contracts.py`,
  `docs/PREREG_CAVA_AGENT_MEMORY_V1.md`, `docs/RESULT_CAVA_AGENT_MEMORY_V1.md`,
  `research/agent_memory_eval.py`, manifest/fixtures/baseline+integrated JSON.
- Audit83 closure (`65d80f60`): `src/atomzero/{temporal,improvement,self_improve,doc_ingest}.py`,
  4 yeni `tests/test_*.py`, `docs/RESULT_CAVA_AGENT_SELFMAINT_V492..V495.md`, ledger.
- Audit83 paketi (`cdc791ab`): `data/cava_selfmaint_v492..v495/*`, prereg;
  review+STATE `df433097`: `docs/ADAPTIVE_MEMORY_ENGINE_REVIEW.md`.
- Round11 branch (`research/jepa-applied-round11` @ `c7d090c5`): prereg,
  E7 eval/manifest/refs, skill_fallback/aggregate, contracts; Round10 @ `2496707b`.

## Test/doğrulama komutları ve son sonuçlar
- Audit83 validate 4/4 ok (base `1fdb5deb`); mirror hidden 7P/5F->12P,
  6P/6F->12P, 6P/6F->12P, 5P/7F->12P; mirror targeted 327 base=fixed.
- Audit83 closure main targeted: temporal 35, improvement 194, self_improve
  80, doc_ingest 66 = **375 passed in 99.23s**; gates49 3/4 PASS wall 428.8s;
  ledger 227/470.
- Full pytest audit83 closure sonrası **6819 passed in 834.02s (0:13:54)**
  exit 0; memory merge sonrası koşuyor (`tmp/full_tests_after_memory_v1.log`,
  ~6835 bekleniyor); audit82 sonrası 6771 passed in 808.30s.
- Adaptive-memory-engine: `npm test` 73/73 pass (~24s), `npm run typecheck`
  exit 0; OpenCode E2E 32/32+18/18+17/17+13/13+27/27 (repo docs).
- Cava Agent Memory V1: frozen gate **PASS** (A recovery 3/3, context 607 vs
  2940 tok, prompt 676 vs 94739; B 7/7 fact/186 tok/3 refs; C recall;
  D delta 0); main'de 121 Cava+memory test passed/24.24s; eval recheck PASS.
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
- Cava Agent Memory V1 main'e merge edildi (`754d2de9`, opt-in default off;
  dar sentetik CPU-only sonuç; ürün/verimlilik iddiası yok; yalnız eski
  "contract unavailable" testi güncellendi). V2/ürün wiring için yeni gate.
- Product gate **NO-GO**; feature default-off; main'e merge yok. Round8 PASS;
  Round9/10 NO-GO; Round11 koşuyor; E3-E6 tüketildi, E7 tüketilecek; tuning yok.
- Round7-10 arşivli; R6-10 lokal kopyalar + disk (C: ~127GB boş, tmp
  10.27GB, checkpoints 51.2GB) temizlik adayı.

## Açık sorular
- Memory merge sonrası full pytest (~6835) yeşil mi?
- Round11 strict G2'yi geçer mi; Round12 (E8, seeds 24-26) ve Audit84 ne olsun?
- Product wiring gate kapsamı ve disk cleanup (checkpoints/tmp) nasıl?
