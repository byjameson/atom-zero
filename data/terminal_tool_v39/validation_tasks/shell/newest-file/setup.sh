#!/usr/bin/env bash
set -eu
rm -f old.txt middle.txt newest.txt
printf 'o\n' > old.txt
touch -t 202001010000 old.txt
printf 'm\n' > middle.txt
touch -t 202101010000 middle.txt
printf 'n\n' > newest.txt
touch -t 202201010000 newest.txt
