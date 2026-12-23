# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-23 19:52.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + Streamft + JEPA)
  kanıt disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye
  sokmak. JEPA ayrı applied branch + gate PASS etmeden `src/atomzero` değişmez.
  Yerel-only repo: push/PR/paylaşım yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: `3036fa57` (v400-v403 kapatıldı: hepsi
  FAIL; 4 fix + 4 hidden dosya; hidden 53; targeted 205/80/76/93; gate tally
  **184/381**). Önceki: `a2a1d130` (Streamft audit44 doc), `38531dbd` (STATE),
  `8aa7a0d8` (v400-v403 paket, base `dbc1a90f`), `77d7eb0a` (JEPA Round3 doc).
- Full suite v396-v399 closure sonrası: **5748 passed in 816.81s**
  (`tmp/full_tests_after_v399.log`, 0 failed). v400-v403 closure sonrası full
  pytest background (`tmp/full_tests_after_v403.log`, PID 55184).
- Parent repo (streamft) son commit: `d483636` (audit 44: 37 hidden passed;
  tüm streamft **1645 passed** in 206.83s; RESULT_STREAMFT_AUDIT44 atom doc).
  Audit 43 öncesi `264a675`; audit 43 tüm streamft 1608 passed.
- Cava audit 60 (v400-v403) koşuldu ve kapatıldı (`3036fa57`):
  - v400 `research_queue_page_row_nonfinite_chunks` FAIL 82.8s
  - v401 `weekly_reports_next_id_oversized_stored_id` FAIL 81.8s
  - v402 `knowledge_gaps_next_id_oversized_stored_id` FAIL 66.4s
  - v403 `experts_registry_get_oversized_int_json` FAIL 60.2s
  - Hepsi selector region `def`/decorator satırını içerdiği için strict region
    semantiği reddetti (`lines region outside function` / `region block must
    contain statements, not a full function/class`); diff 0. Ders: audit 61'de
    selector yalnız gövde satırları (def/decorator hariç).
- Lium: pod26 `brave-hawk-7a` destroy edildi (23m ~$0.10, $0.25/h; `lium ps`
  boş; bakiye **$97.84032384296104**). v400-v403 koşusu 0/4 PASS, wall 394.8s
  (`tmp/unattended_v400_403.json`, stopped_reason too-many-failures).
- JEPA Round1/2/3: **hepsi NO-GO**; Round3 (`research/jepa-applied-round3`
  head `36121ec9`, main doc `77d7eb0a`): 12/12 koşu bitti, G0/G2/G3/G4 true,
  **G1 false** (dense arith .6602 >= .50, date .3408 < .50). Modeller
  (arith/date): dense .6602/.3408, rolejepa .6870/.4333, rolece .4472/.4472,
  tokenlm .0324/.0389. G2 yalnız combined gap .1130 ile geçti (date farkı
  -.0139); frozen eval SHA `1d54792e...` korundu; `src/atomzero` dokunulmadı.
- Disk temizliği 2026-12-23: C: boş ~118.6GB; scratch_corpus_v6 Storage Box'a
  yükleme sürüyor (log hâlâ 0 byte, `tokens.bin` tamamlanınca satır basılıyor);
  doğrulama sonrası lokal silinecek. BOINC yok.

## Son yapılanlar (son 10 madde)
- v400-v403 kapatıldı (`3036fa57`): 4 FAIL (0/0/0/0); 4 fix + 4 hidden dosya;
  hidden 53; targeted 205/80/76/93; ledger **184/381**; pod26 destroy $0.10.
- Streamft audit 44 entegre (`d483636`): serve nonfinite max_tokens, verify
  triggers file decode/ValueError, adapter sidecar decoding; hidden 37; probe
  3/3; targeted 188; tüm streamft **1645 passed** in 206.83s; RESULT doc
  `a2a1d130`.
- Full suite v396-v399 sonrası: **5748 passed in 816.81s**
  (`tmp/full_tests_after_v399.log`).
- JEPA Round3 12/12 bitti + aggregate NO-GO (G1 dense date .3408); branch doc +
  summary `36121ec9`, main doc `77d7eb0a`.
- Cava audit 60 (v400-v403) üretildi: hidden 53, base 29 fail -> fixed 53 pass,
  targeted 401, probe 4/4, fresh apply eşleşti; paket+validate ok x4 (`8aa7a0d8`,
  base `dbc1a90f`); pod26 açıldı/koştu/kapatıldı.
- Streamft audit 43 entegre (`264a675`): checkpoint nonfinite alanlar,
  lm_resume bytes overflow, autotune config validation; hidden 43; probe 12/12;
  targeted 430; tüm streamft **1608 passed** in 144.65s; RESULT doc `dbc1a90f`.
- v396-v399 kapatıldı (`621dfcb1`): v398 PASS, v396/v397/v399 FAIL; hidden 46;
  targeted 63/106/90/65; ledger 184/377; pod25 destroy $0.07.
- Full suite v395 sonrası: **5702 passed in 889.52s**.
- Streamft audit 42 entegre (`d81947e`, 35 hidden, tüm streamft 1565 passed).
- Disk temizliği: Qwen2.5-* (~73GB) + HF cache (~23GB) + pip cache + eski JEPA
  temp'leri + eski audit temp'leri silindi; scratch_corpus_v6 upload sürüyor.

## Sıradaki adımlar
1. v400-v403 closure sonrası full pytest sonucunu `tmp/full_tests_after_v403.log`
   bitince STATE'e işle (beklenen ~100 test artışı).
2. Cava audit 61 (v404-v407): 4 yeni untargeted deterministic defect üret;
   selector body-only (def/decorator hariç); hidden+patch yaz, mirror doğrula,
   paketle + validate x4 + commit; yeni pod aç, koştur, kapat.
3. Streamft audit 45: 3 yeni deterministic defect üret, hidden+patch, mirror
   doğrula, parent'a explicit-path entegre et, atom RESULT doc + commit.
4. JEPA Round4: G1 dense date için train-only/dev hata analizi (frozen eval'a
   dokunmadan), yeni prereg, aynı eval SHA ile koş.
5. Disk temizliği: scratch_corpus_v6 upload doğrulaması (ARCHIVE_OK) + rapor
   (`docs/STORAGE_2026-12-23.md`); checkpoints/tmp arşiv adaylarını gözden geçir.
6. STATE/CONTINUE_HERE güncelle; pod açık kalmasın (`lium ps` boş).

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen SHA yoksa ürün/yetenek iddiası
  yok. FAIL gate'lerde de referans fix ürüne uygulanır, hidden test ayrı dosyaya
  konur, RESULT/ledger güncellenir; task reuse yok.
- Gate selector bölgesi sadece fonksiyon gövdesi olmalı; def/decorator/staticmethod
  satırları dahil edilirse model edit'i strict-region tarafından reddediliyor.
- Frozen eval üzerinde tuning yasak; NO-GO olduğu gibi kaydedilir.
- Lium gate koşuları: aynı `cava_14b_server.py` 4-bit nf4, SSH forward
  18001->pod:8000; her batch sonrası pod derhal rm, `lium ps` boş doğrula.
- `data/` gitignored -> gate paketleri `git add -f`; ilgisiz untracked dosyalar
  (kaggle/*, research/results/*, docs/drafts/*, dist_*) stage edilmez.
- Subagent modeli: `opendesign/deepseek-v4.1-flash-1214`.

## Değişen dosyalar (son commit'ler)
- Atom: `STATE.md`, `docs/JEPA_APPLIED_ROUND3.md`,
  `docs/RESULT_CAVA_AGENT_SELFMAINT_V396..V403.md`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V400..V403.md`,
  `docs/RESULT_STREAMFT_AUDIT43/44_2026-12-23.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`, `data/cava_selfmaint_v400..v403/*`,
  `src/atomzero/{knowledge_graph,instruction_verifier,briefing,weekly_reports,
  research_queue,knowledge_gaps,experts}.py`, yeni `tests/test_*`.
- Parent: `streamft/{serve,verify,adapter}.py`,
  `tests/test_streamft_audit44_*.py` (`d483636`).
- JEPA branch: `docs/JEPA_APPLIED_ROUND3.md`,
  `research/results/jepa_applied_round3_summary.json` (`36121ec9`).

## Test/doğrulama komutları ve son sonuçlar
- Full pytest v396-v399 sonrası: **5748 passed in 816.81s** (0 failed);
  v400-v403 sonrası background (`tmp/full_tests_after_v403.log`).
- Streamft audit 44: hidden 37 passed; tüm streamft **1645 passed** in 206.83s.
- Streamft audit 43: hidden 43 passed; tüm streamft **1608 passed** in 144.65s.
- v400-v403 koşu 0/0/0/0; hidden 53; targeted 205/80/76/93; ledger 184/381.
- v396-v399 koşu 1/4 PASS (v398); hidden 46; targeted 63/106/90/65;
  ledger 184/377; pod25 wall 430.7s.
- v400-v403 audit: hidden base 29 fail/24 pass -> fixed 53 passed; targeted
  401 passed; probes 4/4; validate ok x4 (`8aa7a0d8`).
- JEPA Round3 aggregate: NO-GO, G1 false; dense .6602/.3408, rolejepa
  .6870/.4333, rolece .4472/.4472, tokenlm .0324/.0389.

## Bilinen hatalar/riskler
- Gate modeli (14B 4-bit) son 2 turda 0/8 PASS; v400-v403'te region seçimi
  nedeniyle hiç edit denemesi uygulanamadı; audit 61'de body-only selector şart.
- JEPA G1 (dense anchor >= .50 iki ailede) 3 turdur geçilemedi (date .3408);
  Round4 prereg gerekli; rolejepa date rolece_final'in altında (-.0139).
- Subagent provider `opendesign/deepseek-v4.1-flash-1214` bakiye hatası
  (`insufficient_balance`) -> audit'ler doğrudan (lead agent) deterministik.
- Disk C: ~118.6GB boş; scratch_corpus_v6 upload log hâlâ 0 byte (`tokens.bin`
  tamamlanınca satır basılıyor); ARCHIVE_OK sonrası lokal silinecek
  (`tmp/archive_scratch_v6_2026-12-23.log`).
- JEPA Round3 branch worktree'sinde manifest görünürde M kalıyor (SHA doğru
  `aa30e93...`); commit edilmedi, dosyaya dokunma.
- Tüm streamft hidden testleri yeni test dosyalarıyla büyüyor; tam suite ~3-4 dk.

## Açık sorular
- JEPA Round4'te G1 için yalnız train-only veri/step stratejisi mi, yoksa
  model/architecture değişikliği mi pre-register edilmeli?
- Disk cleanup: non-keep-list checkpoints (~37GB) ve atom-zero-clean/tmp
  (~10.3GB) adayları için archive/sil kararı.
