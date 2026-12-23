#define _POSIX_C_SOURCE 199309L
/* gigaam -m model.tstt [--lang CODE] [--stream 160|320|640] [--raw] [--events] [-t N] file.wav ...
 * Reads 16 kHz mono WAV. --stream feeds 10 ms packets, as a microphone would. --events prints one line per
 * piece of new text: the audio fed so far in milliseconds, a tab, then the text. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "../src/tstt.h"

static double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (double)t.tv_sec + (double)t.tv_nsec * 1e-9;
}

static char text[1 << 20];

static int stream(tstt_model *m, const float *pcm, int n, int chunk_ms, int events) {
    tstt_stream *s = tstt_stream_new(m, chunk_ms, tstt_get_threads(m));
    if (!s) return -1;
    size_t len = 0;
    int r = 0;
    for (int i = 0; r >= 0; i += 160) {
        const int last = i + 160 >= n, count = last ? n - i : 160;
        r = tstt_stream_feed(s, pcm + i, count, last, text + len, sizeof text - len);
        if (r > 0 && events) printf("%d\t%s\n", (i + count) / 16, text + len);
        if (r > 0) len += (size_t)r;
        if (last) break;
    }
    tstt_stream_free(s);
    return r < 0 ? -1 : (int)len;
}

int main(int argc, char **argv) {
    const char *model = NULL, *lang = NULL;
    int chunk_ms = 0, threads = 4, raw = 0, events = 0, i = 1, err = 0;
    for (; i < argc && argv[i][0] == '-'; i++) {
        if (!strcmp(argv[i], "--raw")) raw = 1;
        else if (!strcmp(argv[i], "--events")) events = 1;
        else if (i + 1 == argc) break;
        else if (!strcmp(argv[i], "-m")) model = argv[++i];
        else if (!strcmp(argv[i], "-t")) threads = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--lang")) lang = argv[++i];
        else if (!strcmp(argv[i], "--stream")) chunk_ms = atoi(argv[++i]);
        else break;
    }
    if (!model || i >= argc || argv[i][0] == '-') {
        fprintf(stderr, "usage: %s -m model.tstt [--lang CODE] [--stream 160|320|640] [--raw] [--events] [-t N] file.wav ...\n", argv[0]);
        return 2;
    }
    if (chunk_ms && chunk_ms != 160 && chunk_ms != 320 && chunk_ms != 640) {
        fprintf(stderr, "--stream takes 160, 320 or 640\n");
        return 2;
    }
    tstt_model *m = tstt_load(model);
    if (!m) return 1;
    tstt_set_threads(m, threads);
    if (tstt_set_language(m, lang)) { fprintf(stderr, "unsupported language: %s\n", lang); tstt_free(m); return 2; }
    if (tstt_set_mode(m, raw ? "verbatim" : "clean")) { fprintf(stderr, "cannot select the output head\n"); tstt_free(m); return 1; }
    double audio = 0, compute = 0;
    for (; i < argc; i++) {
        float *pcm = NULL;
        int n = 0;
        if (tstt_read_wav(argv[i], &pcm, &n)) { fprintf(stderr, "cannot read %s\n", argv[i]); err = 1; continue; }
        text[0] = 0;
        const double start = now();
        const int r = chunk_ms ? stream(m, pcm, n, chunk_ms, events) : tstt_transcribe_chunked(m, pcm, n, 20.f, text, sizeof text);
        compute += now() - start;
        audio += n / 16000.0;
        free(pcm);
        if (r < 0) { fprintf(stderr, "failed: %s\n", argv[i]); err = 1; continue; }
        printf("%s%s\n", events ? "=\t" : "", text);
        fflush(stdout);
    }
    fprintf(stderr, "audio %.2f s, compute %.2f s, RTF %.4f\n", audio, compute, audio > 0 ? compute / audio : 0);
    tstt_free(m);
    return err;
}
