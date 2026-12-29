#!/bin/bash
# chatwork プラグインが初回の起動時に取得するファイルの一覧（URL と sha256）を、次のバージョンで作り直す。
set -euo pipefail

# renovate: datasource=npm depName=@chatwork/mcp-server
SERVER_VERSION="1.0.0"
# renovate: datasource=node-version depName=node
NODE_VERSION="24.24.0"

SERVER_REPOSITORY="chatwork/chatwork-mcp-server"
REGISTRY="https://registry.npmjs.org"
SERVER_URL="$REGISTRY/@chatwork/mcp-server/-/mcp-server-$SERVER_VERSION.tgz"
NODE_URL="https://nodejs.org/dist/v$NODE_VERSION"
ASSETS_PATH="$(dirname "$0")/../../plugins/chatwork/bootstrap/assets.txt"

work_dir=$(mktemp -d)
trap 'rm -rf "$work_dir"' EXIT

curl -fsSL -o "$work_dir/server.tgz" "$SERVER_URL"
curl -fsSL "$REGISTRY/-/npm/v1/attestations/@chatwork%2fmcp-server@$SERVER_VERSION" |
  jq -e '.attestations[] | select(.predicateType == "https://slsa.dev/provenance/v1") | .bundle' > "$work_dir/bundle.json"
gh attestation verify "$work_dir/server.tgz" --bundle "$work_dir/bundle.json" --digest-alg sha512 \
  --repo "$SERVER_REPOSITORY" --signer-workflow "$SERVER_REPOSITORY/.github/workflows/deploy.yaml" \
  --source-ref "refs/tags/$SERVER_VERSION"
curl -fsSL -o "$work_dir/checksums.txt" "$NODE_URL/SHASUMS256.txt"

node_line() {
  local platform=$1 archive_name="node-v$NODE_VERSION-$2" executable=$3 sha256
  sha256=$(grep "  $archive_name$" "$work_dir/checksums.txt" | cut -d' ' -f1)
  echo "$platform $NODE_URL/$archive_name $sha256 ${archive_name%$4}/$executable"
}

{
  echo "chatwork-mcp-server $SERVER_URL $(sha256sum "$work_dir/server.tgz" | cut -d' ' -f1) package/dist/index.js"
  node_line Darwin-arm64 darwin-arm64.tar.gz bin/node .tar.gz
  node_line Darwin-x86_64 darwin-x64.tar.gz bin/node .tar.gz
  node_line Windows-AMD64 win-x64.zip node.exe .zip
  node_line Windows-ARM64 win-arm64.zip node.exe .zip
  # クラウドセッションには Node.js が入っているため、取得せずに使う
  echo "Linux-x86_64 - - node"
} > "$work_dir/assets.txt"
mv "$work_dir/assets.txt" "$ASSETS_PATH"
