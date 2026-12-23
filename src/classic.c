/* CS2202 P3: replay a 2 KiB BIP L1, an optional victim cache and a
 * non-inclusive 128 KiB MFU L2. All figures are demand-access counts. */
#include "cache_model.h"

enum { SHADOW_LINES = SETS * WAYS };

typedef struct {
    uint64_t keys[SHADOW_LINES];  /* index 0 is most recently used */
    unsigned used;
} Recency;

static bool remove_key(Recency *list, uint64_t key)
{
    for (unsigned i = 0; i < list->used; ++i) {
        if (list->keys[i] != key) continue;
        --list->used;
        memmove(list->keys + i, list->keys + i + 1,
                (list->used - i) * sizeof list->keys[0]);
        return true;
    }
    return false;
}

static void insert_front(Recency *list, uint64_t key, unsigned limit)
{
    if (list->used < limit) ++list->used;
    memmove(list->keys + 1, list->keys, (list->used - 1) * sizeof list->keys[0]);
    list->keys[0] = key;
}

/* Open addressing with linear probing. Store key + 1 so that zero denotes
 * a free slot. Neither an L1 line nor an L2 page can reach UINT64_MAX. */
typedef struct {
    uint64_t *slots;
    size_t capacity, used;
} Seen;

static bool insert_key(Seen *seen, uint64_t value)
{
    size_t mask = seen->capacity - 1;
    uint64_t hash = (value ^ (value >> 32)) * UINT64_C(0x9e3779b97f4a7c15);
    size_t i = (size_t)(hash ^ (hash >> 32)) & mask;
    while (seen->slots[i]) {
        if (seen->slots[i] == value) return false;
        i = (i + 1) & mask;
    }
    seen->slots[i] = value;
    ++seen->used;
    return true;
}

static bool is_first(Seen *seen, uint64_t key)
{
    if (seen->used >= seen->capacity / 2) {
        size_t n = seen->capacity ? 2 * seen->capacity : 128;
        Seen bigger = {calloc(n, sizeof *seen->slots), n, 0};
        require(bigger.slots != NULL, "out of memory for compulsory misses");
        for (size_t i = 0; i < seen->capacity; ++i)
            if (seen->slots[i]) insert_key(&bigger, seen->slots[i]);
        free(seen->slots);
        *seen = bigger;
    }
    return insert_key(seen, key + 1);
}

typedef struct {
    uint64_t n, misses, evictions, first, capacity, conflict;
    Seen seen;
    Recency shadow;
} Stats;

static void record(Stats *s, uint64_t key, bool miss, bool replaced)
{
    ++s->n;
    s->evictions += replaced;
    /* The fully associative LRU shadow also advances on actual hits. */
    bool present = remove_key(&s->shadow, key);
    bool cold = is_first(&s->seen, key);
    insert_front(&s->shadow, key, SHADOW_LINES);
    if (miss) {
        ++s->misses;
        if (cold) ++s->first;
        else if (present) ++s->conflict;
        else ++s->capacity;
    }
}

static void output(const Stats *s)
{
    require(s->first + s->capacity + s->conflict == s->misses &&
            s->evictions <= s->misses && s->misses <= s->n, "invalid counters");
    printf(",%" PRIu64 ",%" PRIu64 ",%" PRIu64 ",%" PRIu64 ",%" PRIu64 ",%" PRIu64,
           s->n, s->misses, s->evictions, s->first, s->capacity, s->conflict);
}

typedef struct {
    uint64_t block, old;
} Request;

static void replay(const Trace *input, const char *name, uint32_t seed)
{
    BIP top[SETS];
    init_bip(top, seed);
    Stats l1 = {0};
    Request *stream = NULL;
    size_t capacity = 0;

    /* Victim-cache responses never change the L1 insertion decisions.
     * Preserve both the requested line and the line displaced at each miss. */
    for (size_t i = 0; i < input->length; ++i) {
        uint64_t block = input->block[i], old;
        bool miss = bip_access(&top[block % SETS], block, BIP_THRESHOLD, &old);
        if (miss) {
            if (l1.misses == capacity) {
                capacity = capacity ? 2 * capacity : 256;
                stream = resize_array(stream, capacity, sizeof *stream);
            }
            stream[l1.misses] = (Request){block, old};
        }
        record(&l1, block, miss, old != EMPTY);
    }
    free(l1.seen.slots);
    static const unsigned sizes[] = {0, 2, 4, 8, 16, 32};
    for (size_t k = 0; k < sizeof sizes / sizeof sizes[0]; ++k) {
        unsigned lines = sizes[k];
        MFU bottom[SETS];
        init_mfu(bottom);
        Stats l2 = {0};
        Recency vc = {0};
        uint64_t probes = 0, swaps = 0;
        for (size_t i = 0; i < l1.misses; ++i) {
            Request r = stream[i];
            if (lines) {
                ++probes;
                bool hit = remove_key(&vc, r.block);
                if (r.old != EMPTY) insert_front(&vc, r.old, lines);
                if (hit) {
                    ++swaps;
                    continue;
                }
            }
            uint64_t page = r.block / LINES_PER_PAGE;
            bool evicted;
            bool miss = mfu_access(&bottom[page % SETS], page, &evicted);
            record(&l2, page, miss, evicted);
        }
        require(l2.n + swaps == l1.misses, "invalid L2 traffic");
        printf("%s,%" PRIu32 ",%u", name, seed, lines);
        output(&l1);
        printf(",%" PRIu64 ",%" PRIu64, probes, swaps);
        output(&l2);
        putchar('\n');
        free(l2.seen.slots);
    }
    free(stream);
}

static void examples(void)
{
    BIP top[SETS];
    MFU bottom[SETS];
    uint64_t old;
    bool evicted;
    const uint64_t lines[] = {0, 16, 0, 32, 48, 0};
    const uint64_t pages[] = {0, 16, 0, 0, 32, 16};
    const uint64_t tied[] = {0, 16, 0, 16, 32};
    init_bip(top, seeds[0]);
    for (unsigned i = 0; i < 6; ++i)
        require(bip_access(top, lines[i], BIP_THRESHOLD, &old) == ("MMHMMH"[i] == 'M'), "L1 example");
    require(top->tag[0] == 0 && top->tag[1] == 48, "L1 tags");
    init_bip(top, seeds[0]);
    for (unsigned i = 0; i < 5; ++i)
        bip_access(top, 16 * i, BIP_THRESHOLD, &old);
    require(top->victim == 0 && top->rng % 1024 == 83, "BIP promotion");
    init_mfu(bottom);
    for (unsigned i = 0; i < 6; ++i)
        require(mfu_access(bottom, pages[i], &evicted) == ("MMHHMH"[i] == 'M'), "MFU example");
    require(bottom->tag[0] == 32 && bottom->tag[1] == 16, "MFU tags");
    init_mfu(bottom);
    for (unsigned i = 0; i < 5; ++i) mfu_access(bottom, tied[i], &evicted);
    require(bottom->tag[0] == 32 && bottom->tag[1] == 16, "LRU tie");
    puts("PASS BIP insertions, priority changes, MFU and LRU tie");
}

int main(int argc, char **argv)
{
    if (argc == 2 && !strcmp(argv[1], "--test")) {
        examples();
        return 0;
    }
    require(argc > 1, "classic FILE.trace ...");
    puts("program,seed,lines,N1,M1,evict1,cold1,capacity1,conflict1,Nv,vc_swaps,"
         "N2,M2,evict2,cold2,capacity2,conflict2");
    for (int j = 1; j < argc; ++j) {
        char *name = program_name(argv[j]);
        Trace input = load(argv[j]);
        for (unsigned i = 0; i < PRIMARY_SEEDS; ++i) replay(&input, name, seeds[i]);
        free(input.block);
        free(name);
    }
    return fflush(stdout) == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}
