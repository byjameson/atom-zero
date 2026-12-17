# HANDOFF - Atom Zero / JEPA (2026-12-17)

Bu doküman oturumu devralacak ajan içindir. Projeyi, mimariyi, yapılanları,
deney sonuçlarını, kararları ve kalan işleri kaydeder.

## 0. Kısa özet: nereden devam

- Proje: **Atom Zero**, yerel çalışan bir AI asistanı; hedef ASI'ye doğru
  sürekli geliştirme. Artık **yalnızca bu PC'de** geliştiriliyor, hiçbir yere
  yayınlanmıyor (GitHub push yok, public HF/Kaggle yüklemesi yok).
- Odak: **JEPA** (Joint Embedding Predictive Architecture) araştırması ve
  **gate döngüsü** (Atom Zero'nun kendi kendini geliştirme ölçümü).
- Gate tally: **67/109**. 19 doğrulanmış paket (v132-v150) GPU olmadığı için
  hiç koşulmadı.
- JEPA dalı: `research/jepa-spike`. En güçlü sonuç: recurrent JEPA
  derinlik genellemesi (1.7M/4M/13M, 3 seed, 4x menzil).
- Repo: `C:\Users\biris\Desktop\opencode\ai gelistir\atom-zero-clean`

## 1. Projenin amacı

Kullanıcının hedefi: Atom Zero'yu geliştirirken yeni dallar açmak, mevcut
dalları geliştirmek ve bu dalların birbirini beslediği bir döngüyle sürekli
ilerlemek. Uzun vadede Artificial Superintelligence. Kullanıcı önce ücretsiz
GPU kaynaklarını (lokal RTX 3050 → Colab → Kaggle), gerektiğinde vast.ai'yi
kullanmamızı istiyor.

## 2. Çalışma ortamı

- Windows 10/11, Python 3.11.9, PowerShell kabuğu.
- Donanım: NVIDIA RTX 3050 Laptop GPU, 6 GB VRAM; CPU; ~31 GB RAM.
- Git repo'ları:
  - `atom-zero-clean` (bu proje, kendi .git'i)
  - Üst dizin `ai gelistir` ayrı bir git repo'su: `streamft/` ve `research/`
    orada yaşıyor (streamft'in kendi .git'i yok).
- `data/` .gitignore'da; gate paketleri `git add -f` ile ekleniyor.

## 3. Mimari ve önemli dizinler

- `src/atomzero/` - ürün paketi (Python).
  - `chat_server.py` (~7000 satır): HTTP sunucusu ve tüm endpoint'ler.
  - `agent_runtime.py` (~2100): CLI/agent oturumu, komut yönlendirme.
  - `briefing.py` (~2600): briefing/görev/etiket yönetimi + CLI.
  - `doc_memory.py` (~2400): SQLite + FTS5 + vektör/ANN arama, chunking.
  - `conversation_memory.py` (~730): tipli konuşma hafızası (state machine).
  - `skills.py` (~550): bildirimsel beceriler, zincir çalıştırma.
  - `improvement.py` (~1050): iyileştirme planları, karar defteri (ledger).
  - `proactive.py` (~1020): proaktif mesaj kararı (günlük limit, sessiz saat).
  - `safety.py` / `ml_safety.py`: güvenlik filtresi (kural + opsiyonel ML).
  - `jepa.py`: JEPA bileşenleri (bu oturumda eklendi, JEPA dalında).
  - Diğerleri: `doc_ingest`, `knowledge_graph`, `relations`, `timeline`,
    `temporal`, `freshness`, `claims`, `contradictions`, `citation_gate`,
    `answerability`, `version_diff`, `weekly_reports`, `memory_ledger`,
    `research_queue`, `knowledge_gaps`, `feedback`, `accepted_tools`,
    `self_code`, `audit`, `morphology`, `routed`, `transformer`, `lora`,
    `calibrate`, `copy_tool`, `copy_router`, `tool_planner`, `escalation`,
    `reliability`, `defect_scan`, ...
- `research/`: gate harness'i ve deney betikleri.
  - `cava_function_agent.py`: gate ajanı; `replace_region`, `_region_statement`.
  - `gate_loop.py`: paket keşfi, `--validate` (base-fail/reference-pass),
    `--run`.
  - `unattended_loop.py`: çoklu gate oturumu, `--cleanup-cmd`.
  - `jepa_probe.py`, `jepa_vs_lm.py`, `jepa_recurrent.py`,
    `jepa_text_probe.py`: JEPA deneyleri.
- `data/cava_selfmaint_v*/`: gate paketleri (hidden test, reference_patch.py,
  issue, run_gate.py) ve tüketilenlerin `results/`.
- `docs/`: `PREREG_CAVA_AGENT_SELFMAINT_V*.md`,
  `RESULT_CAVA_AGENT_SELFMAINT_V*.md`, `UNATTENDED_LOOP_2026-12-15.md`,
  `JEPA.md` (JEPA araştırma/deney günlüğü), `CONTINUE_HERE.md`.
- `tests/`: ~3000+ test.

## 4. Dallar ve son commit'ler

- `main` (ürün + gate paketleri): son commit `fd13acec`
  ("fix: localize aware timestamps and keep unrestorable tag tasks").
  Önemli son commit'ler: `b1588bc5` (local-only kuralı),
  `49d2a3e2` (v148-v150 paketleri), `79d1269d`, `c25c27ab`, `0e472c27`
  (improvement), `438fedd0`, `fd13acec` (briefing), `e834b3b4`
  (doc_memory atomiklik), `35f89b8d` (doc_memory 4 düzeltme),
  `46d66864`, `92390fcf`, `2e048faf` (skills), `d56e55f4`, `350ac9df`,
  `d4e94157` (agent_runtime).
- `research/jepa-spike` (JEPA araştırması): son commit `3b7c46f5`
  ("research: confirm the pooled-window probe over three seeds").
  Başlangıç noktası `eb499138`.

Not: Bu oturumda JEPA işleri hep `research/jepa-spike` üzerinde, agent/ürün
düzeltmeleri ise `main` üzerinde yapıldı. Dosya yolu hataları birkaç kez dal
karışıklığından çıktı: `research/jepa_*.py` YALNIZCA JEPA dalında var.

## 5. Gate döngüsü (self-maintenance)

Protokol:
- Her gate önce pre-registration commit'i (`docs/PREREG_..._V<N>.md`), sonra
  paket (`data/cava_selfmaint_v<N>/`) gerektirir.
- `gate_loop.py --validate` paketi geçici bir worktree'de dener: gizli test
  base'de başarısız, referans yamadan sonra geçmeli.
- Ajan (`cava_function_agent.py`) tek bir bölgeyi (`--replace-region`) düzenler,
  sınırlı sayıda onarım turu yapar, 600 s bütçe.
- Model: Qwen2.5-Coder-14B-Instruct, Colab T4 üzerinde, VPS ters tüneli +
  yerel `18001` yönlendirmesi ile. `ATOMZERO_MODEL_TIMEOUT=120`.
- Bir gate tüketildikten sonra tekrar koşulmaz.

Tally: **67/109** (son tüketilenler):
| Gate | Sonuç | Not |
|---|---:|---|
| v123 | 1/1 PASS | |
| v124 | 0/1 | regex group/timeout |
| v125 | 0/1 | NameError |
| v126 | 0/1 | `low.split()` kısmi çözüm |
| v127 | 0/1 | `delta.squeeze(1)` IndexError |
| v128 | 0/1 | indeks kayması |
| v129 | 0/1 | uç nokta koptu (altyapı) |
| v130 | **1/1 PASS** | |
| v131 | 0/1 | boş bölge blokları |

Tüketilmemiş ve doğrulanmış paketler: **v132-v150 (19 gate)**.
- v132 `chat_human_thank_you_question`
- v133 `instruction_check_list_items_multiple_and`
- v134 `neural_embedder_embed_empty`
- v135 `instruction_check_sentences_splitting`
- v136 `safety_has_short_stem_prefix`
- v137 `chat_human_name_fact_boundary`
- v138 `instruction_check_list_items_empty_parts`
- v139 `briefing_rename_task_tag_atomicity`
- v140 `accepted_tools_load_tools_payload_type`
- v141 `copy_tool_extract_bracket_aside`
- v142 `weekly_reports_markdown_non_utf8`
- v143 `feedback_store_load_non_utf8`
- v144 `claims_cli_file_non_utf8`
- v145 `consensus_cli_file_non_utf8`
- v146 `temporal_cli_file_non_utf8`
- v147 `ml_safety_head_threshold_validation`
- v148 `conversation_memory_tag_truncation`
- v149 `conversation_memory_generator_tags`
- v150 `conversation_memory_terminal_initial_state`

Neden koşulmadılar: GPU uç noktası yok. Colab GPU kotası dolu ("GPU arka ucuna bağlanılamıyor"), Kaggle kerneli kuyrukta başlamadı, vast.ai bakiyesi yalnızca **$0.31**.

Gate sonuçları: RESULT dokümanları `docs/RESULT_CAVA_AGENT_SELFMAINT_V*.md`,
oturum kayıtları `docs/UNATTENDED_LOOP_2026-12-15.md`.

## 6. JEPA kolu (`research/jepa-spike`)

### Kütüphane: `src/atomzero/jepa.py`
- `StepEncoder(dim, slots, heads)`: adım token'larını K normalleştirilmiş latent
  slota attention-pooling ile indirger; `mask` ile padding desteği var.
- `LatentPredictor(dim, slots, heads, ff, layers)`: latent bloklar üzerinde
  nedensel tahmin (blok t → t+1).
- `jepa_loss(pred, target)`: stop-gradient hedefe MSE.
- `HaltingHead`, `halting_loss(probs, lengths)`, `halt_steps(probs, threshold)`.
- `ema_update(target, source, decay)`.
- `sigreg(z, directions, knots, t_max)`: Epps-Pulley istatistiğiyle izotropik
  Gauss düzenlileştirmesi (LeJEPA).
- `vicreg_terms(z)`: VICReg varyans + kovaryans terimleri.
- `rollout_latents(predictor, latents, steps)`: kapalı döngü latent rollout.
- `fit_linear_map(source, target, ridge)`: Platonic Reasoning'deki tek lineer
  hizalama haritası (kapalı form ridge).
- Testler: `tests/test_jepa.py`, son koşu **24 passed**.

### Deneyler ve sonuçlar
Kaynaklar ve tam tablo: `docs/JEPA.md`.

1. **Probe** (`research/jepa_probe.py`): 8-durumlu permütasyon, RTX 3050'de
   3.24 s: JEPA nearest-target isabeti **1.00**, kimlik tabanı **0.00**,
   hedef yayılımı 1.04 (çökme yok).
2. **Tek geçişli karşılaştırma** (`research/jepa_vs_lm.py`, 14.2M parametre,
   fark ~%1): depth 4 doğrulukları:
   - LM: **0.2959** (2 seed)
   - EMA hedefli JEPA: **0.2959** (4 seed)
   - VICReg JEPA: 0.2676 (2 seed)
   - SIGReg JEPA: 0.1220 (2 seed)
   - Rollout, 2 katmanlı predictor, karışık derinlik eğitimi, pozisyon
     jitter'ı: hepsi negatif.
   - Derinlik 5'te iki model de tam **0.0** (uzunluğa kilitlenme).
3. **Recurrent JEPA** (`research/jepa_recurrent.py`) - **en güçlü olumlu sonuç**:
   yalnızca depth 4'te eğitim, aynı hücre tekrarlanıyor:
   - 1.73M: depth 4/5/6/8/12/16 hepsinde **1.00** (3 seed); depth 32: 0.59,
     depth 64: 0.07.
   - 3.87M: lr 5e-4, 6000 adım → depth 4/8/16: **1.00**.
   - 13.2M: lr 2e-4, 8000 adım → depth 4/8/16: **1.00** (684 s).
   - Derinlik 8 tabanı, 20k adım: depth 8/16/32: **1.00** → 4x menzili göreli.
4. **Halting**: durum tabanlı hedef (soğurucu sıfır) ile 4x derinlikte gerçek
   terminal adımla **%99 birebir durma**; uzunluk tabanlı hedefle genelleşmiyor.
5. **Metin probe'u** (`research/jepa_text_probe.py`, doküman cümleleri adım):
   - Son cümle doc-probe (3 seed): JEPA 0.0838 vs LM 0.0914.
   - Pencere ortalaması doc-probe (3 seed): **JEPA 0.1405 vs LM 0.1365**.
   - Sonraki cümle getirimi, 300 doküman, window 8 (6 seed): **JEPA 39.2%**
     vs LM 37.9%.
   - 600 doküman (3 seed): **JEPA 32.5% vs LM 42.8%** (LM önde).
   - 300 doküman, window 16 (2 seed): JEPA 43.7% vs LM 23.4%.

### Yorum
JEPA'nın sağlam kazancı uzunluktan bağımsız latent yineleme ilkesinde:
derinlik genellemesi 3 ölçekte ve 3 seed'de kanıtlandı. Metin temsillerinde
ise LM ile başa baş ya da geride. Anti-collapse için EMA ve VICReg SIGReg'den
çok daha iyi.

## 7. Agent/ürün kolu: bulunan ve düzeltilen bug'lar

Subagent madenciliği + bağımsız doğrulama ile:
- `agent_runtime.py` (`d4e94157`, `350ac9df`, `d56e55f4`):
  1. `research` belge hafızası yokken `ValueError` fırlatıyordu → normal cevap.
  2. Başarısız görev önizlemesi bayat bekleyen aksiyonu bırakıyordu.
  3. `tag audit action delete extra` fazladan kelimeyi filtre sanıyordu.
  4. `confirm plan` atomik değildi → rollback + plan korunuyor.
- `skills.py` (`2e048faf`, `92390fcf`, `46d66864`):
  1. Şablon yer tutucuları yeniden ikame ediliyordu (enjeksiyon).
  2. String boolean'lar ters okunuyordu (`"false"` → True).
  3. `match` `_compiled` yoksa KeyError veriyordu; devre dışı skill eşleşiyordu.
  4. `execute_chain` `{query}` içermeyen prompt'a önceki cevabı iletmiyordu.
  5. CLI hata yollarında exit 0 dönüyordu.
- `doc_memory.py` (`35f89b8d`, `e834b3b4`): bayat vektör önbelleği, `kind`
  filtresinin FTS isabetlerine uygulanmaması, embedding isabetlerinde metadata
  eksikliği, eklemenin provenance'ı sıfırlaması, `add_blocks_result` atomikliği.
- `improvement.py` (`0e472c27`, `c25c27ab`, `79d1269d`): `known`/`learned`
  boşluklarının hâlâ bekleyen sayılması, imkânsız gate özetlerinin geçmesi,
  `runner_audit` yanlış anahtar, büyük tamsayı önceliğinde OverflowError,
  ISO olmayan `at` kabulü.
- `briefing.py` (`438fedd0`, `fd13acec`): null durumun "open" sayılmaması,
  briefing'in oturum verisini alias'laması, tz-aware damganın yerelleştirilmemesi,
  undo edilemeyen görev etiketinin kaybolması.
- `streamft/data.py` (üst repo): büyük korpusu tek seferde tokenize etmenin
  bellek hatası → satır hizalı parçalama; 1.1MB metinde parçalı = tek seferlik
  tokenizasyon doğrulandı.

Test durumu:
- `main`: son tam paket **3035 passed** (briefing düzeltmelerinden önce);
  sonrasında `tests/test_briefing.py` 35 passed, `test_doc_memory.py` 39,
  `test_improvement.py` 133. **Tam paket yeniden koşulmalı.**
- `research/jepa-spike`: son tam paket **3038 passed** (maske testinden önce);
  `tests/test_jepa.py` son 24 passed.

## 8. Altyapı

- **vast.ai**: API anahtarı `Desktop/vastai.txt`; `vastai` CLI kurulu;
  `~/.config/vastai/vast_api_key` ayarlı. Bakiye **$0.31 kredi** (ödenmiş 0).
  Açık instance yok (`vastai show instances` → `[]`). Ucuz GPU'lar mevcut
  (T4, RTX 3060, A4000...). 14B sunucu için bakiye yetersiz görünüyor.
- **Storage box**: `u734861.your-storagebox.de`, kullanıcı `u734861`,
  port **23** (SFTP/SSH). Erişim doğrulandı; `atomzero-archive/` klasörü var;
  yazma/silme çalışıyor. Gerekince arşiv diski olarak kullanılacak.
- **streamft**: üst dizin `streamft/` (ayrı .git yok; üst repo `ai gelistir`).
  `streamft fit` çalışıyor; `streamft data` ilk denemede Rust bellek hatası
  verdi, `data.py` düzeltildi, sonraki denemelerde çıktı üretmedi (boş dizin).
  JEPA'yı streamft ile eğitmek için `StreamingLoRATrainer` alt sınıflanıp LM
  kaybı yerine JEPA kaybı konabilir; henüz yapılmadı.
- **VMware Ubuntu**: kullanıcı `byjameson`, şifre `arslan123` - henüz
  kullanılmadı; testler Windows'ta koşuldu.
- **Subagent'lar**: OpenCode subagent mekanizması çalışıyor; madenci oturumları
  uygulama kapanınca kaybolur.

## 9. Teknik kararlar ve gerekçeleri

1. **Proje local-only** (AGENTS.md): GitHub push, PR, public HF/Kaggle yüklemesi,
   sosyal/blog paylaşımı yok. Gerekçe: kullanıcı talebi (2026-12-16/17).
   CI de yok; doğrulama yerel `python -m pytest -q` ile.
2. **Gate protokolü**: önce pre-registration commit, tek bölge düzeltmesi,
   base-fail/reference-pass zorunlu, tüketilen görev tekrar kullanılmaz.
   Gerekçe: ölçülebilir, tekrarlanabilir self-maintenance kanıtı; ASI/RSI
   iddiası yalnızca ön-kayıtlı gate geçerse.
3. **JEPA ayrı dalda** (`research/jepa-spike`), ürün `main`'de. Gerekçe:
   kullanıcı "yeni bir dal açarak JEPA'ya geçelim" dedi; iki hat karışmasın.
4. **Gate modeli**: Qwen2.5-Coder-14B-Instruct, Colab T4, VPS tüneli.
   Gerekçe: 6 GB lokal kart 14B'yi taşıyamıyor (ölçüldü: ~2.97 tok/s).
5. **JEPA'da anti-collapse**: EMA hedef veya VICReg; SIGReg bu görevde zayıf.
   Gerekçe: eşit bütçeli karşılaştırma sonuçları.
6. **Recurrent JEPA**: uzunluktan bağımsız hücre tekrarı. Gerekçe: tek geçişli
   model depth 5'te 0.0 veriyordu; yineleme 4x menzilde 1.00 veriyor.
7. **Eşleştirilmiş yardımcı kayıplar**: JEPA'yı LM ile karşılaştırırken her iki
   tarafa aynı ek hedefleri vermek. Gerekçe: eşleşmemiş başlıklar yanıltıcı
   sonuç verdi (halting kaybı JEPA'yı 0.33→0.89, LM'i 0.31→0.84 yaptı).
8. **Subagent madenciliği + bağımsız doğrulama**: subagent bulgusunu körü körüne
   paketlememek. Gerekçe: birkaç kez şekil/anahtar detayı yanlış raporlandı
   (ör. v141 seçici, v148 referans bölgesi doğrulamada yakalandı).

## 10. Yarım kalan işler

- **v132-v150 gate'leri**: hiç koşulmadı; GPU gerekli.
- **proactive.py** (subagent bulguları, doğrulama durumu):
  - DOĞRULANDI ama DÜZELTİLMEDİ:
    1. `_safe_int` `OverflowError` sızdırıyor: `state["count"] = float("inf")`
       iken `should_initiate` çöküyor. Düzeltme: `except` içine
       `OverflowError` eklemek.
    2. `build_candidate` öncelik sırası çelişkisi: `pending_gaps` (priority 60)
       `claim_gaps` (65) önünde dönüyor. Düzeltme: dal sırasını önceliklere
       göre değiştirmek veya numaraları düzeltmek.
  - DOĞRULANMADI (subagent raporu): config argümanı verilince ack nedeni
    kayboluyor; çift ack iki günlük limit harcıyor; bilinmeyen pid'de yanlış
    neden bastırılıyor.
- **JEPA**: halting afin görevde uzunluğa kilitli; metin tarafında 600 dokümanda
  LM önde; stokastik latent dalı negatif.
- **streamft**: veri hattı son denemede çıktı üretmedi; JEPA entegrasyonu yok.
- **VMware test yolu** ve **storage box** henüz gerçek iş için kullanılmadı.

## 11. Sıradaki görevler (öncelik sırasıyla)

1. **GPU kapasitesi bul** (Colab kotası sıfırlanınca / Kaggle oturumu boşalınca /
   vast.ai bakiyesi yüklenince). Sonra T4 uç noktasını kur ve v132-v150'yi koştur.
2. `proactive.py`'de doğrulanmış iki kusuru düzelt (`_safe_int`, öncelik sırası),
   her biri için regresyon testi ekle.
3. `main` üzerinde tam test paketini yeniden koş (briefing düzeltmelerinden
   sonra).
4. JEPA dalında: doc-probe farkını kapatacak deneyleri sürdür (daha fazla seed,
   adım segmentli izler), halting'i uzunluktan bağımsız hale getir.
5. streamft veri hattını çöz; JEPA kaybını streamft'in akış eğiticisine entegre
   etmeyi değerlendir.

## 12. Komutlar

Testler:
```
python -m pytest -q
python -m pytest tests\test_jepa.py -q
python -m pytest tests\test_briefing.py tests\test_doc_memory.py tests\test_improvement.py -q
```

Gate durumu ve doğrulama:
```
python research\gate_loop.py --list
python research\gate_loop.py --gate cava_selfmaint_v132 --validate
```

GPU uç noktası açılınca gate oturumu (gate listesini güncel tut):
```
python research\unattended_loop.py --gates cava_selfmaint_v132,cava_selfmaint_v133,cava_selfmaint_v134 --url "http://127.0.0.1:18001/generate" --threshold 0 --max-failures 2 --out tmp\unattended.json --cleanup-cmd "python tmp\cleanup_v123_v125.py"
```
(Colab notebook: `kaggle/cava_14b_server_colab.ipynb`; VPS ters tüneli 18000;
yerel yönlendirme `ssh -N -L 18001:127.0.0.1:18000 root@116.203.85.37`.)

JEPA:
```
# JEPA dalina gec
git checkout research/jepa-spike

python research\jepa_probe.py --steps 400
python research\jepa_vs_lm.py --steps 4000 --seeds 2
python research\jepa_recurrent.py --steps 3000 --eval-depths 4 8 16
python research\jepa_recurrent.py --dim 512 --ff 2048 --cell-layers 4 --steps 8000 --lr 2e-4 --eval-depths 4 8 16
python research\jepa_text_probe.py --limit-docs 300 --steps 3000 --window 8
```

vast.ai:
```
vastai show instances
vastai search offers "num_gpus=1 dph_total<0.3" -o dph_total
```

## 13. Bilinen tuzaklar

- `research/jepa_*.py` yalnızca `research/jepa-spike` dalında; `main`'de yok.
- Yerel denemelerde `atomzero` bazen kurulu (eski) paketten import edilir:
  doğru sonuç için `$env:PYTHONPATH="src"` kullan.
- `data/` gitignored: paketleri commit etmek için `git add -f`.
- PowerShell `git`/`ssh` çıktısını stderr üzerinden "hata" gibi gösterir;
  gerçek çıkış kodu ayrıca kontrol edilmeli.
