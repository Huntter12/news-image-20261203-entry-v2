#!/usr/bin/env python3
"""news-image-20261203 v2 entrypoint (stdlib only).

Copies the pre-rendered entry.png (in this repository) to the output
directory make.fun expects. The image itself is drawn by build.py;
this program does no drawing, no network, and no randomness, so two
runs write byte-identical files.
"""
import os
import shutil
import sys


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "entry.png")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, "entry.png")
    shutil.copyfile(src, dst)
    print("wrote %s (%d bytes)" % (dst, os.path.getsize(dst)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
