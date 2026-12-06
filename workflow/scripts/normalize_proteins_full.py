#!/usr/bin/env python3
import sys
from pathlib import Path
src, dst, audit = map(Path, sys.argv[1:])
names, counts, seen = [], {}, set()
current = None
with src.open() as inp, dst.open('x') as out:
    for line in inp:
        if line.startswith('>'):
            current = line[1:].split()[0]
            if not current or current in seen:
                raise ValueError('Empty or duplicate protein ID')
            seen.add(current)
            out.write(line)
        else:
            if current is None and line.strip():
                raise ValueError('Sequence before header')
            n = line.count('.')
            if n:
                counts[current] = counts.get(current, 0) + n
            out.write(line.replace('.', 'X'))
if not seen:
    raise ValueError('No protein records')
with audit.open('x') as f:
    f.write('protein_id\tdot_replaced_with_X\n')
    for name, n in counts.items():
        f.write(f'{name}\t{n}\n')
print(f'Proteins: {len(seen)}; proteins with replacements: {len(counts)}; dots replaced: {sum(counts.values())}')
