#!/bin/sh
# The same file runs in the isolated guest and on an existing Linux host.
set -eu
: "${OUT:=/out}"
mkdir -p "$OUT"
uname -a
gcc --version
valgrind --version
while read -r scale rel; do
 name=$(basename "$rel")
 key="$name-$scale"
 echo "Collecting $key"
 dir="pb/$rel"
 src="$dir/$name.c"
 target="$OUT/$key"
 mkdir -p "$target"
 # Only bracket the measured kernel. Keep the original optimization barrier.
 { echo 'volatile unsigned long p3_begin __attribute__((aligned(64))), p3_end __attribute__((aligned(64)));'
   sed -e 's/polybench_start_instruments;/polybench_start_instruments; p3_begin = 1; __asm__ volatile ("" ::: "memory");/' \
       -e 's/polybench_stop_instruments;/__asm__ volatile ("" ::: "memory"); p3_end = 1; polybench_stop_instruments;/' "$src"
 } > "$target/marked.c"
 build() {
  gcc -O2 -g -fno-pie -no-pie "-D${scale}_DATASET" -I pb/utilities -I "$dir" pb/utilities/polybench.c "$@" -lm
 }
 build "$target/marked.c" -o "$key"
 nm -n "$key" > "$target/symbols.txt"
 cp "$key" "$target/binary"
 build -DPOLYBENCH_DUMP_ARRAYS "$src" -o original
 build -DPOLYBENCH_DUMP_ARRAYS "$target/marked.c" -o marked
 ./original > "$target/original.dump" 2>&1
 ./marked > "$target/marked.dump" 2>&1
 cmp "$target/original.dump" "$target/marked.dump"
 test -s "$target/marked.dump"
 valgrind --tool=lackey --trace-mem=yes --log-file="$target/lackey.raw" "./$key" > "$target/stdout" 2>"$target/stderr"
 valgrind --tool=cachegrind --cache-sim=yes --I1=32768,8,64 --D1=32768,8,64 --LL=262144,8,64 --cachegrind-out-file="$target/cg.out" "./$key" > "$target/cg.stdout" 2>"$target/cg.stderr"
 wc -c "$target/lackey.raw"
done < suite.txt
