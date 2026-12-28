#!/bin/sh
# Ends a run start.sh opened: its run folder and the changed records go back to the shared folder, each compared after.
# usage: . <work folder>/run.env && sh "$C/finish.sh"        (also after a run or a finish.sh that broke off)
# When another session changed the shared records meanwhile, nothing of the run's records is written (the files belong
# together): they are kept whole in the run folder (unsaved/), to be merged by hand.
set -e
[ -f "${W:?first: . <work folder>/run.env}/before.sha" ] || { echo "STOP: no open run at $W"; exit 1; }
[ ! -f "$W/saved" ] || { echo "saved before: nothing done"; exit 0; }
DEST=$CLOUD/scans/$RUN_NAME
mkdir -p "$DEST"; cp -r "$RUN/." "$DEST/"
sums() { (cd "$1" && find . -type f ! -name '*.lock' ! -name '*.saving' ! -name job-search.env -exec sha256sum {} + | LC_ALL=C sort); }
over() {  # the run is over: its mark goes, unless a later run took it
    echo "$1" >"$W/saved"
    if grep -q "^$RUN_NAME " "$CLOUD/scans/.running" 2>/dev/null; then rm -f "$CLOUD/scans/.running"; fi
}
keep() {  # the run's records stay readable in the shared folder
    mkdir -p "$DEST/unsaved"; cp -r "$W/records/." "$DEST/unsaved/"; over unsaved
    echo "the run's own records are whole in $DEST/unsaved: merge them by hand before the next run"; exit 1
}
LC_ALL=C sort "$W/before.sha" >"$W/found.sha"
sums "$W/records" >"$W/left.sha"; sums "$CLOUD/records" >"$W/shared.sha"
LC_ALL=C comm -13 "$W/found.sha" "$W/left.sha" | cut -c67- >"$W/changed.txt"
cut -c67- "$W/before.sha" | while read -r f; do [ -f "$W/records/$f" ] || echo "$f"; done >"$W/gone.txt"
# Another session's: a shared file that is neither as the run found it nor as the run leaves it, or one that is gone.
{ LC_ALL=C sort -u "$W/found.sha" "$W/left.sha" | LC_ALL=C comm -13 - "$W/shared.sha" | cut -c67-
  cut -c67- "$W/found.sha" | while read -r f; do
      [ -f "$CLOUD/records/$f" ] || grep -qxF "$f" "$W/gone.txt" || echo "$f"
  done; } >"$W/theirs.txt"
if [ -s "$W/theirs.txt" ] && { [ -s "$W/changed.txt" ] || [ -s "$W/gone.txt" ]; }; then
    echo "STOP: the shared records changed while this run was open:"; head -5 "$W/theirs.txt"; keep
fi
# jobs.json last: a save cut short leaves the shared one naming only files that are there. Each file is written beside
# its place and renamed, so a cut copy never leaves half a file; the first one that fails ends the save.
{ grep -v '/jobs\.json$' "$W/changed.txt"; grep '/jobs\.json$' "$W/changed.txt"; } >"$W/order.txt" || true
bad=0
while read -r f; do
    { mkdir -p "$(dirname "$CLOUD/records/$f")" && cp "$W/records/$f" "$CLOUD/records/$f.saving" \
        && mv "$CLOUD/records/$f.saving" "$CLOUD/records/$f"; } || { echo "NOT SAVED: $f"; bad=1; break; }
done <"$W/order.txt"
sleep "${SAVE_WAIT:-5}"
[ $bad = 1 ] || while read -r f; do
    cmp -s "$W/records/$f" "$CLOUD/records/$f" || { echo "NOT SAVED: $f"; bad=1; }
done <"$W/changed.txt"
[ $bad = 0 ] || keep
# Only now: a file the run moved away (a job into the archive) goes once its new place is read back whole.
while read -r f; do rm -f "$CLOUD/records/$f"; done <"$W/gone.txt"
# The person's profile, when an answer of this run went into it.
if [ -f "$CLOUD/home/profile.json" ] && ! cmp -s "$W/home/profile.json" "$CLOUD/home/profile.json"; then
    if [ "$(sha256sum <"$CLOUD/home/profile.json")" = "$(cat "$W/profile.sha")" ]; then
        cp "$W/home/profile.json" "$CLOUD/home/profile.json"
    else
        cp "$W/home/profile.json" "$DEST/profile.unsaved.json"; echo "NOT SAVED: the profile changed meanwhile: merge $DEST/profile.unsaved.json"
    fi
fi
over saved
echo "records: $(wc -l <"$W/changed.txt") files saved, $(wc -l <"$W/gone.txt") moved away; run folder: $DEST"
