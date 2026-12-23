# What we tried

Goal: show the first correct word 200 to 500 ms after speech starts, with no loss of accuracy, and shrink the file.
None of these variants met both parts, so none of them is released. The published file is a plain int8 conversion.

All numbers come from public FLEURS recordings in six languages. A test set of 316 or 556 clips was kept apart from
training. Word error rate (WER) is for 320 ms streaming. The runs are from December 2026. We no longer have these
weights, so treat the table as notes and not as something you can reproduce from this repository.

## 316 clips

| Variant | WER | First correct word, live |
| --- | ---: | ---: |
| Q8, baseline | 6.46% | 860 to 894 ms |
| 160 ms chunks | 7.91% | 855 ms |
| Early emission training, 320 ms | 7.60% | 810 ms |
| FastEmit | 6.75% | 884 ms |
| Switch from 160 to 320 ms | 6.89% | 893 ms |
| Switch from 240 to 320 ms | 21.53% | 785 ms |
| Int4 feed-forward layers, 623 MB | 6.89% | 845 ms |
| The same, distilled layer by layer | 6.41% | 845 ms |
| Reused encoder block | 12.66% | 832 ms |

The distilled 623 MB file looked equal here. On other recordings of the same sentences it made 309 errors against 295.

## 556 clips

| Variant | WER | WER Polish | WER English |
| --- | ---: | ---: | ---: |
| Q8, baseline | 6.50% | 9.63% | 7.05% |
| Int4 feed-forward layers, 623 MB | 6.90% | 9.70% | 8.09% |
| The same, distilled end to end | 6.82% | 9.31% | 8.29% |
| Q8 with tuned norms in layers 10 to 12 | 6.44% | 9.37% | 6.95% |

The last row lost three words in French, and its confidence interval includes zero.

## Preview heads

A small CTC head on layer 12 reads the encoder early and leaves the final text alone. It put a correct first word on
screen within 500 ms of audio in 129 of 556 clips, against 32 for the baseline. The median only moved from 906 to
842 ms, and it changed letters it had already shown in 349 clips.

## What limits the delay

- At 320 ms the encoder gets its first full chunk after 330 ms of audio. A faster engine cannot remove that wait.
- Tiny encoders trained from scratch were too weak. The best had 7 correct first words within 200 ms, out of 556.
- Moving a recording by 80 to 240 ms changes the first words, also in the baseline. Test with shifted audio.
