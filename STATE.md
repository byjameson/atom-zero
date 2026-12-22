# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + Streamft + JEPA)
  kanıt disipliniyle sürekli geliştirmek; ayrı dalları birbirini besleyen bir
  döngüye sokmak. JEPA olgunlaşınca ayrı applied branch + gate ile Atom Zero'ya
  entegre edip karşılaştırmak. Yerel-only repo: push/PR/paylaşım yok.

## Mevcut durum
- Son commit (main `agent/dev`): `1ee2e576` + STATE commit'i; repo local-only.
- Gate tally: **156/320**. Son kapanan: v340 FAIL, v341 FAIL, v342 PASS
  (`6efa1364`, `b291400a`, `fa765de2`).
- v343-v345 paketleme+doğrulama arka planda (audit45; base `1ee2e576`/güncel HEAD).
- Tam test suite (v340-v342 sonrası): **5170 passed** (754.60 s;
  `tmp/full_tests_after_v342.log`).
- JEPA: Round14 PASS `17b0ee6d`, Round15 PASS `2ce1d204`, Round16 PASS
  `03f0681c` (arith+date; rolejepa .9141/.8037 vs rolece .6408/.7215, dense
  .8855/.7615, tokenlm .0504/.7067; G1-G4 true, G2/G3 combined rule).
- Applied JEPA Round1 (`research/jepa-applied-round1`, `6f183386`, worktree
  `jepa_applied_round1_wt`): 12 final koşu lokal RTX 3050'de arka planda
  (`jepa_applied_round1_artifacts`). rolece_dense s0 arith .1194/date .0250,
  s1 .1333/.0111 (dense anchor düşük -> gate muhtemelen NO-GO; frozen eval
  üzerinde tuning yok, tüm koşular tamamlanacak).
- Streamft: audit 30 entegre parent `83c196b` (1149 streamft testi); audit 31
  tamamlandı (39 hidden, entegrasyon bekliyor). Parent son commit `83c196b`;
  atom-zero-clean son commit `1ee2e576` (+STATE).
- Lium: pod yok (`lium ps` boş), bakiye **$99.2702**; CLI yapılandırılmış
  (key değeri yazılmaz). Colab GPU kotası dolu; Kaggle AUP/batch uygun değil.
- BOINC Central: değerlendirildi; CPU yavaş, CUDA probe 2 GPU hostunda Podman
  `--gpus all`/CDI hatasıyla 10/10 fail; batch 295/296/297 iptal; şu an
  kullanılmıyor (karar asistan yetkisinde, gerekirse yeniden bakılır).

## Son yapılanlar (son 5-10 madde)
- JEPA Round16 tüm 12 koşu + aggregate PASS; `docs/JEPA_ROUND16.md` +
  `research/results/jepa_round16_summary.json` commit `03f0681c`.
- Applied JEPA tasarım raporu `docs/JEPA_APPLIED_DESIGN_2026-12-23.md`
  (`f3f8fb74`); Round1 prereg/kod/manifest/contract testleri `6f183386`;
  final koşular başlatıldı.
- v340 FAIL, v341 FAIL, v342 PASS kapatıldı (fix/hidden test/RESULT/ledger).
- Streamft audit 29 entegre (`69d2635`, 1109 test), audit 30 entegre
  (`83c196b`, 1149 test); audit 31 tamamlandı (39 hidden).
- v337-v339 FAIL kapatıldı (tally 155/317 -> sonra v342 ile 156/320).
- BOINC CUDA probe sonucu ve BOINC ekibine önerilen mesaj dokümante edildi;
  tüm BOINC batch'leri iptal edildi.
- Full suite 5080 -> v334-v336 sonrası; 5125 -> v337-v339 sonrası; 5170 ->
  v340-v342 sonrası passed.

## Sıradaki adımlar
1. v343-v345 doğrulama bitince commit et, Lium pod12 aç, gate'leri koştur,
   sonuçları kapat (RESULT/tally/fix/hidden test) ve pod'u yok et.
2. Applied Round1 12 koşu bitince `jepa_applied_round1_aggregate.py` +
   `jepa_applied_round1_product_eval.py`; sonucu (muhtemelen NO-GO) commit et;
   train-only tanı ile nedenini kaydet, frozen eval tuning yapma.
3. Streamft audit 31'i entegre et (parent `83c196b`), tüm streamft testlerini
   koştur, RESULT doc + commit; yeni audit (Streamft 32 / Cava 46) başlat.
4. Uygun olduğunda full suite'i yeniden koştur, CONTINUE_HERE/HANDOFF/STATE
   güncelle; Lium/AWS/Colab/Kaggle kaynaklarını kullanmadan önce durumu kontrol et.

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen veri SHA olmadan ürün
  entegrasyonu/yetenek iddiası yok. JEPA applied gate PASS etmeden `src/atomzero`
  değişmez.
- Applied Round1'de holdout/mix dosyaları worktree'den çıkarıldı; sadece
  `arith_train`/`date_train`/manifest kullanılıyor. Bu D silmeleri commit'e
  eklenmeyecek.
- Lium gate koşuları: aynı `cava_14b_server.py` 4-bit nf4, SSH port-forward
  (`18001 -> pod:8000`); her batch sonrası pod derhal rm, `lium ps` boş kontrol.
- BOINC şu an kullanılmıyor (CPU verimsiz, GPU container Podman/CDI hatası).
- Subagent çağrılarında model `opendesign/deepseek-v4.1-flash-1214` kullanılıyor.

## Değişen dosyalar (son commit'ler)
- `STATE.md` (bu dosya), `docs/CONTINUE_HERE.md`, `docs/HANDOFF_2026-12-22.md`,
  `docs/BOINC_CENTRAL_2026-12-22.md`, `AGENTS.md`.
- Gate closure: `src/atomzero/{knowledge_graph,doc_ingest,citation_gate}.py`,
  yeni `tests/test_*` hidden dosyaları, `docs/RESULT_CAVA_AGENT_SELFMAINT_V340..V342.md`,
  `docs/UNATTENDED_LOOP_2026-12-15.md`.
- Streamft parent: `streamft/{spiking_knowledge,checkpoint,spiking}.py` + yeni
  `tests/test_streamft_audit30_*.py`, `docs/RESULT_STREAMFT_AUDIT30_2026-12-22.md`.
- Applied JEPA worktree: `research/jepa_applied_round1_*.py`, `eval_manifest`,
  `tests/test_jepa_applied_round1_contracts.py`, `docs/JEPA_APPLIED_ROUND1_PREREG.md`.

## Test/doğrulama komutları ve son sonuçlar
- Full suite: `python -m pytest -q` -> **5170 passed** (v340-v342 sonrası,
  `tmp/full_tests_after_v342.log`).
- Streamft: `python -m pytest -q tests/test_streamft*.py` -> **1149 passed**
  (audit 30 entegrasyonu sonrası parent `83c196b`).
- Round16 aggregate: PASS (G1-G4 true; problems []).
- Applied Round1 contracts: `pytest tests/test_jepa_applied_round1_contracts.py -q`
  -> 9 passed; `test_jepa.py` -> 36 passed (subagent raporu).

## Bilinen hatalar/riskler
- Applied Round1 dense anchor şu an çok düşük (.1194/.0250, .1333/.0111):
  gerçek `skills_v24` train split'i 2500-step from-scratch 1.3M model için zor;
  gate NO-GO olabilir. Frozen eval üzerinde tuning yasak; sonuç kaydedilip
  train-only teşhis ile sonraki round planlanmalı.
- Lium pod'ları mail/ödeme riski: her kullanımdan sonra `lium ps` boş ve
  `lium rm` doğrulanmalı. Colab GPU şu an usage-limit; Kaggle batch GPU queue
  ve AUP nedeniyle endpoint için uygun değil.
- Çalışma ağacında önceden var olan ilgisiz değişiklikler/untracked dosyalar
  var (kaggle/*, research/results/*, docs/drafts/*, docs/BATCH_1.7.0_PLAN.md);
  yalnızca açık path'ler stage edilmeli.
- Uzun süren arka plan komutları/alt agent'lar tamamlanınca STATE güncellenmeli.

## Açık sorular
- Applied Round1 NO-GO çıkarsa: Round17 için daha güçlü eğitim bütçesi/mimari mi,
  yoksa daha dar görev mi (ör. date-only/template sınırı) seçilmeli? Karar
  train-only teşhis + yeni prereg ile verilecek.
- Lium kredisi (~$99.27) büyük model deneyi (300M/1.5B QLoRA) için ne zaman
  kullanılmalı? Şu an gate'ler için küçük tutuluyor.
