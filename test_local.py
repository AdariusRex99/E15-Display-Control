"""Offline smoke test. No system service or USB hardware required."""
import tempfile, subprocess, time
from pathlib import Path
from PIL import Image
import control as c
import light

with tempfile.TemporaryDirectory() as d:
    c.folder=Path(d)
    c.target=c.folder/'current.mp4'
    c.backup=c.folder/'previous.mp4'
    c.restart=lambda:None
    run=c.run
    c.run=lambda *args: str(c.app/'player.py').encode() if args[0]=='systemctl' else run(*args)
    src=c.folder/'test.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=blue:s=320x240:r=24:d=0.5',str(src)],check=True)
    for fps in (30,24):
        c.swap(src,lambda *a:None,'Center',fps)
        assert c.ready(c.inspect_video(c.target)[1],fps)
    c.swap(c.backup,lambda *a:None,'Center',24)
    assert c.ready(c.inspect_video(c.target)[1],30)
    assert c.ready(c.inspect_video(c.backup)[1],24)
    light.value=c.folder/'brightness.txt'
    img=Image.new('RGB',(8,8),(100,200,0))
    for n in (100,80,1):
        light.save(n)
        time.sleep(.06)
        assert light.adjust(img).getpixel((0,0))==(n,n*2,0)
    print('OK')
