# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 00:09.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + Streamft + JEPA)
  kanıt disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye
  sokmak. JEPA ayrı applied branch + gate PASS etmeden `src/atomzero` değişmez.
  Yerel-only repo: push/PR/paylaşım yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: **`2a8aa9cd`** (v420-v423 closure, 2/4
  PASS, tally **193/401**, 4 fix + 4 RESULT + 43 hidden test). Öncesi:
  `da1d32fe` (STATE audit65), `44f77b33` (v420-v423 paketi, validate ok x4,
  base `b4d70ce5`), `e9364c69` (Streamft duraklatma), `b4d70ce5` (STATE full
  suite v419), `44965478` (v416-v419 closure, 1/4 PASS, tally 191/397),
  `103267cd` (JEPA Round4 NO-GO doc).
- Full atom pytest v420-v423 closure sonrası **çalışıyor** (PID 53872,
  `tmp/full_tests_after_v423.log`). Önceki closure: **5984 passed in 780.11s**
  (`tmp/full_tests_after_v419.log`).
- Cava audit 64 (v416-v419) koşuldu ve kapatıldı: **1/4 PASS** —
  v416 PASS 79.9s (jobs verify_receipt extra outputs; model ekstra check ile
  geçti), v417 FAIL 96.8s (empty region block x2), v418 FAIL 129.0s
  (`torch.isfinite(float)` TypeError + empty region block; final hidden
  3p/7f), v419 FAIL 87.9s (empty region block x2). Hidden 44; targeted
  88/222/95/87 = **492 passed**; session wall 500.1s; gates30 podu destroy
  (22m ~$0.09); `lium ps` sonrası yalnız JEPA5 podu; bakiye
  **$97.30593292643327**. Ledger **191/397**.
- Cava audit 65 (v420-v423) **koşuldu ve kapatıldı (`2a8aa9cd`)**: **2/4
  PASS** — v420 PASS 103.7s (chat_human k<=0 guard), v421 FAIL 94.4s
  (`edit produced no change` + model `is_lora` attribute hatası), v422 FAIL
  136.4s (empty region block x2), v423 PASS 56.0s (audit error+ok). Hidden
  43; targeted 98/67/36/43 = **244 passed**; session wall 488.3s; gates31
  podu destroy (14m ~$0.07); `lium ps` yalnız JEPA5 podu; bakiye
  **$97.00961271459992**. Ledger **193/401**.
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
  **23:15:55**'te başladı; **00:08'de 9/12 run tamamdı** (`rolejepa_final s2`
  27750/32000; düzeltilmiş driver `round==5` doğrulaması çalışıyor).
  Watcher `jepa5_watch.py` / `jepa5_watch.log` dakikada bir izliyor;
  bitince JSON indir + pod destroy + `lium ps`/balance + aggregate
  (`jepa_applied_round5_summary.json`). Tahmini bitiş ~00:22.
- JEPA Round1/2/3/4 hepsi NO-GO; ürün entegrasyonu hâlâ bloklu.
- Disk: Storage Box arşivi tamam (`ARCHIVE_OK`; remote 2 dosya /
  12,000,009,243 byte / 0 mismatch; lokal `scratch_corpus_v6` silindi;
  C: ~133.7GB boş; `docs/STORAGE_2026-12-23.md`). BOINC yok.

## Son yapılanlar (son 10 madde)
- v420-v423 kapatıldı (`2a8aa9cd`): 2/4 PASS (v420/v423), hidden 43, targeted
  98/67/36/43=244, RESULT doc x4, ledger 193/401, gates31 destroy (~$0.07).
- Audit65 (v420-v423) mirror/probe/validate tamamlandı ve paketlendi
  (`44f77b33`, validate ok x4); gates31 podunda koşuldu.
- Full atom pytest v416-v419 closure sonrası: **5984 passed in 780.11s**.
- Streamft proaktif geliştirme kullanıcı kararıyla duraklatıldı (`e9364c69`);
  odak Atom Zero gate'leri + agent tooling + JEPA.
- v416-v419 kapatıldı (`44965478`): 1/4 PASS (v416), hidden 44, targeted
  88/222/95/87=492, RESULT doc x4, ledger 191/397, gates30 destroy.
- JEPA Round5 freeze (`31c556c2`); ilk pod run'ı driver bug'ıyla kaybedildi
  (~$0.04); driver düzeltildi, yeni podla 12 koşu 23:15:55'te başladı
  (00:08'de 9/12).
- JEPA Round4 NO-GO doc branch `0d3f11fa` + main `103267cd`; pod destroy
  (35m ~$0.15).
- Full atom pytest v412-v415 closure sonrası: **5940 passed in 797.70s**.
- v412-v415 kapatıldı (`1ffd949c`): 2/4 PASS, hidden 45, targeted
  115/50/42/89=296, ledger 190/393, gates29 destroy.
- STATE + STORAGE `ARCHIVE_OK` commit (`9f368ea6`); C: 133.7GB boş.

## Sıradaki adımlar
1. JEPA Round5 watcher bitince (`jepa5_watch.log`): 12 run JSON indirildi mi,
   pod destroy + `lium ps` boş + balance kontrol; aggregate sonucu
   `jepa_applied_round5_summary.json`; sonucu branch'e dürüstçe commit et +
   `docs/JEPA_APPLIED_ROUND5.md` + main doc + STATE.
2. Full atom pytest (`tmp/full_tests_after_v423.log`) bitince sonucu STATE'e
   işle ve commit et.
3. JEPA Round5 sonucu NO-GO ise Round6 tek değişiklik pre-register (ör.
   train-only date odaklı augmentation veya schedule); PASS yoksa ürün
   entegrasyonu yok.
4. Audit66 (v424-v427): audit64 subagent havuzundan kalan untargeted
   adaylardan seç (ör. `neural_reranker_rerank_negative_k`,
   `answerability_numbers_multi_separator`,
   `instruction_verifier_select_answer_default_unknown_patterns`,
   `jepa_sigreg_directions_shape_validation`, `lora_state_dict_root_lora_linear`,
   `self_code_audit_tree_max_per_kind_type`, `briefing_plan_goal_nonfinite_max_steps`,
   `instruction_repair_int_value_overflow`, `instruction_verifier_one_sentence_numeric`);
   hidden+patch+mirror+probe+validate+paket+Lium koşu.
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
- Atom (`2a8aa9cd`): `docs/RESULT_CAVA_AGENT_SELFMAINT_V420..V423.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`,
  `src/atomzero/{chat_human,lora,defect_scan,audit}.py`,
  `tests/test_{chat_human_retrieve_nonpositive_k,lora_parameters_non_lora_trainable,
  defect_scan_group_reads_multiarg,audit_summarize_results_error_ok}.py`.
- Atom (`44f77b33`): `docs/PREREG_CAVA_AGENT_SELFMAINT_V420..V423.md`,
  `data/cava_selfmaint_v420..v423/*`; (`44965478`): v416-v419 closure.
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
  exit 0, `tmp/full_tests_after_v419.log`); v420-v423 closure sonrası çalışıyor
  (`tmp/full_tests_after_v423.log`).
- Full pytest v412-v415 closure sonrası: **5940 passed in 797.70s** (0 failed,
  exit 0, `tmp/full_tests_after_v415.log`).
- Audit65 paketi: hidden base 22 fail/21 pass -> fixed **43 passed**; targeted
  87/57/25/32 = **201 passed** both mirrors; probe 4/4; fixed==fresh; validate x4 ok.
- v420-v423 koşu 2/4 PASS (v420/v423); hidden 43; targeted 98/67/36/43=244;
  session wall 488.3s; gates31 destroy $0.07; ledger 193/401.
- Audit64 kapanış: hidden 44; targeted 88/222/95/87=492; koşu 1/4 PASS; ledger 191/397.
- JEPA Round5 contracts: **7 passed in 30.36s**; `--freeze-aug` SHA `f107c02a...`;
  remote `CHECK_OK`; 00:08'de 9/12 run tamam.
- JEPA Round4 aggregate NO-GO; summary SHA `ee7d5adb...`; G1 dense date .4926.

## Bilinen hatalar/riskler
- Tek aktif Lium podu: JEPA5 `golden-matrix-38` ($0.30/h, TTL 3h ~02:15,
  spend cap $0.90; uptime ~55m); watcher bitince destroy + `lium ps` boş
  doğrulanmalı. İlk JEPA5 pod denemesi driver `round==4` bug'ıyla boşa gitti
  (~$0.04; düzeltildi ve yeni podla yeniden başlatıldı). gates31 kapatıldı.
- Gate modeli (14B 4-bit) v404-v407/408-411/412-415'te 2/4, v416-v419'da 1/4,
  v420-v423'te 2/4 PASS verdi; sık hatalar: empty region block, SyntaxError,
  shape check, full function region, yanlış tip/attribute; body-only selector
  ve net contract kritik.
- JEPA G1 4 turdur geçilemedi; Round4 dense date .4926 (<.50, fark .0074);
  G2/G3/G4 true. Round5 steps=32000 ile deneniyor; PASS garantisi yok.
- Full testlerde Windows HTTP/port flaky ConnectionAbortedError görülebiliyor
  (tek test rerun / temiz suite ile doğrulanmalı).
- JEPA worktree'lerinde LF'e çevrilen tracked dosyalar git'te M görünür
  (line-ending); eval/aug manifest SHA'ları LF working copy'ye göre doğru.

## Açık sorular
- JEPA Round5 (steps=32000) G1 dense date'i .50 üstüne taşıyacak mı; G2
  each-family korunacak mı? Değilse Round6 için hangi tek train-only değişiklik?
- Audit66 (v424-v427) aday seçimi ve model başarısı ne olacak?
- Disk cleanup: non-keep-list checkpoints (~37GB) ve atom-zero-clean/tmp
  (~10.3GB) archive/sil kararı.
