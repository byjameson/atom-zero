#!/usr/bin/env bash
set -eu
head -c 400 /dev/zero > a.txt
head -c 300 /dev/zero > b.txt
head -c 200 /dev/zero > c.txt
head -c 100 /dev/zero > d.txt
