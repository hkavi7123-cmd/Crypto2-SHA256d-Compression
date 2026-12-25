#!/bin/bash
set -e

# Detect clang or gcc
if command -v clang >/dev/null 2>&1; then
    CC=clang
elif command -v gcc >/dev/null 2>&1; then
    CC=gcc
else
    echo "Error: Neither clang nor gcc found in PATH"
    exit 1
fi

echo "================================================================="
echo "Building with $CC AddressSanitizer + UndefinedBehaviorSanitizer"
echo "Flags: -std=c11 -O2 -mavx2 -msha -Wall -Wextra -Werror -fno-strict-aliasing -fsanitize=address,undefined"
echo "================================================================="

$CC -std=c11 -O2 -mavx2 -msha -Wall -Wextra -Werror -fno-strict-aliasing -fsanitize=address,undefined sha256_scanner.c -o scanner_san -lm -lpthread

echo "Running verification suite under ASan + UBSan..."
./scanner_san --verify
