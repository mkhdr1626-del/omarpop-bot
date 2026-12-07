import os,re,glob,random,shutil,asyncio as A
from telethon import TelegramClient as T,events as V,Button as U
from telethon.tl.types import*
from telethon.tl.functions.upload import SaveBigFilePartRequest as S
import imageio_ffmpeg
F=imageio_ffmpeg.get_ffmpeg_exe()
E=os.environ
O=int(E['OWNER_ID'])
B=T('b',int(E['API_ID']),E['API_HASH'])
R=524288
L=A.Lock()
P=['']
FT=(glob.glob('/usr/share/fonts/**/*.ttf',recursive=True)+[''])[0]
async def run(*a):
 p=await A.create_subprocess_exec(F,*a,stdout=-1,stderr=-1)
 return(await p.communicate())[1].decode('latin1')
async def info(p):
 r=await run('-i',p)
 h,m,s=re.search(r'Duration: (\d+):(\d+):([\d.]+)',r).groups()
 w,t=re.search(r'Video:.*?, (\d{2,5})x(\d{2,5})',r).groups()
 return int(h)*3600+int(m)*60+float(s),int(w),int(t)
async def seg(c,m,f,i,b,sz,ps):
 x=0
 while ps[i]<b and x<40:
  try:
   it=c.iter_download(m,offset=ps[i]*R,limit=b-ps[i],request_size=R,file_size=sz).__aiter__()
   while ps[i]<b:
    d=await A.wait_for(it.__anext__(),25)
    assert len(d)==min(R,sz-ps[i]*R)
    os.pwrite(f,d,ps[i]*R)
    ps[i]+=1;x=0
  except StopAsyncIteration:break
  except Exception:x+=1;await A.sleep(1)
async def dl(c,m,p,sz):
 n=-(-sz//R);k=-(-n//4)
 f=os.open(p,os.O_CREAT|os.O_WRONLY)
 r=list(range(0,n,k));ps=list(r)
 g=A.gather(*[seg(c,m,f,i,min(a+k,n),sz,ps) for i,a in enumerate(r)])
 while not g.done():
  await A.sleep(1)
  P[0]='Download %d%%'%((sum(ps)-sum(r))*100//n)
 os.close(f)
 return sum(ps)-sum(r)==n and os.path.getsize(p)==sz
async def up(c,p,nm):
 n=-(-os.path.getsize(p)//R);fid=random.getrandbits(63)
 sm=A.Semaphore(6);dn=[0]
 async def one(i):
  async with sm:
   with open(p,'rb') as f:
    f.seek(i*R);d=f.read(R)
   for _ in range(9):
    try:
     await c(S(fid,i,n,d));break
    except Exception:await A.sleep(2)
   else:raise IOError('upload')
   dn[0]+=1
   P[0]='Upload %d%%'%(dn[0]*100//n)
 await A.gather(*[one(i) for i in range(n)])
 return InputFileBig(fid,n,nm)
async def enc(i,o,q):
 d=(await info(i))[0]
 v='scale=-2:%d'%q
 if FT:v+=',drawtext=fontfile=%s:text=OmarPOPe:x=12:y=10:fontsize=%d:fontcolor=white@0.5'%(FT,q//16)
 p=await A.create_subprocess_exec(F,'-y','-i',i,'-map','0:v:0','-map','0:a:0?','-vf',v,'-c:v','libx264','-preset','ultrafast','-crf','29','-c:a','aac','-movflags','+faststart','-progress','pipe:1',o,stdout=-1,stderr=-3)
 async for l in p.stdout:
  if l.startswith(b'out_time_us='):
   P[0]='Encode %d%%'%(int(l[12:])/1e4/d)
 if await p.wait():raise IOError('ffmpeg')
async def job(c,m,q,chat):
 t='/tmp/j%d'%m.id
 os.mkdir(t)
 try:
  n=(m.file.name or 'v').rsplit('.',1)[0]+'_%dp.mp4'%q
  i=t+'/i';o=t+'/'+n;h=t+'/t.jpg'
  if not await dl(c,m.media,i,m.file.size):raise IOError('download')
  await enc(i,o,q)
  d,w,e=await info(o)
  await run('-y','-ss',str(min(3,d/2)),'-i',o,'-frames:v','1','-vf','scale=320:-2',h)
  fh=await up(c,o,n)
  await c.send_file(chat,fh,thumb=h,mime_type='video/mp4',attributes=[DocumentAttributeVideo(d,w,e,supports_streaming=True)])
 finally:
  shutil.rmtree(t,True)
@B.on(V.NewMessage(func=lambda e:not e.out and(e.post or e.sender_id==O)))
async def h(e):
 if e.file and 'video' in(e.file.mime_type or '')and not re.search(r'_\d+p.mp4$',e.file.name or ''):
  await e.reply('Quality?',buttons=[[U.inline('%dp'%q,b'%d'%q) for q in(240,360,480,720)]])
@B.on(V.CallbackQuery(func=lambda e:e.sender_id==O))
async def k(e):
 b=await e.get_message()
 m=await b.get_reply_message()
 s=await e.edit('Queued')
 async def tk():
  while 1:
   await A.sleep(4)
   try:await s.edit(P[0])
   except Exception:pass
 async with L:
  z=A.ensure_future(tk())
  try:
   await job(B,m,int(e.data),e.chat_id)
   P[0]='Done'
  except Exception as x:P[0]='Error: %s'%x
  z.cancel()
  await s.edit(P[0])
B.start(bot_token=E['BOT_TOKEN'])
B.run_until_disconnected()
