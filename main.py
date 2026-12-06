import os,re,time,asyncio,urllib.request
import imageio_ffmpeg
from telethon import TelegramClient,events,Button
FF=imageio_ffmpeg.get_ffmpeg_exe()
OWNER=int(os.environ.get("OWNER_ID") or 0)
W="w"
os.makedirs(W,exist_ok=True)
for fn,u in (("font.ttf","NotoNaskhArabic/NotoNaskhArabic-Regular.ttf"),("wm.ttf","NotoSans/NotoSans-Bold.ttf")):
    fp=os.path.join(W,fn)
    if not os.path.exists(fp):
        try: urllib.request.urlretrieve("https://github.com/googlefonts/noto-fonts/raw/main/hinted/ttf/"+u,fp)
        except Exception as e: print("font skip",e)
ST="FontName=Noto Naskh Arabic,FontSize=19,PrimaryColour=&H00E8E8E8,OutlineColour=&H80000000,BorderStyle=1,Outline=2,Shadow=0,Alignment=2,MarginV=28"
c=TelegramClient("b",int(os.environ["API_ID"]),os.environ["API_HASH"])
WAIT={}
def hms(s):
    s=int(max(0,s));return "%d:%02d:%02d"%(s//3600,s%3600//60,s%60)
async def dur(p):
    pr=await asyncio.create_subprocess_exec(FF,"-i",p,stderr=asyncio.subprocess.PIPE,stdout=asyncio.subprocess.PIPE)
    _,e=await pr.communicate()
    m=re.search(r"Duration: (\d+):(\d+):([\d.]+)",e.decode("utf8","ignore"))
    return int(m.group(1))*3600+int(m.group(2))*60+float(m.group(3)) if m else 0
async def enc(src,dst,h,sub,st,title):
    D=await dur(src)
    v=[]
    if h: v.append("scale=-2:'min(%d,ih)'"%h)
    if sub: v.append("subtitles=%s:fontsdir=%s:force_style='%s'"%(sub,W,ST))
    v.append("drawtext=fontfile=%s/wm.ttf:text='OmarPOPe':fontcolor=white@0.35:fontsize=h/16:x=w-tw-24:y=20"%W)
    a=[FF,"-y","-i",src]
    if v: a+=["-vf",",".join(v)]
    a+=["-c:v","libx264","-preset","veryfast","-crf","27","-c:a","aac","-b:a","96k","-movflags","+faststart","-progress","pipe:1","-nostats",dst]
    pr=await asyncio.create_subprocess_exec(*a,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.DEVNULL)
    t0=time.time();last=0
    while True:
        l=await pr.stdout.readline()
        if not l: break
        l=l.decode().strip()
        if l.startswith("out_time_ms=") and D:
            try: cur=int(l.split("=")[1])/1e6
            except: continue
            if time.time()-last>8:
                last=time.time()
                p=min(99,cur/D*100);el=time.time()-t0
                eta=el/max(p,1)*(100-p)
                try: await st.edit("%s\n📊 %d%%\n⏱ مر %s | فاضل تقريباً %s"%(title,p,hms(el),hms(eta)))
                except Exception: pass
    await pr.wait()
    return pr.returncode
async def fastdl(m,dst,st):
    size=m.file.size;CH=1048576;P=8
    n=(size+CH-1)//CH;per=(n+P-1)//P
    done=[0];lt=[time.time()];t0=time.time()
    fd=os.open(dst,os.O_RDWR|os.O_CREAT|os.O_TRUNC)
    os.ftruncate(fd,size)
    async def part(i):
        s0=i*per;cnt=min(per,n-s0)
        if cnt<=0: return
        off=s0*CH
        async for ch in c.iter_download(m.media,offset=off,request_size=CH,limit=cnt):
            b=bytes(ch);os.pwrite(fd,b,off);off+=len(b);done[0]+=len(b)
            if time.time()-lt[0]>8:
                lt[0]=time.time()
                try: await st.edit("⬇️ تنزيل %d%% (%d من %d ميجا)\n⏱ %s"%(done[0]*100//size,done[0]>>20,size>>20,hms(time.time()-t0)))
                except Exception: pass
    try:
        await asyncio.gather(*[part(i) for i in range(P)])
        os.close(fd)
    except Exception as ex:
        print("fastdl fail",ex)
        try: os.close(fd)
        except Exception: pass
        await m.download_media(file=dst)
        #
async def run(m,sub,qs,st):
    src=os.path.join(W,"src.mp4")
    await st.edit("⬇️ بنزّل الفيديو من القناة...")
    await fastdl(m,src,st)
    before=max(1,os.path.getsize(src)//1048576)
    for h in qs:
        dst=os.path.join(W,"o.mp4")
        title="🔥 جاري دمج الترجمة" if sub else "⚙️ بضغط %dp"%h
        rc=await enc(src,dst,h,sub,st,title)
        if rc:
            await st.edit("❌ فشل. ابعت سكرين للوجز.")
            return
        after=max(1,os.path.getsize(dst)//1048576)
        tag=("%dp"%h) if h else "الأصلي"
        await st.edit("⬆️ برفع %s ..."%tag)
        await c.send_file(m.chat_id,dst,caption="OmarPOPe | %s | %dMB (قبل %dMB)"%(tag,after,before),supports_streaming=True)
        os.remove(dst)
    os.remove(src)
    await st.edit("✅ خلصت")
    await asyncio.sleep(15)
    try: await st.delete()
    except Exception: pass
@c.on(events.CallbackQuery)
async def cb(e):
    if e.sender_id!=OWNER:
        return await e.answer("🔒 مغلق، للأدمن بس",alert=True)
    a,ch,mi=e.data.decode().split("|")
    m=(await c.get_messages(int(ch),ids=[int(mi)]))[0]
    st=await e.get_message()
    await e.answer()
    if a=="srt":
        WAIT[e.sender_id]=(m,st)
        await st.edit("📝 ابعت ملف الترجمة .srt للبوت في الشات الخاص (Document).")
        return
    await st.edit("⚙️ بدأت المعالجة...")
    await run(m,None,[720,480,360],st)
@c.on(events.NewMessage(func=lambda e: e.is_private and e.document))
async def doc(e):
    if (OWNER and e.sender_id!=OWNER) or e.sender_id not in WAIT:
        return
    m,st=WAIT.pop(e.sender_id)
    p=os.path.join(W,"sub.srt")
    await e.download_media(file=p)
    await e.reply("👍 وصلت، التقدم في القناة")
    await st.edit("📥 الترجمة وصلت...")
    await run(m,p,[0],st)
@c.on(events.NewMessage(func=lambda e: e.is_channel and not e.out and e.video))
async def chan(e):
    if not OWNER:
        return
    k="%d|%d"%(e.chat_id,e.id)
    b=[[Button.inline("⚡ ضغط 3 جودات","enc|"+k),Button.inline("📝 حرق ترجمة فقط","srt|"+k)]]
    await c.send_message(e.chat_id,"🎬 اختار (للأدمن فقط)",buttons=b,reply_to=e.id)
@c.on(events.NewMessage(pattern="/start"))
async def st(e):
    await e.reply("ID بتاعك: %d\nحطه في المتغير OWNER_ID"%e.sender_id)
c.start(bot_token=os.environ["BOT_TOKEN"])
c.run_until_disconnected()
