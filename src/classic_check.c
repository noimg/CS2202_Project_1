/* C11/POSIX threads. Workers own separate traces and result slots. Only
 * the main thread writes CSV, in manifest order regardless of scheduling. */
#include "cache_model.h"
#include <pthread.h>
#include <stdatomic.h>

enum { ROWS_PER_JOB = 17 };

typedef struct {
    unsigned threshold;
    uint32_t seed;
    uint64_t m1, m2_mfu, m2_lru;
} Result;

typedef struct {
    char stage[64], name[256], path[4096];
    size_t accesses;
    Result rows[ROWS_PER_JOB];
} Job;

typedef struct {
    Job *jobs;
    size_t count;
    atomic_size_t next;
} Queue;

static void check(Job *job)
{
    static const unsigned thresholds[] = {BIP_THRESHOLD, 0, 32, 128, 256, 1024};
    const size_t seed_count = sizeof seeds / sizeof seeds[0];
    Trace input = load(job->path);
    job->accesses = input.length;
    size_t row = 0;
    for (size_t t = 0; t < sizeof thresholds / sizeof thresholds[0]; ++t) {
        unsigned p = thresholds[t];
        /* Test the frozen candidate with all six seeds. Deterministic
         * insertions need just one run, other thresholds use three. */
        size_t runs = p == BIP_THRESHOLD ? seed_count :
                      (p == 0 || p == 1024) ? 1 : PRIMARY_SEEDS;
        for (size_t i = 0; i < runs; ++i) {
            BIP top[SETS];
            MFU bottom[SETS];
            LRU lru[SETS];
            init_bip(top, seeds[i]);
            init_mfu(bottom);
            init_lru(lru);
            Result r = {.threshold = p, .seed = seeds[i]};
            for (size_t k = 0; k < input.length; ++k) {
                uint64_t b = input.block[k], old;
                if (!bip_access(&top[b % SETS], b, p, &old)) continue;
                ++r.m1;
                uint64_t page = b / LINES_PER_PAGE;
                bool evicted;
                r.m2_mfu += mfu_access(&bottom[page % SETS], page, &evicted);
                r.m2_lru += lru_access(&lru[page % SETS], page);
            }
            require(row < ROWS_PER_JOB, "too many results");
            job->rows[row++] = r;
        }
    }
    require(row == ROWS_PER_JOB, "missing results");
    free(input.block);
}

static void *worker(void *arg)
{
    Queue *queue = arg;
    for (;;) {
        size_t n = atomic_fetch_add_explicit(&queue->next, 1, memory_order_relaxed);
        if (n >= queue->count) break;
        check(&queue->jobs[n]);
        if (n % 25 == 0) fprintf(stderr, "case %zu/%zu\n", n + 1, queue->count);
    }
    return NULL;
}

static void read_manifest(Queue *q, const char *path)
{
    FILE *f = fopen(path, "r");
    require(f != NULL, "missing manifest");
    size_t capacity = 0;
    char line[4608];
    while (fgets(line, sizeof line, f)) {
        require(strchr(line, '\n') || feof(f), "manifest line too long");
        if (!*skip_space(line)) continue;
        if (q->count == capacity) {
            capacity = capacity ? 2 * capacity : 32;
            q->jobs = resize_array(q->jobs, capacity, sizeof *q->jobs);
        }
        Job *job = &q->jobs[q->count++];
        int a = 0, b = 0;
        char extra;
        int fields = sscanf(line, "%63s%n %255s%n %4095s %c",
                            job->stage, &a, job->name, &b, job->path, &extra);
        require(fields == 3 && isspace((unsigned char)line[a]) &&
                isspace((unsigned char)line[b]), "manifest error");
    }
    require(!ferror(f) && q->count > 0, "empty or unreadable manifest");
    require(fclose(f) == 0, "cannot close manifest");
}

int main(int argc, char **argv)
{
    require(argc == 3, "classic_check manifest.txt threads");
    char *end;
    errno = 0;
    unsigned long threads = strtoul(argv[2], &end, 10);
    require(isdigit((unsigned char)*argv[2]) && !*end && !errno && threads > 0,
            "threads must be a positive integer");

    Queue queue = {0};
    atomic_init(&queue.next, 0);
    read_manifest(&queue, argv[1]);
    size_t n = threads < queue.count ? threads : queue.count;
    pthread_t *pool = resize_array(NULL, n, sizeof *pool);
    for (size_t i = 0; i < n; ++i)
        require(pthread_create(&pool[i], NULL, worker, &queue) == 0, "cannot start thread");
    for (size_t i = 0; i < n; ++i)
        require(pthread_join(pool[i], NULL) == 0, "cannot join thread");
    free(pool);

    puts("stage,program,threshold,seed,N1,M1,M2_MFU,M2_LRU");
    for (size_t i = 0; i < queue.count; ++i) {
        const Job *job = &queue.jobs[i];
        for (unsigned j = 0; j < ROWS_PER_JOB; ++j) {
            const Result *r = &job->rows[j];
            printf("%s,%s,%u,%" PRIu32 ",%zu,%" PRIu64 ",%" PRIu64 ",%" PRIu64 "\n",
                   job->stage, job->name, r->threshold, r->seed, job->accesses,
                   r->m1, r->m2_mfu, r->m2_lru);
        }
    }
    free(queue.jobs);
    return fflush(stdout) == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}
