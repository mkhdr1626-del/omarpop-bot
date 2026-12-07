import os,re,glob,random,subprocess as X
from asyncio import*
from telethon import TelegramClient as T,events as V,Button as U
from telethon.tl.types import*
from telethon.tl.functions.upload import SaveBigFilePartRequest as S
from imageio_ffmpeg import get_ffmpeg_exe as G
F=G();E=os.environ;O=int(E['OWNER_ID']);R=524288
B=T('b',int(E['API_ID']),E['API_HASH'])
L=Lock();P=['',''];D={}
Q={240:(110,48),360:(220,64),480:(400,64),720:(800,96)}
FT=(glob.glob('/usr/share/fonts/**/*.ttf',recursive=1)or[''])[0]
def info(p):
 r=X.run([F,'-i',p],capture_output=1).stderr
 h,m,s=re.search(rb'Duration: (\d+):(\d+):([\d.]+)',r).groups()
 w,t=re.search(rb'Video:.*?, (\d+)x(\d+)',r).groups()
 return int(h)*3600+int(m)*60+float(s),int(w),int(t)
async def dl(c,m,p,sz):
 n=-(-sz//R);k=-(-n//4);f=open(p,'wb');ps=[i*k for i in range(4)]
 async def seg(i):
  b=min(i*k+k,n);x=0
  while ps[i]<b and x<40:
   try:
    it=c.iter_download(m,offset=ps[i]*R,limit=b-ps[i],request_size=R,file_size=sz)
    while ps[i]<b:
     d=await wait_for(it.__anext__(),25)
     assert len(d)==min(R,sz-ps[i]*R)
     f.seek(ps[i]*R);f.write(d);ps[i]+=1;x=0
     P[0]=f'{P[1]} {(sum(ps)-6*k)*100//n}%'
   except StopAsyncIteration:break
   except:x+=1;await sleep(1)
 await gather(*[seg(i) for i in range(4)])
 f.close()
 return sum(ps)==6*k+n and os.path.getsize(p)==sz
async def up(c,p,nm):
 n=-(-os.path.getsize(p)//R);fid=random.getrandbits(63);dn=[0]
 sm=Semaphore(6)
 async def one(i):
  async with sm:
   with open(p,'rb') as f:
    f.seek(i*R);d=f.read(R)
   try:await c(S(fid,i,n,d))
   except:raise IOError('up')
   dn[0]+=1;P[0]=f'{P[1]} {dn[0]*100//n}%'
 await gather(*[one(i) for i in range(n)])
 return InputFileBig(fid,n,nm)
async def enc(i,o,q,d):
 br,ar=Q[q];v='scale=-2:%d'%q
 if FT:v+=',drawtext=fontfile=%s:text=OmarPOPe:x=12:y=10:fontsize=14:fontcolor=white@.5'%FT
 p=await create_subprocess_exec(F,'-i',i,'-vf',v,'-c:v','libx264','-preset','ultrafast','-b:v',f'{br}k','-maxrate',f'{br*3//2}k','-c:a','aac','-b:a',f'{ar}k','-movflags','+faststart','-progress','pipe:1',o,stdout=-1,stderr=-3)
 async for l in p.stdout:
  if l.startswith(b'out_time_us='):P[0]=f'{P[1]} {int(int(l[12:])/1e4/d)}%'
 if await p.wait():raise IOError('ffmpeg')
async def job(c,m,qs,chat):
 t='/tmp/j%d'%m.id;os.mkdir(t)
 try:
  i=t+'/i';n=(m.file.name or'v').split('.')[0];P[1]='dl'
  if not await dl(c,m.media,i,m.file.size):raise IOError('dl')
  for q in qs:
   o=t+'/%d.mp4'%q;h=t+'/%d.jpg'%q;P[1]=f'{q}p enc'
   await enc(i,o,q,(m.video.duration or 1))
   d,w,e=info(o)
   X.run([F,'-ss',str(d/2),'-i',o,'-vframes','1','-vf','scale=320:-2',h],capture_output=1)
   P[1]=f'{q}p up'
   fh=await up(c,o,'%s_%dp.mp4'%(n,q))
   await c.send_file(chat,fh,thumb=h,mime_type='video/mp4',attributes=[DocumentAttributeVideo(d,w,e,supports_streaming=True)])
 finally:
  os.system('rm -rf '+t)
def ui(i):
 s=D.get(i,())
 return str(sorted(s))[1:-1]or'-',[[U.inline('%dp'%q,b'%d'%q) for q in Q],[U.inline('GO',b'g')]]
async def tk(s):
 while 1:
  await sleep(4)
  try:await s.edit(P[0])
  except:pass
@B.on(V.NewMessage(func=lambda e:e.video and not e.out and(e.post or e.sender_id==O)))
async def h(e):
 t,b=ui(0)
 D[(await e.reply(t,buttons=b)).id]=set()
@B.on(V.CallbackQuery(func=lambda e:e.sender_id==O))
async def k(e):
 s=await e.get_message()
 if e.data!=b'g':
  D[s.id]=D.get(s.id,set())^{int(e.data)}
  t,b=ui(s.id)
  await e.edit(t,buttons=b)
  await e.answer()
  return
 qs=sorted(D.pop(s.id,None)or())
 if not qs:return await e.answer('Choose',alert=1)
 await e.answer()
 m=await s.get_reply_message()
 async with L:
  z=ensure_future(tk(s))
  try:
   await job(B,m,qs,e.chat_id)
   P[0]='OK'
  except Exception as x:P[0]=str(x)
  z.cancel();await s.edit(P[0])
B.start(bot_token=E['BOT_TOKEN'])
B.run_until_disconnected()
