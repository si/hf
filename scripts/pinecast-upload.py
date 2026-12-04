#!/usr/bin/env python3
"""Send a file to Pinecast using the form returned by the Pinecast MCP `start_upload` tool.

Usage: python3 scripts/pinecast-upload.py <start_upload-result.json> <file>

The JSON is the start_upload result ({"url": ..., "fields": {...}, ...}) saved to a file
(keep it in the scratchpad, never commit it: the fields include temporary AWS credentials).
Prints the HTTP status; 204 means the upload worked. Then pass the result's `handle` to
create_episode (`audio`/`artwork`).
"""
import json
import subprocess
import sys

if len(sys.argv) != 3:
    sys.exit(__doc__)

form = json.load(open(sys.argv[1]))
args = ["curl", "-sS", "-o", "/dev/stderr", "-w", "%{http_code}\n", form["url"]]
for key, value in form["fields"].items():
    args += ["--form-string", f"{key}={value}"]
# The file must be the last field or S3 refuses the upload.
args += ["-F", f"file=@{sys.argv[2]}"]
result = subprocess.run(args, capture_output=True, text=True)
print(result.stdout.strip() or "000", result.stderr.strip())
sys.exit(0 if result.stdout.strip() == "204" else 1)
