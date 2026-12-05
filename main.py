import os,asyncio,shutil,time,subprocess as sp
import imageio_ffmpeg
from telethon import TelegramClient,events
FF=imageio_ffmpeg.get_ffmpeg_exe()
A=int(os.environ["API_ID"]);H=os.environ["API_HASH"];T=os.environ["BOT_TOKEN"]
W=os.path.join(os.getcwd(),"w");os.makedirs(W,exist_ok=True)
Q=[(720,27),(480,28),(360,29)]
try:NV="h264_nvenc" in sp.run([FF,"-hide_banner","-encoders"],capture_output=True,text=True).stdout
except Exception:NV=False
b=TelegramClient("s",A,H)
L=asyncio.Lock()
def hm(s):
    s=int(max(0,s));return f"{s//60}:{s%60:02d}" if s<3600 else f"{s//3600}:{s%3600//60:02d}:{s%60:02d}"
def isvid(e):
    return e.is_channel and not e.is_group and not e.out and e.file and (e.file.mime_type or "").startswith("video")
@b.on(events.NewMessage(func=isvid))
async def h(e):
    async with L:
        d=f"{W}/{e.id}";os.makedirs(d,exist_ok=True)
        st=None;t0=time.time();last=[0.0];D=[float(getattr(e.file,"duration",0) or 0)]
        async def upd(t):
            if time.time()-last[0]<15:return
            last[0]=time.time()
            try:await st.edit(t)
            except Exception:pass
        async def dlp(c,t):
            if t:await upd(f"⏳ بنزّل {int(c*100/t)}%")
        def build(nv):
            fc="[0:v]split=3[a][b][c];"+";".join(f"[{x}]scale=-2:min({h}\\,ih)[v{h}]" for x,(h,c) in zip("abc",Q))
            cmd=[FF,"-y","-progress","pipe:1","-nostats","-i",src,"-filter_complex",fc]
            for h_,c in Q:
                v=["-c:v","h264_nvenc","-preset","p1","-rc","vbr","-cq",str(c+2),"-b:v","0"] if nv else ["-c:v","libx264","-preset","superfast","-crf",str(c)]
                cmd+=["-map",f"[v{h_}]","-map","0:a:0?"]+v+["-c:a","aac","-b:a","96k","-movflags","+faststart",f"{d}/{h_}.mp4"]
            return cmd
        async def enc(nv):
            p=await asyncio.create_subprocess_exec(*build(nv),stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.DEVNULL)
            while True:
                ln=await p.stdout.readline()
                if not ln:break
                t=ln.decode().strip()
                if t.startswith("out_time_us=") and D[0]>0:
                    try:el=int(t.split("=")[1])/1000000
                    except Exception:el=0
                    pc=min(99,int(el*100/D[0]))
                    if el>5:await upd(f"⚙️ بضغط 720/480/360\n⏱ {hm(D[0])}\n📊 {pc}% — فاضل {hm(el/(max(pc,1)/100)-el)}")
            await p.wait()
            return p.returncode
        try:
            st=await b.send_message(e.chat_id,"⏳ بنزّل الفيديو...")
            src=await b.download_media(e.message,d+"/in",progress_callback=lambda c,t:asyncio.ensure_future(dlp(c,t)))
            th=d+"/t.jpg"
            r=await asyncio.create_subprocess_exec(FF,"-y","-ss","3","-i",src,"-frames:v","1","-vf","scale=320:-2",th)
            await r.wait()
            rc=await enc(NV)
            if rc!=0 and NV:
                await st.edit("⚠️ GPU مش شغال، رجوع للمعالج")
                rc=await enc(False)
            if rc!=0:
                await st.edit("❌ الضغط فشل");return
            await st.edit(f"⬆️ برفع الجودات\n⏱ {hm(D[0])}")
            cap=e.raw_text or ""
            for h_,c in Q:
                await b.send_file(e.chat_id,f"{d}/{h_}.mp4",caption=(cap+"\n" if cap else "")+f"{h_}p",reply_to=e.id,thumb=th,supports_streaming=True)
            await st.edit(f"✅ خلص\n⏱ {hm(D[0])}\n⌛ {hm(time.time()-t0)}")
        except Exception as x:
            if st:
                try:await st.edit(f"❌ {x}")
                except Exception:pass
        finally:
            shutil.rmtree(d,ignore_errors=True)
async def main():
    await b.start(bot_token=T)
    print("BOT RUNNING",flush=True)
    await b.run_until_disconnected()
asyncio.run(main())
