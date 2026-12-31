from pathlib import Path
import os,sys,time
base=Path(__file__).resolve().parent
value=base/'brightness.txt'
def read():
    try:return max(1,min(100,int(value.read_text())))
    except (ValueError,OSError):return 100
def save(n):
    tmp=value.with_suffix('.tmp')
    tmp.write_text(str(n))
    os.replace(tmp,value)
last=0
level=None
def adjust(img):
    global last,level,lut
    now=time.monotonic()
    if level is None or now-last>=0.045:
        last=now
        n=read()
        if n!=level:
            level=n
            lut=[(i*n+50)//100 for i in range(256)]*3
    return img if level==100 else img.point(lut)

if __name__=='__main__':
    import tinyscreen
    # systemd already serializes playback. Avoid global process-name cleanup.
    tinyscreen.stop_existing=lambda:None
    if sys.argv[1:]==['--blank']:
        tinyscreen._send_blank_frame()
    else:
        original=tinyscreen.image_to_jpeg
        def encode(img,quality=80):
            return original(adjust(img),quality)
        tinyscreen.image_to_jpeg=encode
        tinyscreen.main()
