#!/bin/sh
# Ends a run start.sh opened: its run folder and the changed records go back to the shared folder, each compared after.
# usage: . <work folder>/run.env && sh "$C/finish.sh"        (also after a run that broke off)
set -e
[ -f "${W:?first: . <work folder>/run.env}/before.sha" ] || { echo "STOP: no open run at $W"; exit 1; }
mkdir -p "$CLOUD/scans"; cp -r "$RUN" "$CLOUD/scans/"
cd "$W/records"
# A record another session changed in the shared folder since the start: nothing of this run's records is written.
moved=$(cd "$CLOUD/records" && find . -type f ! -name '*.lock' ! -name job-search.env -exec sha256sum {} + | sort -k2 |
    LC_ALL=C sort | { LC_ALL=C sort "$W/before.sha" >"$W/b.srt"; LC_ALL=C comm -3 "$W/b.srt" -; } | head -3)
if [ -n "$moved" ]; then
    echo "STOP: the shared records changed while this run was open; only the run folder was saved:"; echo "$moved"
    rm -f "$CLOUD/scans/.running"; exit 1
fi
find . -type f ! -name '*.lock' ! -name job-search.env -exec sha256sum {} + | LC_ALL=C sort >"$W/a.srt"
LC_ALL=C comm -13 "$W/b.srt" "$W/a.srt" | cut -c67- >"$W/changed.txt"
cut -c67- "$W/before.sha" | while read -r f; do [ -f "$f" ] || echo "$f"; done >"$W/gone.txt"
# jobs.json last: a save cut short leaves the shared one naming only files that are there.
{ grep -v '/jobs\.json$' "$W/changed.txt"; grep '/jobs\.json$' "$W/changed.txt"; } >"$W/order.txt" || true
while read -r f; do mkdir -p "$(dirname "$CLOUD/records/$f")"; cp "$f" "$CLOUD/records/$f"; done <"$W/order.txt"
while read -r f; do rm -f "$CLOUD/records/$f"; done <"$W/gone.txt"
sleep "${SAVE_WAIT:-5}"; bad=0
while read -r f; do cmp -s "$f" "$CLOUD/records/$f" || { echo "NOT SAVED: $f"; bad=1; }; done <"$W/changed.txt"
rm -f "$CLOUD/scans/.running"
echo "records: $(wc -l <"$W/changed.txt") files saved, $(wc -l <"$W/gone.txt") moved away; run folder: $CLOUD/scans/$RUN_NAME"
[ $bad = 0 ]
