#!/bin/sh
# Run contracts through the commands in the hook configurations or the registered
# extension callback. Real-client/hosted runs are documented in VERIFICATION.md.
set -eu
cd "$(dirname "$0")/.."
python3 -m unittest -v test_hooks
python3 -m unittest discover -s integrations/kiro -p test_kiro.py -v
python3 -m unittest discover -s integrations -p test_command_audit.py -v
node --test integrations/pi/test.mjs
