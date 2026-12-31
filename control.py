#!/usr/bin/env python3
import os, sys, shutil, tempfile, subprocess as sp, json, queue, threading, fcntl, time
from pathlib import Path
from fractions import Fraction
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

home=Path.home()
folder=home/'.local/share/e15-control/videos'
active=folder/'active'
target=active/'current.mp4'
backup=active/'previous.mp4'
unit='msi-e15.service'
app=home/'.local/share/e15-control'
rates=(24,30,45,60)
positions={'Top':'0','Center':'(ih-oh)/2','Bottom':'ih-oh'}
def crop(pos):
    return ('scale=2240:1080:force_original_aspect_ratio=increase:flags=lanczos,'
            'crop=2240:1080:(iw-ow)/2:'+positions[pos]+',setsar=1')
def run(*cmd):
    p=sp.run(cmd,stdout=sp.PIPE,stderr=sp.PIPE,timeout=90)
    if p.returncode:
        raise RuntimeError(p.stderr.decode(errors='replace')[-600:] or 'Command failed: '+str(cmd[0]))
    return p.stdout

def install():
    app.mkdir(parents=True,exist_ok=True)
    dest=app/'control.py'
    if Path(__file__).resolve()!=dest:
        shutil.copyfile(__file__,dest)
    icon=app/'e15.svg'
    icon.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="15" fill="#141518"/><rect x="7" y="13" width="50" height="34" rx="6" fill="none" stroke="#efbd65" stroke-width="4"/><path d="M26 21L41 30 26 39Z M21 52H43V56H21Z" fill="#efbd65"/></svg>')
    desktop=home/'.local/share/applications/e15-control.desktop'
    desktop.parent.mkdir(parents=True,exist_ok=True)
    desktop.write_text(f"""[Desktop Entry]
Type=Application
Name=E15 Display Control
Comment=Choose a video for the MSI MEG CORELIQUID E15
Exec=/usr/bin/python3 "{dest}"
Icon={icon}
Terminal=false
Categories=Utility;
""")

def inspect_video(src):
    j=json.loads(run('ffprobe','-v','error','-select_streams','V:0','-show_entries','stream=width,height,codec_name,pix_fmt,avg_frame_rate,r_frame_rate:format=duration','-of','json',src))
    if not j.get('streams'): raise ValueError('No video track found.')
    return float(j['format'].get('duration',0)),j['streams'][0]

def ready(s,fps=30):
    try:
        return (s['width']==2240 and s['height']==1080
                and s['codec_name']=='h264' and s['pix_fmt']=='yuv420p'
                and Fraction(s['avg_frame_rate'])==fps and Fraction(s['r_frame_rate'])==fps)
    except (KeyError,ValueError,TypeError,ZeroDivisionError):
        return False

def preview(src,duration,pos):
    return run('ffmpeg','-v','error','-i',src,'-ss',str(min(1,duration/4)),'-map','0:V:0','-frames:v','1','-vf',crop(pos)+',scale=560:270','-f','image2pipe','-c:v','png','-')

def encode(src,out,duration,progress,pos,fps):
    with tempfile.TemporaryFile() as err:
        with sp.Popen(['ffmpeg','-nostdin','-v','error','-xerror','-y','-i',src,'-map','0:V:0','-vf',f'fps={fps},'+crop(pos),'-c:v','libx264','-preset','slow','-crf','15','-pix_fmt','yuv420p','-an','-progress','pipe:1',out],stdout=sp.PIPE,stderr=err,text=True) as p:
            for line in p.stdout:
                if line.startswith('out_time_us=') and duration and line.strip()[12:].isdigit():
                    progress(min(98,int(line[12:])/10000/duration))
            if p.wait():
                err.seek(0)
                raise RuntimeError(err.read().decode(errors='replace')[-600:] or 'Video conversion failed.')
    length,s=inspect_video(out)
    if not ready(s,fps) or not length or (duration and length<duration-0.5):
        raise ValueError('Incomplete output. The current video was kept.')

def restart():
    run('systemctl','restart',unit)
    time.sleep(2)
    run('systemctl','is-active','--quiet',unit)

def swap(src,notify,pos,fps):
    if target.exists() and target.samefile(src):return
    if backup.exists() and backup.samefile(src):src=backup
    if (target.exists() and not target.is_file()) or target.is_symlink(): raise ValueError('Invalid playback path: '+str(target))
    if str(app/'player.py') not in run('systemctl','show',unit,'-p','ExecStart','--value').decode():
        raise ValueError('Unexpected playback service configuration. No changes made.')
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        new=Path(tmp)/'new.mp4'
        old=Path(tmp)/'old.mp4'
        if src==backup:
            shutil.copyfile(backup,new)
        else:
            duration,stream=inspect_video(src)
            if ready(stream,fps):
                notify(35,'Copying optimized video without re-encoding…')
                if src.suffix.lower()=='.mp4':
                    shutil.copyfile(src,new)
                else:
                    run('ffmpeg','-nostdin','-v','error','-i',src,'-map','0:V:0','-c:v','copy','-an',new)
                if not inspect_video(new)[1].get('codec_name')=='h264':
                    raise ValueError('Copy failed. The current video was kept.')
            else:
                encode(src,new,duration,lambda n:notify(n,'Optimizing video…'),pos,fps)
        inspect_video(new)
        if target.exists():os.link(target,old)
        notify(99,'Restarting playback. Approve the KDE prompt if asked.')
        os.replace(new,target)
        try:
            restart()
            if old.exists():os.replace(old,backup)
        except Exception as e:
            if old.exists():
                os.replace(old,target)
                restart()
            else:
                target.unlink(missing_ok=True)
                sp.run(["systemctl","stop",unit])
            raise RuntimeError('Playback failed. Check the service log.\n'+str(e))

def file_info(stream):
    try:
        rate=float(Fraction(stream['avg_frame_rate']))
    except (ValueError,TypeError,KeyError,ZeroDivisionError):
        rate=0
    fps_text=f'{rate:.3f}'.rstrip('0').rstrip('.') if rate>0 else '?'
    return f"Current file: {stream['width']} x {stream['height']} @ {fps_text} fps"

def gui():
    root=tk.Tk()
    root.title('E15 Display Control 1.5.2')
    bg='#111317'; gold='#f4c578'; muted='#b5bbc5'
    root.configure(bg=bg)
    box=tk.Frame(root,bg=bg,padx=22,pady=16); box.pack()
    def label(txt,size,color,bold=False):
        w=tk.Label(box,text=txt,bg=bg,fg=color,font=('Sans',size,'bold' if bold else 'normal'),anchor='w',wraplength=560,justify='left')
        w.pack(fill='x',pady=2);return w
    label('MSI MEG CORELIQUID E15 360',10,gold,True)
    name=label('Display Control',15,'white',True)
    screen=tk.Canvas(box,width=560,height=270,bg='black',highlightthickness=0)
    screen.pack(pady=(8,5))
    info=label('Loading preview…',10,muted)
    pos=tk.StringVar(value='Center')
    fps=tk.IntVar(value=30)
    segments=[]
    def group(title,var,items):
        line=tk.Frame(box,bg=bg);line.pack(fill='x',pady=4)
        tk.Label(line,text=title,bg=bg,fg='white',font=('Sans',10,'bold'),width=15,anchor='w').pack(side='left')
        for val in items:
            b=tk.Button(line,text=str(val),width=7,relief='flat',bd=0,pady=6,font=('Sans',10,'bold'),cursor='hand2',activebackground=gold,command=lambda v=val:change(var,v))
            b.pack(side='left',expand=True,fill='x',padx=1)
            segments.append((b,var,val))
    group('Crop',pos,positions)
    group('FPS',fps,rates)
    import light
    line=tk.Frame(box,bg=bg)
    line.pack(fill='x',pady=4)
    tk.Label(line,text='Brightness',bg=bg,fg='white',font=('Sans',10,'bold'),width=15,anchor='w').pack(side='left')
    bright=tk.IntVar(value=light.read())
    pct=tk.Label(line,text=f'{bright.get()}%',width=6,anchor='e',bg=bg,fg=gold,font=('Sans',10,'bold'))
    pct.pack(side='right')
    def live(*args):
        pct.config(text=f'{bright.get()}%')
        try:light.save(bright.get())
        except OSError:pct.config(text='Error')
    bright.trace_add('write',live)
    tk.Scale(line,from_=1,to=100,variable=bright,orient='horizontal',showvalue=False,bg=gold,fg='white',activebackground='#ffe1a5',troughcolor='#33363e',highlightthickness=0,bd=0,sliderrelief='flat',sliderlength=18,width=15,cursor='hand2').pack(side='left',expand=True,fill='x')
    hint=label('',10,muted)
    status=label('',10,gold)
    style=ttk.Style();style.theme_use('clam')
    style.configure('Gold.Horizontal.TProgressbar',background=gold,troughcolor='#292b31',borderwidth=0,lightcolor=gold,darkcolor=gold)
    bar=ttk.Progressbar(box,style='Gold.Horizontal.TProgressbar',length=560);bar.pack(pady=9,fill='x')
    row=tk.Frame(box,bg=bg); row.pack(fill='x')
    events=queue.Queue(); busy=False; selected=None; stream={}
    def refresh():
        editable=selected not in (None,target,backup)
        for b,var,val in segments:
            chosen=var.get()==val
            b.config(bg=gold if chosen else '#292d34',fg=bg if chosen else 'white',disabledforeground=bg if chosen else muted,state='normal' if editable and not busy else 'disabled')
        buttons[0].config(state='disabled' if busy else 'normal')
        buttons[1].config(state='normal' if not busy and backup.is_file() else 'disabled')
        buttons[2].config(state='normal' if not busy and selected not in (None,target) else 'disabled')
        hint.config(text={'Top':'Keep the top edge and crop the bottom.','Center':'Crop equally from the top and bottom.','Bottom':'Keep the bottom edge and crop the top.'}[pos.get()] if editable else 'Select a source video to change the crop or frame rate.')
        if editable and not busy:
            status.config(text='Compatible format · Copy without re-encoding' if ready(stream,fps.get()) else f'Create a {fps.get()} fps copy · Original stays unchanged')
    def change(var,v):
        if busy or var.get()==v:return
        var.set(v)
        if var is pos:start(selected)
        else:refresh()
    def notify(n,s): events.put(('progress',n,s))
    def work(src,apply,position,rate):
        try:
            if apply: swap(src,notify,position,rate)
            path=target if apply else src
            duration,data=inspect_video(path)
            events.put(('done',path,preview(path,duration,position),apply,data))
        except Exception as e:events.put(('error',str(e)))
    def start(src,apply=False):
        nonlocal busy
        if busy:return
        busy=True
        refresh()
        bar['value']=0
        status.config(text='Please wait…')
        threading.Thread(target=work,args=(src,apply,pos.get(),fps.get()),daemon=False).start()
    def choose():
        f=filedialog.askopenfilename(title='Select source video',initialdir=str(home),filetypes=[('Videos','*.mp4 *.mkv *.webm *.mov *.avi *.m4v'),('All files','*')])
        if f:
            pos.set('Center');fps.set(30)
            start(Path(f))
    def button(txt,cmd,primary=False):
        b=tk.Button(row,text=txt,command=cmd,relief='flat',bd=0,padx=10,pady=9,bg=gold if primary else '#282a31',fg=bg if primary else 'white',activebackground='#ffe2a1',font=('Sans',10,'bold'))
        b.pack(side='right' if primary else 'left',padx=3);return b
    buttons=[button('Select video',choose),button('Previous video',lambda:start(backup,True)),button('Apply',lambda:start(selected,True),True)]
    def poll():
        nonlocal busy,selected,stream
        while not events.empty():
            v=events.get()
            if v[0]=='progress':
                bar['value']=v[1];status.config(text=v[2]);continue
            busy=False;selected=None
            try:
                if v[0]=='error':raise RuntimeError(v[1])
                screen.img=tk.PhotoImage(data=v[2],format='png')
                screen.delete('all');screen.create_image(0,0,image=screen.img,anchor='nw')
                selected=v[1];stream=v[4]
                name.config(text='Now playing' if selected==target else selected.name[:46])
                try:rate=float(Fraction(stream['avg_frame_rate']))
                except Exception:rate=0
                info.config(text=file_info(stream))
                if selected in (target,backup):
                    pos.set('Center');fps.set(round(rate) if round(rate) in rates else 30)
                status.config(text='Video applied · Service running' if v[3] else ('Previous file' if selected==backup else 'Ready'))
                bar['value']=100 if v[3] else 0
            except Exception as e:
                status.config(text='Action failed')
                messagebox.showerror('E15 Display Control',str(e))
            refresh()
        root.after(75,poll)
    root.protocol('WM_DELETE_WINDOW',lambda: root.bell() if busy else root.destroy())
    poll()
    if target.exists():start(target)
    else:
        info.config(text='Select a local video to get started.')
        status.config(text='Ready')
        refresh()
    root.mainloop()

if __name__=='__main__':
    app.mkdir(parents=True,exist_ok=True)
    lock=open(app/'lock','w')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:sys.exit('E15 Display Control is already running.')
    if '--install' in sys.argv:install()
    gui()
