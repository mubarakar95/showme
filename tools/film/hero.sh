# sh tools/film/hero.sh OUT: the frames of hero.cjs as the films and pictures of the front page
set -e
for s in wide small; do
  to="web/site/media/hero$([ $s = small ] && echo -small || true)"
  ffmpeg -v error -y -framerate 24 -pattern_type glob -i "$1/$s/*.jpg" -c:v libx264 -preset slow -crf "${CRF:-25}" -pix_fmt yuv420p -movflags +faststart -an "$to.mp4"
  ffmpeg -v error -y -i "$1/$s/0_062.jpg" -q:v 5 "$to.jpg"
done
