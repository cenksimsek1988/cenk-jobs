#!/bin/sh
# Opens a run without the person's computer (skills/daily-run/cloud.md): copies the records of a shared folder to this
# machine and writes the settings every later shell call begins with. Prints the lines to use after it.
# usage: sh start.sh <shared folder>        (WORK_DIR: where the copy goes, default /tmp/cenk-jobs-run)
# The shared folder: records/ (a main folder), and what may be there: cloud.env (KEY=value lines that win over
# job-search.env here), home/ (the cenk folder with the person's profile.json, saved with the records),
# python-libs.tgz (lib/ and model/ of the title gate). Its scans/ gets one folder a run.
set -e
[ -d "${1:?usage: sh start.sh <shared folder>}" ] || { echo "STOP: $1 is no folder"; exit 1; }
CLOUD=$(cd "$1" && pwd)
W=${WORK_DIR:-/tmp/cenk-jobs-run}
C=$(cd "$(dirname "$0")" && pwd); P=$(dirname "$C")
[ -f "$CLOUD/records/job-search.env" ] || { echo "STOP: $CLOUD/records is not here"; exit 1; }
case "$CLOUD$W$P" in *[!A-Za-z0-9/._-]*) echo "STOP: a folder's name holds a space or a sign: $CLOUD, $W, $P"; exit 1 ;; esac
if [ -e "$W" ] && [ ! -f "$W/run.env" ]; then echo "STOP: $W is not a run's folder: name another as WORK_DIR"; exit 1; fi
mkdir -p "$CLOUD/scans"
find "$CLOUD/scans" -maxdepth 1 -name .running -mmin +360 -exec rm -f {} +  # a run that broke off
# noclobber: of two starts at once only one makes the mark.
if ! (set -C; echo "started $(date -u +%FT%TZ)" >"$CLOUD/scans/.running") 2>/dev/null; then
    echo "STOP: a run is open: $(cat "$CLOUD/scans/.running"). It counts as broken off after 6 hours."; exit 1
fi
trap '[ "$?" = 0 ] || rm -f "$CLOUD/scans/.running"' EXIT
if [ -f "$W/before.sha" ] && [ ! -f "$W/saved" ]; then  # a run that broke off: its records are in no other place
    mv "$W" "$W.unsaved-$(date +%s)"; echo "NOTE: a run before this one never saved its records: $(ls -d "$W".unsaved-* | tail -1)"
fi
rm -rf "$W"; mkdir -p "$W/home"; : >"$W/run.env"
PY=$(command -v python3 || command -v python)
# The session's own cenk-base plugin sets CENK_BASE by itself, to whatever version it is: tried like any other.
B=${CENK_BASE:-}
if [ -f "$B/lib/profile.py" ] && ! why=$("$PY" -I "$C/base_fits.py" "$B" 2>&1); then
    echo "NOTE: cenk-base $B not used: $why"; B=
fi
if [ ! -f "$B/lib/profile.py" ]; then
    # "stable" is the newest cenk-base this plugin's tests passed with. One that does not fit all the same, or cannot be
    # fetched, stops no run: then the commit below, known to fit.
    B=$W/cenk-base
    for ref in stable 64eb0baa09dcbe764aa8d5cc1b8cc598346518ac; do
        rm -rf "$B"
        if ! { git init -q "$B" && git -C "$B" fetch -q --depth 1 https://github.com/cenksimsek1988/cenk-base "$ref" &&
            git -C "$B" checkout -q FETCH_HEAD; } 2>/dev/null; then why="cannot be fetched"
        elif why=$("$PY" -I "$C/base_fits.py" "$B" 2>&1); then break; fi
        echo "NOTE: cenk-base $ref not used: $why"
    done
fi
[ -f "$B/lib/profile.py" ] || { echo "STOP: no cenk-base that fits: set CENK_BASE to a newer one's folder, or try again with network"; exit 1; }
if [ -f "$CLOUD/python-libs.tgz" ]; then
    tar -xzf "$CLOUD/python-libs.tgz" -C "$W"
    "$PY" -m venv --without-pip "$W/venv"
    site=$("$W/venv/bin/python" -c "import site; print(site.getsitepackages()[0])")
    cp -r "$W/lib/." "$site/"
    "$W/venv/bin/python" -c "import numpy, onnxruntime" 2>/dev/null || {
        echo "NOTE: python-libs.tgz was made for another Python than $("$PY" -V): the vector gate is off"; rm -rf "$W/venv"; }
fi
[ -x "$W/venv/bin/python" ] && PY=$W/venv/bin/python
cp -r "$CLOUD/records" "$W/records"
[ ! -d "$CLOUD/home" ] || cp -r "$CLOUD/home/." "$W/home/"
[ ! -f "$W/home/profile.json" ] || sha256sum <"$W/home/profile.json" >"$W/profile.sha"
"$PY" -I - "$P/scripts" "$W/records/job-search.env" "$CLOUD/cloud.env" "JOB_SEARCH_HOME=$W/records" RECORDS_HOME= \
    "CHROME=$C/print_page.py" "VECTOR_MODEL_DIR=$W/model" <<'PY'
import os
import sys
scripts, file, extra, *own = sys.argv[1:]
sys.path.insert(0, scripts)
import jsenv
import settings
cloud = jsenv.Env(extra) if os.path.isfile(extra) else None
pairs = [pair.split("=", 1) for pair in own] + [(key, cloud[key]) for key in (cloud.own if cloud else []) if key != "TZ"]
settings.write(jsenv.Env(file), pairs)
PY
if [ ! -d "$W/model" ] || [ ! -x "$W/venv/bin/python" ]; then
    "$PY" -I "$P/scripts/settings.py" --env "$W/records/job-search.env" set VECTOR_GATE=off >/dev/null
fi
(cd "$W/records" && find . -type f ! -name '*.lock' ! -name job-search.env -exec sha256sum {} + | sort -k2) >"$W/before.sha"
Z=$(sed -n 's/^TZ=//p' "$CLOUD/cloud.env" 2>/dev/null | tr -d '\r' || true); Z=${Z:-${TZ:-UTC}}
DAY=$(TZ=$Z date +%F); RUN=$DAY; n=2
while [ -d "$CLOUD/scans/$RUN" ]; do RUN=$DAY-$n; n=$((n + 1)); done
mkdir -p "$W/scans/$RUN"
echo "$RUN started $(date -u +%FT%TZ)" >"$CLOUD/scans/.running"
cat >"$W/run.env" <<EOF
export TZ=$Z CENK_BASE=$B CENK_HOME=$W/home JOB_SEARCH_ENV=$W/records/job-search.env
export P=$P S=$P/scripts C=$C W=$W CLOUD=$CLOUD RUN=$W/scans/$RUN RUN_NAME=$RUN ID=cloud_$(echo "$RUN" | tr -d -)
PATH=$(dirname "$PY"):\$PATH
cd $W/records
EOF
echo "plugin: $(sed -n 's/.*"version": "\(.*\)".*/\1/p' "$P/.claude-plugin/plugin.json") at $P"
echo "ready. Every shell call begins with:  . $W/run.env"
echo "run folder: $W/scans/$RUN; next: read $P/skills/daily-run/SKILL.md, then cloud.md beside it"
