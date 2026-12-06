#!/usr/bin/env python3
"""Run NanoPlot and report the compressed-input file offset when observable on Linux."""
import argparse
import os
from pathlib import Path
import signal
import subprocess
import time

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--input',required=True); p.add_argument('--outdir',required=True); p.add_argument('--threads',type=int,default=1); p.add_argument('--interval',type=int,default=30)
a=p.parse_args(); source=os.path.realpath(a.input); size=os.stat(source).st_size
if size<=0: raise SystemExit('Input FASTQ is empty')
cmd=['NanoPlot','--fastq',a.input,'--outdir',a.outdir,'--threads',str(a.threads),'--plots','kde','dot','--legacy','hex','--format','pdf','png','--loglength','--percentqual','--N50','--dpi','300']
child=subprocess.Popen(cmd)
def forward(signum,frame):
    if child.poll() is None:
        try: child.send_signal(signum)
        except ProcessLookupError: pass
for sig in (signal.SIGTERM,signal.SIGINT): signal.signal(sig,forward)

def descendants(root):
    parents={}
    for proc in Path('/proc').iterdir():
        if not proc.name.isdigit(): continue
        try:
            status=(proc/'stat').read_text(); tail=status[status.rfind(')')+2:].split(); parents[int(proc.name)]=int(tail[1])
        except (OSError,ValueError,IndexError): continue
    found={root}; changed=True
    while changed:
        new={pid for pid,parent in parents.items() if parent in found}-found
        changed=bool(new); found.update(new)
    return found

def offsets():
    result=[]
    for pid in descendants(child.pid):
        try: fds=list((Path('/proc')/str(pid)/'fd').iterdir())
        except OSError: continue
        for fd in fds:
            try:
                if os.path.realpath(fd)!=source: continue
                info=(Path('/proc')/str(pid)/'fdinfo'/fd.name).read_text()
                for line in info.splitlines():
                    if line.startswith('pos:'): result.append(int(line.split()[1])); break
            except (OSError,ValueError): continue
    return result

print('[progress] Monitoring compressed input; percentage is input read, not overall job completion.',flush=True)
last=-1
while child.poll() is None:
    positions=offsets()
    if positions:
        pct=min(100.0,100*max(positions)/size)
        if pct>=99.99: print('[progress] Input read: ~100%; NanoPlot may still compute statistics and plots.',flush=True)
        else: print(f'[progress] Input read: ~{pct:.1f}% ({max(positions):,}/{size:,} compressed bytes).',flush=True)
        last=time.monotonic()
    elif last<0 or time.monotonic()-last>=120:
        print('[progress] Input offset not visible; NanoPlot is running, stage/percentage unknown.',flush=True); last=time.monotonic()
    try: child.wait(timeout=max(1,a.interval))
    except subprocess.TimeoutExpired: pass
code=child.wait()
print(f'[progress] NanoPlot exited with status {code}.',flush=True)
raise SystemExit(128-code if code<0 else code)
