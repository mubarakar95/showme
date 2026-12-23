#!/bin/bash
# Joins the recorded scenes into docs/demo.mp4 and the moving picture at the top of the README:
#   tools/film/make.sh <folder with a folder of pictures per scene>
set -e
docs="$(cd "$(dirname "$0")/../../docs" && pwd)"; cd "$1"
true > list.txt; for s in homework tap pancake laces phone how results end; do for f in $s/*.jpg; do echo "file '$f'"; done >> list.txt; done
ffmpeg -v error -y -r 30 -f concat -safe 0 -i list.txt -c:v libx264 -preset slow -crf 23 -pix_fmt yuv420p -r 30 -movflags +faststart "$docs/demo.mp4"
ffmpeg -v error -y -ss 5.4 -t 9.4 -i "$docs/demo.mp4" -ss 23 -t 7 -i "$docs/demo.mp4" -filter_complex "[0][1]concat=n=2:v=1,fps=12,scale=960:-2:flags=lanczos" -c:v libwebp -q:v 62 -loop 0 -compression_level 6 "$docs/img/demo.webp"
