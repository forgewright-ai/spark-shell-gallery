#!/bin/sh
# spark-shell.sh DIR -- spark-shell in DIR at the tag below, whose checks judge every theme here.
# The tag must be the commit named and signed by the release key in tools/allowed-signers, or
# nothing is checked out. Move TAG and COMMIT together, in a pull request of the owner's.
set -eu
TAG=v0.224.4
COMMIT=9249d53166cf8e01b5a25a331c47ee9df1325fc2
dir=$1
signers=$(cd "$(dirname "$0")" && pwd)/allowed-signers
git init -q "$dir"
git -C "$dir" fetch -q --depth 1 https://github.com/forgewright-ai/spark-shell.git "refs/tags/$TAG:refs/tags/$TAG"
[ "$(git -C "$dir" rev-parse "$TAG^{commit}")" = "$COMMIT" ] || { echo "spark-shell $TAG is not the commit pinned here"; exit 1; }
git -C "$dir" -c gpg.format=ssh -c "gpg.ssh.allowedSignersFile=$signers" verify-tag "$TAG" >/dev/null 2>&1 \
    || { echo "spark-shell $TAG is not signed by the release key"; exit 1; }
git -C "$dir" -c advice.detachedHead=false checkout -q "$COMMIT"
