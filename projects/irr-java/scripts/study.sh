#!/bin/sh
# Single entry point for every retained measurement, in three layers:
#   kernel   one NPV evaluation, no solving
#   prep     preparation only
#   solve    complete solves at every ladder stage, per input class
# a thread-scaling group (independent solves on 1 to 16 threads), and a library comparison:
#   library  our solvers against org.decampo:xirr and Apache POI Irr (daily, then irregular schedules).
# "study.sh library" runs only the library group and its untimed outcome pass.
# Each group waits for an idle machine and records the load average. Named outputs are replaced.
set -eu
cd "$(dirname "$0")/.."
mode=${1:-full}
mkdir -p results
# Run from a private copy so a rebuild cannot change the code under a running study.
jar=$(mktemp -d)/benchmarks.jar
cp benchmarks/target/benchmarks.jar "$jar"
wait_idle() {
 python3 - <<'PY'
import os,sys,time
deadline=time.time()+900
while os.getloadavg()[0]>=3:
    if time.time()>deadline: sys.exit('Machine did not become idle (1-minute load average >= 3)')
    time.sleep(15)
PY
}
run() {
 name=$1; shift
 [ "$mode" = smoke ] || wait_idle
 printf '%s\n' "Running $name"
 python3 scripts/metadata.py "$name" "$@" -prof gc
 java -jar "$jar" "$@" -prof gc -rf json -rff "results/$name.json" > "results/$name.log" 2>&1
 if grep -q '<failure>' "results/$name.log"; then cat "results/$name.log"; exit 1; fi
 python3 - "$name" <<'PY'
import json,sys
from pathlib import Path
assert json.loads(Path(f'results/{sys.argv[1]}.json').read_text()),sys.argv[1]
PY
}
base='-p configuration=n256 -p frequency=DAILY -p seed=42'
ends='-p stage=HISTORICAL,PADE_GUESS,LOG_NEWTON'
four='-p frequency=DAILY,WEEKLY,MONTHLY,IRREGULAR'
# The library group: POI takes equally spaced periods, so it runs on the daily schedule only.
# Arguments: file prefix, then JMH options shared by both invocations.
library_runs() {
 prefix=$1; shift
 lib='-p configuration=n256 -p seed=42 -p family=standard,wide -p amounts=NORMALIZED,RAW'
 [ "$prefix" = smoke- ] && lib='-p configuration=n16 -p seed=42 -p family=standard,wide -p amounts=NORMALIZED,RAW'
 run ${prefix}library-daily '.*LibraryBench.solve' $lib -p frequency=DAILY -p solver=HISTORICAL,OPTIMIZED,OPTIMIZED_PREPARED,XIRR,POI_IRR,POI_IRR_ZERO_GUESS "$@"
 run ${prefix}library-irregular '.*LibraryBench.solve' $lib -p frequency=IRREGULAR -p solver=HISTORICAL,OPTIMIZED,XIRR "$@"
}
library_diagnostics() {
 java -Xmx512m -cp "$jar" org.example.irr.bench.LibraryDiagnostics > results/library-diagnostics.csv
}
case "$mode" in
 smoke)
  quick='-p configuration=n16 -p frequency=DAILY -p seed=42 -f 1 -wi 1 -i 1 -w 100ms -r 100ms'
  run smoke-kernel '.*KernelBench.evaluate' $quick
  run smoke-prep '.*PrepBench.prepare' $quick
  run smoke-ladder '.*LadderBench.*' $quick
  run smoke-scaling '.*ScalingBench.solve' $quick -t 2
  library_runs smoke- -f 1 -wi 1 -i 1 -w 100ms -r 100ms
  java -Xmx512m -cp "$jar" org.example.irr.bench.LadderDiagnostics > results/diagnostics.csv
  library_diagnostics
  ;;
 full)
  # Layer 1: kernel by size (daily) and by schedule (256 flows).
  run kernel-size '.*KernelBench.evaluate' -p configuration=n100,n365,n1000,n3650,n10000 -p frequency=DAILY -p seed=42 -p call=OLD_POW_VALUE,OLD_AUTODIFF,PHI_DIRECT_VALUE,PHI_INCREMENTAL_VALUE,PHI_INCREMENTAL_BOTH
  run kernel-schedule '.*KernelBench.evaluate' -p configuration=n256 -p seed=42 $four
  # Same gaps in random and ascending order, and one fixed gap: isolates branch predictability.
  run kernel-gaps '.*KernelBench.evaluate' -p configuration=n256 -p seed=42 -p frequency=EVERY_37_DAYS,IRREGULAR_SORTED -p call=PHI_DIRECT_VALUE,PHI_GENERIC_VALUE,PHI_INCREMENTAL_VALUE,PHI_TABLE_VALUE
  # Layer 2: preparation.
  run prep '.*PrepBench.prepare' -p configuration=n256 -p seed=42 $four
  # Layer 3: every stage on every class; then schedules where integer powers matter.
  run ladder '.*LadderBench.prepared' $base
  run ladder-schedule '.*LadderBench.prepared' -p configuration=n256 -p frequency=WEEKLY,MONTHLY,IRREGULAR -p seed=42 -p family=standard
  # Historical versus optimized on dated input, further seeds and sizes.
  run overall-dated '.*LadderBench.dated' $base $ends
  run overall-seeds '.*LadderBench.prepared' -p configuration=n256 -p frequency=DAILY -p seed=20261122,8675309 -p family=standard $ends
  run overall-size '.*LadderBench.prepared' -p configuration=n16,n4096 -p frequency=DAILY -p seed=42 -p family=standard $ends
  # Independent solves on 1 to 16 threads (8 cores, 16 hardware threads on the study machine).
  for threads in 1 2 4 8 16; do
   run scaling-t$threads '.*ScalingBench.solve' $base -t $threads
  done
  # Our solvers against two open-source libraries on identical inputs.
  library_runs ''
  # Untimed outcomes last, so they never compete with a timed run.
  java -Xmx512m -cp "$jar" org.example.irr.bench.LadderDiagnostics > results/diagnostics.csv
  library_diagnostics
  ;;
 library)
  library_runs ''
  library_diagnostics
  ;;
 *) printf '%s\n' 'Usage: study.sh smoke|full|library' >&2; exit 2;;
esac
