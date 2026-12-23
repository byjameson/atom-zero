# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-23 23:24.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + Streamft + JEPA)
  kanıt disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye
  sokmak. JEPA ayrı applied branch + gate PASS etmeden `src/atomzero` değişmez.
  Yerel-only repo: push/PR/paylaşım yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: **`44965478`** (v416-v419 closure, 1/4
  PASS, tally **191/397**, 4 fix + 4 RESULT + 44 hidden test). Öncesi:
  `ba0c4239` (STATE JEPA4 NO-GO/audit64), `103267cd` (JEPA Round4 doc),
  `ec9482b1` (v416-v419 paketi, validate ok x4, base `abdbfd72`), `1ffd949c`
  (v412-v415 closure, tally 190/393), `da780f29` (v412-v415 paket).
- Full atom pytest v416-v419 closure sonrası: **5984 passed in 780.11s**
  (0 failed, exit 0, `tmp/full_tests_after_v419.log`). Önceki closure:
  **5940 passed in 797.70s** (`tmp/full_tests_after_v415.log`).
- Cava audit 64 (v416-v419) koşuldu ve kapatıldı: **1/4 PASS** —
  v416 PASS 79.9s (jobs verify_receipt extra outputs; model ekstra check ile
  geçti), v417 FAIL 96.8s (empty region block x2), v418 FAIL 129.0s
  (`torch.isfinite(float)` TypeError + empty region block; final hidden
  3p/7f), v419 FAIL 87.9s (empty region block x2). Hidden 44; targeted
  88/222/95/87 = **492 passed**; session wall 500.1s; gates30 podu destroy
  (22m ~$0.09); `lium ps` sonrası yalnız JEPA5 podu; bakiye
  **$97.30593292643327**. Ledger **191/397**.
- JEPA Applied Round4 **NO-GO** (honest, frozen eval): branch
  `research/jepa-applied-round4` head `0d3f11fa` (prereg `bf969b1a`, addendum
  `26f1bb2f`), main doc `103267cd`. 12/12 run Lium RTX 4090'da ~30 dk
  hesapla bitti; G0/G2/G3/G4 true, **G1 false** (rolece_dense arith .7574,
  date .4926 < .50; rolejepa .7972/.6537, rolece_final .6408/.5111, tokenlm
  .0398/.1139; G2 gaps arith .1564/date .1426 each-family true; G4 rank
  16.2849/energy .8965/cosine .1049). Summary SHA `ee7d5adb...`; local
  artifacts `...\jepa_applied_round4_artifacts` (12 JSON). Pod destroy
  (35m ~$0.15).
- JEPA Applied Round5 **frozen** (branch `research/jepa-applied-round5`, commit
  `31c556c2`, base `0d3f11fa`): single change `steps=32000` (Round4 16000),
  same dim=128/augmentation (`f107c02a...`)/eval SHA'ları/gates/params
  (1,725,952 / 1,791,872 / 1,725,952 / 1,330,304); 7 contract test pass;
  `--freeze-aug` SHA doğrulandı. **İlk deneme:** eğitim 1 run tamamladı ama
  driver `valid_run` bug'ı (`round == 4` kontrolü) yüzünden run invalid
  sayıldı, watcher pod'u kapattı (8m ~$0.04; eğitim hatası değil).
  Driver `round == 5` ve summary yolu düzeltildi; yeni pod
  `atomzero-jepa5` / `golden-matrix-38` id
  `52326a79-29f6-4f67-81c3-eafde41fcd5e`, RTX 4090 $0.30/h, TTL 3h,
  SSH `granjabachi.duckdns.org:43099`; checks `CHECK_OK`; 12 koşu
  **23:15:55**'te başladı; watcher `jepa5_watch.py` / `jepa5_watch.log`
  dakikada bir izliyor; bitince JSON indir + pod destroy + `lium ps`/balance
  + aggregate (`jepa_applied_round5_summary.json`). Tahmini bitiş ~00:16.
- JEPA Round1/2/3/4 hepsi NO-GO; ürün entegrasyonu hâlâ bloklu.
- Disk: Storage Box arşivi tamam (`ARCHIVE_OK`; remote 2 dosya /
  12,000,009,243 byte / 0 mismatch; lokal `scratch_corpus_v6` silindi;
  C: ~133.7GB boş; `docs/STORAGE_2026-12-23.md`). BOINC yok.

## Son yapılanlar (son 10 madde)
- Full atom pytest v416-v419 closure sonrası: **5984 passed in 780.11s**.
- v416-v419 kapatıldı (`44965478`): 1/4 PASS (v416), hidden 44, targeted
  88/222/95/87=492, RESULT doc x4, ledger 191/397, gates30 destroy.
- JEPA Round5 prereg/scripts/tests freeze (`31c556c2`); ilk pod run'ı driver
  bug'ıyla kaybedildi (~$0.04); driver düzeltildi, yeni podla 12 koşu başladı
  (23:15:55; ilk run valid, `runs=1`).
- v416-v419 audit-64 paketi (`ec9482b1`) + validate x4; mirror hidden 44,
  targeted 448 both, probe 4/4, fresh==fixed.
- JEPA Round5 prereg/scripts/tests freeze (`31c556c2`); ilk pod run'ı driver
  bug'ıyla kaybedildi (~$0.04); driver düzeltildi, yeni podla 12 koşu başladı.
- JEPA Round4 NO-GO doc branch `0d3f11fa` + main `103267cd`; pod destroy
  (35m ~$0.15).
- Full atom pytest v412-v415 closure sonrası: **5940 passed in 797.70s**.
- v412-v415 kapatıldı (`1ffd949c`): 2/4 PASS, hidden 45, targeted
  115/50/42/89=296, ledger 190/393, gates29 destroy.
- STATE + STORAGE `ARCHIVE_OK` commit (`9f368ea6`); C: 133.7GB boş.
- Streamft audit 46 entegre (`ceaf187`); full streamft **1714 passed**;
  RESULT doc `d03a8bba`.
- Kalan audit64 subagent adayları audit65 havuzu için kaydedildi.
- Full pytest v408-v411 closure + audit46: 5895 passed (1065.57s).

## Sıradaki adımlar
1. JEPA Round5 watcher bitince (`jepa5_watch.log`): 12 run JSON indirildi mi,
   pod destroy + `lium ps` boş + balance kontrol; aggregate sonucu
   `jepa_applied_round5_summary.json`; sonucu branch'e dürüstçe commit et +
   `docs/JEPA_APPLIED_ROUND5.md` + main doc, STATE.
3. Audit65 (v420-v423): audit64 subagent'larından kalan untargeted güçlü
   adaylardan 4 seç (ör. `answerability_numbers_multi_separator`,
   `chat_human_retrieve_nonpositive_k`, `neural_reranker_rerank_negative_k`,
   `lora_parameters_non_lora_trainable`, `jepa_sigreg_directions_shape_validation`,
   `defect_scan_group_reads_multiarg`, `audit_summarize_results_error_ok`,
   `self_code_audit_tree_max_per_kind_type`, `briefing_plan_goal_nonfinite_max_steps`,
   `instruction_repair_int_value_overflow`, `instruction_verifier_one_sentence_numeric`,
   `instruction_verifier_select_answer_default_unknown_patterns`); hidden+patch+
   mirror+fresh_apply+probe, validate x4, paketle, Lium pod ile koş.
4. JEPA Round5 sonucu NO-GO ise Round6 tek değişiklik pre-register (ör.
   train-only date odaklı augmentation veya schedule); PASS yoksa ürün
   entegrasyonu yok.
5. Storage/disk: non-keep-list checkpoints (~37GB) ve atom-zero-clean/tmp
   (~10.3GB) review/archive; pod bırakma kontrolü (`lium ps` boş).
6. STATE/CONTINUE_HERE güncel tut.

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen SHA yoksa ürün/yetenek iddiası
  yok. FAIL gate'lerde de referans fix ürüne uygulanır, hidden test ayrı dosyaya
  konur, RESULT/ledger güncellenir; task reuse yok.
- Gate selector bölgesi sadece fonksiyon gövdesi olmalı; def/decorator satırı
  dahil edilirse model edit'i strict-region tarafından reddediliyor.
- Frozen eval üzerinde tuning yasak; NO-GO olduğu gibi kaydedilir.
- JEPA Round4 C1b dim96->128 + steps8000->16000 (confounded); Round5 tek
  değişiklik steps16000->32000, dim128 sabit; transport Lium RTX 4090 açıkça
  prereg'de; tüm final koşular aynı podda.
- Lium gate koşuları: aynı `cava_14b_server.py` 4-bit nf4, SSH forward
  18001->pod:8000; her batch sonrası pod derhal rm, `lium ps` boş doğrula.
- `data/` gitignored -> gate paketleri `git add -f`; ilgisiz untracked dosyalar
  (kaggle/*, research/results/*, docs/drafts/*, dist_*, docs/BATCH_1.7.0_PLAN.md)
  stage edilmez.
- Subagent modeli: parent OpenCode oturum modelini miras alır; `model`
  parametresi verilmez (`opencode-go/deepseek-v4.1-flash`).
- **Streamft geliştirmesi duraklatıldı** (kullanıcı kararı, 2026-12-23):
  Atom Zero'nun Streamft'ye fiilen ihtiyaç duyduğu bir nokta olmadıkça yeni
  Streamft audit/geliştirme turu açılmayacak; token/efor Atom Zero gate'leri,
  ajan tooling ve JEPA'ya odaklanacak. Mevcut Streamft işleri (audit 44-46,
  full suite 1714 passed) tamamlanmış durumda.

## Değişen dosyalar (son commit'ler)
- Atom (`44965478`): `docs/RESULT_CAVA_AGENT_SELFMAINT_V416..V419.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`,
  `src/atomzero/{jobs,answerability,jepa,instruction_repair}.py`,
  `tests/test_{jobs_verify_receipt_undeclared_outputs,
  answerability_years_drops_pre1900,jepa_sadl_supply_nan_demand_zero,
  instruction_repair_sentence_count_decimal_url}.py`.
- Atom (`103267cd`): `docs/JEPA_APPLIED_ROUND4.md`; (`ec9482b1`):
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V416..V419.md`, `data/cava_selfmaint_v416..v419/*`;
  (`1ffd949c`): v412-v415 closure files.
- JEPA branch (`research/jepa-applied-round5` @ `31c556c2`):
  `docs/JEPA_APPLIED_ROUND5_PREREG.md`,
  `research/jepa_applied_round5_{skill_fallback,aggregate}.py`,
  `research/jepa_applied_round5_aug_manifest.json`,
  `tests/test_jepa_applied_round5_contracts.py`.
- JEPA branch (`research/jepa-applied-round4` @ `0d3f11fa`): Round4 result doc
  + summary; addendum `26f1bb2f`; prereg `bf969b1a`.
- Uncommitted docs: `STATE.md` (bu güncelleme).

## Test/doğrulama komutları ve son sonuçlar
- Full pytest v416-v419 closure sonrası: **5984 passed in 780.11s** (0 failed,
  exit 0, `tmp/full_tests_after_v419.log`).
- Full pytest v412-v415 closure sonrası: **5940 passed in 797.70s** (0 failed,
  exit 0, `tmp/full_tests_after_v415.log`).
- v416-v419 audit-64: hidden base 21 fail/23 pass -> fixed **44 passed**;
  targeted 88/222/95/87 = **492 passed**; probe 4/4; fixed==fresh; validate x4 ok.
- v416-v419 koşu 1/4 PASS (v416); hidden 44; session wall 500.1s; gates30
  destroy $0.09; ledger 191/397.
- JEPA Round5 contracts: **7 passed in 30.36s**; `--freeze-aug` SHA
  `f107c02a...`; checks remote `CHECK_OK`.
- JEPA Round4 aggregate NO-GO; summary SHA `ee7d5adb...`; G1 false dense date .4926.
- Streamft audit 46: hidden 35; full streamft 1714 passed 260.91s.

## Bilinen hatalar/riskler
- Tek aktif Lium podu: JEPA5 `golden-matrix-38` ($0.30/h, TTL 3h ~02:15,
  spend cap $0.90); watcher bitince destroy + `lium ps` boş doğrulamalı.
  İlk JEPA5 pod denemesi driver `round==4` bug'ıyla boşa gitti (~$0.04;
  düzeltildi ve yeni podla yeniden başlatıldı).
- Gate modeli (14B 4-bit) v404-v407/408-411/412-415'te 2/4, v416-v419'da 1/4
  PASS verdi; sık hatalar: empty region block, SyntaxError, shape check,
  full function region, yanlış tip kontrolü; body-only selector ve net
  contract kritik.
- JEPA G1 4 turdur geçilemedi; Round4 dense date .4926 (<.50, fark .0074);
  G2/G3/G4 true. Round5 steps=32000 ile deneniyor; PASS garantisi yok.
- Full testlerde Windows HTTP/port flaky ConnectionAbortedError görülebiliyor
  (tek test rerun / temiz suite ile doğrulanmalı).
- JEPA worktree'lerinde LF'e çevrilen tracked dosyalar git'te M görünür
  (line-ending); eval/aug manifest SHA'ları LF working copy'ye göre doğru.

## Açık sorular
- JEPA Round5 (steps=32000) G1 dense date'i .50 üstüne taşıyacak mı; G2
  each-family korunacak mı? Değilse Round6 için hangi tek train-only değişiklik?
- Audit65 için kalan adaylardan hangi 4'ü seçilmeli (untargeted + model için
  çözülebilir + net contract)?
- Disk cleanup: non-keep-list checkpoints (~37GB) ve atom-zero-clean/tmp
  (~10.3GB) archive/sil kararı.
