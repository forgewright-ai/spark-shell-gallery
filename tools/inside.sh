#!/bin/sh
# inside.sh NAME -- the judge, in its container: no network, and nothing of a submission runs.
# /in/NAME.spark-theme is judged by spark-shell's own check (/ss, a signed tag), unpacked by
# spark-shell's reader, held to a published theme's limits, and each picture is drawn whole.
# It leaves /out/verdict (pass or decline), /out/reason (why, one line), /out/contrast (the
# text's and the accent's, on the ground) and /out/NAME (the checked files).
set -eu
name=$1
file=/in/$name.spark-theme
folder=/out/$name
export HOME=/tmp/home TMPDIR=/tmp MAGICK_TMPDIR=/tmp
mkdir -p "$HOME"

decline() {   # decline WHY -- the verdict and its reason, and the judge is done
    echo decline > /out/verdict
    printf '%s\n' "$1" | cut -c1-200 > /out/reason
    exit 0
}

drawn_whole() {   # drawn_whole PICTURE -> 0 when a decoder draws all of it, at the size its header says
    header=$(python3 -I /ss/lib/look.py picture "$1") || return 1   # "png WIDTH HEIGHT"
    drawn=$(timeout 60 convert -limit time 60 -regard-warnings "${header%% *}:$1" -format '%w %h' info: 2>/dev/null) || return 1
    [ "$drawn" = "${header#* }" ]
}

said=$(sh /ss/spark-shell theme check "$file" 2>&1) || decline "$(printf '%s\n' "$said" | tail -1 | sed 's/^spark-shell theme: //')"
inside=$(python3 -I /ss/lib/look.py unpack "$file" /out 2>&1) || decline "$inside"
[ "$inside" = "$name" ] || decline "the file is named $name and the theme in it is not: one name for both"
said=$(python3 -I /tools/submission.py stills "$folder" "$name") || decline "$said"
for picture in "$folder"/*.png "$folder"/*.jpg "$folder"/*.jpeg; do
    [ -e "$picture" ] || continue
    drawn_whole "$picture" || decline "its ${picture##*/} could not be drawn whole at the size it says"
done
python3 -I /tools/submission.py contrast "$folder" > /out/contrast
echo pass > /out/verdict
