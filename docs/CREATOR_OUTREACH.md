# Creator outreach — Atom Zero

**Status: HOLD.** Do not send these emails yet. The external baseline shows
Atom Zero 1.5B at 16/30 vs Qwen2.5-1.5B at 18/30 on the same held-out tasks;
the current model is not a raw-quality win. Use this document only after the
review bar is met or after the framing is changed to a verified coding-loop
research demo.

## Review bar before sending

- At least one **measured advantage** over a similar-size model on a public,
  reproducible task, or
- a working **verified coding-loop demo** with an honest research-preview
  label, plus retention numbers, or
- a new base model (6B-token pretrain) with a clear, gated improvement.

Use this only after the reviewer kit and the external baseline table are ready.
Do not claim AGI, autonomous self-improvement, or frontier-model parity.

## Who to contact

- Small/local AI channels: CPU inference, laptop LLMs, private AI.
- Coding-agent and dev-tool channels: agents that fix tests, sandboxed code.
- Open-source model reviewers: Hugging Face / ModelScope releases.
- Turkish AI channels: local-first, source-cited answers in Turkish is a plus.

## Subject lines

- `A 300M local model with a verified coding loop (open source)`
- `Small local AI that fixes failing tests — review copy`
- `Atom Zero 4.2.0: 300M routed model + verified coding loop`

## English email (short)

Hi [Name],

I’m building Atom Zero, an open-source local AI. The released 4.2.0 is a
four-path routed 300M chat/copy model; the 1.5B bridge is the base for the
research coding controller. The loop proposes a patch, runs the tests in a
disposable sandbox, reads the failure, retries, and keeps only what passes.

What might be interesting for your audience:

- A 300M model that runs locally and copies structured records exactly.
- A cited document-QA demo.
- A coding loop that turns a failing test into a verified patch.
- Honest limits: research preview, no AGI claim.

Reviewer kit: [link]
2-minute demo: [link]
GitHub: https://github.com/byjameson/atom-zero

If you’d like, I can send a short screen recording or answer technical
questions before you decide.

Thanks,
Gökhan

## Turkish email (short)

Merhaba [İsim],

Atom Zero adında açık kaynak, yerel bir AI geliştiriyorum. Yayınlanan 4.2.0,
dört yollu 300M chat/copy modeli; 1.5B bridge ise test-doğrulamalı coding
loop’un araştırma kontrolcüsü. Loop patch üretir, testleri sandbox’ta çalıştırır,
hatayı okur, tekrar dener ve sadece geçeni saklar.

İzleyiciniz için ilginç olabilecekler:

- Yerelde çalışan, yapılandırılmış kaydı tam kopyalayan 300M model.
- Kaynak gösteren doküman QA demosu.
- Failing test’i doğrulanmış patch’e çeviren coding loop.
- Dürüst sınırlar: araştırma önizlemesi, AGI iddiası yok.

Reviewer kit: [link]
2 dakikalık demo: [link]
GitHub: https://github.com/byjameson/atom-zero

İsterseniz kısa bir ekran kaydı gönderebilir veya teknik soruları
yanıtlayabilirim.

Teşekkürler,
Gökhan

## Don’t say

- “AGI” or “ASI”.
- “Fully autonomous self-improvement”.
- “Beats GPT/Qwen” without the same-task table.
- “6B-token model” (not trained yet).
- “Under 10% drift” (current public number is 22.75%).

## Follow-up

One follow-up after 5–7 days. Include one concrete new result (for example the
external baseline or the 374-task v4 gate), not a reminder.
