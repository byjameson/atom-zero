# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-23 22:27.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + Streamft + JEPA)
  kanıt disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye
  sokmak. JEPA ayrı applied branch + gate PASS etmeden `src/atomzero` değişmez.
  Yerel-only repo: push/PR/paylaşım yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: **`da780f29`** (v412-v415 audit-63 paketi,
  validate ok x4, base `a97832b9`). Öncesi: `a97832b9` (STATE full suite +
  audit46), `d03a8bba` (audit46 RESULT+STATE), `b57c5afa` (v408-v411 closure,
  2/4 PASS, tally **188/389**).
- Full atom pytest v408-v411 closure + audit46 sonrası: **5895 passed in
  1065.57s** (0 failed, exit 0, `tmp/full_tests_after_v411.log`).
- Parent streamft audit 46 entegre: parent commit **`ceaf187`**; atom RESULT
  `docs/RESULT_STREAMFT_AUDIT46_2026-12-23.md`; hidden 35; full streamft
  **1714 passed in 260.91s** (ilk koşuda 1 flaky Windows ConnectionAbortedError;
  ilgili test tek başına pass, temiz rerun yeşil).
- Cava audit 62 (v408-v411) kapandı: 2/4 PASS (v408/v411), hidden 43,
  targeted 104/81/46/87=318, ledger 188/389, pod28 destroy, bakiye o an
  $97.66331113053049.
- Cava audit 63 (v412-v415) **paketlendi (`da780f29`)**: mirror hidden 45
  (base 20 fail/25 pass -> fixed 45 pass), targeted 104/39/31/77 = 251 both,
  probe 4/4, `fixed==fresh_apply`, base!=fixed sadece 4 modül; `gate_loop
  --validate` x4 verdict ok (`tmp/validate_v412..415.json`).
  - v412 `doc_memory_sync_directory_dot_empty_prefix` (`sync_directory`
    1071; `.` -> prefix empty hatası)
  - v413 `conversation_memory_apply_classifier_malformed_return`
    (`_apply_classifier` 392:395; string->karakter tag, int->TypeError)
  - v414 `claims_comparison_features_turkish_entity_fold`
    (`_comparison_features` 206:207; U+0130 -> i+U+0307 eşleşmiyor)
  - v415 `tool_planner_text_del_control_char` (`_text` 43; DEL 0x7f kabul)
  - Audit 63 pod: `atomzero-gates29` / `noble-orbit-0f` id
    `080f3641-53fb-482b-a11a-7a3b754b6391`, RTX 4090 $0.30/h, TTL 2h,
    SSH `209.135.147.172:40200`; setup arka planda başladı 22:24
    (`...\gates29_setup.log`). Hazır olunca tunnel + unattended v412-v415.
- JEPA Applied Round4 (C1b) **frozen**: branch `research/jepa-applied-round4`,
  commit `bf969b1a` + **addendum `26f1bb2f`** (compute transport Lium).
  `dim=128, steps=16000`, aynı Round3 augmentation manifesti (`f107c02a...`),
  aynı eval SHA'ları (`aa30e93c...` / `1d54792e...`), expected params dense
  1,725,952 / rolejepa 1,791,872 / rolece_final 1,725,952 / tokenlm 1,330,304.
  Local deneme `rolece_dense` seed0 12500/16000'da (2349.2s) durduruldu;
  partial log `...\jepa_applied_round4_artifacts_local_partial`, skorlanmadı,
  aggregate dışı. **Final 12 koşu Lium RTX 4090'da**:
  pod `atomzero-jepa4` / `eager-lion-f9` id
  `a1deda29-6bfb-4a2e-8488-117735d7b0d9`, $0.25/h, TTL 6h (local 04:20),
  SSH `105.30.48.146:20031`; remote `/workspace/jepa4` hash `CHECK_OK`
  (torch 2.12.0+cu130 CUDA, tokenizers 0.23.3); driver 22:23:15'te başladı;
  ilk ölçüm ~89 step/s (`rolece_dense s0` 6500/16000 73s) -> 12 koşu tahmini
  ~30-60 dk. Lokal watcher (`jepa4_watch.py`, log `jepa4_watch.log`) dakikada
  bir kontrol ediyor; bitince JSON'ları indirip pod'u destroy, `lium ps` +
  balance, sonra aggregate çalıştıracak.
- JEPA Round1/2/3 hepsi NO-GO; Round3 G1 false (dense arith .6602, date .3408);
  diagnosis underfitting + date day-precision (frozen eval yüklenmedi).
- Disk: Storage Box arşivi **tamamlandı**: `scratch_corpus_v6` remote
  `/atomzero-archive/2026-12-23/scratch_corpus_v6` 2 dosya / 12,000,009,243
  byte / 0 mismatch; lokal silindi (`ARCHIVE_OK` 22:14:44;
  `docs/STORAGE_2026-12-23.md`). BOINC yok.

## Son yapılanlar (son 10 madde)
- v412-v415 audit-63 paketi + validate x4 commit (`da780f29`); audit63 pod
  setup başlatıldı.
- JEPA Round4 Lium'a taşındı: addendum `26f1bb2f`, pod `atomzero-jepa4`,
  remote driver + lokal watcher başladı (22:23); local partial durduruldu.
- Storage Box upload `ARCHIVE_OK`: remote 2 dosya 12.0GB doğrulandı, lokal
  `scratch_corpus_v6` silindi; `docs/STORAGE_2026-12-23.md` güncellendi.
- Full atom pytest 5895 passed (1065.57s) ve STATE commit `a97832b9`.
- Streamft audit 46 parent commit `ceaf187` + atom RESULT doc `d03a8bba`;
  full streamft 1714 passed.
- v408-v411 kapatıldı (`b57c5afa`): 2/4 PASS, hidden 43, ledger 188/389.
- JEPA Round4 prereg/script/aggregate/test freeze (`bf969b1a`); 7 test pass.
- v404-v407 kapatıldı (`57cd4f04`): 2/4 PASS; full suite 5852 passed.
- Streamft audit 45 entegre (`17b665b`): hidden 34; full 1679 passed.
- Streamft audit 44 entegre (`d483636`): hidden 37; full 1645 passed.

## Sıradaki adımlar
1. JEPA watcher bitince (`jepa4_watch.log`/notification): indirilen 12 run
   JSON, aggregate sonucu (`jepa_applied_round4_summary.json`), `lium ps` boş
   ve balance kontrol; sonucu branch'e dürüstçe commit et + `docs/
   JEPA_APPLIED_ROUND4.md`; NO-GO/PASS'e göre Round5 kararı.
2. gates29 setup bitince SSH tunnel `18001->8000`, health preflight, sonra
   `ATOMZERO_MODEL_TIMEOUT=120 python research/unattended_loop.py --gates
   cava_selfmaint_v412,cava_selfmaint_v413,cava_selfmaint_v414,
   cava_selfmaint_v415 --url http://127.0.0.1:18001/generate --threshold 0
   --max-failures 4 --out tmp/unattended_v412_415.json`; bitince pod destroy
   + `lium ps` boş + balance.
3. v412-v415 kapat: 4 reference patch'i uygula, hidden testleri
   `tests/test_doc_memory_sync_directory_dot_empty_prefix.py`,
   `tests/test_conversation_memory_apply_classifier_malformed_return.py`,
   `tests/test_claims_comparison_features_turkish_entity_fold.py`,
   `tests/test_tool_planner_text_del_control_char.py` olarak koy; targeted
   104/39/31/77 ve combined çalıştır; 4 RESULT doc + ledger güncelle; commit;
   sonra full atom pytest + STATE.
4. Audit 63 sonrası audit 64 adayları (subagent + doğrulama) planla.
5. Storage Box sonrası disk temizliği adayları: non-keep-list checkpoints
   (~37GB), atom-zero-clean/tmp (~10.3GB) review/archive.
6. STATE/CONTINUE_HERE güncel tut; iki Lium pod'un da kapandığını doğrula.

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen SHA yoksa ürün/yetenek iddiası
  yok. FAIL gate'lerde de referans fix ürüne uygulanır, hidden test ayrı dosyaya
  konur, RESULT/ledger güncellenir; task reuse yok.
- Gate selector bölgesi sadece fonksiyon gövdesi olmalı; def/decorator satırı
  dahil edilirse model edit'i strict-region tarafından reddediliyor.
- Frozen eval üzerinde tuning yasak; NO-GO olduğu gibi kaydedilir.
- JEPA Round4 tek frozen değişiklik C1b: dim 96->128 + steps 8000->16000
  (confounded capacity+optimization; PASS/NO-GO'da tek faktöre atıf yok).
  Compute transport Lium addendumu 26f1bb2f: config/script/eval/gate aynı,
  tüm final 12 koşu aynı RTX 4090'da; local partial skorlanmadı/aggregate dışı.
- Lium gate koşuları: aynı `cava_14b_server.py` 4-bit nf4, SSH forward
  18001->pod:8000; her batch sonrası pod derhal rm, `lium ps` boş doğrula.
- `data/` gitignored -> gate paketleri `git add -f`; ilgisiz untracked dosyalar
  (kaggle/*, research/results/*, docs/drafts/*, dist_*, docs/BATCH_1.7.0_PLAN.md)
  stage edilmez.
- Subagent modeli: parent OpenCode oturum modelini miras alır; `model`
  parametresi verilmez (`opencode-go/deepseek-v4.1-flash`).

## Değişen dosyalar (son commit'ler)
- Atom (`da780f29`): `docs/PREREG_CAVA_AGENT_SELFMAINT_V412..V415.md`,
  `data/cava_selfmaint_v412..v415/{hidden/test_t1.py,issues/t1_task_atomicity.md,
  reference_patch.py,run_gate.py}`.
- Atom (`a97832b9`): `STATE.md`; (`d03a8bba`):
  `docs/RESULT_STREAMFT_AUDIT46_2026-12-23.md`, `STATE.md`.
- JEPA branch (`research/jepa-applied-round4` @ `26f1bb2f`):
  `docs/JEPA_APPLIED_ROUND4_PREREG_ADDENDUM.md`;
  `bf969b1a`: `docs/JEPA_APPLIED_ROUND4_PREREG.md`,
  `research/jepa_applied_round4_{skill_fallback,aggregate}.py`,
  `research/jepa_applied_round4_aug_manifest.json`,
  `tests/test_jepa_applied_round4_contracts.py`.
- Uncommitted docs: `STATE.md`, `docs/STORAGE_2026-12-23.md`.

## Test/doğrulama komutları ve son sonuçlar
- Full pytest v408-v411 closure + audit46 sonrası: **5895 passed in 1065.57s**
  (0 failed, exit 0, `tmp/full_tests_after_v411.log`).
- v412-v415 audit-63: hidden base 20 fail/25 pass -> fixed **45 passed**;
  targeted 104/39/31/77 = **251 passed** both mirrors; probe 4/4
  DEFECT_PRESENT -> FIXED; fixed==fresh_apply (92 src files);
  validate x4 verdict ok (`tmp/validate_v412..415.json`).
- JEPA Round4 contracts: 7 passed in 30.38s; freeze-aug SHA `f107c02a...`.
- JEPA remote ölçüm: `rolece_dense s0` 6500/16000 73.2s (~89 step/s).
- Streamft audit 46: hidden 35 passed; full streamft **1714 passed, 260.91s**.
- v408-v411 koşu 2/4 PASS; hidden 43; targeted 104/81/46/87=318;
  ledger 188/389; session wall 477.3s.
- Streamft audit 45: hidden 34; full 1679 passed; audit 44: hidden 37; full 1645.

## Bilinen hatalar/riskler
- İki Lium pod'u aktif: JEPA `eager-lion-f9` ($0.25/h, TTL 6h; watcher bitince
  destroy edecek) ve gates29 `noble-orbit-0f` ($0.30/h, TTL 2h; gate koşusu
  bitince manuel destroy edilmeli). TTL'ler dolmadan işleri bitir/kapat.
- Gate modeli (14B 4-bit) v404-v407 ve v408-v411'de 2/4 PASS verdi
  (v405/v409 SyntaxError, v406 partial edit, v410 region parse); body-only
  selector kuralı korunmalı.
- JEPA G1 (dense anchor >= .50 iki ailede) 3 turdur geçilemedi (date .3408);
  Round4 C1b devam ediyor; G2 kırılgan; PASS garanti değil. Local partial
  koşu addendum ile geçersiz/dışlanmış durumda.
- Parent full streamft ilk koşuda 1 flaky Windows ConnectionAbortedError verdi
  (`test_streamft_audit22_*`); tek başına pass, temiz rerun 1714 passed.
- JEPA worktree'sinde LF'e çevrilen tracked dosyalar git'te M görünür
  (line-ending); eval/aug manifest SHA'ları LF working copy'ye göre doğru;
  commit'lere ilgisiz dosya eklenmez.

## Açık sorular
- JEPA Round4 sonucu G1'i geçecek mi; değilse Round5 için hangi train-only
  değişiklik (arch/objective/data) pre-register edilmeli?
- Audit 63 (v412-v415) model başarısı ne olacak; audit 64 adayları için hangi
  yeni subagent kapsamları açılmalı?
- Disk cleanup: non-keep-list checkpoints (~37GB) ve atom-zero-clean/tmp
  (~10.3GB) için archive/sil kararı.
