# Kaldigimiz yer (2026-12-17, PC kapanmadan once)

## Durum
- Tally: 67/109. 19 dogrulanmis gate tuketilmemis: v132-v150
  (`data/cava_selfmaint_v132` .. `v150`).
- GPU uc noktasi yok: Colab GPU kotasi dolu; Kaggle GPU kerneli kuyrukta
  baslamiyor; lokal RTX 3050 14B gate modelini tasiyamiyor (~2.97 token/s).
- vast.ai: API anahtari calisiyor (`Desktop/vastai.txt` ->
  `~/.config/vastai/vast_api_key`), acik instance yok, bakiye yalnizca
  **$0.31 kredi**. Anlamli bir 14B oturumu icin yetersiz.
- Proje yalnizca bu PC'de: GitHub'a push yok (AGENTS.md kurali, `main`
  commit `b1588bc5`).

## Dallar
- `main`: gate paketleri + AGENTS kurali; son commit `49d2a3e2`
  (v148-v150 paketleri). Tam test paketi: 3014 passed.
- `research/jepa-spike`: JEPA calismalari; son commit `73a63670`.
  `tests/test_jepa.py`: 23 passed.

## JEPA'da neredeyiz
- Recurrent JEPA (uzunluktan bagimsiz latent dongu) derinlik genellemesini
  1.7M ve 4M'de sagliyor: yalnizca depth 4'te egitim -> depth 8/12/16'da
  0.79-1.00 (sans 0.031).
- 13M'de iki tarifle de sans duzeyinde kaldi; lr 2e-4 / 8000 adim denemesi PC
  kapanmadan once durduruldu (sonuc yok, yeniden baslatilmali).
- Halting, durum tabanli hedefle 4x derinlikte %99 birebir durma gosterdi;
  uzunluk tabanli hedefle genellesmiyor.
- Esletirilmis yardimci kayiplarla JEPA ~ token LM (EMA 0.2959 vs LM 0.2959);
  en guclu konfigurasyonda 0.9541 vs 0.6211 (tek gorev, az seed).
- Yorum: mimari icgoru umut verici; LM'e karsi guvenilir ustunluk henuz yok.

## Siradaki adimlar
1. GPU kapasitesi acilinca T4 uc noktasini kur: `kaggle/cava_14b_server_colab.ipynb`,
   ters tunel VPS 18000, yerel 18001; `/health` + `/generate` dogrula.
2. Gate oturumu (`research/unattended_loop.py`) ile v132-v150'yi sirayla kostur;
   2 ardisik hatada durur. Temizlik: `python tmp/cleanup_v123_v125.py`.
3. JEPA dalinda: 13M kosusunu yeniden baslat; sonra cok-token'li adim bloklari
   ve gercek adim segmentli metin verisi.
4. Agent kolu: `agent_runtime.py` madenciligi icin subagent baslatildi
   (sessionID `ses_d7ec9747bffeZHYPs9rQpt1Uo9`); PC kapaninca yarida kalir,
   yeniden baslatilabilir.

## Agent kolunda dogrulanmis bulgular (subagent + bagimsiz dogrulama)
- `_research` belge hafizasi yokken `ValueError` firlatiyordu; duzeltildi
  (`d4e94157`).
- Basarisiz onizleme eski bekleyen aksiyonu birakiyordu; `tag audit` fazladan
  kelimeyi filtre saniyordu; `confirm plan` atomik degildi: hepsi duzeltildi
  (`350ac9df`, `d56e55f4`) + regresyon testleri.
- `skills.py`: sablon yer tutucularinin yeniden ikamesi ve string boolean'larin
  ters cevrilmesi duzeltildi (`2e048faf`). Kalan dogrulanmis adaylar:
  1. `execute_chain`: `{query}` icermeyen adim prompt'una onceki cevap
     aktarilmiyor (sessiz kayip).
  2. `SkillRegistry.match`: `_compiled` anahtarini ve `enabled` alanini
     varsayiyor; `SkillRegistry(registry.list()).match(...)` KeyError veriyor.
  3. `skills` CLI hata yollarinda exit 0 / "ok": true donduruyor.
- `doc_memory.py` (subagent + bagimsiz dogrulama): 5 kusur bulundu, hepsi
  duzeltildi (`35f89b8d`, `e834b3b4`): bayat vektor onbellegi, `kind`
  filtresinin FTS isabetlerine uygulanmamasi, embedding isabetlerinde metadata
  eksikligi, eklemenin provenance'i sifirlamasi ve `add_blocks_result`'in
  atomik olmamasi (artik hata halinde rollback yapiliyor).

## Temizlik (kapanmadan once)
- Arka plan JEPA kosusu durduruldu (sonuc uretmeden).
- Acik vast.ai instance yok; VPS'te tunel yok; 9GB'lik
  `qwen2.5-coder:14b` silindi.

## lora.py (subagent + bagimsiz dogrulama)
- Duzeltildi: sifir rank'ta tum modeli dondurma (`4f609b10`), kok attention
  sarmalama (`dc4b47b8`), QKV bias tensorlerinin sessizce atilmasi
  (`4a895637`), karisik LoRA geometrisinin sessizce yutulmasi (`d755893c`).
- Duzeltilmemis (dogrulandi): `apply_adapter` atomik degil - basarisiz yukleme
  sonrasi model sarmalanmis ve tum parametreler dondurulmus kalir.
