# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-23 23:00.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + Streamft + JEPA)
  kanıt disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye
  sokmak. JEPA ayrı applied branch + gate PASS etmeden `src/atomzero` değişmez.
  Yerel-only repo: push/PR/paylaşım yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: **`103267cd`** (JEPA Applied Round4 NO-GO
  doc). Öncesi: `ec9482b1` (v416-v419 audit-64 paketi, validate ok x4, base
  `abdbfd72`), `abdbfd72` (STATE v412-v415 closure), `1ffd949c` (v412-v415
  closure 2/4 PASS, tally **190/393**), `da780f29` (v412-v415 paket),
  `9f368ea6` (STATE+STORAGE), `d03a8bba` (Streamft audit46 RESULT).
- Full atom pytest v412-v415 closure sonrası: **5940 passed in 797.70s**
  (0 failed, exit 0; `tmp/full_tests_after_v415.log`).
- Cava audit 63 (v412-v415) kapandı: 2/4 PASS (v412/v415), hidden 45,
  targeted 115/50/42/89=296, ledger 190/393, session wall 489.5s; gates29
  podu destroy (11m ~$0.06).
- Cava audit 64 (v416-v419) **paketlendi (`ec9482b1`)**: mirror hidden **44**
  (base 21 failed/23 passed -> fixed 44 passed), targeted
  77/211/85/75 = **448 both**, probe 4/4, `fixed==fresh_apply`, base!=fixed
  sadece 4 modül; `gate_loop --validate` x4 verdict ok (`tmp/validate_v416..419.json`).
  - v416 `jobs_verify_receipt_undeclared_outputs` (`verify_receipt` 256;
    receipt'ta spec dışı output hash'leri kabul ediliyor)
  - v417 `answerability_years_drops_pre1900` (`_years` 106:107; DATE_RE
    1000-2099 kabul ederken `(19|20)xx` filtresi 1066/1776'yı düşürüyor)
  - v418 `jepa_sadl_supply_nan_demand_zero` (`sadl_supply` 411; NaN/+inf
    demand_zero pozitiflik kontrolünü geçiyor -> NaN loss)
  - v419 `instruction_repair_sentence_count_decimal_url` (`_sentence_count`
    88:89; ondalık/URL noktalarını cümle sanıp spurious repair üretiyor)
  - Audit 64 pod: `atomzero-gates30` / `brave-orbit-c0` id
    `d878c57c-3076-47a6-ac50-fd61775eb3d7`, RTX 4090 $0.25/h, TTL 2h,
    SSH `105.30.48.146:20031`; setup 22:58'de başladı (`gates30_setup.log`),
    health bekleniyor; hazır olunca tunnel + unattended v416-v419 koşulacak.
- JEPA Applied Round4 (C1b) **tamamlandı: NO-GO (honest, frozen eval)**;
  branch `research/jepa-applied-round4` head **`0d3f11fa`** (prereg `bf969b1a`,
  addendum `26f1bb2f`); main result doc `docs/JEPA_APPLIED_ROUND4.md`
  (`103267cd`). 12/12 run Lium RTX 4090'da ~30 dk hesapla tamamlandı
  (toplam pod 35 dk ~$0.15, destroy; `lium ps` o an yalnız gates30; bakiye
  JEPA sonrası **$97.46267755418327**). Sonuç: G0/G2/G3/G4 **true**,
  **G1 false** — rolece_dense arith **.7574** (>=.50), date **.4926**
  (<.50, 0.0074 altında); rolejepa .7972/.6537, rolece_final .6408/.5111,
  tokenlm .0398/.1139; G2 family gaps arith .1564 / date .1426 (each-family +
  combined true), G3 gaps .7574/.5398, G4 effective rank 16.2849 / energy
  .8965 / cosine .1049 / extraction 1.0-0.9991. Frozen eval SHA'ları korundu
  (`aa30e93c...`/`1d54792e...`), summary SHA `ee7d5adb...`; local partial
  koşu addendumla dışlandı; artifact'lar
  `...\jepa_applied_round4_artifacts` (12 run JSON). Round3 -> Round4:
  dense .6602/.3408 -> .7574/.4926; rolejepa .6870/.4333 -> .7972/.6537.
- JEPA Round1/2/3/4 hepsi NO-GO; ürün entegrasyonu hâlâ bloklu.
- Disk: Storage Box arşivi tamam (`ARCHIVE_OK` 22:14:44; remote 2 dosya /
  12,000,009,243 byte / 0 mismatch; lokal `scratch_corpus_v6` silindi;
  C: boş ~133.7GB; `docs/STORAGE_2026-12-23.md`). BOINC yok.

## Son yapılanlar (son 10 madde)
- JEPA Round4 sonucu branch'e (`0d3f11fa`) ve main docs'a (`103267cd`) yazıldı:
  NO-GO; G1 dense date .4926 (<.50), diğer gate'ler true; pod destroy
  (35m ~$0.15), balance kaydı.
- Audit64 (v416-v419) paketlendi (`ec9482b1`, validate ok x4); gates30 pod
  setup başlatıldı.
- Full atom pytest v412-v415 closure sonrası: **5940 passed in 797.70s**.
- v412-v415 kapatıldı (`1ffd949c`): 2/4 PASS, hidden 45, targeted
  115/50/42/89=296, ledger 190/393, gates29 destroy.
- v412-v415 audit-63 paketi (`da780f29`), validate x4; dört aday seçildi ve
  mirror/probe doğrulandı (hidden 45, targeted 251, fresh==fixed).
- STATE + STORAGE `ARCHIVE_OK` commit (`9f368ea6`); local scratch silindi,
  C: 133.7GB boş.
- JEPA Round4 Lium'a taşındı (addendum `26f1bb2f`), 12 run 35 dk'da bitti,
  JSON'lar indirildi, pod destroy, aggregate çalıştırıldı.
- Streamft audit 46 entegre (`ceaf187`); full streamft 1714 passed;
  RESULT doc `d03a8bba`.
- Full atom pytest v408-v411 closure + audit46 sonrası 5895 passed (1065.57s).
- Audit63 için 5 subagent + Audit64 için 3 subagent aday taraması yapıldı.

## Sıradaki adımlar
1. gates30 setup bitince (`gates30_setup.log`) SSH tunnel `18001->8000`,
   health preflight, `ATOMZERO_MODEL_TIMEOUT=120 python research/
   unattended_loop.py --gates cava_selfmaint_v416,cava_selfmaint_v417,
   cava_selfmaint_v418,cava_selfmaint_v419 --url http://127.0.0.1:18001/
   generate --threshold 0 --max-failures 4 --out tmp/unattended_v416_419.json`;
   bitince pod destroy + `lium ps` boş + balance.
2. v416-v419 kapat: 4 reference patch'i uygula, hidden testleri
   `tests/test_jobs_verify_receipt_undeclared_outputs.py`,
   `tests/test_answerability_years_drops_pre1900.py`,
   `tests/test_jepa_sadl_supply_nan_demand_zero.py`,
   `tests/test_instruction_repair_sentence_count_decimal_url.py` olarak kopyala;
   targeted 77/211/85/75 + combined çalıştır; 4 RESULT doc + ledger güncelle;
   commit; sonra full atom pytest + STATE.
3. JEPA Round5 planı: G1 dense date .4926 (<.50) sadece 0.0074 farkla kaçtı;
   non-gating train/dev date teşhisi + tek pre-registered train-only değişiklik
   (ör. date odaklı augmentation/schedule) tasarla; frozen eval'a dokunma.
4. Audit65 adayları: audit64 subagent'larından kalan untargeted güçlü adaylar
   (`instruction_verifier_select_answer_default_unknown_patterns`,
   `answerability_numbers_multi_separator`, `chat_human_retrieve_nonpositive_k`,
   `neural_reranker_rerank_negative_k`, `lora_parameters_non_lora_trainable`,
   `jepa_sigreg_directions_shape_validation`, `defect_scan_group_reads_multiarg`,
   `audit_summarize_results_error_ok`, `self_code_audit_tree_max_per_kind_type`,
   `briefing_plan_goal_nonfinite_max_steps`, `instruction_repair_int_value_overflow`,
   `instruction_verifier_one_sentence_numeric`, vb.) içinden seçilebilir.
5. Storage/disk: non-keep-list checkpoints (~37GB) ve atom-zero-clean/tmp
   (~10.3GB) review/archive adayları; pod bırakma (`lium ps` boş doğrula).
6. STATE/CONTINUE_HERE güncel tut.

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen SHA yoksa ürün/yetenek iddiası
  yok. FAIL gate'lerde de referans fix ürüne uygulanır, hidden test ayrı dosyaya
  konur, RESULT/ledger güncellenir; task reuse yok.
- Gate selector bölgesi sadece fonksiyon gövdesi olmalı; def/decorator satırı
  dahil edilirse model edit'i strict-region tarafından reddediliyor.
- Frozen eval üzerinde tuning yasak; NO-GO olduğu gibi kaydedilir.
- JEPA Round4 tek frozen değişiklik C1b: dim 96->128 + steps 8000->16000
  (confounded capacity+optimization; tek faktöre atıf yok). Compute transport
  addendumu `26f1bb2f`: config/script/eval/gate aynı, tüm final 12 koşu aynı
  RTX 4090'da; local partial skorlanmadı/aggregate dışı.
- Lium gate koşuları: aynı `cava_14b_server.py` 4-bit nf4, SSH forward
  18001->pod:8000; her batch sonrası pod derhal rm, `lium ps` boş doğrula.
- `data/` gitignored -> gate paketleri `git add -f`; ilgisiz untracked dosyalar
  (kaggle/*, research/results/*, docs/drafts/*, dist_*, docs/BATCH_1.7.0_PLAN.md)
  stage edilmez.
- Subagent modeli: parent OpenCode oturum modelini miras alır; `model`
  parametresi verilmez (`opencode-go/deepseek-v4.1-flash`).

## Değişen dosyalar (son commit'ler)
- Atom (`103267cd`): `docs/JEPA_APPLIED_ROUND4.md`; (`ec9482b1`):
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V416..V419.md`,
  `data/cava_selfmaint_v416..v419/{hidden/test_t1.py,issues/t1_task_atomicity.md,
  reference_patch.py,run_gate.py}`.
- Atom (`1ffd949c`): `docs/RESULT_CAVA_AGENT_SELFMAINT_V412..V415.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`,
  `src/atomzero/{doc_memory,conversation_memory,claims,tool_planner}.py`,
  dört yeni hidden test dosyası.
- Atom (`9f368ea6`): `STATE.md`, `docs/STORAGE_2026-12-23.md`.
- JEPA branch (`research/jepa-applied-round4` @ `0d3f11fa`):
  `docs/JEPA_APPLIED_ROUND4.md`,
  `research/results/jepa_applied_round4_summary.json`;
  `26f1bb2f`: `docs/JEPA_APPLIED_ROUND4_PREREG_ADDENDUM.md`;
  `bf969b1a`: prereg/scripts/aug manifest/tests.
- Uncommitted docs: `STATE.md` (bu güncelleme).

## Test/doğrulama komutları ve son sonuçlar
- Full pytest v412-v415 closure sonrası: **5940 passed in 797.70s** (0 failed,
  exit 0, `tmp/full_tests_after_v415.log`).
- v416-v419 audit-64: hidden base 21 fail/23 pass -> fixed **44 passed**;
  targeted 77/211/85/75 = **448 passed** both mirrors; probe 4/4
  DEFECT_PRESENT -> FIXED; fixed==fresh_apply; validate x4 ok.
- JEPA Round4 aggregate: **NO-GO**, G1 false; rolece_dense .7574/.4926,
  rolejepa .7972/.6537, rolece_final .6408/.5111, tokenlm .0398/.1139;
  summary SHA `ee7d5adb...`; 12/12 run integrity_ok true.
- v412-v415 koşu 2/4 PASS; hidden 45; targeted 115/50/42/89=296; ledger
  190/393; session wall 489.5s; gates29 destroy $0.06.
- Streamft audit 46: hidden 35 passed; full streamft 1714 passed 260.91s.
- Streamft audit 45: hidden 34; full 1679 passed; audit 44: hidden 37; full 1645.
- Full pytest v408-v411 closure + audit46: 5895 passed in 1065.57s.

## Bilinen hatalar/riskler
- Tek Lium podu aktif: gates30 `brave-orbit-c0` ($0.25/h, TTL 2h, spend cap
  $0.50); v416-v419 koşusu bitince manuel/otomatik destroy edilmeli. JEPA podu
  destroy edildi (35m ~$0.15); `lium ps` JEPA sonrası yalnız gates30 gösterdi.
- Gate modeli (14B 4-bit) v404-v407, v408-v411 ve v412-v415'te 2/4 PASS
  verdi; v413 shape check, v414 full function/SyntaxError, v409 SyntaxError,
  v406 partial edit, v410 region parse. Body-only selector kuralı korunmalı.
- JEPA G1 4 turdur geçilemedi; Round4'te dense date .4926 <.50 (fark .0074);
  G2 bu tur each-family + combined true; NO-GO dürüstçe kaydedildi; Round5
  için train-only değişiklik pre-register edilmeli; G1 hâlâ riskli.
- Full testlerde Windows HTTP/port flaky ConnectionAbortedError görülebiliyor
  (tek test rerun / temiz suite ile doğrulanmalı).
- JEPA worktree'sinde LF'e çevrilen tracked dosyalar git'te M görünür
  (line-ending); eval/aug manifest SHA'ları LF working copy'ye göre doğru;
  commit'lere ilgisiz dosya eklenmez.

## Açık sorular
- JEPA Round5 için hangi tek train-only değişiklik G1 dense date'i .50 üstüne
  taşır (date odaklı augmentation/schedule/uzun training)? Frozen eval'a
  dokunmadan pre-register edilmeli.
- Audit64 koşu sonucu ve audit65 aday seçimi (kalan subagent havuzundan).
- Disk cleanup: non-keep-list checkpoints (~37GB) ve atom-zero-clean/tmp
  (~10.3GB) için archive/sil kararı.
