#!/bin/sh
# Run after coldplug, before mounting root; the name is retained for installed layouts.
if [ -r /lib/dracut-lib.sh ]; then . /lib/dracut-lib.sh; else . /usr/lib/dracut-lib.sh; fi
. /usr/lib/zenbook-a16/dsp-policy.sh

msg() { info "$*"; }
a16_emergency() {
    warn "$1"
    warn 'A16 DSP startup stopped before root mount; reboot and add zenbook.a16.dsp=off to the kernel line (e in GRUB).'
    # A hook subprocess must never return to the root-mount sequence.
    while :; do /bin/sh -i </dev/console >/dev/console 2>&1; done
}
run_hook
