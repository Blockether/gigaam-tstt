"""Word error rate and first text delay on FLEURS. Python 3.9 or later, no packages.

  python3 tools/bench.py model.tstt data/pl_pl --lang pl --count 60

The folder holds test.tsv and test.tar.gz from google/fleurs (data/<config>/ on Hugging Face). Takes the first COUNT
recordings with distinct sentences in archive order. Prints one JSON line per mode and language setting.
Delay is audio time from the estimated speech onset to the first text. It leaves out compute time.
"""
import argparse, array, json, re, statistics, struct, subprocess, tarfile, tempfile, unicodedata
from pathlib import Path

CLI = Path(__file__).resolve().parent.parent / "build/gigaam"


def words(text):
    text = unicodedata.normalize("NFC", text).casefold().replace("’", "'")
    return re.findall(r"\w+(?:'\w+)*", text)


def edits(ref, hyp):
    row = list(range(len(hyp) + 1))
    for i, a in enumerate(ref, 1):
        prev, row[0] = row[0], i
        for j, b in enumerate(hyp, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (a != b))
    return row[-1]


def onset_ms(path):
    """The first 20 ms with an RMS of at least one sixth of the 95th percentile."""
    data, at = path.read_bytes(), 12
    while data[at:at + 4] != b"data":
        if data[at:at + 4] == b"fmt ":
            assert struct.unpack_from("<HHI", data, at + 8) == (3, 1, 16000), "expected mono 16 kHz float32"
        at += 8 + int.from_bytes(data[at + 4:at + 8], "little")
    size = int.from_bytes(data[at + 4:at + 8], "little")
    pcm = array.array("f", data[at + 8:at + 8 + size])
    rms = [sum(x * x for x in pcm[i:i + 320]) ** 0.5 for i in range(0, len(pcm) - 319, 320)]
    level = sorted(rms)[int(len(rms) * 0.95)] / 6
    return 20 * next(i for i, x in enumerate(rms) if x >= level)


def select(folder, count, out):
    refs = {}
    for line in (folder / "test.tsv").read_text("utf-8").splitlines():
        cols = line.split("\t")
        refs[cols[1]] = cols[3]
    clips, seen = [], set()
    with tarfile.open(folder / "test.tar.gz") as tar:
        for member in tar:
            name = Path(member.name).name
            ref = refs.get(name)
            if not member.isfile() or not ref or ref in seen:
                continue
            seen.add(ref)
            path = out / f"{len(clips)}.wav"
            path.write_bytes(tar.extractfile(member).read())
            clips.append((path, words(ref)))
            if len(clips) == count:
                break
    return clips


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model"); ap.add_argument("folder", type=Path)
    ap.add_argument("--lang", required=True); ap.add_argument("--count", type=int, default=60)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--chunks", type=int, nargs="+", default=[0, 640, 320, 160], help="0 is full context")
    ap.add_argument("--auto-only", action="store_true", help="skip the runs with a known language")
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        clips = select(a.folder, a.count, Path(tmp))
        onsets = [onset_ms(p) for p, _ in clips]
        for chunk in a.chunks:
            for lang in ("auto",) if a.auto_only else ("auto", a.lang):
                cmd = [str(CLI), "-m", a.model, "-t", str(a.threads), "--lang", lang, "--events"]
                if chunk:
                    cmd += ["--stream", str(chunk)]
                run = subprocess.run(cmd + [str(p) for p, _ in clips], capture_output=True, text=True, check=True)
                texts, first, pending = [], [], None
                for line in run.stdout.splitlines():
                    head, _, body = line.partition("\t")
                    if head == "=":
                        texts.append(body); first.append(pending); pending = None
                    elif pending is None and body.strip():
                        pending = int(head)
                assert len(texts) == len(clips), "one result per clip"
                errors = sum(edits(ref, words(t)) for (_, ref), t in zip(clips, texts))
                total = sum(len(ref) for _, ref in clips)
                delay = [f - o if f is not None else float("inf") for f, o in zip(first, onsets)]
                print(json.dumps({
                    "language": a.lang, "setting": lang, "chunk_ms": chunk or "full", "clips": len(clips),
                    "words": total, "errors": errors, "wer": round(100 * errors / total, 2),
                    "empty": sum(not words(t) for t in texts),
                    "first_text_ms": round(statistics.median(delay)) if chunk else None,
                    "rtf": float(run.stderr.rsplit("RTF", 1)[1]),
                }), flush=True)


if __name__ == "__main__":
    main()
