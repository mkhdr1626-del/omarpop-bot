import os,time,asyncio,urllib.request
import imageio_ffmpeg
from telethon import TelegramClient,events,Button
FF=imageio_ffmpeg.get_ffmpeg_exe()
E=os.environ
OWNER=int(E.get("OWNER_ID") or 0)
W="w";os.makedirs(W,exist_ok=True)
F=W+"/f.ttf"
if not os.path.exists(F):
    try: urllib.request.urlretrieve("https://github.com/googlefonts/noto-fonts/raw/main/hinted/ttf/NotoNaskhArabic/NotoNaskhArabic-Regular.ttf",F)
    except Exception: pass
c=TelegramClient("b",int(E["API_ID"]),E["API_HASH"])
WAIT={}
def hms(s):
    s=int(s);return "%d:%02d:%02d"%(s//3600,s%3600//60,s%60)
async def enc(src,dst,h,sub,st,t,D):
    v=[]
    if h: v.append("scale=-2:'min(%d,ih)'"%h)
    if sub: v.append("subtitles=%s:fontsdir=%s"%(sub,W))
    v.append("drawtext=fontfile=%s:text='OmarPOPe':fontcolor=white@0.35:fontsize=h/16:x=w-tw-24:y=20"%F)
    a=[FF,"-y","-i",src,"-vf",",".join(v),"-c:v","libx264","-preset","veryfast","-crf","27","-c:a","aac","-progress","pipe:1",dst]
    pr=await asyncio.create_subprocess_exec(*a,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.DEVNULL)
    t0=time.time();last=0
    while True:
        l=await pr.stdout.readline()
        if not l: break
        if l.startswith(b"out_time_ms="):
            try: cur=int(l.split(b"=")[1])/1e6
            except: continue
            if time.time()-last>8:
                last=time.time()
                p=("📊 %d%% | "%min(99,cur/D*100)) if D else ""
                await st.edit("%s\n%s⏱ %s"%(t,p,hms(time.time()-t0)))
    await pr.wait();return pr.returncode
async def run(m,sub,qs,st):
    src=W+"/src.mp4"
    D=(m.file.duration if m.file else 0) or 0
    size=(m.file.size if m.file else 0) or 0
    got=[0];chg=[time.time()];edt=[0];t0=time.time()
    async def prog(cur,tot):
        got[0]=cur;chg[0]=time.time();tot=tot or size or 1
        if time.time()-edt[0]>6:
            edt[0]=time.time()
            try: await st.edit("⬇️ %d%% (%d/%d) %s"%(cur*100//tot,cur>>20,tot>>20,hms(time.time()-t0)))
            except Exception: pass
    t=asyncio.ensure_future(m.download_media(file=src,progress_callback=prog))
    while not t.done():
        await asyncio.sleep(3)
        if got[0]>1048576 and time.time()-chg[0]>40:
            t.cancel();break
    if not t.cancelled():
        try: await t
        except Exception as ex: print(ex)
    if not os.path.exists(src) or os.path.getsize(src)<1048576:
        await st.edit("❌ فشل");return
    for h in qs:
        dst=W+"/o.mp4"
        t2="🔥 دمج" if sub else "⚙️ %dp"%h
        if await enc(src,dst,h,sub,st,t2,D):
            await st.edit("❌ فشل");return
        await st.edit("⬆️ %d"%h)
        await c.send_file(m.chat_id,dst,caption="OmarPOPe %s %dMB"%("%dp"%h if h else "",max(1,os.path.getsize(dst)//1048576)),supports_streaming=True)
        os.remove(dst)
    os.remove(src);await st.edit("✅ خلصت");await asyncio.sleep(5)
    try: await st.delete()
    except Exception: pass
@c.on(events.CallbackQuery)
async def cb(e):
    if e.sender_id!=OWNER: return await e.answer("🔒 مغلق",alert=True)
    a,ch,mi=e.data.decode().split("|")
    m=(await c.get_messages(int(ch),ids=[int(mi)]))[0]
    st=await e.get_message();await e.answer()
    if a=="srt":
        WAIT[e.sender_id]=(m,st)
        await st.edit("📝 ابعت .srt");return
    await st.edit("⚙️")
    await run(m,None,[720,480,360],st)
@c.on(events.NewMessage(func=lambda e: e.is_private and e.document))
async def doc(e):
    if (OWNER and e.sender_id!=OWNER) or e.sender_id not in WAIT: return
    m,st=WAIT.pop(e.sender_id);p=W+"/sub.srt"
    await e.download_media(file=p)
    await run(m,p,[0],st)
@c.on(events.NewMessage(func=lambda e: e.is_channel and not e.out and e.video))
async def chan(e):
    if not OWNER: return
    k="%d|%d"%(e.chat_id,e.id)
    b=[[Button.inline("⚡ ضغط 3","enc|"+k),Button.inline("📝 حرق","srt|"+k)]]
    await c.send_message(e.chat_id,"🎬 اختار",buttons=b,reply_to=e.id)
@c.on(events.NewMessage(pattern="/start"))
async def st(e):
    await e.reply("%d"%e.sender_id)
c.start(bot_token=E["BOT_TOKEN"])
c.run_until_disconnected()
