---
license: mit
base_model: ai-sage/GigaAM-Multilingual-v2
base_model_relation: quantized
language: [ru, en, kk, ky, uz, be, fr, es, ba, ka, hy, ro, tk, az, tg, de, it, nl, pl, pt, tt]
pipeline_tag: automatic-speech-recognition
tags: [tstt, quantized, int8, streaming, cpu]
---
# GigaAM Multilingual v2 · Q8 TSTT

Live speech recognition in 21 languages on a plain CPU. This is
[GigaAM Multilingual v2](https://huggingface.co/ai-sage/GigaAM-Multilingual-v2) as one 823 MB file for the small C99
engine in [gigaam-tstt](https://github.com/Blockether/gigaam-tstt). It does not load in Transformers.

## Original and this version

| | Original | This version |
| --- | --- | --- |
| Weights | Float16 safetensors, 1,575 MB | Int8 encoder in one `.tstt` file, 823 MB |
| Training | By SberDevices | None. The weights are converted, not retrained |
| Runtime | PyTorch with Transformers, or ONNX | C99 on the CPU, with no Python or ONNX |
| Languages and output | 21 languages, raw and formatted text | The same |
| Live chunks | 160, 320 or 640 ms | The same, with the same 32-frame left context |
| Start of speech | Plain greedy decoding | A blank must win by a margin before the first token, so fewer quiet openings are lost |
| After a long pause | Plain greedy decoding | Live decoding lowers the blank score after two seconds without text, so speech is picked up again |
| Mixed scripts in `auto` | One reading | The library can also return a second reading that prefers Latin letters |
| Timing | Optional times for each word | Time and confidence for each token, through the C callback |
| Not included | | The SSL model, the separate voice activity model, GPU inference and fine-tuning |

## Results

Word error rate (WER) on the first 60 different test sentences per language in [FLEURS](https://huggingface.co/datasets/google/fleurs).
Lower is better. Case and punctuation are ignored.

| Language | Setting | Whole file | 640 ms | 320 ms | 160 ms |
| --- | --- | ---: | ---: | ---: | ---: |
| Polish | `auto` | 6.27% | 8.80% | 10.30% | 10.49% |
| Polish | `pl` | 5.90% | 8.43% | 10.11% | 10.77% |
| English | `auto` | 4.90% | 6.17% | 6.56% | 7.59% |
| English | `en` | 4.90% | 6.09% | 6.25% | 7.19% |
| German | `auto` | 3.31% | 5.18% | 6.48% | 6.84% |
| German | `de` | 3.46% | 4.97% | 6.12% | 6.62% |

With the language set, live text is better in most rows. Pass it when you know it.

### Int8 against float32

Both files ran in this engine on the same clips with `auto`, so the only difference is the number format.

| Language | Words | Whole file, float32 | Whole file, int8 | 320 ms, float32 | 320 ms, int8 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Polish | 1,068 | 5.90% (63 errors) | 6.27% (67 errors) | 10.49% (112 errors) | 10.30% (110 errors) |
| English | 1,265 | 4.74% (60 errors) | 4.90% (62 errors) | 6.64% (84 errors) | 6.56% (83 errors) |
| German | 1,389 | 3.53% (49 errors) | 3.31% (46 errors) | 6.41% (89 errors) | 6.48% (90 errors) |

In total over 3,722 words, whole files gave 172 errors with float32 and 175 with int8. At 320 ms the counts were 285
and 283.

### Time to the first text

Median time from the start of speech to the first text, in audio time. The script finds the start of speech by loudness.
Compute time is not included, and the first text can still be a wrong word.

| Language | Setting | 640 ms | 320 ms | 160 ms |
| --- | --- | ---: | ---: | ---: |
| Polish | `auto` | 1,120 ms | 920 ms | 870 ms |
| Polish | `pl` | 940 ms | 810 ms | 730 ms |
| English | `auto` | 1,030 ms | 830 ms | 780 ms |
| English | `en` | 1,010 ms | 810 ms | 690 ms |
| German | `auto` | 1,340 ms | 1,180 ms | 1,130 ms |
| German | `de` | 1,110 ms | 1,010 ms | 960 ms |

Shorter chunks show text sooner and make more mistakes. 320 ms is a good default.

### Limits of these numbers

- 60 clips per language is a small sample. A gap of a few words can be chance.
- We did not run the original PyTorch code on these clips. Its authors report 3.40% for Polish, 5.42% for English and
  3.16% for German on whole files. They used other test data and rules, so do not compare those figures with this table.
- Only Polish, English and German were measured here. We have no results for the other 18 languages.

## Example

A Polish clip from FLEURS with `--lang pl --stream 320`. The final text matches the reference.

> Podróżni zwiedzający państwa obłożone szczególnie wysokimi podatkami mogą czasem zaoszczędzić sporo pieniędzy,
> szczególnie na takich towarach jak alkohol i tytoń.

| Audio time | New text |
| ---: | --- |
| 2,250 ms | `Podróż` |
| 2,570 ms | `ni zw` |
| 2,890 ms | `iedza` |
| 3,210 ms | `jący ` |
| 3,530 ms | `państwa ` |
| 3,850 ms | `obło` |
| … | |

## Run it

You need a C compiler and an arm64 or x86-64 computer with macOS or Linux.

```sh
git clone https://github.com/Blockether/gigaam-tstt && cd gigaam-tstt && make
curl -LO https://huggingface.co/Blockether/GigaAM-Multilingual-v2-Q8-TSTT/resolve/main/gigaam-multilingual-v2.q8.tstt
./build/gigaam -m gigaam-multilingual-v2.q8.tstt --lang pl --stream 320 recording.wav
```

The input is a 16 kHz WAV file.

## Contents

| File | Purpose |
| --- | --- |
| `gigaam-multilingual-v2.q8.tstt` | Weights, both tokenizers and settings |
| `LICENSE` | MIT license of the original model |
| `NOTICE` | Sources and changes |
| `SHA256SUMS` | Checksums |

## How it was made

The file comes from revision `c21483b5e185ff32f6fb2e2c801f92f4e7fbfee8` of the original, converted with
[tools/convert.py](https://github.com/Blockether/gigaam-tstt/blob/main/tools/convert.py). Running the script again
gives the same bytes. The [notes on our experiments](https://github.com/Blockether/gigaam-tstt/blob/main/docs/experiments.md)
cover the smaller and retrained variants that we did not release.

## License

MIT, as the original by SberDevices. This project is not affiliated with its authors.
