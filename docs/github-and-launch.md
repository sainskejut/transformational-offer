# Cara Letak di GitHub dan Lancarkan Agent

Dokumen ini menerangkan cara praktikal untuk publish repo ini ke GitHub dan mula menggunakan **Buyer Transformation Architect** sebagai Custom GPT, prompt manual, atau API workflow.

## 1. Letak Repo Ini di GitHub

### Option A — Guna GitHub CLI

Jika komputer sudah ada GitHub CLI (`gh`), jalankan:

```bash
gh auth login
gh repo create transformational-offer --private --source=. --remote=origin --push
```

Tukar `--private` kepada `--public` jika mahu repo terbuka.

### Option B — Guna Git Remote Biasa

1. Pergi ke GitHub.
2. Klik **New repository**.
3. Nama repo cadangan: `transformational-offer`.
4. Jangan tambah README baru di GitHub kerana repo ini sudah ada README.
5. Copy URL repo, contohnya:

```text
git@github.com:USERNAME/transformational-offer.git
```

6. Dalam folder repo ini, jalankan:

```bash
git remote add origin git@github.com:USERNAME/transformational-offer.git
git push -u origin work
```

Jika branch utama di GitHub mahu dipanggil `main`, jalankan:

```bash
git branch -M main
git push -u origin main
```

## 2. Cara Guna Paling Cepat — Manual Prompt

Cara paling cepat ialah copy isi fail [`agents/offer-extraction-agent.md`](../agents/offer-extraction-agent.md), kemudian paste sebagai instruction kepada ChatGPT atau mana-mana AI assistant.

Workflow:

1. Buka fail `agents/offer-extraction-agent.md`.
2. Copy semua kandungan.
3. Paste ke ChatGPT dengan arahan:

```text
Use this as your system instruction. Start by asking me Phase 1 extraction questions.
```

4. Jawab soalan Phase 1.
5. Minta agent generate final **Transformational Offer**.

## 3. Cara Lancarkan Sebagai Custom GPT

Untuk jadikan ini Custom GPT:

1. Buka ChatGPT.
2. Pergi ke **Explore GPTs**.
3. Klik **Create**.
4. Masuk ke tab **Configure**.
5. Letak nama GPT, contohnya `Buyer Transformation Architect`.
6. Dalam bahagian **Instructions**, paste kandungan penuh `agents/offer-extraction-agent.md`.
7. Dalam bahagian **Knowledge**, upload fail berikut jika mahu GPT boleh rujuk struktur repo:
   - `agents/offer-extraction-agent.md`
   - `schemas/transformational-offer-output.json`
   - apa-apa PDF framework yang mahu dijadikan rujukan
8. Dalam **Conversation starters**, tambah contoh:
   - `Help me extract a transformational offer from my skill.`
   - `Ask me the Phase 1 questions first.`
   - `Build a PLF-style launch sequence from my offer.`
9. Save GPT.

Nota: Custom GPT ini tidak perlu coding untuk versi pertama. Ia boleh terus berfungsi sebagai guided interview agent.

## 4. Cara Lancarkan Sebagai API Workflow

Jika mahu guna dalam app sendiri, gunakan fail prompt dan schema sedia ada:

- Prompt behavior: `agents/offer-extraction-agent.md`
- Structured output contract: `schemas/transformational-offer-output.json`

High-level flow:

1. App load kandungan `agents/offer-extraction-agent.md` sebagai system/developer instruction.
2. User jawab soalan extraction.
3. Model generate final output ikut format markdown atau JSON.
4. Jika perlukan output machine-readable, validate output terhadap `schemas/transformational-offer-output.json`.

Contoh pseudo-flow:

```text
SYSTEM: [content from agents/offer-extraction-agent.md]
USER: Saya jual servis FB Ads untuk founder kecil.
ASSISTANT: [asks Phase 1 extraction questions]
USER: [answers]
ASSISTANT: [generates Transformational Offer]
```

## 5. Cadangan Struktur Multi-Agent Seterusnya

Repo sekarang mengandungi satu master agent. Jika mahu pecahkan kepada banyak Custom GPT / agents yang bekerja sama, susun begini:

1. **Extraction Agent** — tanya Phase 1 dan keluarkan raw insight.
2. **Reframe Agent** — detect buyer desire, identity shift, certainty, speed, peace, control, status, freedom, dan belonging.
3. **Mechanism Agent** — bina nama framework, process, dan 3-5 steps.
4. **Offer Stack Agent** — susun core transformation, vehicle, speed, simplicity, support, proof, dan scarcity.
5. **PLC Agent** — bina PLC1 hingga PLC4.
6. **Final Synthesizer Agent** — gabung semua output menjadi satu Transformational Offer.

Untuk versi pertama, lebih mudah guna `Buyer Transformation Architect` sebagai single master agent. Selepas workflow stabil, baru pecahkan kepada multi-agent.

## 6. Checklist Sebelum Guna dengan Client

Pastikan ada jawapan jelas untuk:

- Siapa audience paling spesifik?
- Apa pain atau struggle mereka sekarang?
- Apa transformation yang mereka mahu?
- Apa quick win yang boleh diberi dengan cepat?
- Apa cara lama yang gagal?
- Apa mechanism unik yang buat approach ini lain?
- Apa proof atau logical proof yang boleh menyokong offer?
- Apa scarcity yang benar dan bukan dibuat-buat?

Jika jawapan masih kabur, jangan terus tulis sales page. Kembali ke Phase 1 extraction dahulu.
