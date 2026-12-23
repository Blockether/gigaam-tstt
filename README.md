# gigaam-tstt

Live speech recognition in 21 languages on a plain CPU. This is
[GigaAM Multilingual v2](https://huggingface.co/ai-sage/GigaAM-Multilingual-v2) as one 823 MB file, with a small C99
engine that has no dependencies.

It reads a whole recording or gives you text while someone is still talking.

The model file and its card are on [Hugging Face](https://huggingface.co/Blockether/GigaAM-Multilingual-v2-Q8-TSTT).

## Try it

You need a C compiler and an arm64 or x86-64 computer with macOS or Linux.

```sh
git clone https://github.com/Blockether/gigaam-tstt && cd gigaam-tstt
make
curl -LO https://huggingface.co/Blockether/GigaAM-Multilingual-v2-Q8-TSTT/resolve/main/gigaam-multilingual-v2.q8.tstt
echo "461f86b253b2636f970db0e0c5ff5ca2052d1226a478848531b1c08aa830c147  gigaam-multilingual-v2.q8.tstt" | shasum -a 256 -c

./build/gigaam -m gigaam-multilingual-v2.q8.tstt --lang pl recording.wav
./build/gigaam -m gigaam-multilingual-v2.q8.tstt --lang pl --stream 320 --events recording.wav
```

The input is a 16 kHz WAV file. To convert another file: `ffmpeg -i input.m4a -ar 16000 -ac 1 recording.wav`.

| Option | Meaning |
| --- | --- |
| `--lang CODE` | Spoken language. Leave it out to detect it |
| `--stream 160\|320\|640` | Live mode, with this chunk size in milliseconds |
| `--events` | In live mode, print each new piece of text with its time |
| `--raw` | Lowercase text without punctuation |
| `-t N` | Number of threads, 4 by default |

Languages: `ru en kk ky uz be fr es ba ka hy ro tk az tg de it nl pl pt tt`.

## What differs from the original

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

Run it yourself. The script needs only Python, plus `test.tsv` and `test.tar.gz` for one language from FLEURS:

```sh
python3 tools/bench.py gigaam-multilingual-v2.q8.tstt fleurs/pl_pl --lang pl --count 60
```

We also tried smaller files, extra training and preview heads. None was better overall, so none is released.
[docs/experiments.md](docs/experiments.md) has the numbers.

## Use it from code

`make shared` builds a library for any language with a C interface. The API is in [src/tstt.h](src/tstt.h).

```c
tstt_model *model = tstt_load("gigaam-multilingual-v2.q8.tstt");
tstt_set_language(model, "pl");
tstt_stream *live = tstt_stream_new(model, 320, 4);
char text[4096];
/* For each block of 16 kHz mono samples. Pass 1 instead of 0 with the last one. */
if (tstt_stream_feed(live, samples, count, 0, text, sizeof text) > 0) fputs(text, stdout);
tstt_stream_free(live);
tstt_free(model);
```

Each call returns only the new text. Text that was already returned does not change.

## Make the file yourself

This gives the same bytes as the published file.

```sh
pip install torch numpy safetensors sentencepiece huggingface_hub
hf download ai-sage/GigaAM-Multilingual-v2 --revision c21483b5e185ff32f6fb2e2c801f92f4e7fbfee8 --local-dir original
python tools/convert.py original gigaam-multilingual-v2.q8.tstt --quant q8
```

## Credits and license

MIT. The model is by SberDevices ([license](LICENSE-gigaam)). The engine builds on
[tstt](https://github.com/spelabs-ai/tstt) by SPE Labs ([license](LICENSE-tstt)). See [NOTICE](NOTICE).
This project is not affiliated with either of them.
