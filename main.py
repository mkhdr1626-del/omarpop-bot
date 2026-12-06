import os,subprocess as sp,urllib.request
import imageio_ffmpeg
from telethon import TelegramClient,events,Button
FF=imageio_ffmpeg.get_ffmpeg_exe()
OWNER=int(os.environ.get("OWNER_ID") or 0)
W="w"
os.makedirs(W,exist_ok=True)
FONT=os.path.join(W,"font.ttf")
if not os.path.exists(FONT):
    try:
        urllib.request.urlretrieve("https://github.com/googlefonts/noto-fonts/raw/main/hinted/ttf/NotoNaskhArabic/NotoNaskhArabic-Regular.ttf",FONT)
    except Exception as e:
        print("font skip",e)
ST="FontName=Noto Naskh Arabic,FontSize=19,PrimaryColour=&H00E8E8E8,OutlineColour=&H80000000,BorderStyle=1,Outline=2,Shadow=0,Alignment=2,MarginV=28"
c=TelegramClient("b",int(os.environ["API_ID"]),os.environ["API_HASH"])
WAIT={}
def ff(a):
    r=sp.run([FF]+a,capture_output=True,text=True)
    return r.returncode,r.stderr[-700:]
def vf(h,s):
    v="scale=-2:'min(%d,ih)'"%h
    if s:
        v+=",subtitles=%s:fontsdir=%s:force_style='%s'"%(s,W,ST)
    return v
async def build(m,s,st):
    src=os.path.join(W,"src.mp4")
    await m.download_media(file=src)
    before=max(1,os.path.getsize(src)//1048576)
    for h in (720,480,360):
        dst=os.path.join(W,"o%d.mp4"%h)
        await st.edit("⚙️ OmarPOPe\n⏳ جاري %dp ..."%h)
        rc,err=ff(["-y","-i",src,"-vf",vf(h,s),"-c:v","libx264","-preset","veryfast","-crf","27","-c:a","aac","-b:a","96k","-movflags","+faststart",dst])
        if rc:
            await st.edit("❌ فشل %dp:\n%s"%(h,err))
            return
        after=max(1,os.path.getsize(dst)//1048576)
        await c.send_file(m.chat_id,dst,caption="OmarPOPe | %dp | %dMB (قبل %dMB)"%(h,after,before),supports_streaming=True)
        os.remove(dst)
    os.remove(src)
    await st.edit("✅ خلصت، الفيديوهات في القناة.")
@c.on(events.CallbackQuery)
async def cb(e):
    if OWNER and e.sender_id!=OWNER:
        return await e.answer("مش متاح",alert=True)
    a,ch,mi=e.data.decode().split("|")
    m=(await c.get_messages(int(ch),ids=[int(mi)]))[0]
    if a=="srt":
        WAIT[e.sender_id]=m
        return await e.edit("📝 ابعت ملف الترجمة .srt هنا في الشات كملف (Document).")
    await e.edit("⚙️ بدأت المعالجة...")
    await build(m,None,e.message)
@c.on(events.NewMessage(func=lambda e: e.is_private and e.document))
async def doc(e):
    if (OWNER and e.sender_id!=OWNER) or e.sender_id not in WAIT:
        return
    m=WAIT.pop(e.sender_id)
    p=os.path.join(W,"sub.srt")
    await e.download_media(file=p)
    st=await e.reply("⚙️ الترجمة وصلت، بادي أحرقها وأضغط...")
    await build(m,"w/sub.srt",st)
@c.on(events.NewMessage(func=lambda e: e.is_channel and not e.out and e.video))
async def chan(e):
    if not OWNER:
        return
    k="%d|%d"%(e.chat_id,e.id)
    b=[[Button.inline("⚡ التلات جودات","enc|"+k),Button.inline("📝 ترجمة SRT","srt|"+k)]]
    await c.send_message(OWNER,"🎬 فيديو جديد في القناة\nتحب أعمل فيه إيه؟",buttons=b)
@c.on(events.NewMessage(pattern="/start"))
async def st(e):
    await e.reply("ID بتاعك: %d\nحطه في المتغير OWNER_ID"%e.sender_id)
c.start(bot_token=os.environ["BOT_TOKEN"])
c.run_until_disconnected()
