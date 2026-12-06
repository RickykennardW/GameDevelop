#!/usr/bin/env bash
# Balance V2 sweep: rebuild, compile and run tools/campaign-sim.js for each strategy over all 25 missions.
#   bash tools/run-balance-sweep.sh OUTDIR [strategy ...]     (default: all ten strategies; mixed = no refinery, mixedref = early refinery)
set -e
cd "$(dirname "$0")/.."
OUT=${1:?output folder}; shift || true
STRATS=${*:-"mixed low2 low2u star bloom prism upgrade fusion mixedref beginner"}
export GD_VALIDATION_HOME='D:\GameDev\.gd-validation' GD_RUNTIME='D:/GameDev/Game/GDevelop/resources/GDJS/Runtime' GD_BROWSER='C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'
python tools/build-campaign-balance.py >/dev/null && python tools/build-campaign.py >/dev/null && python tools/embed-free-placement.py >/dev/null
node tools/validate-clean-project.cjs --scene="Game Scene" >/dev/null && node tools/validate-clean-project.cjs --scene=Levels >/dev/null && python tools/run-clean-validation.py --prepare >/dev/null
mkdir -p "$OUT"; n=0
for s in $STRATS; do
  python -B tools/balance-browser.py tools/campaign-sim.js "$OUT/$s.json" --levels --mode=$s > "$OUT/$s.log" 2>&1 &
  n=$((n+1)); sleep 6
  if [ $((n % 5)) -eq 0 ]; then wait; fi
done
wait
grep -c "BALANCE PROGRESS" "$OUT"/*.log || true
