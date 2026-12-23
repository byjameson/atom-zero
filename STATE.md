# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır yazma. Ayrıntılı raporlar `docs/` altında.
> Durum 2026-12-23 02:35 — kullanıcı PC'yi kapatıyor; yarın buradan devam.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + Streamft + JEPA)
  kanıt disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye
  sokmak. JEPA ayrı applied branch + gate PASS etmeden `src/atomzero` değişmez.
  Yerel-only repo: push/PR/paylaşım yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: `2c888caf` (Streamft audit 32 docs).
  Gate tally: **157/323** (v343 FAIL, v344 PASS, v345 FAIL kapandı `7cd51018`).
- Parent repo (streamft) son commit: `eef7dd7` (audit 32 entegre; tüm streamft
  testleri **1219 passed**).
- Audit 46 (v346-v348) tamamlandı; `data/cava_selfmaint_v346..348` ve
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V346..348.md` oluşturuldu ama **validate
  başarısız: C: diski doldu** (`No space left on device` worktree add sırasında).
  Paketler/prereg'ler henüz commit edilmedi; doğrulama tekrarı gerek.
- Applied JEPA Round1: 8/12 kosu tamam; worktree `data/` altinda silinmis olan `skills_v24/{arith_train,date_train,manifest}.json` + `chat_en_bpe8k.json` ana repodan geri kopyalandi (SHA'lar dogrulandi; holdout/mix silinmis kaldi); kalan 4 kosu (rolece_final s2, tokenlm s0-2) lokal RTX 3050'de calisiyor. Biten ara sonuclar: rolejepa_final s0-2 arith .1083/.0944/.0778, date .0111/.0167/.0250; rolece_final s0-1 arith .0222/.0250, date .0250/.0250 -> G1 dense .119-.133 arith, .011-.025 date (esigin cok altinda, NO-GO bekleniyor).
- Lium: pod yok, bakiye **$99.2136**. BOINC kullanılmıyor.
- Diskte yer yok (C: dolu): yarın önce temizlik şart. Adaylar: temp
  `integrate_streamft*`, `streamft_audit*/base|fixed` mirror'ları, eski audit
  mirror'ları, HF cache (~24.7GB), `data/scratch_corpus_v6` (~11.2GB);
  önemli olanları storage box'a atıp gereksizleri sil.

## Son yapılanlar (son 5-10 madde)
- Streamft audit 32 entegre (`eef7dd7`): spiking_knowledge source trust
  refresh, checkpoint sidecar alpha mismatch, merge malformed state; 31 hidden
  test; 1219 passed; RESULT_STREAMFT_AUDIT32 (`2c888caf`).
- v343 FAIL/v344 PASS/v345 FAIL kapatıldı (`7cd51018`); targeted 67/66/67;
  pod12 destroy (~$0.06); bakiye $99.2136.
- Streamft audit 31 entegre (`441112b`, 1188 test) — audit 32 öncesi.
- Audit 46 tamamlandı: v346 numeric_router._durations pure-hour, v347
  briefing._task_overdue null status, v348 knowledge_graph._entity_in_chunk
  case; base hidden 6f/4f/5f -> fixed 9/10/8 passed; targeted 30/50/34.
- v346-v348 paketleme scripti çalıştı ama validate disk dolu nedeniyle
  `invalid-base`; commit edilmedi.
- Tam pytest v343-v345 sonras?: **5214 passed, 1 failed** (781.52 s; disk dolu `OSError: [Errno 28] No space left on device` in `test_self_improve.py::test_autonomous_loop_verifies_and_merges`) -> `tmp/full_tests_after_v345.log`; disk temizli?i sonras? tekrar ko?.
  PC kapanınca yarıda kalmış olabilir, yarın kontrol et.
- Applied JEPA Round1 8/12 kosu tamamlandi; aktif egitim durduruldu (kullanici PC kapatiyor).

## Sıradaki adımlar
1. Disk temizliği (C: dolu) -> `python research/gate_loop.py --gate
   cava_selfmaint_v346 --validate` (ve v347/v348) tekrar; başarılıysa
   `git add -f data/cava_selfmaint_v346..348` + prereg docs commit et.
2. Lium pod13 aç (gentle-orbit-cf, $0.31/h, `--ttl 2h -y --json`), server.py +
   lium_setup.sh yükle, SSH forward 18001, `ATOMZERO_MODEL_TIMEOUT=120`
   `python research/unattended_loop.py --gates cava_selfmaint_v346,cava_selfmaint_v347,cava_selfmaint_v348 --url http://127.0.0.1:18001/generate --threshold 0 --max-failures 3 --out tmp\unattended_v346_348.json`
   -> sonuçları kapat (fix/hidden/RESULT/ledger, tally) -> pod13 destroy +
   `lium ps` boş + bakiye.
3. Applied Round1 kalan 7 koşu (~45-50 dk GPU) -> `python
   research/jepa_applied_round1_aggregate.py --artifacts <art> --out
   research/results/jepa_applied_round1_summary.json` -> `python
   research/jepa_applied_round1_product_eval.py --artifacts <art> --out
   <art>/product_eval.json --device cpu` -> `docs/JEPA_APPLIED_ROUND1.md` +
   summary commit (outcome ne olursa olsun).
4. `tmp/full_tests_after_v345.log` sonucunu kontrol et / gerekirse tam suite
   yeniden koştur; CONTINUE_HERE/HANDOFF/STATE güncelle.
5. Yarın yeni audit'ler (Streamft 33, Cava 47) başlat.

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen SHA yoksa ürün/yetenek iddiası
  yok. FAIL gate'lerde de referans fix ürüne uygulanır, hidden test ayrı dosyaya
  konur, RESULT/ledger güncellenir; task reuse yok.
- Applied Round1'de holdout/mix dosyaları worktree'den çıkarıldı; D silmeleri
  commit edilmez. Frozen eval üzerinde tuning yasak.
- Lium gate koşuları: aynı `cava_14b_server.py` 4-bit nf4, SSH forward
  18001->pod:8000; her batch sonrası pod derhal rm.
- `data/` gitignored -> gate paketleri `git add -f`; ilgisiz untracked dosyalar
  (kaggle/*, research/results/*, docs/drafts/*, dist_*) stage edilmez.

## Değişen dosyalar (son commit'ler)
- Atom: `docs/RESULT_STREAMFT_AUDIT32_2026-12-22.md`, `docs/CONTINUE_HERE.md`,
  `STATE.md`, `docs/RESULT_CAVA_AGENT_SELFMAINT_V343..V345.md`,
  `src/atomzero/{chat_human,web_research}.py`, yeni hidden test dosyaları,
  `docs/UNATTENDED_LOOP_2026-12-15.md`.
- Parent: `streamft/{spiking_knowledge,checkpoint,merge}.py`,
  `tests/test_streamft_audit32_*.py` (commit `eef7dd7`).
- Uncommitted (yarın commit): `data/cava_selfmaint_v346..348/`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V346..348.md`.

## Test/doğrulama komutları ve son sonuçlar
- Streamft: parent `tests/test_streamft*.py` -> **1219 passed** (audit32 sonrası).
- v343-v345 targeted+hidden: 67/66/67 passed; validate ok.
- v346-v348 validate: **invalid-base (disk dolu)**, tekrar gerek.
- Full suite v343-v345 sonras?: **5214 passed, 1 failed** (disk dolu OSError; kod regresyonu de?il).
  yarım olabilir.
- Applied Round1 contracts: 9 passed + test_jepa 36 passed.

## Bilinen hatalar/riskler
- **C: diski dolu** — worktree/pytest/indirme başarısız olabilir; ilk iş temizlik.
- PC kapanınca arka plan (JEPA eğitimi, pytest, audit) kesilecek; JEPA
  eğitimi kaldığı yerden otomatik devam etmez, eksik run'lar belirlenip
  yeniden koşturulmalı (rolece_dense s0-2 ve rolejepa_final s0-1 tamam).
- Applied Round1 dense anchor çok düşük -> gate NO-GO olası; train-only teşhis
  + yeni prereg ile Round17 planlanacak.
- Lium pod açılırsa her kullanımdan sonra destroy + `lium ps` boş doğrula.

## Açık sorular
- Round17: daha güçlü bütçe/mimari mi, daha dar görev mi? Train-only teşhis
  (dev split) + yeni prereg ile karar verilecek.
- Diskte hangi eski deney verileri storage box'a taşınıp hangileri silinecek?
