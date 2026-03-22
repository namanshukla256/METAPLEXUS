#!/bin/bash
# Download and extract the EsViritu virus genome database (v3.2.4)
# Size: ~127 MB compressed, ~400 MB extracted
# Contains 19,925 high-quality virus genome assemblies across 63 taxonomic families

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
DEFAULT_DATA_DIR="$REPO_ROOT/data"
DATA_DIR="${1:-$DEFAULT_DATA_DIR}"
DB_URL="https://zenodo.org/records/17716199/files/esviritu_db_v3.2.4.tar.gz"
EXPECTED_MD5="24d85c1ec3cbffff12e921d2f39c91b2"
INSTALL_ROOT="$DATA_DIR/esviritu_DB"
INSTALL_DIR="$INSTALL_ROOT/v3.2.4"
ARCHIVE_NAME="esviritu_db_v3.2.4.tar.gz"

echo "=== EsViritu Database Setup ==="
echo "Target directory: $DATA_DIR"

mkdir -p "$DATA_DIR"
cd "$DATA_DIR"

if [ -d "$INSTALL_DIR" ]; then
    echo "Database already exists at: $INSTALL_DIR"
    echo "Remove it first if you want to re-download."
    exit 0
fi

echo "Downloading EsViritu database v3.2.4..."
if command -v wget &> /dev/null; then
    wget -q --show-progress "$DB_URL" -O "$ARCHIVE_NAME"
elif command -v curl &> /dev/null; then
    curl -L --progress-bar "$DB_URL" -o "$ARCHIVE_NAME"
else
    echo "ERROR: Neither wget nor curl is installed."
    echo "Install one of them and rerun this script."
    exit 127
fi

echo "Verifying checksum..."
if command -v md5sum &> /dev/null; then
    echo "$EXPECTED_MD5  $ARCHIVE_NAME" | md5sum -c -
elif command -v md5 &> /dev/null; then
    ACTUAL_MD5=$(md5 -q "$ARCHIVE_NAME")
    if [ "$ACTUAL_MD5" != "$EXPECTED_MD5" ]; then
        echo "ERROR: Checksum mismatch! Expected $EXPECTED_MD5, got $ACTUAL_MD5"
        rm -f "$ARCHIVE_NAME"
        exit 1
    fi
    echo "Checksum OK."
else
    echo "WARNING: No md5sum or md5 command found, skipping checksum verification."
fi

echo "Extracting..."
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT
tar -xzf "$ARCHIVE_NAME" -C "$TMP_DIR"

EXTRACTED_DIR="$TMP_DIR/v3.2.4"
if [ ! -d "$EXTRACTED_DIR" ]; then
    echo "ERROR: Expected extracted directory '$EXTRACTED_DIR' was not found."
    exit 1
fi

mkdir -p "$INSTALL_ROOT"
mv "$EXTRACTED_DIR" "$INSTALL_DIR"

echo "Cleaning up..."
rm -f "$ARCHIVE_NAME"
trap - EXIT
rm -rf "$TMP_DIR"

echo ""
echo "EsViritu database installed at: $INSTALL_DIR"
echo ""
echo "Add this to your backend/.env:"
echo "  ESVIRITU_DB_PATH=../data/esviritu_DB/v3.2.4"
