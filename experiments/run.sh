#!/bin/sh
# Rebuild all four tools with a C11 compiler. Leave measured CSV files intact.
set -eu
cd "$(dirname "$0")/.."
case "$*" in
    ""|--extended) ;;
    *) echo "Usage: sh experiments/run.sh [--extended]" >&2; exit 2 ;;
esac
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1
unset PYTHONOPTIMIZE
mkdir -p reproductions
export TMPDIR="$PWD/reproductions"
cc=${CC:-gcc}
build() {
    "$cc" -std=c11 -O3 -Wall -Wextra -pedantic "$@"
}
build src/classic.c -o reproductions/classic
build src/compare.c -o reproductions/compare
build -pthread src/classic_check.c -o reproductions/check
build src/trace.c -o reproductions/trace
python3 tests/test_cache.py
./reproductions/classic --test
python3 tests/test_replays.py reproductions
python3 tests/test_trace.py reproductions/trace
python3 experiments/unpack.py "$@"
./reproductions/classic results/traces/*.trace > reproductions/recounters.csv
python3 experiments/score.py reproductions/recounters.csv
./reproductions/compare results/traces/*.trace > reproductions/paired-training.csv
python3 tests/verify_replay.py training
if [ "${1-}" = "--extended" ]; then
    ./reproductions/check experiments/new.list "${JOBS:-2}" > reproductions/new.csv
    python3 experiments/score.py --check-new
    ./reproductions/compare results/classic-v*/traces/*.trace > reproductions/paired-new60.csv
    python3 experiments/classic_analysis.py reproductions/validation experiments/historical.csv reproductions/new.csv
    python3 experiments/classic_refit.py experiments reproductions/validation
    python3 tests/verify_replay.py new60
fi
