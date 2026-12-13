#!/bin/sh
# judge.sh FILE SPARK_SHELL OUT -- a theme file, NAME.spark-theme, judged in a container with no
# network, a read-only root, no privilege and limits on time, memory and processes, as the user
# who runs this script, so what it leaves in OUT is that user's to read and remove. SPARK_SHELL
# is a checkout of spark-shell at a signed tag; OUT receives what tools/inside.sh leaves.
# Prints "pass", or "decline" and why, and exits 0 or 1. A judge that does not finish declines.
set -eu
# python 3.13 on Debian 12, with ImageMagick: pinned, bump the digest with a point release
IMAGE=python:3.13-bookworm@sha256:24350ce1cdf71fde4eb3d42047cb2e822b461d9ec32308138e0fec7d450c4135
file=$1 spark_shell=$2 out=$3
name=$(basename "$file" .spark-theme)
case $name in [a-z]*) ;; *) echo "decline a theme's name is lowercase letters, digits and -"; exit 1 ;; esac
case $name in *[!a-z0-9-]*) echo "decline a theme's name is lowercase letters, digits and -"; exit 1 ;; esac
tools=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$out"
timeout 300 docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges \
    --user "$(id -u):$(id -g)" --memory 3g --memory-swap 3g --pids-limit 256 --cpus 2 --tmpfs /tmp:rw,size=1g,mode=1777 \
    -v "$(cd "$(dirname "$file")" && pwd)/$name.spark-theme:/in/$name.spark-theme:ro" \
    -v "$(cd "$spark_shell" && pwd):/ss:ro" -v "$tools:/tools:ro" -v "$(cd "$out" && pwd):/out" \
    "$IMAGE" sh /tools/inside.sh "$name" >/dev/null 2>&1 || :
case $(cat "$out/verdict" 2>/dev/null || :) in
    pass) echo pass ;;
    decline) echo "decline $(tr -cd 'A-Za-z0-9 .,:_-' < "$out/reason" | cut -c1-200)"; exit 1 ;;
    *) echo "decline the check did not finish"; exit 1 ;;
esac
