#!/bin/sh
set -eu
export CGO_ENABLED=0
dir=dist/v0.1.0
mkdir -p "$dir"
for os in darwin linux windows; do
  for arch in amd64 arm64; do
    name="u8rank-v0.1.0-$os-$arch"
    if [ "$os" = windows ]; then name="$name.exe"; fi
    GOOS=$os GOARCH=$arch go build -trimpath -buildvcs=false -ldflags="-s -w" -o "$dir/$name" ./cmd/u8rank
  done
done
(cd "$dir" && shasum -a 256 u8rank-* > SHA256SUMS && shasum -a 256 -c SHA256SUMS)
