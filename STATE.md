# STATE — Atom Zero / Streamft / Agent / JEPA

> Oturum başında ve compaction sonrasında ilk iş bu dosyayı okumak; her anlamlı
> adımdan sonra güncellemek. Sır (API key/token/şifre) yazma. Ayrıntılı
> raporlar/loglar `docs/` altındadır; bu dosya kısa tutulur.
> Son güncelleme: 2026-12-23 12:35.

## Hedef
- Atom Zero'yu (self-maintenance gate'leri + agent tooling + Streamft + JEPA)
  kanıt disipliniyle sürekli geliştirmek; dalları birbirini besleyen döngüye
  sokmak. JEPA ayrı applied branch + gate PASS etmeden `src/atomzero` değişmez.
  Yerel-only repo: push/PR/paylaşım yok.

## Mevcut durum
- Atom repo (`agent/dev`) son commit: `ad8242f7` (docs; fix commit `54995a8b`).
  Gate tally: **159/326** (v346 FAIL 0/1, v347 PASS 1/1, v348 PASS 1/1 kapandı).
- Parent repo (streamft) son commit: `50bff57` (audit 33 entegre; tüm streamft
  testleri **1255 passed**).
- Applied JEPA Round1: **12/12 koşu tamamlandı**, aggregate **NO-GO**: G0 true,
  G1 false, G2 false, G3 false, G4 true. Exact (arith/date): rolejepa_final
  .0935/.0176, rolece_final .0213/.0250, rolece_dense .1240/.0167, tokenlm
  .0046/.0129; G2 gaps arith +.0722, date -.0074 (combined +.0324); G3 gaps
  +.0889/+.0047. Summary `research/results/jepa_applied_round1_summary.json`
  commit `f6eddd8c` (branch `research/jepa-applied-round1`). Product eval CPU
  simülasyonu arka planda çalışıyor (`jepa_applied_round1_artifacts/product_eval.json`);
  bitince `docs/JEPA_APPLIED_ROUND1.md` yazılıp commit edilecek.
- Lium: pod yok (`lium ps` boş), bakiye **$99.1271**; pod13 `cosmic-wolf-f8`
  v346-v348 sonrası destroy edildi (21m at $0.25/h ~$0.09).
- Disk: C: boş alan ~5.8GB; eski audit mirror'ları 1.9GB temizlendi.
- Cava audit 47 (v349-v351) subagent'ı arka planda; Streamft audit 34 başlatıldı.
- BOINC kullanılmıyor. Full suite v346-v348 sonrası henüz koşulmadı (product_eval
  bitince koşulacak).

## Son yapılanlar (son 5-10 madde)
- v346 FAIL/v347 PASS/v348 PASS kapatıldı (`54995a8b`): fixes + hidden testler
  (targeted 39/60/42 passed), RESULT V346-V348, ledger; pod13 destroy.
- Applied Round1 12 koşu + aggregate NO-GO; summary commit `f6eddd8c`.
- Streamft audit 33 entegre (`50bff57`, 36 hidden, 1255 passed);
  RESULT_STREAMFT_AUDIT33 atom docs commit.
- Pod13 kurulumu + model indirme + v346-v348 koşusu (pod13 hazırlığı ~15 dk).
- JEPA worktree `data/skills_v24` eksikleri geri yüklendi (SHA doğrulamalı).
- Streamft audit 32 entegre (`eef7dd7`, 1219 passed) ve v343-v345 kapanışı
  (önceki gün; tally 159/326'ya giden seri).
- v346-v348 paketleme + validate (`d1a3e837`).

## Sıradaki adımlar
1. Product eval bitince `docs/JEPA_APPLIED_ROUND1.md` yaz (NO-GO gerekçeleri,
   metrikler, train-only teşhis notu) + product_eval.json'u branch'e commit et;
   main'e kısa referans ekle.
2. Cava audit 47 (v349-v351) sonucunu al: paketle, validate, Lium GPU aç
   (tüm GPU'lar kiralık olabilir; retry döngüsü), koştur, kapat, pod destroy.
3. Streamft audit 34 sonucunu entegre et (mirror + patch + hidden + tüm
   streamft testleri + RESULT doc + parent commit).
4. Full suite v346-v348 sonrası koştur (disk yeterli mi kontrol et), sonucu
   STATE/CONTINUE_HERE/HANDOFF'a işle; temizlik gerekirse storage box kullan.
5. Round17 JEPA tasarımı: train-only teşhis (neden dense .124; 1680 sabit satır
   2500 step ezberi) + yeni prereg (muhtemelen daha fazla/üretilmiş train-only
   veri veya daha dar görev).

## Önemli kararlar ve gerekçeleri
- Kanıt disiplini: pre-registered gate + frozen SHA yoksa ürün/yetenek iddiası
  yok. FAIL gate'lerde de referans fix ürüne uygulanır, hidden test ayrı dosyaya
  konur, RESULT/ledger güncellenir; task reuse yok.
- Applied Round1'de holdout/mix dosyaları worktree'den çıkarıldı; D silmeleri
  commit edilmez. Frozen eval üzerinde tuning yasak; NO-GO sonucu olduğu gibi
  kaydedilir.
- Lium gate koşuları: aynı `cava_14b_server.py` 4-bit nf4, SSH forward
  18001->pod:8000; her batch sonrası pod derhal rm, `lium ps` boş doğrula.
- `data/` gitignored -> gate paketleri `git add -f`; ilgisiz untracked dosyalar
  (kaggle/*, research/results/*, docs/drafts/*, dist_*) stage edilmez.
- Subagent modeli: `opendesign/deepseek-v4.1-flash-1214`.

## Değişen dosyalar (son commit'ler)
- Atom: `STATE.md`, `docs/CONTINUE_HERE.md`,
  `docs/RESULT_STREAMFT_AUDIT33_2026-12-22.md`,
  `docs/RESULT_CAVA_AGENT_SELFMAINT_V346..V348.md`,
  `src/atomzero/{numeric_router,briefing,knowledge_graph}.py`,
  yeni hidden testler, `docs/UNATTENDED_LOOP_2026-12-15.md`.
- Parent: `streamft/{checkpoint,evals,spiking_knowledge}.py`,
  `tests/test_streamft_audit33_*.py` (commit `50bff57`).
- JEPA branch: `research/results/jepa_applied_round1_summary.json` (`f6eddd8c`),
  `docs/JEPA_APPLIED_ROUND1.md`, `research/results/jepa_applied_round1_product_eval.json`
  (`4c0055b2`).

## Test/doğrulama komutları ve son sonuçlar
- Streamft: parent `tests/test_streamft*.py` -> **1255 passed** (audit 33 sonrası).
- v346-v348 targeted+hidden: 39/60/42 passed; validate ok x3.
- Applied Round1 aggregate: NO-GO (G0/G4 true; G1/G2/G3 false).
- Full suite: son doğrulanmış 5170 passed (v342); v343-v345 5214 passed 1 failed
  (disk dolu OSError); v346-v348 sonrası koşulacak.

## Bilinen hatalar/riskler
- Applied Round1 dense anchor .124/.017 çok düşük -> NO-GO; muhtemel neden
  1680 sabit satır/2500 step ezber (Round16 6000 üretilmiş satır kullanmıştı);
  train-only dev teşhisi + Round17 prereg gerek.
- Disk C: ~5.8GB boş; büyük işler öncesi izle (HF cache 24.7GB, scratch_corpus_v6
  11.2GB hâlâ aday).
- Lium'da GPU bulunurluğu değişken; retry döngüsü kullanılıyor, pod açık kalırsa
  hemen destroy.

## Açık sorular
- Round17: daha fazla/üretilmiş train-only veri + daha güçlü bütçe mi, yoksa
  daha dar görev (ör. tek adım/date-only) mi? Train-only teşhis + yeni prereg
  ile karar verilecek.
- Diskteki HF cache / scratch_corpus_v6 için storage box'a taşıma planı.
