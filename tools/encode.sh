#!/usr/bin/env bash
# render/frames + render/trailer.wav -> trailer/harbin_trailer.mp4 (1920x1080, 30fps, 180초, 100MB 미만)
set -eu; cd "$(dirname "$0")/.."; F=render/frames; n=$(ls $F | grep -c 'jpg$'); [ "$n" -eq 5400 ] || { echo "프레임 부족: $n/5400"; exit 1; }; [ -f render/trailer.wav ] || (cd tools && python3 build_trailer_audio.py); mkdir -p trailer
V="-c:v libx264 -preset medium -b:v 3400k -maxrate 8500k -bufsize 12000k -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -r 30"; IN="-y -loglevel error -framerate 30 -start_number 0 -i $F/%05d.jpg"; VF="scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p"
ffmpeg $IN -vf $VF $V -pass 1 -passlogfile render/x264 -an -f mp4 /dev/null; ffmpeg $IN -i render/trailer.wav -vf $VF $V -pass 2 -passlogfile render/x264 -c:a aac -b:a 192k -ar 48000 -frames:v 5400 -t 180 -movflags +faststart trailer/harbin_trailer.mp4
ffprobe -v error -show_entries format=duration,size:stream=codec_name,width,height,r_frame_rate,nb_frames,duration -of default=nw=1 trailer/harbin_trailer.mp4
