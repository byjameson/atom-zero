# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-23 12:00 (kullanıcı PC'yi açtı, çalışma devam ediyor).

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + Streamft + JEPA)
  kanıt disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye
  sokmak. JEPA ayrı applied branch + gate PASS etmeden `src/atomzero` değişmez.
  Yerel-only repo: push/PR/paylaşım yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: `afcaddd0` + bu STATE commit'i.
  Gate tally: **157/323** (v343 FAIL, v344 PASS, v345 FAIL kapandı `7cd51018`).
- v346-v348 paketlendi + validate edildi (`d1a3e837`, base `2c888caf`,
  verdict ok x3). Lium pod13 açıldı: `cosmic-wolf-f8` / `atomzero-gates13`
  (noble-fox-76, RTX4090, $0.25/h, 2h TTL); server.py+setup.sh yüklendi, model
  indiriliyor (~6GB), SSH forward 18001 arka planda; health gelince v346-v348
  `unattended_loop.py` ile koşulacak, sonra pod derhal destroy edilecek.
- Parent repo (streamft) son commit: `eef7dd7` (audit 32 entegre; tüm streamft
  testleri **1219 passed**).
- Applied JEPA Round1: 8/12 koşu bitti (rolece_dense s0-2, rolejepa_final
  s0-2, rolece_final s0-1). Kalan 4 koşu (rolece_final s2, tokenlm s0-2) lokal
  RTX 3050'de çalışıyor; worktree `data/` eksikleri (skills_v24 train+manifest,
  tokenizer) ana repodan SHA doğrulamalı kopyalandı (holdout/mix silinmiş
  kaldı). Ara sonuçlar: rolejepa_final s0-2 arith .1083/.0944/.0778, date
  .0111/.0167/.0250; rolece_final s0-1 arith .0222/.0250, date .0250/.0250;
  dense .119-.133/.011-.025 -> G1 eşiği (>=.50) çok altında, NO-GO bekleniyor.
- Arka planda Streamft audit 33 ve Cava audit 47 (v349-v351) subagent'ları.
- Disk: C: boş alan ~5.8GB (eski audit mirror'ları 1.9GB temizlendi). HF cache
  ~24.7GB ve data/scratch_corpus_v6 ~11.2GB hâlâ aday temizlik.
- BOINC kullanılmıyor. Lium bakiyesi pod13 öncesi $99.2136.

## Son yapılanlar (son 5-10 madde)
- Pod13 `cosmic-wolf-f8` açıldı (noble-fox-76, $0.25/h); server + setup
  başlatıldı; SSH forward 18001 kuruldu.
- v346-v348 validate `verdict: ok` x3, paketler+prereg'ler commit `d1a3e837`.
- JEPA worktree `data/skills_v24` eksikleri geri yüklendi; kalan 4 koşu
  yeniden başlatıldı (önceki deneme tokenizer/manifest eksikliğiyle düşmüştü).
- Streamft audit 32 entegre (`eef7dd7`, 31 hidden, 1219 passed);
  RESULT_STREAMFT_AUDIT32 (`2c888caf`).
- v343 FAIL/v344 PASS/v345 FAIL kapatıldı (`7cd51018`), targeted 67/66/67,
  pod12 destroy (~$0.06), bakiye $99.2136.
- Tam pytest v343-v345 sonrası: 5214 passed, 1 failed (disk dolu OSError,
  `tmp/full_tests_after_v345.log`; temizlik sonrası tekrar koşulacak).
- Eski audit mirror'larından 1.9GB disk temizlendi.

## Sıradaki adımlar
1. Pod13 health OK olunca `ATOMZERO_MODEL_TIMEOUT=120` ile
   `python research/unattended_loop.py --gates cava_selfmaint_v346,cava_selfmaint_v347,cava_selfmaint_v348 --url http://127.0.0.1:18001/generate --threshold 0 --max-failures 3 --out tmp\unattended_v346_348.json`
   -> sonuçları kapat (fix/hidden/RESULT/ledger, tally) -> pod13 destroy +
   `lium ps` boş + bakiye.
2. JEPA kalan 4 koşu bitince `jepa_applied_round1_aggregate.py` +
   `jepa_applied_round1_product_eval.py`; sonucu (muhtemelen NO-GO) commit et;
   train-only teşhis yaz; frozen eval tuning yapma.
3. Audit 33 (Streamft) entegrasyonu ve audit 47 (v349-v351) paketleme.
4. Disk temizliği (gerekirse storage box'a taşı); full suite v346-v348 sonrası
   tekrar; CONTINUE_HERE/HANDOFF/STATE güncelle.

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen SHA yoksa ürün/yetenek iddiası
  yok. FAIL gate'lerde de referans fix ürüne uygulanır, hidden test ayrı dosyaya
  konur, RESULT/ledger güncellenir; task reuse yok.
- Applied Round1'de holdout/mix dosyaları worktree'den çıkarıldı; D silmeleri
  commit edilmez. Frozen eval üzerinde tuning yasak.
- Lium gate koşuları: aynı `cava_14b_server.py` 4-bit nf4, SSH forward
  18001->pod:8000; her batch sonrası pod derhal rm, `lium ps` boş doğrula.
- `data/` gitignored -> gate paketleri `git add -f`; ilgisiz untracked dosyalar
  (kaggle/*, research/results/*, docs/drafts/*, dist_*) stage edilmez.
- Subagent modeli: `opendesign/deepseek-v4.1-flash-1214`.

## Değişen dosyalar (son commit'ler)
- Atom: `STATE.md`, `docs/CONTINUE_HERE.md`,
  `docs/RESULT_STREAMFT_AUDIT32_2026-12-22.md`,
  `docs/RESULT_CAVA_AGENT_SELFMAINT_V343..V345.md`,
  `src/atomzero/{chat_human,web_research}.py`, yeni hidden test dosyaları,
  `docs/UNATTENDED_LOOP_2026-12-15.md`, `data/cava_selfmaint_v346..348/`,
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V346..348.md`.
- Parent: `streamft/{spiking_knowledge,checkpoint,merge}.py`,
  `tests/test_streamft_audit32_*.py` (commit `eef7dd7`).
- JEPA worktree: `research/jepa_applied_round1_*.py`, manifest, tests, prereg.

## Test/doğrulama komutları ve son sonuçlar
- Streamft: parent `tests/test_streamft*.py` -> **1219 passed** (audit 32 sonrası).
- v343-v345 targeted+hidden: 67/66/67 passed; validate ok.
- v346-v348 validate: verdict ok x3 (base_passed false, reference_passed true).
- Full suite: 5214 passed, 1 failed (disk dolu OSError; v345 sonrası).
- Applied Round1 contracts: 9 passed + test_jepa 36 passed.

## Bilinen hatalar/riskler
- Applied Round1 dense anchor çok düşük -> gate NO-GO olası; train-only teşhis
  (dev split) + yeni prereg ile Round17 planlanacak. Muhtemel neden: 1680
  sabit satır/2500 step -> ezber; Round16 6000 üretilmiş satır kullanmıştı.
- C: diski hâlâ dar (~5.8GB); worktree/pytest/HF indirmeleri için izle.
- Pod13 model indirme yavaşsa (noble-fox-76) kontrol et; iş bitince pod'u
  destroy etmeyi unutma.
- JEPA kalan koşular audit subagent'larıyla CPU paylaştığı için yavaşladı;
  bitmelerini bekle, gereksiz müdahale etme.

## Açık sorular
- Round17: daha güçlü eğitim bütçesi/veri çeşitlemesi mi (üretilmiş train-only
  satırlar), daha dar görev mi? Train-only teşhis + yeni prereg ile karar.
- Diskte HF cache / scratch_corpus_v6 için storage box'a taşıma stratejisi.
