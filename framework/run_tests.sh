#!/bin/sh
# MDeck framework host tests: stdlib only, no network, no car.
# CI (compileall+invariants+tests, exit codes): ./ci.sh
set -e
cd "$(dirname "$0")"
python3 -m compileall -q mdeck tests
python3 -m unittest discover -s tests -v
