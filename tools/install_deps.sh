#!/usr/bin/env bash
# ffmpeg (with ffprobe) and the Noto CJK fonts of the frames (news/render.py reads
# /usr/share/fonts/opentype/noto/Noto{Sans,Serif}CJK-{Regular,Bold}.ttc) on a GitHub runner.
#
# Cinema v8.0: Checks ffmpeg and Noto CJK INDEPENDENTLY (fixing the ubuntu-24.04 dead-code bug where
# missing preinstalled ffmpeg bypassed ~/.cache/noto-cjk and forced cold apt-get on 100% of runs),
# caches static ffmpeg+ffprobe (~35 MB) alongside Noto CJK (~65 MB), and skips redundant `fc-cache -f`
# because all active renderers load the .ttc files by direct path.
#
# bash tools/install_deps.sh      (needs sudo and curl; exits 1 when neither way worked)
set -uo pipefail

FONTS=/usr/share/fonts/opentype/noto
FFMPEG_URLS=(
  "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-linux64-gpl.tar.xz"
  "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-n7.1-latest-linux64-gpl-7.1.tar.xz"
  "https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz"
)
NOTO=https://github.com/notofonts/noto-cjk/raw/main
APT_TIMEOUTS=(-o Acquire::Retries=2 -o Acquire::http::Timeout=20)
NOTO_CACHE="${NOTO_CACHE_DIR:-$HOME/.cache/noto-cjk}"
FFMPEG_CACHE="${FFMPEG_CACHE_DIR:-$HOME/.cache/ffmpeg-static}"

ffmpeg_ready() {
  ffmpeg -hide_banner -version >/dev/null 2>&1 && ffprobe -hide_banner -version >/dev/null 2>&1
}

fonts_ready() {
  local family weight file
  for family in Sans Serif; do
    for weight in Regular Bold; do
      file=$FONTS/Noto${family}CJK-$weight.ttc
      [[ -s $file && $(stat -c %s "$file") -gt 1000000 ]] || return 1
    done
  done
}

ready() {
  ffmpeg_ready && fonts_ready
}

ffmpeg_from_cache() {
  [[ -s "$FFMPEG_CACHE/ffmpeg" && -s "$FFMPEG_CACHE/ffprobe" ]] || return 1
  sudo install -m 755 "$FFMPEG_CACHE/ffmpeg" "$FFMPEG_CACHE/ffprobe" /usr/local/bin/ || return 1
  hash -r
  ffmpeg_ready
}

save_ffmpeg_cache() {
  local bf bp
  bf=$(command -v ffmpeg 2>/dev/null || true)
  bp=$(command -v ffprobe 2>/dev/null || true)
  [[ -n "$bf" && -n "$bp" ]] || return 0
  # Only cache self-contained static binaries (avoid caching dynamic apt ffmpeg missing shared libs)
  if [[ "$bf" == "/usr/local/bin/ffmpeg" ]]; then
    mkdir -p "$FFMPEG_CACHE" 2>/dev/null || return 0
    [[ -s "$FFMPEG_CACHE/ffmpeg" ]] || cp -f "$bf" "$FFMPEG_CACHE/ffmpeg" 2>/dev/null || true
    [[ -s "$FFMPEG_CACHE/ffprobe" ]] || cp -f "$bp" "$FFMPEG_CACHE/ffprobe" 2>/dev/null || true
  fi
}

fonts_from_cache() {
  local family weight src
  [[ -d "$NOTO_CACHE" ]] || return 1
  sudo mkdir -p "$FONTS"
  for family in Sans Serif; do
    for weight in Regular Bold; do
      src="$NOTO_CACHE/Noto${family}CJK-$weight.ttc"
      [[ -s "$src" && $(stat -c %s "$src") -gt 1000000 ]] || return 1
      sudo ln -sf "$src" "$FONTS/Noto${family}CJK-$weight.ttc"
    done
  done
  fonts_ready
}

fonts_from_github() {
  local family weight pids=() ok=0
  sudo mkdir -p "$FONTS"
  mkdir -p "$NOTO_CACHE"
  for family in Sans Serif; do
    for weight in Regular Bold; do
      [[ -s $FONTS/Noto${family}CJK-$weight.ttc && $(stat -c %s "$FONTS/Noto${family}CJK-$weight.ttc") -gt 1000000 ]] && continue
      if [[ -s "$NOTO_CACHE/Noto${family}CJK-$weight.ttc" && $(stat -c %s "$NOTO_CACHE/Noto${family}CJK-$weight.ttc") -gt 1000000 ]]; then
        sudo ln -sf "$NOTO_CACHE/Noto${family}CJK-$weight.ttc" "$FONTS/Noto${family}CJK-$weight.ttc"
        continue
      fi
      (
        tmp_font=$(mktemp)
        if curl -fsSL --retry 3 --max-time 180 -o "$tmp_font" "$NOTO/$family/OTC/Noto${family}CJK-$weight.ttc" \
            && [[ $(stat -c %s "$tmp_font") -gt 1000000 ]]; then
          mv -f "$tmp_font" "$NOTO_CACHE/Noto${family}CJK-$weight.ttc"
          sudo ln -sf "$NOTO_CACHE/Noto${family}CJK-$weight.ttc" "$FONTS/Noto${family}CJK-$weight.ttc"
          exit 0
        fi
        rm -f "$tmp_font"
        exit 1
      ) &
      pids+=($!)
    done
  done
  for pid in "${pids[@]}"; do
    wait "$pid" || ok=1
  done
  [[ $ok == 0 ]] || return 1
  fonts_ready
}

ffmpeg_from_github() {
  local tmp url bin_ffmpeg bin_ffprobe
  for url in "${FFMPEG_URLS[@]}"; do
    tmp=$(mktemp -d)
    if curl -fsSL --retry 2 --max-time 240 -o "$tmp/ffmpeg.tar.xz" "$url" && tar -xJf "$tmp/ffmpeg.tar.xz" -C "$tmp"; then
      bin_ffmpeg=$(find "$tmp" -type f -name ffmpeg -perm -u+x | head -1)
      bin_ffprobe=$(find "$tmp" -type f -name ffprobe -perm -u+x | head -1)
      if [[ -n "$bin_ffmpeg" && -n "$bin_ffprobe" ]]; then
        sudo install -m 755 "$bin_ffmpeg" "$bin_ffprobe" /usr/local/bin/
        rm -rf "$tmp"
        hash -r
        if ffmpeg_ready; then
          save_ffmpeg_cache
          return 0
        fi
      fi
    fi
    rm -rf "$tmp"
    echo "::warning::ffmpeg fallback URL failed, trying next mirror: $url"
  done
  return 1
}

from_apt() {
  local pkgs=()
  ffmpeg_ready || pkgs+=(ffmpeg)
  fonts_ready || pkgs+=(fonts-noto-cjk)
  [[ ${#pkgs[@]} -eq 0 ]] && return 0
  timeout 90 sudo apt-get update -qq "${APT_TIMEOUTS[@]}" \
    && timeout 240 sudo apt-get install -y -qq "${APT_TIMEOUTS[@]}" "${pkgs[@]}"
}

save_fonts_cache() {
  local family weight
  mkdir -p "$NOTO_CACHE" 2>/dev/null || return 0
  for family in Sans Serif; do
    for weight in Regular Bold; do
      [[ -s "$NOTO_CACHE/Noto${family}CJK-$weight.ttc" ]] || cp -f "$FONTS/Noto${family}CJK-$weight.ttc" "$NOTO_CACHE/" 2>/dev/null || true
    done
  done
}

# Fast path: check ffmpeg & Noto CJK independently via caches/direct mirrors BEFORE ever touching apt-get!
ready && { save_fonts_cache; save_ffmpeg_cache; exit 0; }

if ! ffmpeg_ready; then
  ffmpeg_from_cache || ffmpeg_from_github || true
fi
if ! fonts_ready; then
  fonts_from_cache || fonts_from_github || true
fi

if ready; then
  save_fonts_cache
  save_ffmpeg_cache
  echo "ffmpeg and Noto CJK fonts ready (cached/fast path)"
  exit 0
fi

# Fallback to apt only for whichever piece is still missing
if from_apt && ready; then
  save_fonts_cache
  echo "ffmpeg and Noto CJK fonts ready (apt fallback)"
  exit 0
fi

echo "::error::no ffmpeg, no ffprobe or no Noto CJK fonts: neither cache, direct mirrors, nor apt worked"
exit 1
