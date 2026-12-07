# script.json — kaise likhna hai (Claude ke liye)

`projects/<name>/transcript.txt` poora parho (times seconds mein hain, case ke shuru se). Phir
`projects/<name>/script.json` likho:

```json
{
  "title": "Sovereign Citizen Claims He Has NO NAME... Judge OBLITERATES Him!",
  "voice": "en-US-BrianMultilingualNeural",
  "cold_open": [51.3, 66.6],
  "hearing": [1.4, 531.0],
  "skip": [[369.5, 446.5]],
  "auto_trim": 2.5,
  "vo": [
    {"id": "hook",  "broll": 16.0, "text": "..."},
    {"id": "p1",    "at": 67.8,    "text": "..."},
    {"id": "p2",    "at": 124.7,   "text": "..."},
    {"id": "outro", "broll": 448.0, "text": "..."}
  ]
}
```

| field | matlab |
|---|---|
| `cold_open` | sab se garam 15-30 sec (defendant ki badtameezi / judge ka jawab). Real audio ke saath sab se pehle chalta hai. Ending (faisla) **kabhi** cold open mein mat do. |
| `hearing` | case kahan se kahan tak (docket call se faisle tak). Uploader ka intro/outro bahar. |
| `highlights` | **hook montage** (cold_open ki jagah): `[[a,b],[a,b],[a,b]]` — 2-4 sab se garam lamhe, har ek 4-10 sec, kul 15-30 sec, real audio, ek ke baad ek. Faisla/ending kabhi nahi. |
| `skip` | hearing ke bore hisse jo poore kaatne hain (length kam karne ke liye). |
| `keep` | **lambi hearing ko chhota karna**: `[[a,b],...]` = sirf ye hisse rakho (main points), baqi sab kat jata hai. `skip` se aasan jab 40-60% katna ho. |
| `auto_trim` | is se lambi khamoshi khud kat jati hai (seconds). 0 = off. |
| `hook` | cold open ke baad narrator. `broll` = kis second ki footage neeche slow chale (koi aisa lamha jismein defendant dikhe). |
| `p1, p2...` | commentary blocks. `at` = hearing ka woh second jahan hearing rok ke ye bolna hai — **kisi sentence ke khatam hone pe** (transcript line ka start time lo). Neeche usse pehle ki footage 0.5x chalti hai. |
| `info` | (T05 News Desk panel + ticker) `{"case_title": "People v. Dallas Williams", "court": "14A-1 District Court, Michigan", "charge": "Unpaid child support", "judge": "Judge J. Cedric Simpson"}` |
| `labels` | name tags (T05, T06, T07, T09, T10, T13): `{"L0": ["JUDGE WOLFE", "COURTROOM"]}` — layout id se (layout.json / layout_check.jpg mein tiles 1,2,3 ka order). Sab layouts ke liye ek jaisa: `"labels_default": [...]`. **Zoom jab bolne wale ke hisaab se tiles ki jagah badalta hai to labels mat do** (ghalat naam aa jata hai). |
| `outro` | faisle ke baad. `broll` = faisle ke paas ka second. |

## Likhne ke rules (competitors se — Verdictly / CourtroomAlice / AudittheCourt)
**Hook (35-50 words, ~12-16 sec — Verdictly/CourtroomAlice naapa):** kaun hai → kya kiya → judge ne kya kiya → ending ka tease (bataye baghair)
→ **"Let's get into it."**
> "This man walked into court on his own criminal case and told the judge he doesn't have a name. He says
> he's not the defendant. He's the attorney of fact for the defendant... What happened next is one of the
> cleanest shutdowns you'll ever see. Let's get into it."

**Commentary block (45-110 words, ~16-40 sec; research/B templates 170-260 words, 65-100 sec):** kya hua (1-2 lines) + ye kyun ghalat/sahi hai (law ya
common sense, 1-2 lines) + aage kya hone wala hai ka tease. Kabhi kabhi viewer se sawal.
- Short punchy sentences, 3rd person, past/present tense.
- Judge ko **naam se** ("Judge Wolfe"), defendant ko "this sovereign citizen / this man / [naam]".
- Halki roasting OK, gaali nahi. **Sirf transcript ke facts.** Dates/amounts transcript se.
- Numbers words mein likho ("thirty-three days", "a thousand dollars") — voice behtar bolti hai.

**Outro (60-140 words, ~20-55 sec; research/B templates 250-300 words ~100 sec):** faisla saaf saaf (kya mila, kitna, kab) + 1 line verdict/opinion + comment ka sawal
("Was the judge right...? Let me know in the comments.").

## Pacing — voice kitni, commentary kitni (competitors se NAAPA, Dec 2026)
18 latest videos, 6 channels, speaker-ID se narrator vs court seconds gine — poori report:
`~/Documents/Remotion/courtroom-niche/COMMENTARY-MEASURE.md`.

| Channel (avg views) | Narration % | Blocks | Hook | Mid block | Outro | Court between blocks |
|---|---|---|---|---|---|---|
| Audit the Court (373K) | **23%** (19-28) | 5-9 | 57-120 s | 65-98 s | 91-116 s | ~6 min |
| Verdictly (141K) | **14%** (13-16) | 2-4 | 12-16 s | ~40 s | 31-55 s | ~5 min |
| CourtroomAlice (44K) | **9%** (7-12) | 4-5 | 13-16 s | 16-20 s | 19-24 s | ~4 min |
| GavelCases (7K) | 6% | 1 | — | — | end summary 2-3 min | — |
| Judge_Reacts (13K) / CourtLines (3.5K) | **0%** (sirf re-upload) | 0 | — | — | — | — |

Sabaq: jitni asli commentary, utne views. 0% wale sab se chhote channels hain (aur reused-content ka khatra).

| | Court Studio default |
|---|---|
| Final length | **Hearing ke hisaab se (HARD, kabhi 8-10 min default nahi):** hearing ≤20 min → poori (+narration) · 30 min → ~25 min · **1 ghanta → kam az kam 40 min** · 1.5 ghanta → ~50 min · **2 ghante → ~1 ghanta** · 3 ghante → ~75 min. Student ne khud length boli ho to wahi (`"target_min"`). |
| Narration share | **T templates: 12-20%** (Verdictly/Alice style). **B / research templates: 18-30%** (Audit the Court). `build.py --dry` dikhata hai; **10% se kam kabhi nahi** (re-upload lagta hai). |
| Cold open | highlights 15-22 sec (real audio) → phir hook. |
| Hook | **12-16 sec, 35-50 words** → "Let's get into it." (B templates: 60-120 sec case background). |
| Commentary block | har **~4-5 min court** ke baad ek. T: **16-40 sec (45-110 words)**. B: 65-100 sec. |
| Court clips | blocks ke beech 3-7 min court; 8+ min bina rukay nahi. |
| Outro | faisla + opinion + comment ka sawal: **20-55 sec (60-140 words)**. B: ~100 sec. |
| Kya katna | case numbers padhna, scheduling, "unmute yourself", doosre logon ke cases, khamoshi, breakout room. |
| Kya rakhna | defendant ka claim, judge ka sawal/jawab, conflict ka peak, faisla, judge ka aakhri lecture. |
`build.py --dry` length + narration % batata hai; "TOO LITTLE commentary" aaye to blocks barhao.

## Kitne blocks?
Har **~4-5 min court** pe 1 block. 10 min video ≈ hook + 2 + outro · 20 min ≈ hook + 4 + outro · 40 min ≈ hook + 8 + outro · 60 min ≈ hook + 12 + outro.
Narration % 12 se kam aaye → blocks thore lambe (35-40 sec) ya outro lamba. 20 se upar → blocks chhote.
Lambi video mein `keep` sirf asli bore hisse nikaalne ke liye (case numbers, scheduling, khamoshi, doosre cases) — main points ke naam pe 1 ghante ko 10 min mat banao.
`voice.py` ke baad `build.py --dry` se length dekho aur `skip`/blocks adjust karo.

## Text badla?
Sirf `voice.py` dobara chalao — jo block badla wahi dobara banta hai.
