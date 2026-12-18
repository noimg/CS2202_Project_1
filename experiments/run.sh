#!/bin/sh
# Build and replay from any working directory. Never modify the measured CSV files.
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
python3 experiments/unpack.py "$@"
python3 tests/test_cache.py
g++ -std=c++17 -O3 src/classic.cpp -o reproductions/classic
g++ -std=c++17 -O3 src/compare.cpp -o reproductions/compare
./reproductions/classic --test
./reproductions/classic results/traces/*.trace > reproductions/recounters.csv
python3 experiments/score.py reproductions/recounters.csv
./reproductions/compare results/traces/*.trace > reproductions/paired-training.csv
python3 tests/verify_replay.py training
if [ "${1-}" = "--extended" ]; then
    g++ -O3 -std=c++17 -pthread src/classic_check.cpp -o reproductions/check
    ./reproductions/check experiments/new.list "${JOBS:-2}" > reproductions/new.csv
    python3 experiments/score.py --check-new
    ./reproductions/compare results/classic-v*/traces/*.trace > reproductions/paired-new60.csv
    python3 experiments/classic_analysis.py reproductions/validation experiments/historical.csv reproductions/new.csv
    python3 experiments/classic_refit.py experiments reproductions/validation
    python3 tests/verify_replay.py new60
fi

