#!/usr/bin/env python3
import sys
with open(sys.argv[1], 'rb') as inp, open(sys.argv[2], 'wb') as out:
    for line in inp:
        if line.startswith(b'>'):
            out.write(line.rstrip(b'\r\n') + b'\n')
        else:
            seq = b''.join(line.split())
            for i in range(0, len(seq), 80):
                out.write(seq[i:i+80] + b'\n')
