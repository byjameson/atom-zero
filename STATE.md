# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 00:48.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + Streamft + JEPA)
  kanıt disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye
  sokmak. JEPA applied gate PASS etti; ürün entegrasyonu ayrı product-wiring
  branch + pre-registered gate ile yapılacak. Yerel-only repo: push/PR yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: **`08c2feec`** (v424-v427 closure,
  **0/4 PASS**, tally **193/405**, 4 fix + 4 RESULT + 49 hidden test). Öncesi:
  `b7a24422` (STATE product wiring), `8a40571b` (STATE full suite 6027),
  `9b70bdae` (v424-v427 paketi, validate ok x4, base `471eec0e`),
  `471eec0e` (STATE JEPA Round5 PASS), `d6ca7cc2` (JEPA Round5 PASS doc),
  `2a8aa9cd` (v420-v423 closure 2/4 PASS, tally 193/401).
- Full atom pytest v424-v427 closure sonrası: **6076 passed in 746.56s**
  (0 failed, exit 0, `tmp/full_tests_after_v427.log`). Önceki closure:
  **6027 passed in 798.35s** (`tmp/full_tests_after_v423.log`).
- Cava audit 66 (v424-v427) koşuldu ve kapatıldı: **0/4 PASS** —
  v424 FAIL 97.1s (`ValueError: region block does not parse` x2),
  v425 FAIL 85.0s (diff 1 satır, sıkı thousands regex; hidden kontrol fail),
  v426 FAIL 70.7s (regex `1[- ]?sentence` extra-space kontrol fail +
  `edit produced no change`), v427 FAIL 134.9s (early return'tan sonra
  validation; one-row malformed fail + `edit produced no change`).
  Hidden 49; targeted 37/234/305/107 = **683 passed**; session wall 496.6s
  (`stopped_reason too-many-failures`); gates32 podu destroy (15m ~$0.08);
  `lium ps` **No active pods**; bakiye **$96.87218105567773**. Ledger **193/405**.
- **JEPA Applied Round5: PASS (honest, frozen eval)**. Branch
  `research/jepa-applied-round5` head **`d000d4f6`** (prereg `31c556c2`),
  main doc `d6ca7cc2`. Single change vs Round4: `steps=32000`, dim128, aynı
  augmentation `f107c02a...`/eval SHA'ları/gates. 12/12 run Lium RTX4090'da
  ~60 dk; pod destroy (1.0h ~$0.31). Sonuç: **G0-G4 all true** — dense
  **.7241/.7231**, rolejepa **.8009/.8843**, rolece_final **.7334/.7444**,
  tokenlm **.0408/.3268**; G2 gaps arith .0675/date .1399 combined .1037 ->
  each-family false, combined true; G3 .7601/.5575; G4 rank 26.5436/energy
  .9091/cosine .0921/extraction .9991/.9981. Summary SHA `d52e18f3...`;
  artifact'lar `...\jepa_applied_round5_artifacts` (12 JSON). Ürün entegrasyonu
  ayrı product-wiring gate'e bağlı; ASI/yetenek iddiası yok.
- JEPA product-wiring branch **`product/jepa-skill-fallback`** (worktree
  `...\jepa_product_wiring_wt`, base `8a40571b`):
  - prereg `docs/JEPA_PRODUCT_WIRING_PREREG.md` commit **`66ffbd63`**
    (default-off CPU-only `skill_latent.py` + `chat_server --skill-latent-model`,
    fresh seed 3,4,5 retrain/export, fresh E1 720 rows, G0-G4 gate).
  - implementation commit **`d0f98e5d`**: `src/atomzero/skill_latent.py`
    (inference-only executor, strict a1-a8/d1-d4 parser, SHA/weights_only
    export/load, fail-closed fallback), `src/atomzero/chat_server.py` default-off
    flag/hook, `tests/test_skill_latent.py`; tests **66 passed**, chat_server
    suite 67 passed.
  - E1 fresh eval generator + `research/jepa_product_gate.py` + prereg addendum
    subagent arka planda çalışıyor; fresh seed 3,4,5 training/export ve E1
    scoring henüz yapılmadı.
- JEPA Round1/2/3/4 NO-GO; Round5 PASS. Streamft proaktif geliştirme
  duraklatıldı (`e9364c69`). Storage Box arşivi tamam (`ARCHIVE_OK`, local
  scratch silindi, C: ~133.7GB boş, `docs/STORAGE_2026-12-23.md`). BOINC yok.

## Son yapılanlar (son 10 madde)
- v424-v427 kapatıldı (`08c2feec`): 0/4 PASS, hidden 49, targeted 683,
  ledger 193/405, gates32 destroy; full pytest **6076 passed in 746.56s**.
- Product wiring implementation commit `d0f98e5d` (`skill_latent.py`,
  `chat_server.py` hook, 66+67 test pass); E1/gate subagent başlatıldı.
- Product wiring prereg commit `66ffbd63`; branch
  `product/jepa-skill-fallback` oluşturuldu.
- Audit66 paketi (`9b70bdae`, validate x4) + gates32 koşusu (0/4).
- Full atom pytest v420-v423 closure sonrası: **6027 passed in 798.35s**.
- JEPA Round5 PASS branch `d000d4f6` + main doc `d6ca7cc2`; pod destroy,
  no active pods.
- v420-v423 kapatıldı (`2a8aa9cd`): 2/4 PASS, hidden 43, targeted 244,
  ledger 193/401, gates31 destroy.
- Full atom pytest v416-v419 closure sonrası: **5984 passed in 780.11s**.
- Streamft proaktif geliştirme duraklatıldı (`e9364c69`).
- JEPA Round4 NO-GO branch `0d3f11fa` / main `103267cd`; pod destroy.

## Sıradaki adımlar
1. Product wiring E1/gate subagent bitince: script/manifest/addendum SHA'larını
   incele; `tests/test_jepa_product_eval.py`, `tests/test_jepa_product_gate.py`
   çalıştır; product branch'e commit et (66ffbd63 prereg + d0f98e5d impl +
   E1/gate commit). Full pytest v427 sonucu işlendi (6076 passed).
3. Fresh seed 3,4,5 retrain/export (frozen Round5 trainer/config, Lium veya
   local; pod iş bitince destroy) + export parity + E1 product gate çalıştır;
   PASS/NO-GO'yu dürüstçe belgele (`JEPA_PRODUCT_WIRING.md`,
   `jepa_product_gate_summary.json`); PASS olmadan default enablement yok.
4. Audit67 (v428-v431): kalan untargeted adaylardan seç (ör.
   `instruction_verifier_select_answer_default_unknown_patterns`,
   `lora_state_dict_root_lora_linear`, `self_code_audit_tree_max_per_kind_type`,
   `briefing_plan_goal_nonfinite_max_steps`,
   `briefing_load_session_deep_json_recursion`,
   `instruction_repair_int_value_overflow`); hidden+patch+mirror+probe+
   validate+paket+Lium koşu+kapanış.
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
- JEPA Round5 PASS applied gate sonucudur; ürün entegrasyonu ayrı product
  wiring branch+gate ister; G2 combined-rule kırılganlığı (arith gap .0675)
  product gate'te ayrıca doğrulanmalı; Round5 checkpoint'leri indirilmedi.
- Lium gate koşuları: aynı `cava_14b_server.py` 4-bit nf4, SSH forward
  18001->pod:8000; her batch sonrası pod derhal rm, `lium ps` boş doğrula.
- `data/` gitignored -> gate paketleri `git add -f`; ilgisiz untracked dosyalar
  stage edilmez. Subagent'lar parent OpenCode modelini miras alır (`model`
  parametresi verilmez).
- **Streamft geliştirmesi duraklatıldı** (kullanıcı kararı, 2026-12-23):
  yalnız Atom Zero ihtiyacı olursa dönülecek; mevcut işler tamam.

## Değişen dosyalar (son commit'ler)
- Atom (`08c2feec`): `docs/RESULT_CAVA_AGENT_SELFMAINT_V424..V427.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`,
  `src/atomzero/{neural_embedder,answerability,instruction_verifier,jepa}.py`,
  4 yeni hidden test.
- Product branch (`product/jepa-skill-fallback` @ `d0f98e5d`):
  `docs/JEPA_PRODUCT_WIRING_PREREG.md` (`66ffbd63`),
  `src/atomzero/skill_latent.py`, `src/atomzero/chat_server.py`,
  `tests/test_skill_latent.py`.
- JEPA branch (`research/jepa-applied-round5` @ `d000d4f6`): Round5 PASS doc +
  summary + prereg/scripts/tests (`31c556c2`).
- Uncommitted docs: `STATE.md` (bu güncelleme).

## Test/doğrulama komutları ve son sonuçlar
- Full pytest v424-v427 closure sonrası: **6076 passed in 746.56s** (0 failed,
  exit 0, `tmp/full_tests_after_v427.log`).
- Full pytest v420-v423 closure sonrası: **6027 passed in 798.35s**.
- Audit66 koşu 0/4 PASS; hidden 49; targeted 37/234/305/107=683; ledger
  193/405; session wall 496.6s; gates32 destroy ~$0.08.
- Audit66 paket: hidden base 22 fail/27 pass -> fixed 49; targeted 24/211/202/95
  = 532 both mirrors; probe 4/4; validate x4 ok.
- Product wiring tests: `tests/test_skill_latent.py` **66 passed in 20.74s**;
  chat_server suite **67 passed in 37.33s**; py_compile ok.
- JEPA Round5 aggregate: **PASS**; G0-G4 all true; dense .7241/.7231,
  rolejepa .8009/.8843, rolece_final .7334/.7444, tokenlm .0408/.3268;
  G2 combined rule only (.1037; arith gap .0675); summary `d52e18f3...`.
- Streamft audit 46: hidden 35; full streamft 1714 passed (duraklatıldı).

## Bilinen hatalar/riskler
- **Aktif Lium podu yok** (`lium ps` No active pods; gates32 destroy edildi).
  Gelecek koşularda pod bırakılmamalı.
- Product wiring henüz gate çalıştırmadı; fresh seed 3,4,5 retrain/export +
  fresh E1 + product gate G0-G4 gerekli; default-off flag dışında ürün
  davranışı değişmemeli; G2 kırılganlığı ve seed spread riski yüksek.
- Gate modeli (14B 4-bit) v424-v427'de 0/4 PASS verdi; sık hatalar: empty
  region block, region block parse, edit produced no change, kısmi/yanlış
  regex, validation sırası. Body-only selector + yeterli context şart.
- Full testlerde Windows HTTP/port flaky ConnectionAbortedError görülebiliyor.
- JEPA/product worktree'lerinde LF'e çevrilen tracked dosyalar git'te M
  görünebilir (line-ending); SHA'lar LF working copy'ye göre doğru.

## Açık sorular
- Product wiring E1 generator/gate addendum SHA'ları ve fresh seed 3,4,5
  retrain/export maliyeti (~1h Lium) planı nasıl olacak?
- Audit67 (v428-v431) aday seçimi?
- Disk cleanup: non-keep-list checkpoints (~37GB) ve atom-zero-clean/tmp
  (~10.3GB) archive/sil kararı.
