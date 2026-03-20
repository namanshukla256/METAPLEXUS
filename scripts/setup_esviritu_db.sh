#!/bin/bash
# Download and extract the EsViritu virus genome database (v3.2.4)
# Size: ~127 MB compressed, ~400 MB extracted
# Contains 19,925 high-quality virus genome assemblies across 63 taxonomic families

set -euo pipefail

DATA_DIR="${1:-../data}"
DB_URL="https://zenodo.org/records/17716199/files/esviritu_db_v3.2.4.tar.gz"
EXPECTED_MD5="24d85c1ec3cbffff12e921d2f39c91b2"

echo "=== EsViritu Database Setup ==="
echo "Target directory: $DATA_DIR"

mkdir -p "$DATA_DIR"
cd "$DATA_DIR"

if [ -d "esviritu_DB/v3.2.4" ]; then
    echo "Database already exists at: $DATA_DIR/esviritu_DB/v3.2.4"
    echo "Remove it first if you want to re-download."
    exit 0
fi

echo "Downloading EsViritu database v3.2.4..."
if command -v wget &> /dev/null; then
    wget -q --show-progress "$DB_URL" -O esviritu_db_v3.2.4.tar.gz
elif command -v curl &> /dev/null; then
    curl -L --progress-bar "$DB_URL" -o esviritu_db_v3.2.4.tar.gz
else
    echo "ERROR: Neither wget nor curl is installed."
    echo "Install one of them and rerun this script."
    exit 127
fi

echo "Verifying checksum..."
if command -v md5sum &> /dev/null; then
    echo "$EXPECTED_MD5  esviritu_db_v3.2.4.tar.gz" | md5sum -c -
elif command -v md5 &> /dev/null; then
    ACTUAL_MD5=$(md5 -q esviritu_db_v3.2.4.tar.gz)
    if [ "$ACTUAL_MD5" != "$EXPECTED_MD5" ]; then
        echo "ERROR: Checksum mismatch! Expected $EXPECTED_MD5, got $ACTUAL_MD5"
        rm -f esviritu_db_v3.2.4.tar.gz
        exit 1
    fi
    echo "Checksum OK."
else
    echo "WARNING: No md5sum or md5 command found, skipping checksum verification."
fi

echo "Extracting..."
tar -xzf esviritu_db_v3.2.4.tar.gz

echo "Cleaning up..."
rm -f esviritu_db_v3.2.4.tar.gz

echo ""
echo "EsViritu database installed at: $DATA_DIR/esviritu_DB/v3.2.4"
echo ""
echo "Add this to your backend/.env:"
echo "  ESVIRITU_DB_PATH=$DATA_DIR/esviritu_DB/v3.2.4"
