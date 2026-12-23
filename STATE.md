# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 00:34.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + Streamft + JEPA)
  kanıt disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye
  sokmak. JEPA applied gate PASS etti; ürün entegrasyonu ayrı product-wiring
  branch + pre-registered gate ile yapılacak. Yerel-only repo: push/PR yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: **`9b70bdae`** (v424-v427 audit-66
  paketi, validate ok x4, base `471eec0e`). Öncesi: `471eec0e` (STATE JEPA
  Round5 PASS + audit65 closure), `d6ca7cc2` (JEPA Round5 PASS main doc),
  `2a8aa9cd` (v420-v423 closure, 2/4 PASS, tally 193/401), `103267cd` (JEPA
  Round4 NO-GO doc), `44965478` (v416-v419 closure, tally 191/397).
- Full atom pytest v420-v423 closure sonrası: **6027 passed in 798.35s**
  (0 failed, exit 0, `tmp/full_tests_after_v423.log`). Önceki closure:
  **5984 passed in 780.11s** (`tmp/full_tests_after_v419.log`).
- Cava audit 65 (v420-v423) kapandı: 2/4 PASS (v420/v423), hidden 43,
  targeted 98/67/36/43=244, ledger **193/401**, session wall 488.3s;
  gates31 destroy (14m ~$0.07). Bakiye JEPA5 sonrası
  **$96.94869369309994**; gates31 öncesi $97.00961271459992.
- Cava audit 66 (v424-v427) **paketlendi (`9b70bdae`)**: mirror hidden **49**
  (base 22 failed/27 passed -> fixed 49 passed), targeted
  24/211/202/95 = **532 both**, probe 4/4, fixed==fresh, base!=fixed 4 modül;
  `gate_loop --validate` x4 verdict ok (`tmp/validate_v424..427.json`).
  - v424 `neural_reranker_rerank_negative_k` (`rerank` 110; negatif k slice)
  - v425 `answerability_numbers_multi_separator` (`_numbers` 86; çoklu ayraç)
  - v426 `instruction_verifier_one_sentence_numeric`
    (`_parse_one_sentence` 219; "1 sentence" tanınmıyor)
  - v427 `jepa_sigreg_directions_shape_validation` (`sigreg` 249:254;
    directions şekil doğrulaması)
  - Audit 66 pod: `atomzero-gates32` / `noble-raven-b6` id
    `d882371a-2de3-4ed1-b640-ee6dc4ebd3a7`, RTX 4090 $0.32/h, TTL 2h,
    SSH `217.164.125.5:41514`; setup + v424-v427 runner arka planda
    (`tmp/unattended_v424_427.log/json`).
- **JEPA Applied Round5: PASS (honest, frozen eval; ilk applied PASS)**.
  Branch `research/jepa-applied-round5` head **`d000d4f6`** (prereg
  `31c556c2`), main result doc `d6ca7cc2`. Single change vs Round4:
  `steps=32000`, dim128 ve aynı augmentation (`f107c02a...`)/eval SHA'ları/
  gates. 12/12 run Lium RTX4090'da ~60 dk; pod destroy (1.0h ~$0.31;
  `lium ps` o an no active pods; bakiye $96.94869369309994). Sonuç:
  **G0/G1/G2/G3/G4 hepsi true** — dense arith **.7241**, date **.7231**;
  rolejepa **.8009/.8843**; rolece_final **.7334/.7444**; tokenlm
  **.0408/.3268**. G2 family gaps arith **.0675**, date **.1399**, combined
  **.1037** -> **each-family false, combined true** (dürüst not); G3
  .7601/.5575; G4 rank 26.5436/energy .9091/cosine .0921/extraction
  .9991/.9981. Summary SHA `d52e18f3...`; local artifact'lar
  `...\jepa_applied_round5_artifacts` (12 JSON). Ürün entegrasyonu ayrı
  product-wiring branch+gate'e bağlı; ASI/yetenek iddiası yok.
- JEPA product-wiring branch **`product/jepa-skill-fallback`** oluşturuldu
  (worktree `...\jepa_product_wiring_wt`, base `8a40571b`); prereg
  `docs/JEPA_PRODUCT_WIRING_PREREG.md` commit **`66ffbd63`** ile donduruldu
  (default-off CPU-only `skill_latent.py` + `chat_server --skill-latent-model`,
  fresh seed 3,4,5 retrain/export, fresh E1 720 rows, G0-G4). Subagent
  `skill_latent.py` + `chat_server.py` hook + `tests/test_skill_latent.py`
  implementasyonu üzerinde çalışıyor; fresh-seed retrain/gate henüz yok.
- JEPA Round1/2/3/4 NO-GO; Round5 PASS. Streamft proaktif geliştirme
  duraklatıldı (`e9364c69`); yalnız Atom Zero ihtiyaç duyarsa dönülecek.
- Disk: Storage Box arşivi tamam (`ARCHIVE_OK`; remote 2 dosya /
  12,000,009,243 byte / 0 mismatch; lokal scratch_corpus_v6 silindi;
  C: ~133.7GB boş; `docs/STORAGE_2026-12-23.md`). BOINC yok.

## Son yapılanlar (son 10 madde)
- Audit66 (v424-v427) paketlendi (`9b70bdae`, validate x4); gates32 pod setup
  + runner başlatıldı.
- Full atom pytest v420-v423 closure sonrası: **6027 passed in 798.35s**.
- JEPA Round5 PASS sonucu branch `d000d4f6` + main doc `d6ca7cc2`; pod
  destroy, `lium ps` no active pods, bakiye $96.94869369309994.
- v420-v423 kapatıldı (`2a8aa9cd`): 2/4 PASS, hidden 43, targeted 244,
  ledger 193/401, gates31 destroy.
- Audit65 mirror/probe/validate + paket (`44f77b33`, validate x4); gates31
  podunda koşuldu.
- Full atom pytest v416-v419 closure sonrası: **5984 passed in 780.11s**.
- Streamft proaktif geliştirme duraklatıldı (`e9364c69`).
- JEPA Round4 NO-GO doc branch `0d3f11fa` + main `103267cd`; pod destroy
  (35m ~$0.15).
- JEPA Round5 prereg/scripts/tests freeze (`31c556c2`); ilk pod run'ı driver
  bug'ıyla kaybedildi (~$0.04); düzeltilip yeniden koşturuldu.
- v416-v419 kapatıldı (`44965478`): 1/4 PASS, hidden 44, targeted 492,
  ledger 191/397, gates30 destroy.

## Sıradaki adımlar
1. gates32 v424-v427 koşu bitince: pod destroy + `lium ps` boş + balance;
   4 reference patch'i uygula, hidden testleri kopyala
   (`tests/test_neural_reranker_rerank_negative_k.py`,
   `tests/test_answerability_numbers_multi_separator.py`,
   `tests/test_instruction_verifier_one_sentence_numeric.py`,
   `tests/test_jepa_sigreg_directions_shape_validation.py`); targeted
   24/211/202/95 + hidden; 4 RESULT doc + ledger güncelle; commit; full pytest
   + STATE.
2. JEPA product-wiring branch (`product/jepa-skill-fallback` önerisi) +
   `docs/JEPA_PRODUCT_WIRING_PREREG.md`: default-off CPU-only `skill_latent.py`
   + `chat_server.py` hook; fresh seed 3,4,5 retrain/export (Round5 frozen
   recipe), fresh E1 product eval (720 rows), G0-G4 gate (integrity, capability
   ≥.70/family + export parity, G2 vs matched rolece_final, safety/routing,
   latency/full suite); gate PASS olmadan default açma/ürün iddiası yok.
3. Audit67 (v428-v431): kalan untargeted adaylardan seç (ör.
   `instruction_verifier_select_answer_default_unknown_patterns`,
   `lora_state_dict_root_lora_linear`, `self_code_audit_tree_max_per_kind_type`,
   `briefing_plan_goal_nonfinite_max_steps`,
   `briefing_load_session_deep_json_recursion`,
   `instruction_repair_int_value_overflow`, `job/lora/...` kalanlar).
4. Product-wiring gate PASS ederse kontrollü `src/atomzero` entegrasyonu;
   NO-GO ise dürüst kayıt.
5. Storage/disk: non-keep-list checkpoints (~37GB) ve atom-zero-clean/tmp
   (~10.3GB) review/archive; pod bırakma kontrolü (`lium ps` boş).
6. STATE/CONTINUE_HERE güncel tut.

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen SHA yoksa ürün/yetenek iddiası
  yok. FAIL gate'lerde de referans fix ürüne uygulanır, hidden test ayrı dosyaya
  konur, RESULT/ledger güncellenir; task reuse yok.
- Gate selector bölgesi sadece fonksiyon gövdesi olmalı; def/decorator satırı
  dahil edilirse model edit'i strict-region tarafından reddediliyor.
- Frozen eval üzerinde tuning yasak; NO-GO/PASS olduğu gibi kaydedilir.
- JEPA Round5 PASS applied gate sonucudur; ürün entegrasyonu ayrı
  product-wiring branch + gate ister; G2 combined-rule kırılganlığı (arith gap
  .0675) product gate'te ayrıca doğrulanmalı.
- Lium gate koşuları: aynı `cava_14b_server.py` 4-bit nf4, SSH forward
  18001->pod:8000; her batch sonrası pod derhal rm, `lium ps` boş doğrula.
- `data/` gitignored -> gate paketleri `git add -f`; ilgisiz untracked dosyalar
  (kaggle/*, research/results/*, docs/drafts/*, dist_*, docs/BATCH_1.7.0_PLAN.md)
  stage edilmez.
- Subagent modeli: parent OpenCode oturum modelini miras alır; `model`
  parametresi verilmez (`opencode-go/deepseek-v4.1-flash`).
- **Streamft geliştirmesi duraklatıldı** (kullanıcı kararı, 2026-12-23):
  yeni Streamft audit/geliştirme turu açılmayacak; mevcut işler (audit 44-46,
  full suite 1714 passed) tamamlanmış durumda.

## Değişen dosyalar (son commit'ler)
- Atom (`9b70bdae`): `docs/PREREG_CAVA_AGENT_SELFMAINT_V424..V427.md`,
  `data/cava_selfmaint_v424..v427/{hidden/test_t1.py,issues/t1_task_atomicity.md,
  reference_patch.py,run_gate.py}`.
- Atom (`471eec0e`): `STATE.md`; (`d6ca7cc2`): `docs/JEPA_APPLIED_ROUND5.md`;
  (`2a8aa9cd`): v420-v423 closure RESULT/fix/hidden testleri.
- JEPA branch (`research/jepa-applied-round5` @ `d000d4f6`):
  `docs/JEPA_APPLIED_ROUND5.md`,
  `research/results/jepa_applied_round5_summary.json`, prereg/scripts/tests
  (`31c556c2`).
- JEPA branch (`research/jepa-applied-round4` @ `0d3f11fa`): Round4 NO-GO doc
  + summary; addendum `26f1bb2f`; prereg `bf969b1a`.
- Uncommitted docs: `STATE.md` (bu güncelleme).

## Test/doğrulama komutları ve son sonuçlar
- Full pytest v420-v423 closure sonrası: **6027 passed in 798.35s** (0 failed,
  exit 0, `tmp/full_tests_after_v423.log`).
- Full pytest v416-v419 closure sonrası: **5984 passed in 780.11s**.
- Audit66 paketi: hidden base 22 fail/27 pass -> fixed **49 passed**; targeted
  24/211/202/95 = **532 passed** both mirrors; probe 4/4; fixed==fresh;
  validate x4 ok.
- Audit65 koşu 2/4 PASS (v420/v423); hidden 43; targeted 244; ledger 193/401.
- JEPA Round5 aggregate: **PASS**; G0-G4 all true; dense .7241/.7231,
  rolejepa .8009/.8843, rolece_final .7334/.7444, tokenlm .0408/.3268;
  G2 combined rule only (.1037; arith gap .0675); summary SHA `d52e18f3...`.
- JEPA Round4 aggregate: NO-GO (G1 dense date .4926); summary `ee7d5adb...`.
- Streamft audit 46: hidden 35; full streamft 1714 passed (duraklatıldı).

## Bilinen hatalar/riskler
- Aktif Lium podu: gates32 `noble-raven-b6` ($0.32/h, TTL 2h ~02:31,
  spend cap $0.64); v424-v427 koşusu bitince destroy + `lium ps` boş kontrol.
  JEPA5/gates31 destroy edildi.
- JEPA Round5 G2 yalnız combined rule ile geçti (arith gap .0675 < .10);
  product-wiring gate'te bu kırılganlık ayrıca doğrulanmalı; PASS applied
  research gate sonucudur, ürün/kabiliyet/ASI iddiası değildir. Round5 model
  checkpoint'leri indirilmedi; product wiring fresh seed retrain/export ister.
- Gate modeli (14B 4-bit) v404-v407/408-411/412-415'te 2/4, v416-v419'da 1/4,
  v420-v423'te 2/4 PASS verdi; sık hatalar: empty region block, SyntaxError,
  shape check, full function region, yanlış tip/attribute.
- Full testlerde Windows HTTP/port flaky ConnectionAbortedError görülebiliyor.
- JEPA worktree'lerinde LF'e çevrilen tracked dosyalar git'te M görünür
  (line-ending); eval/aug manifest SHA'ları LF working copy'ye göre doğru.

## Açık sorular
- Product-wiring branch/gate implementasyonu: fresh seed 3,4,5 retrain + E1
  fresh eval + default-off skill_latent/chat_server hook; gerçekten yapılmalı mı
  (zaman/maliyet) ve gate eşikleri (G2 kırılganlığı) nasıl dondurulmalı?
- Audit66 koşu sonucu ve audit67 aday seçimi ne olacak?
- Disk cleanup: non-keep-list checkpoints (~37GB) ve atom-zero-clean/tmp
  (~10.3GB) archive/sil kararı.
