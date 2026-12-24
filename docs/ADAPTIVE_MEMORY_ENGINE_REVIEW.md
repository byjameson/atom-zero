# Adaptive Agent Memory Engine incelemesi (Cava Agent entegrasyonu için)

Tarih: 2026-12-24. Kaynak: `C:\Users\biris\Desktop\opencode\ai gelistir\agent kategori\adaptive-memory-engine`
(git `master` @ `55d3d53`, local-only; remote tanımlı değil; MIT; Node `>=24`).

## Yerel doğrulama (bu PC, 2026-12-24)

- `node --version` v24.11.0, `npm` 11.6.1.
- `npm test`: **73/73 pass** (14 test dosyası, 0 fail/skip, ~24 sn).
- `npm run typecheck`: **exit 0** (`tsc --noEmit`).
- Çalışma ağacı testlerden sonra temiz (`git status` boş).
- Repo içi test/benchmark kanıtları: `docs/TESTING.md`, `docs/BENCHMARK*.md`,
  `benchmark/results-*.json`, `tests/*.test.ts` (adapter-opencode dahil 14 dosya).

## Ne yapıyor

- **Core (`src/core/`, TypeScript, `node:sqlite`, sıfır runtime dependency,
  network/LLM/telemetry yok):** crash-safe mesaj journal/queue; SQLite WAL +
  FTS5 yapılandırılmış bellek (scope/branch/trust/provenance/pin/version);
  lossless mesaj + tool-output arşivi; deterministik retrieval ve task-focused
  bellek bloğu; context compiler (token bütçesi, archive-note sıkıştırma,
  güvenli drop); `minimal` varsayılan system-prompt optimizer; compaction
  replacement (özet LLM çağrısı yok, deterministik yeniden kurulum);
  checkpoint/rollback/fork; çevre dosya hash takibi; self-healing verification;
  metrics/cost; opt-in retention/redaction/encrypted backup; CLI.
- **Adapter'lar:** OpenCode v2.5.1 (proje-local `.opencode/plugins/...` bridge;
  hook tabanlı tam adapter), OpenAI Codex CLI (MCP stdio + hooks; kısmi),
  DeepSeek Harness (Cordis plugin; kısmi). Core harness importu içermiyor.
- **Kurulum:** proje-local `.opencode/plugins/adaptive-memory-engine/index.ts`
  → `export { default } from "<REPO>/src/adapters/opencode/index.ts";`;
  veri `~/.adaptive-memory/engine` veya `ADAPTIVE_MEMORY_DIR`; config
  `<dataDir>/config.json` veya `ADAPTIVE_MEMORY_CONFIG`; global OpenCode
  config değiştirilmiyor.

## Kanıtlanan sonuçlar (repo içi + doğrulanan)

| Kanıt | Sonuç |
|---|---|
| Unit/integration (`npm test`) | **73/73**; yerelde tekrar doğrulandı (23.9 sn) |
| Typecheck | exit 0 (yerelde tekrar doğrulandı) |
| OpenCode mock E2E'leri (docs/TESTING.md) | e2e:opencode 32/32, first-turn 18/18, revert-fork 17/17, late-attach 13/13, compaction 27/27 |
| Offline A/B (`results-offline.json`) | baseline 773,081 input token; cache-stable 547,365 (**−29.2%**), eager 163,284 (**−78.9%**); peak 66,187 → 48,632 / 16,528 |
| Task-focus (`results-task-focus.json`) | bellek bloğu 7,624 → 2,065 token (**−72.9%**), 320 → 62 record, `checksPassed: true` |
| Perf (`results-perf-large.json` + doküman) | 3k record/54MB: compileContext p50 35.0ms; 3× 147.4ms; 10× (485MB SQLite) 745.8ms; 4 process × 100 write: 0 error, integrity ok (2.73s) |
| Real-API (README/BENCHMARK_REAL_API, ücretli) | Cross-session recall: flash-1214'te baseline 1/12 check vs plugin 12/12 (6/6 run), eco 2/2; fair archive recall: prompt −57.4%, completion −51.6%, peak −61.6% (9 vs 14 main istek); compaction replacement: run1 prompt −91.2%, özet LLM çağrısı yok (plugin 3/3 run); backlog focused vs all: prompt −10.3%, blok 1,439 vs 4,488 char |
| Real-API sınırları (KNOWN_LIMITATIONS.md) | **Koşullu üstünlük**, her alanda değil: tek provider/2 model, sentetik tasklar; trivial cold-start **+5.2–6.3% prompt**; bazı cache/fresh token rejimlerinde dezavantaj; eager profil token kazancı değil; archive-recall'da baseline partial'a karşı prompt maliyeti yüksek; Gemini/Claude vb. yok |

## Cava Agent ile karşılaştırma

Mevcut Cava Agent (Atom Zero): `research/structured_controller.py` /
`cava_function_agent.py` (harness), `agent_runtime.py` (runtime),
`cava_agent.py` + `conversation_memory.py` (typed task/constraint/decision/
preference/fact, state transitions, FTS5, context compiler, priority,
MemoryExtractor, memory_ledger; Türkçe morfoloji desteği; Python/SQLite).

| Yetenek | Cava Agent | Adaptive Memory Engine |
|---|---|---|
| Typed bellek + state transitions + FTS5 | Var | Var (scope/branch/trust/version/pin) |
| Lossless mesaj + tool-output arşivi | Yok | Var (satır dilimli retrieve) |
| Token bütçeli context compiler + archive-note | Kısmi (context) | Var (quantized/cache-stable/eager) |
| Crash-safe mesaj journal/queue | Yok | Var |
| Compaction replacement (LLM'siz) | Yok | Var |
| Lazy tool exposure + 3 araç (memory/memory_search/history) | Yok | Var |
| Checkpoint/rollback/fork | Yok | Var |
| Trust sanitization + provenance | Kaynak/evidence var | Var (downgrade + pin kuralları) |
| Çevre dosya hash/self-healing | Yok | Var |
| Metrics/cost/retention/redaction/backup | Kısmi ledger | Var |
| Dil/runtime | Python | TypeScript/Node 24 (`node:sqlite`) |

## Cava Agent'a nasıl bağlanabilir

1. **OpenCode oturumları için doğrudan plugin (en hızlı test):** Cava
   geliştirme oturumları OpenCode üzerinde koşuyorsa proje-local bridge
   eklenebilir; önce geçici bir kopyada (`ADAPTIVE_MEMORY_DIR` izole) test
   edilmeli. `promptOptimizer.mode` varsayılanı `minimal` (system prompt'u
   tamamen çıkarır); ilk denemede `audit` bırakılmalı. Global OpenCode config
   değiştirilmemeli. Bu, Cava Agent ürün kodunu değiştirmez; OpenCode
   harness'ının token verimliliğini iyileştirir.
2. **Node sidecar (Python CavaAgent → Node core):** `Engine.compileContext`,
   `MemoryStore`, `ArchiveStore`, `MessageJournal`, `tools-service` için
   küçük bir JSON/stdio veya yerel CLI köprüsü; Cava Python `AgentSession`
   request öncesi/sonrası çağırır. Avantaj: test edilmiş 73 testlik çekirdek
   hazır; dezavantaj: ürüne Node 24 runtime bağımlılığı + şema/oturum eşlemesi.
3. **Python'a seçici port (önerilen ürün yolu):** `conversation_memory.py` /
   `cava_agent.py` içine öncelik sırasıyla: (a) lossless tool-output + mesaj
   arşivi ve `history` benzeri retrieve, (b) archive-note compression + token
   bütçeli context compiler, (c) deterministik compaction reconstruction,
   (d) crash-safe journal, (e) checkpoint/rollback/fork. Cava'nın mevcut
   typed memory/FTS5/Türkçe katmanı korunur; adaptive-memory-engine testleri
   ve 73 testlik contract seti Python portu için referans/eval korpusu olur.
   Node bağımlılığı yok; pre-registered gate ile ölçülür.
4. **Gate/agent tooling için cross-run bellek:** `cava_function_agent.py`
   tek-geçişli bölge rewrite ajanı olduğundan motorun compaction/arşiv
   kazancı doğrudan uygulanmaz; ancak "önceki gate/deneme bilgisi" için
   `memory` / `memory_search` benzeri kalıcı bellek Cava gate ajanına
   eklenebilir. Bu bir yetenek iddiası değil; ayrı gate konusu.

## Öneri / sonraki adım

- Hemen: Cava ürün core'una bağımlılık eklemeden, yukarıdaki 3. seçenek için
  pre-registered bir **Agent Memory Gate** taslağı hazırla: frozen küçük
  eval (uzun tool çıktıları + compaction + görevler arası recall), baseline
  (mevcut CavaAgent) vs archive/compiler'lı CavaAgent; metrik: task doğruluğu
  eşit + prompt token düşüşü (ör. archive-note/compaction senaryoları).
  Adaptive-memory-engine'in testleri ve benchmark sonuçları dış kanıt olarak
  kaydedilir; Cava için PASS olmadan verimlilik iddiası yok.
- Paralel/isteğe bağlı: OpenCode plugin'ini izole bir proje kopyasında
  `promptOptimizer.mode="audit"` ile deneyip OpenCode oturum token metriği
  toplamak; bu yalnızca harness verimliliği kanıtı olur, Cava ürün iddiası
  değildir.
