# Haptic Shoulder (SHULDRD), ICRA 2025: checks of the recordings and the firmware, without the device.
#
#   docker build -t haptic-shoulder .
#   docker run --rm haptic-shoulder
#   docker run --rm -v "$PWD/out:/out" -e OUT_DIR=/out haptic-shoulder    # keeps the figures (out/ must be writable)
#   docker run --rm haptic-shoulder bash /shoulder/docker/extra_checks.sh  # lower limit and damping, simulated
#
# The demo runs matlab/fts_tester.m in GNU Octave on the bundled recordings, compiles main/ for the PC with a small
# stand-in for the Arduino functions (docker/sim), and compiles main/ for the Arduino Mega 2560 with arduino-cli.
# CPU only; no hardware and no MATLAB.
FROM ubuntu:24.04

RUN apt-get -o Acquire::Retries=5 update \
 && DEBIAN_FRONTEND=noninteractive apt-get -o Acquire::Retries=5 install -y --no-install-recommends \
      ca-certificates curl fonts-freefont-otf g++ ghostscript gnuplot-nox octave octave-signal python3-matplotlib python3-scipy \
 && rm -rf /var/lib/apt/lists/*

ARG ARDUINO_CLI=1.6.1
RUN curl -fsSL --retry 8 --retry-all-errors -o /tmp/cli.tar.gz \
      "https://github.com/arduino/arduino-cli/releases/download/v${ARDUINO_CLI}/arduino-cli_${ARDUINO_CLI}_Linux_64bit.tar.gz" \
 && tar -xzf /tmp/cli.tar.gz -C /usr/local/bin arduino-cli \
 && rm /tmp/cli.tar.gz

RUN useradd -m demo
USER demo
RUN for i in 1 2 3 4 5; do arduino-cli core update-index && arduino-cli core install arduino:avr@1.8.6 && exit 0; sleep 5; done; exit 1

USER root
COPY main /shoulder/main
COPY matlab /shoulder/matlab
COPY math_functions/crossProduct.cpp /shoulder/math_functions/
COPY docker /shoulder/docker
RUN mkdir -p /opt/sim && /shoulder/docker/build_sim.sh /shoulder /opt/sim

USER demo
WORKDIR /home/demo
CMD ["python3", "/shoulder/docker/run_demo.py"]
