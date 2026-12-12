#!/bin/zsh
# Name: Patrick Ndizeye | ID: 20251SEN120 | Group: C | Project: TrueKm
# Renders every slide of the deck to docs/presentation/preview/slide-NN.png via Microsoft PowerPoint (PDF export) and pdftoppm.
# Usage: zsh docs/presentation/render_preview.sh   (needs PowerPoint for Mac and poppler: brew install poppler)
D=${0:A:h}
set -- "$D/C_20251SEN120_Patrick_TrueKm_presentation.pptx" "$D/preview"
# export.sh <pptx> <outdir>: PowerPoint -> PDF -> PNG per slide
set -e
C=~/Library/Containers/com.microsoft.Powerpoint/Data/tmp_export
mkdir -p $C; rm -f $C/deck.pptx $C/deck.pdf
cp "$1" $C/deck.pptx
osascript <<OSA
with timeout of 300 seconds
tell application "Microsoft PowerPoint"
  open POSIX file "$C/deck.pptx"
  delay 2
  save active presentation in POSIX file "$C/deck.pdf" as save as PDF
  close active presentation saving no
end tell
end timeout
OSA
mkdir -p "$2"; rm -rf "$2"; mkdir -p "$2"
pdftoppm -png -r 110 $C/deck.pdf "$2/slide"
ls "$2"
