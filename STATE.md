# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-24 06:08.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + JEPA) kanıt
  disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye sokmak.
  JEPA applied Round6 fresh E2'de tekil `teacher_next` değişikliğiyle test
  edildi → **NO-GO**. Product wiring gate finali de **NO-GO** (feature
  default-off, ürün iddiası yok). Yerel-only repo: push/PR yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: **`3fc32605`** (audit72 closure v448-v451,
  **2/4 PASS**: v449/v450 PASS, v448/v451 FAIL, tally **204/426**, 4 fix +
  4 RESULT + 43 hidden test). Öncesi: `2d8e0197` (audit72 paketi, validate ok
  x4, base `72466c59`), `72466c59` (audit71 closure sonrası STATE; a201da5c
  closure `3/4 PASS` tally 202/422), `3d28f898` (audit71 paketi).
- **Cava audit 72 (v448-v451) kapandı: 2/4 PASS**, session wall 536.2 s
  (`completed`), gates38 destroy (19m ~$0.07); audit dir `...\v448_audit`.
  - v448 FAIL 147.9s: `instruction_repair._json_repairs` deep JSON recursion;
    model iki denemede de `ValueError: empty region block` (diff 0); hidden
    12 (base 7F/5P -> fixed 12P); targeted 226 passed; fix uygulandı.
  - v449 PASS 86.0s: `claims._claim_text` None/False/0 coercion; model
    `"" if text in (None, False, 0) else str(text)` (calls4, edit1, diff14);
    hidden 11 (base 5F/6P); targeted 59 passed; reference fix uygulandı.
  - v450 PASS 76.0s: `scoreboard._pytest_counts` oversized digit token;
    model try/except (ValueError, TypeError) -> None (calls2, edit1,
    diff18); hidden 10 (base 5F/5P); targeted 111 passed; reference fix
    uygulandı.
  - v451 FAIL 130.1s: `self_code_diff._load` deep JSON recursion; model iki
    denemede de `ValueError: empty region block` (diff 0); hidden 10 (base
    6F/4P); targeted 194 passed; fix uygulandı.
  - Combined targeted unique: **460 passed in 77.68s**.
- **Full atom pytest audit72 closure sonrası: 6348 passed in 795.85s
  (0:13:15)** (`tmp/full_tests_after_v451.log`, exit 0; önceki: audit71
  sonrası 6305 passed in 742.94s, audit70 sonrası 6261).
- **JEPA Round7 (same-step teacher, Candidate A) hazırlanıyor:** yeni worktree
  `...\jepa_applied_round7_wt`, branch `research/jepa-applied-round7`, parent
  `131d0f45` (Round6 NO-GO); tek frozen değişiklik `jepa_target teacher_next
  -> teacher`; taze frozen E3 eval (seed 20261226, E2 dahil tüm önceki
  split'lerden sıfır overlap), taze seed 9,10,11, strict G2 aynen. Subagent
  eval/trainer/aggregate/contracts/prereg + commit hazırlıyor
  (eğitim/koşu yok).
- **JEPA Applied Round6 (`teacher_next`) kapandı: NO-GO** (branch
  `research/jepa-applied-round6`, head **`131d0f45`** doc+summary; öncesi
  `f9a5880a` prereg/E2 freeze; base `d000d4f6`).
  - E2 manifest SHA `2ef754d7...`, canonical `abef0829...`; 12/12 koşu seeds
    6,7,8 tamamlandı (driver 03:47:48-05:42:31 ~115 dk); 39 artifact
    (151.3 MB) indirildi; pod `atomzero-jepa6` / `gentle-matrix-73` destroy
    05:45:13 (2.0h ~$0.64).
  - Sonuç: **G0 true, G1 true, G2 false, G3 true, G4 true → NO-GO**.
    rolejepa_final arith .7139 (.8083/.7694/.5639), date .8185
    (.7750/.9167/.7639); rolece_final .7278/.6315; rolece_dense .7121/.6352;
    tokenlm .0546/.6880. G2 gaps arith **-0.0139**, date **+.1870**, combined
    .0866; each_family_rule false, combined_rule false, ceiling yok.
    G3 gaps .6593/.1305/combined .3949; G4 rank 21.1203/energy .9061/
    cosine .0955/extraction .9991/.9954.
  - Summary: `...\jepa_applied_round6_wt\research\results\jepa_applied_round6_summary.json`
    SHA `3ac9f5ff...`; doc `docs/JEPA_APPLIED_ROUND6.md` (`131d0f45`).
    Artifact'lar `...\jepa_applied_round6_artifacts`; Storage Box arşivi
    tamam: `/atomzero-archive/2026-12-24/jepa_applied_round6_artifacts`
    (39 dosya, 158,605,357 bayt) + `jepa_product_fresh_artifacts` (52 dosya,
    186,044,946 bayt), `ARCHIVE_EXIT=0` 06:02:44 (`docs/STORAGE_2026-12-24.md`);
    lokal kopyalar silinmedi.
- **JEPA product wiring final: NO-GO** (worktree `...\jepa_product_wiring_wt`,
  branch `product/jepa-skill-fallback` head `01a261f8`, doc/summary commit
  `8245a896`; G0-G3 true, G4 false: full suite 1 line-ending failure +
  latency calibration E1 freeze öncesi yapılmadı; feature default-off, ürün
  iddiası yok, main'e merge edilmedi).
- `lium ps`: **No active pods**; bakiye **$95.26488106175546** (gates38
  sonrası). Round1-4 NO-GO; Round5 PASS; Streamft proaktif geliştirme
  duraklatıldı (`e9364c69`). Storage Box arşivi 2026-12-23 tamam (`ARCHIVE_OK`);
  C: ~129.6 GB boş. BOINC yok.

## Son yapılanlar (son 10 madde)
- Full atom pytest audit72 sonrası: **6348 passed in 795.85s** (exit 0).
- Storage Box arşivi tamam: Round6 artifact 39 dosya + product fresh artifact
  52 dosya `/atomzero-archive/2026-12-24`'e doğrulamalı yüklendi.
- Audit72 closure commit `3fc32605`: 4 reference fix, 4 RESULT doc, 4 hidden
  test dosyası, ledger 202/422 -> **204/426**.
- Audit72 gate koşusu (`atomzero-gates38`): 2/4 PASS (v449/v450), wall 536.2s;
  pod destroy (19m ~$0.07), `lium ps` boş, bakiye $95.2649.
- Gates38 paketi `2d8e0197` validate ok x4 (base 72466c59) ve pod kurulumu
  (`gates38_setup.log` HEALTH_OK 05:40:16).
- Round6 12/12 koşu tamamlandı; artifact 39 dosya/151.3MB indirildi; pod
  destroy; aggregate rc=0 → **NO-GO** (G2 false, arith gap -.0139).
- Round6 doc+summary branch commit `131d0f45` (`docs/JEPA_APPLIED_ROUND6.md`).
- Round6 E2 freeze/prereg commit `f9a5880a` (10 contract test passed).
- Product gate final NO-GO kaydı; product branch `8245a896`; full suite
  6360 passed/1 failed (line-ending).
- Audit71 closure `a201da5c` (3/4 PASS, tally 202/422) + full suite 6305
  passed in 742.94s.
- Audit70 closure `4de097a8` (2/4 PASS, tally 199/418); audit71 paketi
  `3d28f898`; audit72 aday taraması (`_keep_split`/`_age_days` elendi).
- Product fresh training 9/9 + export/parity 720/720 + E1 scoring tamamlandı
  (G0-G3 true).

## Sıradaki adımlar
1. Audit73 aday keşfi (subagent) sonucunu değerlendir: 4 aday seç, taze audit
   dir + hidden/probe/reference patch üret, validate et, paket commit'le.
2. Round7 subagent çıktısını doğrula (E3 manifest SHA, contract testleri,
   commit); sonra Lium RTX 4090 pod ile 12 koşuyu başlat + watcher kur;
   pod'u indirme sonrası derhal destroy et (`lium ps` + balance doğrula).
3. Audit73 gate podu: aynı `cava_14b_server.py` + SSH forward 18001, 4 gate
   koşusu (~10 dk); bitince pod destroy, closure (targeted, RESULT, ledger,
   full pytest).
4. Round7 12 koşu bitince (~2h) aggregate, sonuç ne olursa olsun
   `docs/JEPA_APPLIED_ROUND7.md` + summary commit; E3 tüketilir, tuning yok.
5. Disk temizliği: eski `v*_audit` mirror'ları/base.tar (küçük raporlar
   kalsın), eski JEPA temp worktree'leri, `tmp/` (~10.5GB) ve checkpoints
   adaylarını gözden geçir; unique olanları Storage Box'a arşivle.
6. STATE/CONTINUE_HERE güncel tut; ürün iddiası/ASI yok.

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen SHA yoksa ürün/yetenek iddiası
  yok. FAIL gate'lerde de referans fix ürüne uygulanır, hidden test ayrı
  dosyaya konur, RESULT/ledger güncellenir; task reuse yok. PASS olsa da
  referans fix uygulanır (audit71 v445 deseni).
- Gate selector bölgesi sadece fonksiyon gövdesi; body-only selector + net
  contract. Frozen eval üzerinde tuning yasak; sonuçlar olduğu gibi kaydedilir.
- Round6 tek değişiklik `jepa_target=teacher_next`; strict G2 her iki ailede
  gap >= .10; combined-only geçmez; sonuç **NO-GO** ve E2 tüketildi.
- Product gate: E1 manifest/gate/helper SHA'ları donduruldu; G4 iki dürüst
  nedenle false → **NO-GO**; feature default-off; product branch merge yok.
- Lium gate koşuları: aynı `cava_14b_server.py` 4-bit nf4, SSH forward 18001;
  her batch sonrası pod derhal rm, `lium ps` + balance doğrula. Tüm podlar
  kapalı.
- `data/` gitignored -> gate paketleri `git add -f`; ilgisiz untracked dosyalar
  stage edilmez. Subagent'lar parent modeli miras alır (model override yok).
- Storage Box = harici disk: unique kanıtları oraya arşivle, gereksiz
  scratch'ı sil; sırlar dosyada tutulur, STATE'e yazılmaz.
- Streamft proaktif geliştirmesi duraklatıldı (2026-12-24).

## Değişen dosyalar (son commit'ler)
- Audit72 closure (`3fc32605`): `docs/RESULT_CAVA_AGENT_SELFMAINT_V448..V451.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`,
  `src/atomzero/{instruction_repair,claims,scoreboard,self_code_diff}.py`,
  `tests/test_instruction_repair_json_repairs_deep_json_recursion.py`,
  `tests/test_claims_claim_text_none_metadata_coercion.py`,
  `tests/test_scoreboard_pytest_counts_oversized_digit_token.py`,
  `tests/test_self_code_diff_load_deep_json_recursion.py`.
- Audit72 paketi (`2d8e0197`): `data/cava_selfmaint_v448..v451/*`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V448..V451.md`.
- Round6 branch (`research/jepa-applied-round6`): `131d0f45` doc+summary;
  `f9a5880a` prereg + `research/jepa_applied_round6_*`,
  `tests/test_jepa_applied_round6_contracts.py`.
- Product branch (`product/jepa-skill-fallback` @ `01a261f8`): `8245a896`
  `docs/JEPA_PRODUCT_WIRING.md` + `research/results/jepa_product_gate_summary.json`;
  öncesi `d0f98e5d` impl, `504c9eb8` E1/gate, `693d3cb3` export/score.
- Audit71 closure (`a201da5c`): önceki RESULT/fix/hidden; paket `3d28f898`.

## Test/doğrulama komutları ve son sonuçlar
- Full atom pytest audit72 closure sonrası: **6348 passed in 795.85s
  (0:13:15)**, exit 0 (`tmp/full_tests_after_v451.log`).
- Audit72 closure targeted (main, fix sonrası): group1 226 / group2 59 /
  group3 111 / group4 194; combined unique **460 passed in 77.68s**.
- Audit72 hidden (base -> fixed): v448 7F/5P -> 12P; v449 5F/6P -> 11P;
  v450 5F/5P -> 10P; v451 6F/4P -> 10P; validate x4 `ok`.
- Audit72 gate canlı: v448 0/1 FAIL, v449 1/1 PASS, v450 1/1 PASS,
  v451 0/1 FAIL; session wall 536.2s.
- Audit71 sonrası full pytest: **6305 passed in 742.94s**.
- Round6: aggregate integrity_ok true, problems []; gates G0/G1/G3/G4 true,
  G2 false → NO-GO; contract 10 passed (70.13s / rerun 63.40s).
- Product final: NO-GO; full suite 6360 passed/1 failed (line-ending);
  export parity 720/720; default-off probes 883/883.

## Bilinen hatalar/riskler
- Storage Box arşivi doğrulandı (`ok: true`); lokal artifact kopyaları hâlâ
  yerinde (silinmedi).
- Product gate **NO-GO**; feature default-off; product branch frozen helper
  SHA pinleri CRLF'e bağımlı (LF checkout'ta `verify_helper_shas` kırılır);
  main'e merge edilmedi, ürün iddiası yok.
- Round6 **NO-GO**: next-step teacher arith gap negatif (-.0139, seed8
  .5639); E2 tüketildi, tekrar tuning yok.
- v448/v451 modeli boş region block üretti (0 diff); görev tüketildi, tekrar
  kullanılamaz; referans fix üründe.
- Disk: C: ~129.6 GB boş; eski audit/temp worktree/tmp (~10GB) temizlik
  adayı; checkpoints non-keep-list (~37GB) Storage Box adayı.
- Round6 artifact'ları Storage Box'a gidiyor; doc'taki lokal path arşiv
  sonrası silinirse güncellenmeli.

## Açık sorular
- Round7 (same-step teacher, E3, seed 9-11) strict G2'yi geçebilir mi;
  arith gap >= .10 kapasite/veri sınırı mı?
- Audit73 için hangi 4 aday seçilecek (subagent önerileri bekleniyor)?
- Round6/product artifact'larının lokal kopyaları ne zaman silinsin?
- Disk temizliğinde eski checkpoint/tmp adaylarından hangileri Storage Box'a
  taşınacak?
