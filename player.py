import os,sys,subprocess
from fractions import Fraction
from pathlib import Path
src=sys.argv[1]
try:
    v=subprocess.check_output(['/usr/bin/ffprobe','-v','error','-select_streams','V:0','-show_entries','stream=avg_frame_rate','-of','csv=p=0',src],text=True,timeout=10)
    rate=round(Fraction(v.strip()))
    if rate not in (24,30,45,60):rate=24
except Exception:rate=24
print('E15: Target frame rate',rate,flush=True)
os.execv(sys.executable,['python',str(Path(__file__).with_name('light.py')),'--video',src,'--loop','--fg','--fps',str(rate)])
