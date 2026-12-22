#!/bin/bash
# Run an apt-get command as root, stopping an attempt that hangs and trying
# again, three times in all:  sudo bash .github/retry.sh apt-get install ...
# On 2026-12-22 the install step hung in three CI runs, in two different jobs.
export DEBIAN_FRONTEND=noninteractive
limit=${RETRY_LIMIT:-180}
mirrors=${APT_MIRRORS:-/etc/apt/apt-mirrors.txt}
for attempt in 1 2 3; do
    timeout -k 10 "$limit" "$@" && exit 0
    echo "attempt $attempt failed or took over ${limit}s (exit $?): $*" >&2
    # an install stopped halfway leaves packages unconfigured
    timeout -k 10 60 dpkg --configure -a
    # the runner's Azure mirror is sometimes too slow to finish: leave it
    sed -i 's/azure\.archive\.ubuntu/archive.ubuntu/' "$mirrors"
done
exit 1
