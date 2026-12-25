#!/bin/sh

set -e

exec uv run build.py --serve
