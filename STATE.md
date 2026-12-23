# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 00:21.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + Streamft + JEPA)
  kanıt disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye
  sokmak. JEPA ayrı applied branch + pre-registered gate PASS etmeden
  `src/atomzero` değişmez. Yerel-only repo: push/PR/paylaşım yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: **`d6ca7cc2`** (JEPA Applied Round5 PASS
  result doc `docs/JEPA_APPLIED_ROUND5.md`). Öncesi: `1181b563` (STATE
  v420-v423 closure), `2a8aa9cd` (v420-v423 closure, 2/4 PASS, tally
  **193/401**), `44f77b33` (v420-v423 paketi, validate ok x4, base `b4d70ce5`),
  `e9364c69` (Streamft duraklatma), `44965478` (v416-v419 closure, 1/4 PASS,
  tally 191/397), `103267cd` (JEPA Round4 NO-GO doc).
- Full atom pytest v420-v423 closure sonrası **çalışıyor** (PID 53872,
  `tmp/full_tests_after_v423.log`; 00:18'de ~%62). Önceki closure:
  **5984 passed in 780.11s** (`tmp/full_tests_after_v419.log`).
- Cava audit 65 (v420-v423) kapandı: **2/4 PASS** — v420 PASS 103.7s
  (chat_human k<=0), v421 FAIL 94.4s (model `is_lora` attr yok), v422 FAIL
  136.4s (empty region block x2), v423 PASS 56.0s (audit error+ok). Hidden 43;
  targeted 98/67/36/43 = **244 passed**; session wall 488.3s; gates31 podu
  destroy (14m ~$0.07); ledger **193/401**.
- **JEPA Applied Round5: PASS (honest, frozen eval; ilk applied PASS)**.
  Branch `research/jepa-applied-round5` head **`d000d4f6`** (prereg `31c556c2`),
  main result doc `d6ca7cc2`. Single change vs Round4: `steps=32000` (Round4
  16000), `dim=128` ve aynı augmentation (`f107c02a...`)/eval SHA'ları/gates.
  12/12 run Lium RTX 4090'da ~60 dk hesapla tamamlandı; pod `atomzero-jepa5` /
  `golden-matrix-38` destroy (1.0h ~$0.31; `lium ps` **No active pods**;
  bakiye **$96.94869369309994**). Sonuç: **G0/G1/G2/G3/G4 hepsi true**:
  rolece_dense arith **.7241**, date **.7231** (G1 PASS); rolejepa
  **.8009/.8843**; rolece_final **.7334/.7444**; tokenlm **.0408/.3268**.
  G2 family gaps arith **.0675**, date **.1399**; combined **.1037** ->
  **each-family false, combined true** (G2 sadece combined rule ile geçti;
  dürüst not). G3 gaps .7601/.5575; G4 effective rank 26.5436, energy .9091,
  cosine .0921, extraction .9991/.9981. Summary SHA
  `d52e18f3...`; local artifact'lar `...\jepa_applied_round5_artifacts`
  (12 JSON). Erken Round5 denemesi driver `round==4` bug'ıyla dışlandı (~$0.04).
  Ürün entegrasyonu hâlâ ayrı product-wiring branch+gate'e bağlı; ASI/yetenek
  iddiası yok.
- JEPA Round1/2/3/4 NO-GO; Round5 PASS. Round4 (dim128/steps16000) G1 false
  dense date .4926; Round5 steps32000 G1 iki ailede de geçti.
- Streamft proaktif geliştirmesi **duraklatıldı** (kullanıcı kararı
  `e9364c69`); yalnız Atom Zero ihtiyaç duyarsa dönülecek.
- Disk: Storage Box arşivi tamam (`ARCHIVE_OK`; remote 2 dosya /
  12,000,009,243 byte / 0 mismatch; lokal `scratch_corpus_v6` silindi;
  C: ~133.7GB boş; `docs/STORAGE_2026-12-23.md`). BOINC yok; aktif Lium podu yok.

## Son yapılanlar (son 10 madde)
- JEPA Round5 PASS sonucu branch `d000d4f6` + main doc `d6ca7cc2`; pod
  destroy, `lium ps` no active pods, balance $96.94869369309994.
- v420-v423 kapatıldı (`2a8aa9cd`): 2/4 PASS, hidden 43, targeted 244,
  ledger 193/401, gates31 destroy.
- Audit65 mirror/probe/validate + paket (`44f77b33`, validate x4); gates31
  podunda koşuldu.
- Full atom pytest v416-v419 closure sonrası: **5984 passed in 780.11s**.
- Streamft proaktif geliştirme duraklatıldı (`e9364c69`).
- JEPA Round4 NO-GO doc branch `0d3f11fa` + main `103267cd`.
- JEPA Round5 prereg/scripts/tests freeze (`31c556c2`); ilk pod run'ı driver
  bug'ıyla kaybedildi; düzeltilip yeniden koşturuldu.
- v416-v419 kapatıldı (`44965478`): 1/4 PASS, hidden 44, targeted 492,
  ledger 191/397, gates30 destroy.
- Full atom pytest v412-v415 closure sonrası: **5940 passed in 797.70s**.
- v412-v415 kapatıldı (`1ffd949c`): 2/4 PASS, hidden 45, targeted 296,
  ledger 190/393, gates29 destroy.

## Sıradaki adımlar
1. Full atom pytest (`tmp/full_tests_after_v423.log`) bitince sonucu STATE'e
   işle ve commit et.
2. JEPA product-wiring branch + pre-registered product gate tasarla:
   Round5 PASS'a rağmen `src/atomzero` entegrasyonu ayrı branch/gate ister;
   G2 combined-rule kırılganlığı (arith gap .0675) product gate'te ayrıca
   doğrulanmalı; frozen eval'a dokunmadan deterministik entegrasyon (ör.
   JEPA reranker/executor modülü) ve gate tanımı hazırla; PASS olmadan ürün
   değişikliği yok.
3. Audit66 (v424-v427): audit64 subagent havuzundan kalan untargeted
   adaylardan seç (ör. `neural_reranker_rerank_negative_k`,
   `answerability_numbers_multi_separator`,
   `instruction_verifier_select_answer_default_unknown_patterns`,
   `jepa_sigreg_directions_shape_validation`, `lora_state_dict_root_lora_linear`,
   `self_code_audit_tree_max_per_kind_type`, `briefing_plan_goal_nonfinite_max_steps`,
   `instruction_repair_int_value_overflow`, `instruction_verifier_one_sentence_numeric`);
   hidden+patch+mirror+probe+validate+paket+Lium koşu+kapanış.
4. JEPA product-wiring gate'i PASS ederse kontrollü `src/atomzero` entegrasyonu
   ve yeni frozen gate'ler; yoksa dürüst NO-GO kaydı.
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
- JEPA Round5 tek değişiklik steps16000->32000, dim128 sabit; transport Lium
  RTX 4090 açıkça prereg'de; tüm final koşular aynı podda. PASS applied gate
  sonucudur; ürün entegrasyonu ayrı product-wiring gate'e bağlıdır.
- Lium gate koşuları: aynı `cava_14b_server.py` 4-bit nf4, SSH forward
  18001->pod:8000; her batch sonrası pod derhal rm, `lium ps` boş doğrula.
- `data/` gitignored -> gate paketleri `git add -f`; ilgisiz untracked dosyalar
  (kaggle/*, research/results/*, docs/drafts/*, dist_*, docs/BATCH_1.7.0_PLAN.md)
  stage edilmez.
- Subagent modeli: parent OpenCode oturum modelini miras alır; `model`
  parametresi verilmez (`opencode-go/deepseek-v4.1-flash`).
- **Streamft geliştirmesi duraklatıldı** (kullanıcı kararı, 2026-12-23):
  Atom Zero'nun Streamft'ye fiilen ihtiyaç duyduğu bir nokta olmadıkça yeni
  Streamft audit/geliştirme turu açılmayacak; mevcut işler (audit 44-46, full
  suite 1714 passed) tamamlanmış durumda.

## Değişen dosyalar (son commit'ler)
- Atom (`d6ca7cc2`): `docs/JEPA_APPLIED_ROUND5.md`; (`2a8aa9cd`):
  `docs/RESULT_CAVA_AGENT_SELFMAINT_V420..V423.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`,
  `src/atomzero/{chat_human,lora,defect_scan,audit}.py`, dört hidden test.
- Atom (`44f77b33`): `docs/PREREG_CAVA_AGENT_SELFMAINT_V420..V423.md`,
  `data/cava_selfmaint_v420..v423/*`.
- JEPA branch (`research/jepa-applied-round5` @ `d000d4f6`):
  `docs/JEPA_APPLIED_ROUND5.md`,
  `research/results/jepa_applied_round5_summary.json`,
  `docs/JEPA_APPLIED_ROUND5_PREREG.md`,
  `research/jepa_applied_round5_{skill_fallback,aggregate}.py`,
  `research/jepa_applied_round5_aug_manifest.json`,
  `tests/test_jepa_applied_round5_contracts.py`.
- JEPA branch (`research/jepa-applied-round4` @ `0d3f11fa`): Round4 NO-GO doc +
  summary; addendum `26f1bb2f`; prereg `bf969b1a`.
- Uncommitted docs: `STATE.md` (bu güncelleme).

## Test/doğrulama komutları ve son sonuçlar
- Full pytest v416-v419 closure sonrası: **5984 passed in 780.11s** (0 failed,
  exit 0, `tmp/full_tests_after_v419.log`); v420-v423 closure sonrası çalışıyor
  (`tmp/full_tests_after_v423.log`).
- Audit65: paket hidden base 22 fail/21 pass -> fixed **43 passed**; targeted
  87/57/25/32=201 both mirrors; probe 4/4; validate x4 ok. Koşu 2/4 PASS;
  targeted 98/67/36/43=244; ledger 193/401; session wall 488.3s.
- Audit64: hidden 44; targeted 492; koşu 1/4 PASS; ledger 191/397.
- JEPA Round5 aggregate: **PASS**; G0-G4 all true; dense .7241/.7231,
  rolejepa .8009/.8843, rolece_final .7334/.7444, tokenlm .0408/.3268;
  G2 combined rule only (.1037; arith gap .0675); summary SHA `d52e18f3...`;
  `lium ps` No active pods; balance $96.94869369309994.
- JEPA Round4 aggregate: NO-GO (G1 false dense date .4926); summary SHA
  `ee7d5adb...`.
- Streamft audit 46: hidden 35; full streamft 1714 passed 260.91s (duraklatıldı).

## Bilinen hatalar/riskler
- **Aktif Lium podu yok** (`lium ps` No active pods; JEPA5 ve gates31 destroy
  edildi). Gelecek koşularda pod bırakılmamalı.
- JEPA Round5 G2 yalnız combined rule ile geçti (arith gap .0675 < .10);
  product-wiring gate'te bu kırılganlık ayrıca doğrulanmalı; PASS applied
  research gate sonucudur, ürün/kabiliyet/ASI iddiası değildir.
- Gate modeli (14B 4-bit) v404-v407/408-411/412-415'te 2/4, v416-v419'da 1/4,
  v420-v423'te 2/4 PASS verdi; sık hatalar: empty region block, SyntaxError,
  shape check, full function region, yanlış tip/attribute.
- Full testlerde Windows HTTP/port flaky ConnectionAbortedError görülebiliyor.
- JEPA worktree'lerinde LF'e çevrilen tracked dosyalar git'te M görünür
  (line-ending); eval/aug manifest SHA'ları LF working copy'ye göre doğru.

## Açık sorular
- JEPA product-wiring branch/gate nasıl tasarlanmalı (hangi deterministik
  entegrasyon, hangi frozen gate, G2 kırılganlığı nasıl ele alınmalı)?
- Audit66 (v424-v427) için hangi 4 untargeted aday seçilmeli?
- Disk cleanup: non-keep-list checkpoints (~37GB) ve atom-zero-clean/tmp
  (~10.3GB) archive/sil kararı.
