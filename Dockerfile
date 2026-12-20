# Terminal server for The Forgotten Island.
# ttyd serves a browser terminal (xterm.js) and gives every browser
# connection its own real terminal running server/launch.py.
FROM python:3.12-slim

# Debian (trixie, the base of python:3.12-slim) has no ttyd package, so use
# ttyd's official release binary: pinned version, picked by architecture
# (Fly builds amd64; an Apple Silicon Mac builds arm64), checked against the
# SHA-256 listed in that release's SHA256SUMS.
ARG TTYD_VERSION=1.7.7
ARG TARGETARCH
RUN set -eu; \
    case "$TARGETARCH" in \
      amd64) bin=ttyd.x86_64;  sum=8a217c968aba172e0dbf3f34447218dc015bc4d5e59bf51db2f2cd12b7be4f55 ;; \
      arm64) bin=ttyd.aarch64; sum=b38acadd89d1d396a0f5649aa52c539edbad07f4bc7348b27b4f4b7219dd4165 ;; \
      *) echo "No ttyd binary for architecture: $TARGETARCH" >&2; exit 1 ;; \
    esac; \
    python3 -c 'import sys, urllib.request; urllib.request.urlretrieve(sys.argv[1], sys.argv[2])' \
      "https://github.com/tsl0922/ttyd/releases/download/${TTYD_VERSION}/${bin}" /usr/local/bin/ttyd; \
    echo "${sum}  /usr/local/bin/ttyd" | sha256sum -c -; \
    chmod 755 /usr/local/bin/ttyd

# Game processes run as an unprivileged user who can't write to /app.
RUN useradd --create-home player
WORKDIR /app
COPY . /app
RUN chmod -R a+rX /app
USER player

EXPOSE 8080
CMD ["ttyd", "-p", "8080", "-W", "-a", "-O", "-m", "10", \
     "-t", "disableLeaveAlert=true", "-t", "disableReconnect=true", \
     "-t", "fontSize=14", "-t", "titleFixed=The Forgotten Island", \
     "python3", "/app/server/launch.py"]
