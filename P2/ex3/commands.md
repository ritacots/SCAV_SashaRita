# Exercise 3 - environment and commands

- FFmpeg: `ffmpeg version 9.0.2-full_build-www.gyan.dev Copyright (c) 2000-2026 the FFmpeg developers`
- CPU: 13th Gen Intel(R) Core(TM) i7-1355U (12 logical processors)
- OS: Windows-10-10.0.26300-SP0
- Python: 3.11.9
- VMAF model: `vmaf_v0.6.1` (libvmaf default)
- Input: `P2/videos/bbb_1080_20s.mp4`, target 2000 kbit/s, no audio
- 3 timed rounds (VP8, VP9, H.265, AV1, then again), one encode at a time, laptop plugged in, Docker containers stopped.
- Commands run in `P2/videos/ex3/`. Each encode command was run 3 times; it is listed once.

## Encoder settings

- VP8: `-c:v libvpx -deadline good -cpu-used 1`
- VP9: `-c:v libvpx-vp9 -deadline good -cpu-used 1 -row-mt 1`
- H.265: `-c:v libx265 -preset medium -tag:v hvc1`
- AV1: `-c:v libsvtav1 -preset 6`

## Commands

```
ffmpeg -hide_banner -version
ffprobe -v error -select_streams v:0 -count_packets -show_entries stream=codec_name,width,height,pix_fmt,avg_frame_rate,nb_read_packets -of json 'C:\Users\rtcot\Desktop\upf 2026-2027\1r trimestre\Sistemes de Codificació d'"'"'Audio i Vídeo\SCAV_SashaRita\P2\videos\bbb_1080_20s.mp4'
ffprobe -v error -select_streams v:0 -show_entries packet=size -of csv=p=0 'C:\Users\rtcot\Desktop\upf 2026-2027\1r trimestre\Sistemes de Codificació d'"'"'Audio i Vídeo\SCAV_SashaRita\P2\videos\bbb_1080_20s.mp4'
ffmpeg -hide_banner -loglevel error -nostdin -y -i 'C:\Users\rtcot\Desktop\upf 2026-2027\1r trimestre\Sistemes de Codificació d'"'"'Audio i Vídeo\SCAV_SashaRita\P2\videos\bbb_1080_20s.mp4' -an -pix_fmt yuv420p -c:v libvpx -deadline good -cpu-used 1 -b:v 2000k -pass 1 -passlogfile vp8_pass -f null -
ffmpeg -hide_banner -loglevel error -nostdin -y -i 'C:\Users\rtcot\Desktop\upf 2026-2027\1r trimestre\Sistemes de Codificació d'"'"'Audio i Vídeo\SCAV_SashaRita\P2\videos\bbb_1080_20s.mp4' -an -pix_fmt yuv420p -c:v libvpx -deadline good -cpu-used 1 -b:v 2000k -pass 2 -passlogfile vp8_pass vp8_2000k.webm
ffmpeg -hide_banner -loglevel error -nostdin -y -i 'C:\Users\rtcot\Desktop\upf 2026-2027\1r trimestre\Sistemes de Codificació d'"'"'Audio i Vídeo\SCAV_SashaRita\P2\videos\bbb_1080_20s.mp4' -an -pix_fmt yuv420p -c:v libvpx-vp9 -deadline good -cpu-used 1 -row-mt 1 -b:v 2000k -pass 1 -passlogfile vp9_pass -f null -
ffmpeg -hide_banner -loglevel error -nostdin -y -i 'C:\Users\rtcot\Desktop\upf 2026-2027\1r trimestre\Sistemes de Codificació d'"'"'Audio i Vídeo\SCAV_SashaRita\P2\videos\bbb_1080_20s.mp4' -an -pix_fmt yuv420p -c:v libvpx-vp9 -deadline good -cpu-used 1 -row-mt 1 -b:v 2000k -pass 2 -passlogfile vp9_pass vp9_2000k.webm
ffmpeg -hide_banner -loglevel error -nostdin -y -i 'C:\Users\rtcot\Desktop\upf 2026-2027\1r trimestre\Sistemes de Codificació d'"'"'Audio i Vídeo\SCAV_SashaRita\P2\videos\bbb_1080_20s.mp4' -an -pix_fmt yuv420p -c:v libx265 -preset medium -tag:v hvc1 -b:v 2000k -pass 1 -passlogfile h265_pass -x265-stats h265_pass.log -f null -
ffmpeg -hide_banner -loglevel error -nostdin -y -i 'C:\Users\rtcot\Desktop\upf 2026-2027\1r trimestre\Sistemes de Codificació d'"'"'Audio i Vídeo\SCAV_SashaRita\P2\videos\bbb_1080_20s.mp4' -an -pix_fmt yuv420p -c:v libx265 -preset medium -tag:v hvc1 -b:v 2000k -pass 2 -passlogfile h265_pass -x265-stats h265_pass.log h265_2000k.mp4
ffmpeg -hide_banner -loglevel error -nostdin -y -i 'C:\Users\rtcot\Desktop\upf 2026-2027\1r trimestre\Sistemes de Codificació d'"'"'Audio i Vídeo\SCAV_SashaRita\P2\videos\bbb_1080_20s.mp4' -an -pix_fmt yuv420p -c:v libsvtav1 -preset 6 -b:v 2000k -pass 1 -passlogfile av1_pass -f null -
ffmpeg -hide_banner -loglevel error -nostdin -y -i 'C:\Users\rtcot\Desktop\upf 2026-2027\1r trimestre\Sistemes de Codificació d'"'"'Audio i Vídeo\SCAV_SashaRita\P2\videos\bbb_1080_20s.mp4' -an -pix_fmt yuv420p -c:v libsvtav1 -preset 6 -b:v 2000k -pass 2 -passlogfile av1_pass av1_2000k.mp4
ffprobe -v error -select_streams v:0 -count_packets -show_entries stream=codec_name,width,height,pix_fmt,avg_frame_rate,nb_read_packets -of json 'C:\Users\rtcot\Desktop\upf 2026-2027\1r trimestre\Sistemes de Codificació d'"'"'Audio i Vídeo\SCAV_SashaRita\P2\videos\ex3\vp8_2000k.webm'
ffprobe -v error -select_streams v:0 -show_entries packet=size -of csv=p=0 'C:\Users\rtcot\Desktop\upf 2026-2027\1r trimestre\Sistemes de Codificació d'"'"'Audio i Vídeo\SCAV_SashaRita\P2\videos\ex3\vp8_2000k.webm'
ffmpeg -hide_banner -loglevel error -nostdin -i vp8_2000k.webm -i 'C:\Users\rtcot\Desktop\upf 2026-2027\1r trimestre\Sistemes de Codificació d'"'"'Audio i Vídeo\SCAV_SashaRita\P2\videos\bbb_1080_20s.mp4' -lavfi '[0:v]settb=1/24,setpts=N[dist];[1:v]settb=1/24,setpts=N[ref];[dist][ref]libvmaf=log_fmt=json:log_path=vmaf_vp8.json:n_threads=12' -f null -
ffprobe -v error -select_streams v:0 -count_packets -show_entries stream=codec_name,width,height,pix_fmt,avg_frame_rate,nb_read_packets -of json 'C:\Users\rtcot\Desktop\upf 2026-2027\1r trimestre\Sistemes de Codificació d'"'"'Audio i Vídeo\SCAV_SashaRita\P2\videos\ex3\vp9_2000k.webm'
ffprobe -v error -select_streams v:0 -show_entries packet=size -of csv=p=0 'C:\Users\rtcot\Desktop\upf 2026-2027\1r trimestre\Sistemes de Codificació d'"'"'Audio i Vídeo\SCAV_SashaRita\P2\videos\ex3\vp9_2000k.webm'
ffmpeg -hide_banner -loglevel error -nostdin -i vp9_2000k.webm -i 'C:\Users\rtcot\Desktop\upf 2026-2027\1r trimestre\Sistemes de Codificació d'"'"'Audio i Vídeo\SCAV_SashaRita\P2\videos\bbb_1080_20s.mp4' -lavfi '[0:v]settb=1/24,setpts=N[dist];[1:v]settb=1/24,setpts=N[ref];[dist][ref]libvmaf=log_fmt=json:log_path=vmaf_vp9.json:n_threads=12' -f null -
ffprobe -v error -select_streams v:0 -count_packets -show_entries stream=codec_name,width,height,pix_fmt,avg_frame_rate,nb_read_packets -of json 'C:\Users\rtcot\Desktop\upf 2026-2027\1r trimestre\Sistemes de Codificació d'"'"'Audio i Vídeo\SCAV_SashaRita\P2\videos\ex3\h265_2000k.mp4'
ffprobe -v error -select_streams v:0 -show_entries packet=size -of csv=p=0 'C:\Users\rtcot\Desktop\upf 2026-2027\1r trimestre\Sistemes de Codificació d'"'"'Audio i Vídeo\SCAV_SashaRita\P2\videos\ex3\h265_2000k.mp4'
ffmpeg -hide_banner -loglevel error -nostdin -i h265_2000k.mp4 -i 'C:\Users\rtcot\Desktop\upf 2026-2027\1r trimestre\Sistemes de Codificació d'"'"'Audio i Vídeo\SCAV_SashaRita\P2\videos\bbb_1080_20s.mp4' -lavfi '[0:v]settb=1/24,setpts=N[dist];[1:v]settb=1/24,setpts=N[ref];[dist][ref]libvmaf=log_fmt=json:log_path=vmaf_h265.json:n_threads=12' -f null -
ffprobe -v error -select_streams v:0 -count_packets -show_entries stream=codec_name,width,height,pix_fmt,avg_frame_rate,nb_read_packets -of json 'C:\Users\rtcot\Desktop\upf 2026-2027\1r trimestre\Sistemes de Codificació d'"'"'Audio i Vídeo\SCAV_SashaRita\P2\videos\ex3\av1_2000k.mp4'
ffprobe -v error -select_streams v:0 -show_entries packet=size -of csv=p=0 'C:\Users\rtcot\Desktop\upf 2026-2027\1r trimestre\Sistemes de Codificació d'"'"'Audio i Vídeo\SCAV_SashaRita\P2\videos\ex3\av1_2000k.mp4'
ffmpeg -hide_banner -loglevel error -nostdin -i av1_2000k.mp4 -i 'C:\Users\rtcot\Desktop\upf 2026-2027\1r trimestre\Sistemes de Codificació d'"'"'Audio i Vídeo\SCAV_SashaRita\P2\videos\bbb_1080_20s.mp4' -lavfi '[0:v]settb=1/24,setpts=N[dist];[1:v]settb=1/24,setpts=N[ref];[dist][ref]libvmaf=log_fmt=json:log_path=vmaf_av1.json:n_threads=12' -f null -
```
