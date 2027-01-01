---
layout: single
author: Huijo
date: 2026-12-31
tags:
  - Machine Learning
  - Engineering
classes: wide
title: "How text to speech works, and why a great voice misreads $1.5M"
excerpt: "How a sentence becomes audio, what the best models of December 2026 do differently, and why the voice that ranks 8th with listeners gets nearly half of the codes and numbers wrong."
ai_researched: true
ai_research_note: "The topic, the project and its design decisions are mine. AI did the research, ran the measurements on my project's voices, and wrote the text."
---

[product-demo](https://github.com/ccomkhj/product-demo), my Claude Code plugin, records a web app and narrates it with a text-to-speech (TTS) model. The free voice it uses sounds good. Give it `$1.5M` and it says "dollar one point five em".

How good a voice sounds and whether it says the right words are two different things. A TTS system solves three problems:

1. **Reading.** Which words are these? `St.` is a street or a saint.
2. **Timing.** How long does each sound last, and where are the pauses?
3. **Sound.** What does the waveform look like?

We judge a voice mostly by the third one. In my project, the first two are what breaks. This post follows one sentence through all three, and then looks at what separates the models you can pick today.

Here is the short version, in under two minutes. My doodle presents it with a clone of my voice, and product-demo made the video:

<figure>
  <video controls playsinline preload="none" width="1920" height="1080" style="width: 100%; height: auto;" poster="{{ '/assets/video/how-text-to-speech-works.jpg' | relative_url }}" src="{{ '/assets/video/how-text-to-speech-works.mp4' | relative_url }}" aria-label="A drawing of Huijo explains why a good voice can say the wrong words, and how writing text out fixes it. Subtitles are part of the picture."></video>
</figure>

The voice runs on my own Mac. That is the idea behind my other side project too: [jocal](https://github.com/ccomkhj/jocal) runs a language model there with one command.

## 1. One sentence, three steps

This is "Text to speech looks like one problem. It is three." inside [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M), the free default in product-demo. It has 82 million parameters and runs on a laptop CPU.

<figure>
  <img src="{{ '/assets/images/tts/anatomy.png' | relative_url }}" alt="Text, phonemes, word durations in milliseconds and the waveform of one sentence, lined up on one time axis.">
</figure>

<p><audio controls preload="none" src="{{ '/assets/audio/tts/kokoro-sentence.mp3' | relative_url }}"></audio><br><small>The sentence, read by Kokoro</small></p>

51 characters go in. 73,216 audio samples come out, each one a number for the air pressure at that moment. The text doesn't say how fast, how high, how loud, or in whose voice. The model has to make that up, and there are many right answers.

## 2. Reading

Kokoro never sees your text. It sees phonemes, the symbols for sounds under each word in the figure. A separate program makes them. In my project that program is [eSpeak NG](https://github.com/espeak-ng/espeak-ng), which works with rules and a dictionary. This is what it tells the model to say:

| Written | Should be | Is |
|---|---|---|
| It costs **$1.5M** a year. | one point five million dollars | dollar one point five em |
| Open the **.env.local** file. | dot env dot local | env local |
| I **read** it yesterday. | "red" | "reed" |
| She lives at 221B Baker **St.** | street | "sunt" |
| My name is **Huijo**. | two syllables | "hyoo-ID-joe" |

<p><audio controls preload="none" src="{{ '/assets/audio/tts/kokoro-reading.mp3' | relative_url }}"></audio><br><small>The five sentences as written</small></p>

A better network would say the same wrong words, more beautifully. The mistake happens before the voice model runs.

At least rules are wrong the same way every time. You write the string out in words, listen once, and it stays fixed. In product-demo that is one line in the spec, and it only changes what the voice says, not the subtitles. ("Read" becomes "red". Names work the same way.)

```json
"voice": { "backend": "kokoro", "pronounce": { "$1.5M": "one point five million dollars" } }
```

<p><audio controls preload="none" src="{{ '/assets/audio/tts/kokoro-reading-fixed.mp3' | relative_url }}"></audio><br><small>The first, second and fourth, written out</small></p>

Many products do this for you. They put a *text normalizer* in front: rules or a small model that turns `$1.5M` into words first.

The other way is to drop phonemes and let the voice model learn to read from examples. Qwen3-TTS learned from more than five million hours of speech, and most large models work like this now. Does that solve reading? We need the next step first.

## 3. Timing

Something has to decide that "to" lasts 75 ms and "speech" 325 ms. There are three ways to do it.

<figure>
  <img src="{{ '/assets/images/tts/timing-ways.png' | relative_url }}" alt="One sentence on a time axis, timed three ways. Kokoro gives every word a fixed slot. F5-TTS fixes only the total length. Qwen3-TTS writes 80 ms slices until it stops, between 3.12 and 3.76 seconds in 20 takes.">
</figure>

**Predict it.** A small network guesses a duration for every phoneme. After that, everything can be generated at once. [FastSpeech 2](https://arxiv.org/abs/2006.04558) and [StyleTTS 2](https://arxiv.org/abs/2306.07691), which Kokoro is built on, work this way. It is fast, and it can hardly skip a word, because every phoneme has its slot.

**Fix only the total.** [F5-TTS](https://arxiv.org/abs/2410.06885) guesses how long the whole clip will be from the number of characters. Then it generates the whole clip at once, and the network works out which sound goes where.

**Don't decide.** A language model writes audio piece by piece until it says stop. [VALL-E](https://arxiv.org/abs/2301.02111) made this popular in 2023, and most large open models with a published design work this way. It is the loop you know from text models:

```python
frames = []
while True:
    # a random pick, weighted by probability
    frame = sample(model(voice, text, frames))
    if frame == STOP:
        break
    frames.append(frame)       # one slice, 80 ms in Qwen3-TTS
    play(decoder.next(frame))  # turns the slice into sound
```

Two things follow. The audio can start before the sentence is finished, which is what a voice agent needs. And reading and timing are no longer separate steps. One network does both, and both depend on random picks.

Ask Kokoro for the sentence above 20 times and you get 20 identical clips. Ask Qwen3-TTS and you get 20 performances, between 3.12 and 3.76 seconds long. You can pick the one you like.

## 4. Reading again

With a hard string, the random picks also change the words. I gave the small Qwen3-TTS (0.6B) "It costs $1.5M a year." six times. Three takes drop "dollars", one adds "in", and one ends in gibberish:

<p><audio controls preload="none" src="{{ '/assets/audio/tts/qwen-money.mp3' | relative_url }}"></audio><br><small>The six takes in order. Only the fourth is fully right.</small></p>

What helps is the same trick as before: don't make the model read.

| String | Right as written | Right when written out |
|---|---|---|
| `$1.5M` | 1 of 6 | 6 of 6 |
| 221B Baker `St.` | 0 of 6, always "saint" | 6 of 6 |
| `.env.local` | 0 of 6 | 6 of 6 |
| I `read` it yesterday | 0 of 6, always "reed" | 6 of 6 |

<p><audio controls preload="none" src="{{ '/assets/audio/tts/qwen-money-fixed.mp3' | relative_url }}"></audio><br><small>Six takes of “It costs one point five million dollars a year.”</small></p>

Write out how it should sound, not how you think of it. "Dot env dot local" was not enough, because the model stumbles over "env". "Dot E N V dot local" was right every time. So was "I red it yesterday".

This is one small model, in English, and the best ones read better (section 8). But the rule is cheap: turn numbers, codes and abbreviations into words in your own code, where you can test it. Then check the take, and keep the file.

There is a trap in the checking. product-demo transcribes a cloned voice with Whisper, a speech recognizer, and compares the result with the script. But Whisper knows what text usually looks like, and it tidies up:

| The voice says | Whisper writes |
|---|---|
| dollar one point five em | `$1.5M` |
| Baker saint | Baker St. (4 of 6 takes) |
| one take with an extra short sound before "Text to speech" | Text to speech |

The last one almost went into this post as "all 20 performances have the right words". The results above come from [wav2vec 2.0](https://huggingface.co/facebook/wav2vec2-large-960h-lv60-self), an older recognizer that writes only letters. It has no digits and no dollar sign, so it can't tidy anything into `$1.5M`. (For "read" I used a version that writes phonemes.)

## 5. Sound

In these models, one second of audio is 24,000 numbers. [WaveNet](https://arxiv.org/abs/1609.03499) predicted them one by one in 2016, and it was slow. Most systems since then predict something smaller first and let a decoder turn it into samples. It is usually one of three things.

<figure>
  <img src="{{ '/assets/images/tts/sound-ways.png' | relative_url }}" alt="80 milliseconds of speech as 6 to 8 columns of a spectrogram, as 16 codec tokens, and as one vector. A decoder turns each of them into 1,920 audio samples.">
</figure>

**A spectrogram.** A picture of which frequencies are loud when, with roughly 80 to 100 columns per second. [Tacotron 2](https://arxiv.org/abs/1712.05884) and F5-TTS predict this. (Kokoro skips this step. It predicts pitch and loudness, and its decoder makes audio directly from those and the phonemes.)

**Codec tokens.** A neural codec works like a very aggressive MP3. It turns a slice of audio into a few integers, and back. Each integer is a row number in a learned table of sounds, a *codebook*. Now speech is a list of integers, and you can train a language model on it. For Qwen3-TTS, with 12.5 slices per second, 16 codebooks and 2,048 rows in each:

$$
12.5 \times 16 \times \log_2 2048 = 2{,}200\ \text{bits per second}
$$

The original has 24,000 samples × 16 bits = 384,000. The codec drops 99.4% of that, and the result still sounds like the same person.

Why more than one codebook? Because 2,048 sounds are far too few to describe a voice. In Qwen3-TTS the first code carries roughly what is said. The other 15 describe how it sounds, from coarse to fine: each one corrects the error that is left after the one before. So a frame in the loop above is 16 numbers. A big model picks the first and a small one fills in the rest.

**Vectors.** Picking a row from a table is rounding, and rounding loses detail. Some newer models, like [VoxCPM2](https://arxiv.org/abs/2606.06928), skip the table and generate a vector, a list of exact numbers. With no table there is no row to pick, so they use *flow matching*: start with random numbers and let a network correct them in a few steps, until they fit the text. VoxCPM2 does this for one short slice at a time. F5-TTS does it for the whole spectrogram at once. Many image generators work the same way.

## 6. The voice

In Kokoro, a voice is a table of numbers that ships with the model. You pick one from a list. You can't clone, because the network that makes such a table from a recording was never released.

In Qwen3-TTS, a voice is a prompt, just like in a text model. You put a few seconds of someone's speech and its transcript in front, and the model continues in the same voice, at the same pace, in the same mood. Many models offer a second way: a small network turns the recording into one vector that says who is speaking, but not how.

I tried both on my own voice. With the recording as a prompt, the clone copied how I had read that passage. In a blind test I picked the other one as more like me talking.

## 7. The models, by the choices they make

| Model | Reads | Timing | Predicts | Weights |
|---|---|---|---|---|
| [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M), 82M | Phonemes | Predicted | Audio | Apache 2.0 |
| [F5-TTS](https://arxiv.org/abs/2410.06885), 336M | Letters | Total only | Spectrogram | Non-commercial |
| [Qwen3-TTS](https://arxiv.org/abs/2601.15621), 0.6B/1.7B | Text | By frame | 16 codes, 12.5/s | Apache 2.0 |
| [Drama 3](https://arxiv.org/abs/2610.18010), 35B | Text | By frame | 10 codes, 21.5/s | Own license |
| [VoxCPM2](https://arxiv.org/abs/2606.06928), 2B | Text | By frame | Vectors, 6.25/s | Apache 2.0 |
| [Phonon](https://huggingface.co/gradium/phonon-31m-en), 41M with decoder | Text | By frame | Vectors, 12.5/s | Apache 2.0 |

The same choices as a picture, read from left to right:

<figure>
  <img src="{{ '/assets/images/tts/model-routes.png' | relative_url }}" alt="Four routes from text to sound. Kokoro reads phonemes, predicts a length for every sound and outputs audio. F5-TTS reads letters, fixes the total length and predicts a spectrogram. In Qwen3-TTS, Drama 3, VoxCPM2 and Phonon one language model does the reading and the timing; the first two predict codes, the other two vectors.">
</figure>

The last four are language models with an audio decoder attached. For Drama 3 that is literal: its training started from the text model Qwen3.5, including the [linear attention](/VariationOfMHA/) I wrote about before. The recipe also works small: Phonon has half the parameters of Kokoro and ranks higher.

## 8. State of the art, 31 December 2026

The best public ranking I know is the [Speech Arena](https://artificialanalysis.ai/text-to-speech/leaderboard) by Artificial Analysis. People hear two clips, pick one, and the votes become an Elo score. They also have people check whether hard strings were read correctly, in US English. This table puts the two next to each other. "Codes and numbers" averages two of their tests: strings like `.env.local`, and shorthand like `6'2"`.

| Rank and model | Codes, numbers | Elo | $ per 1M chars |
|---|---|---|---|
| 1. Qwen-Audio-4-TTS | not tested | 1370 | not public |
| 2. Qwen-Audio-3.1-TTS-Plus | 85% | 1366 | 19.31 |
| 3. Voxtral 3.1 TTS | not tested | 1346 | 13.00 |
| 4. Fish Audio S3 Pro | 94% | 1345 | 15.00 |
| 5. Eleven v4 Turbo | 83% | 1344 | 40.00 |
| 8. StepAudio 3 TTS | 53% | 1309 | 14.00 |
| 9. MOSS-TTS-2.0-Pro-Preview | 94% | 1309 | 2.99 |
| 11. Simba 3.5 | 86% | 1300 | 6.58 |
| 14. Drama 3 (best open weights) | 92% | 1286 | 15.00 |
| 33. Ming-3.0-tts (best free for business) | 94% | 1175 | self-host |
| 55. Phonon | not tested | 1106 | self-host |
| 77. Kokoro | 37% | 1062 | 0.65 |

An Elo gap is a win rate. First place against Kokoro is 308 points, so listeners would prefer it about 85% of the time. The error bars of the top six overlap, so their order could change next week. Price does not predict the rank: over 101 models the correlation is 0.04. (I left out some ranks. Kokoro is free if you run it yourself; 0.65 is a hosted price.)

## 9. What differentiates them

**Reading.** Look at ranks 8 and 9. Listeners like them equally. One gets nearly half of the codes and numbers wrong, the other 6%. This tests the whole product, including its normalizer, not only the voice model.

<figure>
  <img src="{{ '/assets/images/tts/elo-vs-reading.png' | relative_url }}" alt="Two scatter plots of 38 models. For words nearly all models score 75 to 95 percent. For codes and numbers they spread from 12 to 94 percent.">
</figure>

On average, models that people like more also read better. But among the 24 tested models above 1200 Elo, the scores still range from 53% to 94%. For words, the range is 81% to 96%.

**Speed.** In a conversation, what counts is the time until you hear something: 191 ms for Eleven v4 Turbo and 95 ms for Simba 3.5, both measured by Artificial Analysis. Vendors publish lower numbers, without the network. Compare only numbers from one source.

**What it was rewarded for.** Many models get a last round of training with a reward. If the reward is "a recognizer understands every word", laughing gets punished. The team behind [Drama 3](https://arxiv.org/abs/2610.18010) rewarded only what people prefer, and the words did not get worse.

**Direction.** Some models let you write how to say it, such as "whisper this" or "slower". Drama 3 follows notes like that. Kokoro gives you a voice and a speed.

## 10. What my own project gets wrong

product-demo has to know when each word is spoken, because a click should land on the word that names it. It estimates: a word that starts 40% into the text starts 40% into the audio. Real timestamps would be better, but not every voice provides them.

Kokoro does know. It predicts the length of every phoneme, uses it, and throws it away. I took those times out of the model and compared:

<figure>
  <img src="{{ '/assets/images/tts/timing-error.png' | relative_url }}" alt="Error of the estimated word start over time for two passages. Plain prose stays within about half a second. A passage with numbers is up to 1.6 seconds early.">
</figure>

A number is short on the page and long in the mouth. The estimate gives it too little time and the other words too much. So the error grows until the number comes, and then jumps to the other side. The reading problem shows up again, this time as a timing bug.

There is a fix that doesn't need the voice model at all. If you have the audio and the words, a recognizer doesn't have to guess what was said. It only has to find where. This is called *forced alignment*, and the letter recognizer from section 4 can do it:

```python
import librosa, torch, torchaudio.functional as F
from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor

name = "facebook/wav2vec2-large-960h-lv60-self"
processor = Wav2Vec2Processor.from_pretrained(name)
model = Wav2Vec2ForCTC.from_pretrained(name)
vocab = processor.tokenizer.get_vocab()

def word_starts(wav, spoken):  # letters and spaces only
    audio, rate = librosa.load(wav, sr=16000)
    inputs = processor(audio, sampling_rate=rate, return_tensors="pt")
    with torch.no_grad():
        logp = model(**inputs).logits.log_softmax(-1)
    letters = spoken.upper().replace(" ", "|")
    targets = torch.tensor([[vocab[c] for c in letters]])
    path, scores = F.forced_align(logp, targets, blank=0)
    spans = F.merge_tokens(path[0], scores[0], blank=0)
    step = len(audio) / rate / logp.shape[1]
    first = [i for i in range(len(letters))
             if i == 0 or letters[i - 1] == "|"]
    return [(w, spans[i].start * step)
            for w, i in zip(spoken.split(), first)]
```

Here are the three ways against Kokoro's own times, on twelve passages with 360 words:

| Average error | Plain prose | With numbers and codes | Words not found |
|---|---|---|---|
| Share of the text (today) | 0.19 s | 0.49 s | 0 |
| Whisper, small model | 0.13 s | 0.15 s | 26 |
| Forced alignment | 0.02 s | 0.02 s | 0 |

The words Whisper doesn't find are mostly the numbers, because it spells them its own way. Alignment takes about 4 seconds on a CPU for a 14-second clip. I tested it on one English voice, and it is not in product-demo yet.

Note what `word_starts` needs: the words as they are spoken, not as they are written. That is the list from section 2 again. You write your strings out once, and both fixes use it.

## 11. How I'd choose

- **Narration:** Fish Audio S3 Pro, which does well in both columns. Kokoro if it must be free and offline.
- **A voice agent:** Eleven v4 Turbo or Simba 3.5. Measure the delay again from your own server.
- **Many codes, on your own machine:** [Ming-3.0-tts](https://huggingface.co/inclusionAI/Ming-3.0-tts-0.5B), MIT license.
- **Your own voice, on your own machine:** Qwen3-TTS, which I use, or VoxCPM2, which I haven't tried. Neither open version is in the ranking above.

Whatever you pick, start with the 20 strings your product says most, including the ugly ones. Write them out the way they should sound. Then listen to them, before you compare voices.
