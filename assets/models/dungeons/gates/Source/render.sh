#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
mkdir -p Previews
frames=$(mktemp -d)
for color in Blue Red; do
  blender -b "Blender/${color}Gate.blend" -t 2 -o "$frames/$color" -s 1 -e 240 -a
  for clip in Stable:1:96 Transition:73:96 Unstable:145:96; do
    IFS=: read -r state first count <<<"$clip"
    ffmpeg -v error -y -framerate 24 -start_number "$first" -i "$frames/$color%04d.png" \
      -frames:v "$count" -c:v libx264 -preset fast -crf 15 -pix_fmt yuv420p -movflags +faststart "Previews/${color}${state}.mp4"
  done
done
echo "Raw frames in $frames"
