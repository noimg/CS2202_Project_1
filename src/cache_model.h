/* Shared C11 implementation for the three replay executables.
 * Addresses are bytes, L1 keys are 64-byte lines, and L2 keys are 4 KiB pages. */
#ifndef CS2202_CACHE_MODEL_H
#define CS2202_CACHE_MODEL_H

#include <ctype.h>
#include <errno.h>
#include <inttypes.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { SETS = 16, WAYS = 2, LINE_BYTES = 64, LINES_PER_PAGE = 64,
       BIP_THRESHOLD = 148, PRIMARY_SEEDS = 3 };
#define EMPTY UINT64_MAX

static const uint32_t seeds[] = {
    2202u, 1234567u, 314159265u, 424242u, 987654321u, 20261218u
};

static inline void require(bool condition, const char *message)
{
    if (!condition) {
        fprintf(stderr, "%s\n", message);
        exit(EXIT_FAILURE);
    }
}

static inline void *resize_array(void *old, size_t count, size_t width)
{
    require(count && count <= SIZE_MAX / width, "array size overflow");
    void *p = realloc(old, count * width);
    require(p != NULL, "out of memory");
    return p;
}

static inline uint32_t draw(uint32_t x)
{
    x ^= x << 13;
    x ^= x >> 17;
    return x ^ (x << 5);
}

typedef struct {
    uint64_t tag[WAYS];
    uint32_t rng;
    unsigned victim;
} BIP;

typedef struct {
    uint64_t tag[WAYS], count[WAYS];
    unsigned last;
} MFU;

typedef struct {
    uint64_t tag[WAYS];
    unsigned victim;
} LRU;

static inline void init_bip(BIP sets[SETS], uint32_t seed)
{
    for (unsigned i = 0; i < SETS; ++i)
        sets[i] = (BIP){{EMPTY, EMPTY}, seed, 0};
}

static inline void init_mfu(MFU sets[SETS])
{
    for (unsigned i = 0; i < SETS; ++i)
        sets[i] = (MFU){{EMPTY, EMPTY}, {0, 0}, 0};
}

static inline void init_lru(LRU sets[SETS])
{
    for (unsigned i = 0; i < SETS; ++i)
        sets[i] = (LRU){{EMPTY, EMPTY}, 0};
}

/* All three access functions return true on a miss. The old line is
 * selected before insertion. Each set draws once per miss, even when cold. */
static inline bool bip_access(BIP *s, uint64_t line, unsigned threshold, uint64_t *old)
{
    *old = EMPTY;
    if (s->tag[0] == line || s->tag[1] == line) {
        s->victim = s->tag[0] == line ? 1 : 0;
        return false;
    }
    bool first = s->tag[0] == EMPTY;
    unsigned way = first ? 0 : s->tag[1] == EMPTY ? 1 : s->victim;
    *old = s->tag[way];
    s->tag[way] = line;
    s->rng = draw(s->rng);
    s->victim = first || (s->rng & 1023u) < threshold ? 1 - way : way;
    return true;
}

/* MFU evicts the more frequently used line. Ties use the older line. */
static inline bool mfu_access(MFU *s, uint64_t page, bool *evicted)
{
    *evicted = false;
    if (s->tag[0] == page || s->tag[1] == page) {
        s->last = s->tag[1] == page;
        ++s->count[s->last];
        return false;
    }
    unsigned way;
    if (s->tag[0] == EMPTY) way = 0;
    else if (s->tag[1] == EMPTY) way = 1;
    else if (s->count[0] == s->count[1]) way = 1 - s->last;
    else way = s->count[1] > s->count[0];
    *evicted = s->tag[way] != EMPTY;
    s->tag[way] = page;
    s->count[way] = 1;
    s->last = way;
    return true;
}

static inline bool lru_access(LRU *s, uint64_t key)
{
    bool miss = s->tag[0] != key && s->tag[1] != key;
    unsigned way;
    if (miss) {
        way = s->tag[0] == EMPTY ? 0 : s->tag[1] == EMPTY ? 1 : s->victim;
        s->tag[way] = key;
    } else {
        way = s->tag[1] == key;
    }
    s->victim = 1 - way;
    return miss;
}

typedef struct {
    uint64_t *block;
    size_t length;
} Trace;

static inline const char *skip_space(const char *p)
{
    while (isspace((unsigned char)*p)) ++p;
    return p;
}

/* strtoull accepts a leading minus sign, which is not a legal address or size. */
static inline bool parse_record(const char *p, uint64_t *address, uint64_t *bytes)
{
    char *end;
    p = skip_space(p);
    if (!isxdigit((unsigned char)*p)) return false;
    errno = 0;
    *address = strtoull(p, &end, 16);
    if (errno || *skip_space(end) != ',') return false;
    p = skip_space(skip_space(end) + 1);
    if (!isdigit((unsigned char)*p)) return false;
    *bytes = strtoull(p, &end, 10);
    return !errno && !*skip_space(end) && *bytes && *address <= UINT64_MAX - (*bytes - 1);
}

/* Materialize once for all seeds. M performs an entire load followed by an
 * entire store; each pass visits every touched line in address order. */
static inline Trace load(const char *path)
{
    FILE *file = fopen(path, "r");
    if (!file) {
        perror(path);
        exit(EXIT_FAILURE);
    }
    Trace t = {0};
    size_t capacity = 0, row = 0;
    char text[512];
    while (fgets(text, sizeof text, file)) {
        ++row;
        const char *p = skip_space(text);
        bool truncated = !strchr(text, '\n') && !feof(file);
        if (!*p && !truncated) continue;
        char op = *p;
        uint64_t start, bytes;
        if (truncated || !op || !strchr("ILSM", op) || !parse_record(p + 1, &start, &bytes)) {
            fprintf(stderr, "%s:%zu: invalid trace record\n", path, row);
            exit(EXIT_FAILURE);
        }
        if (op == 'I') continue;
        uint64_t first = start / LINE_BYTES;
        uint64_t last = (start + (bytes - 1)) / LINE_BYTES;
        unsigned passes = op == 'M' ? 2 : 1;
        uint64_t extra = (last - first + 1) * passes;
        require(extra <= SIZE_MAX / sizeof *t.block - t.length, "trace too large");
        size_t needed = t.length + (size_t)extra;
        if (needed > capacity) {
            capacity = capacity ? capacity + capacity / 2 : 4096;
            if (capacity < needed) capacity = needed;
            t.block = resize_array(t.block, capacity, sizeof *t.block);
        }
        for (unsigned pass = 0; pass < passes; ++pass)
            for (uint64_t b = first; b <= last; ++b) t.block[t.length++] = b;
    }
    require(!ferror(file) && t.length > 0, "empty or unreadable trace");
    require(fclose(file) == 0, "cannot close trace");
    return t;
}

static inline char *program_name(const char *path)
{
    const char *base = path;
    for (const char *p = path; *p; ++p)
        if (*p == '/' || *p == '\\') base = p + 1;
    size_t n = strlen(base);
    if (n >= 6 && !strcmp(base + n - 6, ".trace")) n -= 6;
    char *name = resize_array(NULL, n + 1, 1);
    memcpy(name, base, n);
    name[n] = '\0';
    return name;
}

#endif
