# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-23 21:42.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + Streamft + JEPA)
  kanıt disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye
  sokmak. JEPA ayrı applied branch + gate PASS etmeden `src/atomzero` değişmez.
  Yerel-only repo: push/PR/paylaşım yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: **`d03a8bba`** (STATE + Streamft audit 46
  RESULT doc). Öncesi: `b57c5afa` (v408-v411 closure, 2/4 PASS, tally
  **188/389**, 4 fix + 4 RESULT + 43 hidden test), `da5187e2` (STATE),
  `0f676202` (JEPA Round4 design), `a82195ee` (v408-v411 paketi, base
  `f5163c74`), `57cd4f04` (v404-v407 closure, tally 186/385).
- Full atom pytest v408-v411 closure + audit46 sonrası: **5895 passed in
  1065.57s** (0 failed, exit 0; `tmp/full_tests_after_v411.log`).
- Cava audit 62 (v408-v411) pod28'de koşuldu ve kapatıldı: **2/4 PASS**
  (v408 PASS 77.7s, v409 FAIL 71.8s SyntaxError, v410 FAIL 104.3s region
  parse, v411 PASS 80.3s); hidden 43; targeted 104/81/46/87 = 318 passed;
  session wall 477.3s; pod28 destroy (23m ~$0.09); `lium ps` boş; bakiye
  **$97.66331113053049**.
- Full atom pytest v408-v411 closure sonrası **çalışıyor** (PID 46108,
  `tmp/full_tests_after_v411.log`, beklenen ~15 dk); sonuç gelince STATE'e işle.
- Parent streamft audit 46 entegre edildi (parent commit **`ceaf187`**, atom
  RESULT doc `docs/RESULT_STREAMFT_AUDIT46_2026-12-23.md`):
  `streamft/lora.py` alpha OverflowError, `streamft/spiking_ingest.py` registry
  decode `(OSError, ValueError)`, `streamft/disk_quant_store.py` index/metadata/
  total_size validation. Hidden 35 ayrı dosyada (`tests/test_streamft_audit46_*.py`)
  parent'ta **35 passed in 13.87s**; mirror hidden base 20 fail/15 pass ->
  fixed 35 pass; targeted 287 both; probe 3/3 DEFECT_PRESENT -> FIXED;
  `fixed == fresh_apply`; base!=fixed sadece 3 modül. Full streamft rerun
  arka planda (ilk koşu 1 flaky Windows ConnectionAbortedError verdi, ilgili
  test tek başına pass; ikinci tam koşu bekleniyor).
- JEPA Applied Round4 (C1b) **frozen**: branch `research/jepa-applied-round4`,
  commit `bf969b1a` (base `36121ec9`); `dim=128, steps=16000`, aynı Round3
  augmentation manifesti (`f107c02a...`), aynı eval SHA'ları
  (`aa30e93c...` / `1d54792e...`), expected params dense 1,725,952 /
  rolejepa 1,791,872 / rolece_final 1,725,952 / tokenlm 1,330,304; 7 contract
  test pass; `--freeze-aug` manifest byte-identical. Worktree
  `...\jepa_applied_round4_wt`, artifacts `...\jepa_applied_round4_artifacts`.
  **12 koşu başlatıldı 21:38:36** (driver PID 62276, sıra seed başına dense ->
  rolejepa_final -> rolece_final -> tokenlm, local RTX 3050; tahmini 9-11h).
- JEPA Round1/2/3 hepsi NO-GO; Round3 G1 false (dense arith .6602, date .3408);
  diagnosis underfitting + date day-precision (frozen eval yüklenmedi).
- Cava audit 63 (v412-v415) adayları için 4 paralel read-only subagent
  çalışıyor (agent/tools, knowledge/text, research/reports, safety/routing).
- Disk: C: ~118.5GB boş; `scratch_corpus_v6` Storage Box upload aktif (son
  stat 21:40: remote `tokens.bin` 10.76/12.0GB, `manifest.json` 1743/1743;
  `ARCHIVE_OK` sonrası lokal silinecek). BOINC yok; pod yok.

## Son yapılanlar (son 10 madde)
- JEPA Round4 prereg/script/aggregate/test freeze ve commit (`bf969b1a`);
  7 contract test pass; freeze-aug SHA doğrulandı; 12 koşu başlatıldı.
- v408-v411 kapatıldı (`b57c5afa`): v408/v411 PASS, v409/v410 FAIL; hidden 43;
  targeted 104/81/46/87; RESULT doc x4; ledger 188/389; pod28 destroy.
- Streamft audit 46 mirror + probe + fresh_apply doğrulaması; parent'a 3 patch
  ve 3 hidden test dosyası uygulandı; hidden 35 passed.
- Storage Box upload ilerlemesi doğrulandı: remote tokens.bin 10.76/12.0GB.
- JEPA Round4 worktree/branch oluşturuldu, prereg yazıldı, testler geçti.
- v404-v407 kapatıldı (`57cd4f04`): 2/4 PASS; full suite 5852 passed 861.5s.
- Streamft audit 45 entegre (`17b665b`): hidden 34; full 1679 passed.
- Streamft audit 44 entegre (`d483636`): hidden 37; full 1645 passed.
- JEPA Round3 diagnosis (`29042cf1`) ve Round4 design (`0f676202`) commit.
- Subagent config fix (`39c67733`): parent OpenCode model miras alınıyor.

## Sıradaki adımlar
1. Full atom pytest (`tmp/full_tests_after_v411.log`) bitince sonucu STATE'e işle.
2. Streamft audit 46: full rerun temizse parent explicit-path commit (3 src + 3
   tests), atom `docs/RESULT_STREAMFT_AUDIT46_2026-12-23.md` + commit + STATE.
3. JEPA Round4 koşusunu izle (driver/`train_*.log`, GPU/pspy hata kontrolü);
   12 koşu bitince aggregate çalıştır (`--out research/results/
   jepa_applied_round4_summary.json`), sonucu dürüstçe branch'e commit et,
   `docs/JEPA_APPLIED_ROUND4.md` yaz; FAIL/PASS'e göre karar.
4. Audit 63 (v412-v415): subagent adaylarını doğrula/ele, 4 yeni untargeted
   defect seç; hidden+reference patch+mirror testleri (base/fixed/fresh_apply+
   probe) yap; make_package ile v412-v415 paketle; `gate_loop --validate` x4;
   commit; yeni Lium pod ile koş (body-only selector).
5. Storage Box: upload `ARCHIVE_OK` olunca remote dosya sayısı/boyut doğrula,
   lokal `scratch_corpus_v6` silinmiş olsun, `docs/STORAGE_2026-12-23.md` güncelle.
6. Audit 63 koşusu için Lium pod açılırken önce setup/health, koşu bitince
   derhal destroy + `lium ps` boş + balance kaydı.
7. STATE/CONTINUE_HERE güncel tut; pod bırakma; disk temizliği adayları.

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen SHA yoksa ürün/yetenek iddiası
  yok. FAIL gate'lerde de referans fix ürüne uygulanır, hidden test ayrı dosyaya
  konur, RESULT/ledger güncellenir; task reuse yok.
- Gate selector bölgesi sadece fonksiyon gövdesi olmalı; def/decorator satırı
  dahil edilirse model edit'i strict-region tarafından reddediliyor.
- Frozen eval üzerinde tuning yasak; NO-GO olduğu gibi kaydedilir.
- JEPA Round4 tek frozen değişiklik C1b: dim 96->128 + steps 8000->16000
  (confounded capacity+optimization; PASS/NO-GO'da tek faktöre atıf yok).
- Lium gate koşuları: aynı `cava_14b_server.py` 4-bit nf4, SSH forward
  18001->pod:8000; her batch sonrası pod derhal rm, `lium ps` boş doğrula.
- `data/` gitignored -> gate paketleri `git add -f`; ilgisiz untracked dosyalar
  (kaggle/*, research/results/*, docs/drafts/*, dist_*, docs/BATCH_1.7.0_PLAN.md)
  stage edilmez.
- Subagent modeli: parent OpenCode oturum modelini miras alır; `model`
  parametresi verilmez (`opencode-go/deepseek-v4.1-flash`).

## Değişen dosyalar (son commit'ler)
- Atom (`b57c5afa`): `docs/RESULT_CAVA_AGENT_SELFMAINT_V408..V411.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`,
  `src/atomzero/{copy_tool,doc_memory,freshness,knowledge_gaps}.py`,
  `tests/test_doc_memory_extractive_summary_nonfinite_max_sentences.py`,
  `tests/test_copy_tool_main_text_file_unicode_error.py`,
  `tests/test_freshness_main_oversized_int_json.py`,
  `tests/test_knowledge_gaps_load_oversized_int_json.py`.
- JEPA branch (`research/jepa-applied-round4` @ `bf969b1a`):
  `docs/JEPA_APPLIED_ROUND4_PREREG.md`,
  `research/jepa_applied_round4_{skill_fallback,aggregate}.py`,
  `research/jepa_applied_round4_aug_manifest.json`,
  `tests/test_jepa_applied_round4_contracts.py`.
- Parent (uncommitted): `streamft/{lora,spiking_ingest,disk_quant_store}.py`,
  `tests/test_streamft_audit46_{lora_alpha_overflow,spiking_ingest_registry_decode,disk_quant_index_validation}.py`.

## Test/doğrulama komutları ve son sonuçlar
- Full pytest v404-v407 sonrası: **5852 passed in 861.50s** (0 failed).
- v408-v411 koşu 2/4 PASS (v408/v411); hidden 43; targeted 104/81/46/87 = 318;
  ledger 188/389; session wall 477.3s.
- Streamft audit 46 hidden 35 passed; targeted 287 both mirrors; probes 3/3;
  fixed==fresh_apply; full streamft sonucu bekleniyor (önceki full 1679,
  beklenen +35 = 1714).
- JEPA Round4 contracts: `pytest tests/test_jepa_applied_round4_contracts.py`
  **7 passed in 30.38s**; `--freeze-aug` SHA `f107c02a...` doğrulandı.
- JEPA Round3 aggregate: NO-GO, G1 false; dense .6602/.3408, rolejepa
  .6870/.4333, rolece .4472/.4472, tokenlm .0324/.0389.
- Streamft audit 45: hidden 34; full 1679 passed; audit 44: hidden 37; full 1645.

## Bilinen hatalar/riskler
- Gate modeli (14B 4-bit) v404-v407 ve v408-v411'de 2/4 PASS verdi
  (v405/v409 SyntaxError, v406 partial edit, v410 region parse); body-only
  selector kuralı korunmalı.
- JEPA G1 (dense anchor >= .50 iki ailede) 3 turdur geçilemedi (date .3408);
  Round4 C1b eğitimi sürüyor, 9-11h; G2 kırılgan; PASS garanti değil.
- Parent full streamft ilk koşuda 1 flaky Windows ConnectionAbortedError verdi
  (`test_streamft_audit22_*`), test tek başına pass; ikinci tam koşu bekleniyor.
- Full atom pytest arka planda; olası flaky HTTP testleri izlenmeli.
- Disk: `scratch_corpus_v6` upload devam ediyor (21:40: 10.76/12.0GB);
  `ARCHIVE_OK` öncesi lokal kopya silinmez.
- JEPA Round3/4 worktree'lerinde LF'e çevrilen tracked dosyalar git'te M
  görünür (line-ending); eval/aug manifest SHA'ları LF working copy'ye göre
  doğru; commit'lere ilgisiz dosya eklenmez.

## Açık sorular
- JEPA Round4 sonucu G1'i geçecek mi; değilse Round5 için hangi train-only
  değişiklik (arch/objective/data) pre-register edilmeli?
- Audit 63 için 4 aday seçimi: subagent önerileri arasından en deterministic,
  body-only ve untargeted olanlar seçilecek.
- Disk cleanup: non-keep-list checkpoints (~37GB) ve atom-zero-clean/tmp
  (~10.3GB) için archive/sil kararı.
