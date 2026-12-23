/* Extract the marked kernel's data stream, and replay the whole Lackey log
 * using Cachegrind's I1, D1 and shared last-level cache geometry. */
#include <ctype.h>
#include <errno.h>
#include <inttypes.h>
#include <limits.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { LINE_BYTES = 64, L1_SETS = 64, LL_SETS = 512, WAYS = 8 };
typedef struct { uint64_t way[WAYS]; } Set;

typedef struct {
    Set i1[L1_SETS], d1[L1_SETS];
    Set unified[LL_SETS], data_only[LL_SETS];
} Caches;

typedef struct {
    uint64_t records, instructions, crossing, modifies;
    uint64_t events[9]; /* Ir, I1mr, ILmr, Dr, D1mr, DLmr, Dw, D1mw, DLmw */
    uint64_t separate_misses;
} Counts;

typedef struct { char *text; int capacity; } Line;

/* Read one complete line. Preserve spacing in the extracted trace. */
static int read_line(FILE *file, Line *line)
{
    int used = 0;
    for (;;) {
        if (line->capacity - used < 2) {
            if (line->capacity > INT_MAX / 2)
                return -1;
            int capacity = line->capacity ? 2 * line->capacity : 256;
            char *p = realloc(line->text, (size_t)capacity);
            if (!p)
                return -1;
            line->text = p;
            line->capacity = capacity;
        }
        if (!fgets(line->text + used, line->capacity - used, file))
            return ferror(file) ? -1 : used != 0;
        size_t length = strlen(line->text + used);
        if (!length)
            return -1;
        used += (int)length;
        if (line->text[used - 1] == '\n') {
            line->text[used - 1] = '\0';
            return 1;
        }
        if (feof(file))
            return 1;
    }
}

static FILE *open_input(const char *dir, const char *name)
{
    if (strlen(dir) > SIZE_MAX - strlen(name) - 2)
        return NULL;
    size_t size = strlen(dir) + strlen(name) + 2;
    char *path = malloc(size);
    if (!path)
        return NULL;
    snprintf(path, size, "%s/%s", dir, name);
    FILE *file = fopen(path, "r");
    free(path);
    return file;
}

/* nm -n prints "hex-address type symbol" for defined symbols. */
static bool markers(const char *dir, uint64_t *start, uint64_t *end)
{
    FILE *file = open_input(dir, "symbols.txt");
    if (!file)
        return false;
    Line line = {0};
    int status;
    while ((status = read_line(file, &line)) > 0) {
        char *address = strtok(line.text, " \t\r");
        if (!address || !strtok(NULL, " \t\r"))
            continue;
        char *name = strtok(NULL, " \t\r");
        if (!name || !isxdigit((unsigned char)address[0]))
            continue;
        char *tail;
        errno = 0;
        uintmax_t value = strtoumax(address, &tail, 16);
        if (errno || *tail || value > UINT64_MAX)
            continue;
        if (!strcmp(name, "p3_begin"))
            *start = (uint64_t)value;
        if (!strcmp(name, "p3_end"))
            *end = (uint64_t)value;
    }
    free(line.text);
    return fclose(file) == 0 && status == 0 && *start && *end && *start != *end;
}

static bool parse(const char *s, uint64_t *address, uint64_t *bytes)
{
    s += strspn(s, " \t");
    if (!isxdigit((unsigned char)*s) || (*s == '0' && (s[1] == 'x' || s[1] == 'X')))
        return false;
    char *tail;
    errno = 0;
    uintmax_t addr = strtoumax(s, &tail, 16);
    if (errno || addr > UINT64_MAX || *tail != ',' || !isdigit((unsigned char)tail[1]))
        return false;
    uintmax_t size = strtoumax(tail + 1, &tail, 10);
    if (errno || !size || size > INT_MAX || addr > UINT64_MAX - (size - 1))
        return false;
    if (tail[strspn(tail, " \t\r")])
        return false;
    *address = (uint64_t)addr;
    *bytes = (uint64_t)size;
    return true;
}

/* Each set is ordered MRU to LRU. All ways start at UINT64_MAX, which
 * cannot be a block number after dividing an address by LINE_BYTES. */
static bool cache_miss(Set *sets, unsigned count, uint64_t first, uint64_t last)
{
    bool missed = false;
    for (uint64_t block = first; block <= last; ++block) {
        uint64_t *way = sets[block % count].way;
        unsigned i = 0;
        while (i < WAYS && way[i] != block)
            ++i;
        if (i == WAYS) {
            missed = true;
            i = WAYS - 1;
        }
        while (i > 0) {
            way[i] = way[i - 1];
            --i;
        }
        way[0] = block;
    }
    return missed;
}

static void account(Caches *c, Counts *n, char op, uint64_t address, uint64_t bytes)
{
    bool instruction = op == 'I';
    unsigned index = instruction ? 0 : op == 'S' ? 6 : 3;
    uint64_t first = address / LINE_BYTES;
    uint64_t last = (address + (bytes - 1)) / LINE_BYTES;

    /* Cachegrind counts a modify as one read and a straddling access as
     * one event, but updates the LRU state of every touched line. */
    n->crossing += first != last;
    n->modifies += op == 'M';
    ++n->events[index];
    if (!cache_miss(instruction ? c->i1 : c->d1, L1_SETS, first, last))
        return;
    ++n->events[index + 1];
    n->events[index + 2] += cache_miss(c->unified, LL_SETS, first, last);
    /* Both measurements see the same D1 misses. Only the second LL omits I1. */
    if (!instruction)
        n->separate_misses += cache_miss(c->data_only, LL_SETS, first, last);
}

static const char *extract(FILE *in, FILE *out, uint64_t start, uint64_t end, Counts *n)
{
    Caches c;
    memset(&c, 0xff, sizeof c);
    enum { BEFORE, KERNEL, AFTER } phase = BEFORE;
    bool complete = false;
    Line line = {0};
    const char *error = NULL;
    int status;
    while ((status = read_line(in, &line)) > 0) {
        const char *s = line.text;
        if (!strncmp(s, "==", 2)) {
            if (strstr(s, "Exit code:       0"))
                complete = true;
            continue;
        }
        s += strspn(s, " \t");
        if (!*s)
            continue;
        char op = *s++;
        uint64_t addr, bytes;
        if (!strchr("ILSM", op) || !parse(s, &addr, &bytes)) {
            error = "invalid Lackey record";
            break;
        }
        /* The full-process counts include both marker stores. Output only
         * the intervening data records, with their original operation codes. */
        account(&c, n, op, addr, bytes);
        if (op == 'S' && addr == start) {
            if (phase != BEFORE) {
                error = "duplicate start";
                break;
            }
            phase = KERNEL;
        } else if (op == 'S' && addr == end) {
            if (phase != KERNEL) {
                error = "misplaced end";
                break;
            }
            phase = AFTER;
        } else if (phase == KERNEL) {
            if (op == 'I') {
                ++n->instructions;
            } else {
                if (fputs(line.text, out) == EOF || fputc('\n', out) == EOF) {
                    error = "output error";
                    break;
                }
                ++n->records;
            }
        }
    }
    free(line.text);
    if (error)
        return error;
    if (status < 0)
        return "input error";
    if (phase != AFTER || !n->records || !complete)
        return "incomplete collection";
    return NULL;
}

int main(int argc, char **argv)
{
    if (argc != 3) {
        fprintf(stderr, "usage: trace DIRECTORY OUTPUT.trace\n");
        return EXIT_FAILURE;
    }
    uint64_t start = 0, end = 0;
    if (!markers(argv[1], &start, &end)) {
        fprintf(stderr, "missing markers\n");
        return EXIT_FAILURE;
    }
    FILE *in = open_input(argv[1], "lackey.raw");
    if (!in) {
        fprintf(stderr, "cannot open lackey.raw\n");
        return EXIT_FAILURE;
    }
    FILE *out = fopen(argv[2], "wb");
    if (!out) {
        perror(argv[2]);
        fclose(in);
        return EXIT_FAILURE;
    }
    Counts n = {0};
    const char *error = extract(in, out, start, end, &n);
    if (fclose(in) != 0)
        error = "input error";
    if (fclose(out) != 0)
        error = "output error";
    if (error) {
        fprintf(stderr, "%s\n", error);
        return EXIT_FAILURE;
    }
    printf("%" PRIu64 ",%" PRIu64 ",%" PRIu64 ",%" PRIu64,
           n.records, n.instructions, n.crossing, n.modifies);
    for (unsigned i = 0; i < 9; ++i)
        printf(",%" PRIu64, n.events[i]);
    printf(",%" PRIu64 "\n", n.separate_misses);
    return ferror(stdout) || fflush(stdout) != 0 ? EXIT_FAILURE : EXIT_SUCCESS;
}
