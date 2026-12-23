/* Compare both policies on precisely the same chronological requests. */
#include "cache_model.h"

static double elapsed(size_t n, uint64_t m1, uint64_t m2, unsigned runs)
{
    return 0.209934 + (0.613210 * m1 + 100.0 * m2) / (n * runs);
}

int main(int argc, char **argv)
{
    require(argc > 1, "compare FILE.trace ...");
    puts("program,N1,LRU_M1,LRU_M2,BIP_MFU_M1_mean,BIP_MFU_M2_mean,"
         "LRU_LRU_ns,BIP_MFU_ns,reduction_pct");
    double total_base = 0, total_design = 0;
    for (int j = 1; j < argc; ++j) {
        char *name = program_name(argv[j]);
        Trace data = load(argv[j]);
        LRU up[SETS], down[SETS];
        init_lru(up);
        init_lru(down);
        uint64_t base_m1 = 0, base_m2 = 0, design_m1 = 0, design_m2 = 0;
        for (size_t i = 0; i < data.length; ++i) {
            uint64_t line = data.block[i];
            if (lru_access(&up[line % SETS], line)) {
                ++base_m1;
                uint64_t page = line / LINES_PER_PAGE;
                base_m2 += lru_access(&down[page % SETS], page);
            }
        }

        for (unsigned k = 0; k < PRIMARY_SEEDS; ++k) {
            BIP l1[SETS];
            MFU l2[SETS];
            init_bip(l1, seeds[k]);
            init_mfu(l2);
            for (size_t i = 0; i < data.length; ++i) {
                uint64_t line = data.block[i], old;
                if (bip_access(&l1[line % SETS], line, BIP_THRESHOLD, &old)) {
                    ++design_m1;
                    uint64_t page = line / LINES_PER_PAGE;
                    bool evicted;
                    design_m2 += mfu_access(&l2[page % SETS], page, &evicted);
                }
            }
        }

        double base = elapsed(data.length, base_m1, base_m2, 1);
        double design = elapsed(data.length, design_m1, design_m2, PRIMARY_SEEDS);
        printf("%s,%zu,%" PRIu64 ",%" PRIu64 ",%.10f,%.10f,%.10f,%.10f,%.10f\n",
               name, data.length, base_m1, base_m2, (double)design_m1 / PRIMARY_SEEDS,
               (double)design_m2 / PRIMARY_SEEDS, base, design, 100 * (1 - design / base));
        total_base += base;
        total_design += design;
        free(data.block);
        free(name);
    }
    printf("mean,,,,,,%.10f,%.10f,%.10f\n", total_base / (argc - 1),
           total_design / (argc - 1), 100 * (1 - total_design / total_base));
    return fflush(stdout) == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}
