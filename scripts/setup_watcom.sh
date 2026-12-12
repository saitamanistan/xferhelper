#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
WATCOM_DIR="${ROOT_DIR}/.tools/watcom"
WCL_BIN="${WATCOM_DIR}/binl64/wcl"

if [ -x "${WCL_BIN}" ]; then
    echo "Open Watcom already installed at ${WATCOM_DIR}"
    exit 0
fi

URL="https://github.com/open-watcom/open-watcom-v2/releases/download/Current-build/ow-snapshot.tar.xz"
ARCHIVE="${WATCOM_DIR}/ow-snapshot.tar.xz"

mkdir -p "${WATCOM_DIR}"
echo "Downloading Open Watcom V2 snapshot..."
curl -fL --progress-bar "${URL}" -o "${ARCHIVE}"

echo "Extracting to ${WATCOM_DIR}..."
tar -xf "${ARCHIVE}" -C "${WATCOM_DIR}"
rm -f "${ARCHIVE}"

if [ ! -x "${WCL_BIN}" ]; then
    echo "Error: ${WCL_BIN} not found after extraction" >&2
    exit 1
fi

echo "Installed Open Watcom V2 to ${WATCOM_DIR}"
