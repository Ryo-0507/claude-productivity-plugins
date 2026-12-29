#!/bin/bash
# github-readonly プラグインが初回の起動時に取得するファイルの一覧（URL と sha256）を、次のバージョンで作り直す。
set -euo pipefail

# renovate: datasource=github-releases depName=github/github-mcp-server
SERVER_VERSION="v2.4.2"

SERVER_REPOSITORY="github/github-mcp-server"
RELEASE_URL="https://github.com/$SERVER_REPOSITORY/releases/download/$SERVER_VERSION"
ASSETS_PATH="$(dirname "$0")/../../plugins/github-readonly/bootstrap/assets.txt"

work_dir=$(mktemp -d)
trap 'rm -rf "$work_dir"' EXIT

curl -fsSL -o "$work_dir/checksums.txt" "$RELEASE_URL/github-mcp-server_${SERVER_VERSION#v}_checksums.txt"

verified_line() {
  local platform=$1 archive_name="github-mcp-server_$2" executable=$3 sha256
  curl -fsSL -o "$work_dir/$archive_name" "$RELEASE_URL/$archive_name"
  sha256=$(sha256sum "$work_dir/$archive_name" | cut -d' ' -f1)
  grep -qxF "$sha256  $archive_name" "$work_dir/checksums.txt" ||
    { echo "$archive_name のチェックサムが公式の値と一致しません（取得値: $sha256）" >&2; return 1; }
  gh attestation verify "$work_dir/$archive_name" --repo "$SERVER_REPOSITORY" \
    --signer-workflow "$SERVER_REPOSITORY/.github/workflows/goreleaser.yml" \
    --source-ref "refs/tags/$SERVER_VERSION" >&2
  echo "$platform $RELEASE_URL/$archive_name $sha256 $executable"
}

{
  verified_line Darwin-arm64 Darwin_arm64.tar.gz github-mcp-server
  verified_line Darwin-x86_64 Darwin_x86_64.tar.gz github-mcp-server
  verified_line Linux-x86_64 Linux_x86_64.tar.gz github-mcp-server
  verified_line Windows-AMD64 Windows_x86_64.zip github-mcp-server.exe
  verified_line Windows-ARM64 Windows_arm64.zip github-mcp-server.exe
} > "$work_dir/assets.txt"
mv "$work_dir/assets.txt" "$ASSETS_PATH"
