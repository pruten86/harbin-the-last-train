#!/usr/bin/env bash
# 트레일러 전체 렌더링: 작업자 N개가 장면을 나눠 맡고, 마지막에 빠진 프레임을 채운 뒤 MP4로 묶는다.
# 사용: tools/render_all.sh [작업자 수=4] [내부 해상도 배율=1]
set -u; cd "$(dirname "$0")/.."; N=${1:-4}; SC=${2:-1}; F=render/frames; mkdir -p $F render/logs; rm -rf $F/.locks
for i in $(seq 1 $N); do node tools/render_trailer.mjs --pool --scale $SC > render/logs/w$i.log 2>&1 & sleep 1.5; done; wait
for i in 1 2 3; do [ "$(ls $F | grep -c jpg)" -ge 5400 ] && break; node tools/render_trailer.mjs --scale $SC > render/logs/fill$i.log 2>&1; done
tools/encode.sh
