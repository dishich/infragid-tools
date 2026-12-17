"""Generate a synthetic clip in memory. Report whole-process wall time, no user files."""
import json
import statistics
import subprocess
import time

def run():
    rows = []
    for mode in ('copy_size', 'bicubic', 'lanczos'):
        size = '640:360' if mode == 'copy_size' else '1280:720'
        filt = 'null' if mode == 'copy_size' else f'scale={size}:flags={mode}'
        cmd = ['ffmpeg', '-nostdin', '-v', 'error', '-f', 'lavfi', '-i',
               'testsrc2=size=640x360:rate=30:duration=10', '-vf', filt,
               '-c:v', 'libx264', '-threads', '4', '-preset', 'fast', '-crf', '23',
               '-f', 'h264', 'pipe:1']
        samples = []
        for i in range(6):
            start = time.perf_counter()
            out = subprocess.run(cmd, check=True, stdout=subprocess.PIPE)
            elapsed = time.perf_counter() - start
            if not out.stdout:
                raise RuntimeError('Empty video')
            if i:
                samples.append(round(elapsed, 4))
        rows.append(dict(mode=mode, size=size, seconds=samples,
                         median=statistics.median(samples), bytes=len(out.stdout)))
    return rows

if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
