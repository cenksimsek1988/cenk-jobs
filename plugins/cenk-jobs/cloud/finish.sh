#!/bin/sh
# Ends a run start.sh opened: its run folder and the changed records go back to the shared folder, each compared after.
# usage: . <work folder>/run.env && sh "$C/finish.sh"        (also after a run that broke off)
# When another session changed the shared records meanwhile, nothing of the run's records is written (the files belong
# together): they are kept whole in the run folder (unsaved/), to be merged by hand.
set -e
[ -f "${W:?first: . <work folder>/run.env}/before.sha" ] || { echo "STOP: no open run at $W"; exit 1; }
python3 -I "$C/old_jobs.py" --repair || { echo "STOP: stand-ins of old_jobs.py could not be taken back; nothing saved"; exit 1; }
sums() { (cd "$1" && find . -type f ! -name '*.lock' ! -name '*.saving' ! -name job-search.env -exec sha256sum {} + | LC_ALL=C sort); }
DEST=$CLOUD/scans/$RUN_NAME
mkdir -p "$DEST"; cp -r "$RUN/." "$DEST/"
LC_ALL=C sort "$W/before.sha" >"$W/b.srt"
sums "$W/records" >"$W/a.srt"; sums "$CLOUD/records" >"$W/c.srt"
LC_ALL=C comm -13 "$W/b.srt" "$W/a.srt" | cut -c67- >"$W/changed.txt"
cut -c67- "$W/before.sha" | while read -r f; do [ -f "$W/records/$f" ] || echo "$f"; done >"$W/gone.txt"
keep() {  # the run's records stay readable: the next start.sh empties the work folder
    mkdir -p "$DEST/unsaved"; cp -r "$W/records/." "$DEST/unsaved/"
    rm -f "$CLOUD/scans/.running"
    echo "the run's own records are whole in $DEST/unsaved: merge them by hand before the next run"; exit 1
}
if ! cmp -s "$W/b.srt" "$W/c.srt"; then
    if [ -s "$W/changed.txt" ] || [ -s "$W/gone.txt" ]; then
        echo "STOP: the shared records changed while this run was open:"
        LC_ALL=C comm -3 "$W/b.srt" "$W/c.srt" | sed 's/^\t//' | cut -c67- | sort -u | head -5
        keep
    fi
fi
# jobs.json last: a save cut short leaves the shared one naming only files that are there. Each file is written beside
# its place and renamed, so a cut copy never leaves half a file.
{ grep -v '/jobs\.json$' "$W/changed.txt"; grep '/jobs\.json$' "$W/changed.txt"; } >"$W/order.txt" || true
while read -r f; do
    mkdir -p "$(dirname "$CLOUD/records/$f")"
    cp "$W/records/$f" "$CLOUD/records/$f.saving" && mv "$CLOUD/records/$f.saving" "$CLOUD/records/$f"
done <"$W/order.txt"
sleep "${SAVE_WAIT:-5}"; bad=0
while read -r f; do
    cmp -s "$W/records/$f" "$CLOUD/records/$f" || { echo "NOT SAVED: $f"; bad=1; }
done <"$W/changed.txt"
[ $bad = 0 ] || keep
# Only now: a file the run moved away (a job into the archive) goes once its new place is read back whole.
while read -r f; do rm -f "$CLOUD/records/$f"; done <"$W/gone.txt"
rm -f "$CLOUD/scans/.running"
echo "records: $(wc -l <"$W/changed.txt") files saved, $(wc -l <"$W/gone.txt") moved away; run folder: $DEST"
