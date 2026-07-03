# 1. Start from the minimal Debian-based Python image to reduce baseline attack surface
FROM python:3.11-slim

# 2. Aggressively purge package managers, downloaders, and shells via apt
# We append '|| true' because if a package isn't present, apt exits with a non-zero code and breaks the build.
RUN apt-get remove --purge -y apt curl wget bash dash sh || true

# 3. Purge Python's package manager so LLM-generated code cannot install external payloads
RUN pip uninstall -y pip setuptools wheel || true

# 4. Create a non-root user group (GID 65534 corresponds to 'nogroup' / 'nobody' in POSIX systems)
RUN groupadd -g 65534 nobody-group || true

# 5. Forcefully delete shell and networking binaries just in case apt left residual symlinks or files behind
RUN rm -f /bin/sh /bin/bash /usr/bin/curl /usr/bin/wget || true

# 6. Set the working directory to /tmp. In Unit 13, this will be mounted as a size-limited tmpfs RAM-disk.
WORKDIR /tmp

# 7. Drop privileges from root (UID 0) to UID 65534. Any code running after this point has zero host/OS permissions.
USER 65534

# 8. Set the default startup command using Exec Form (JSON array) so Docker doesn't try to wrap it in /bin/sh
CMD ["python3"]