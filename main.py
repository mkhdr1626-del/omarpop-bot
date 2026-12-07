# ===== OmarPOPe bot - part 1 of 2 =====
import os,glob,shutil,random,re,subprocess as X,sys
try:X.run([sys.executable,'-m','pip','install','-q','telethon','imageio-ffmpeg'],capture_output=1)
except:pass
from asyncio import*
from telethon import TelegramClient as T,events as V,Button as U
from telethon.tl.types import InputFileBig,DocumentAttributeVideo
from telethon.tl.functions.upload import SaveBigFilePartRequest as S
E=os.environ
def sec(k):
 if E.get(k):return E[k]
 try:
  from kaggle_secrets import UserSecretsClient as C
  return C().get_secret(k) or''
 except:return''
O=int(sec('OWNER_ID'));R=524288
set_event_loop(new_event_loop())
B=T('bot',int(sec('API_ID')),sec('API_HASH'))
L=Lock();P=['',''];D={};W={}
Q={240:(150,48),360:(500,64),480:(700,64),720:(900,96)}
def pick():
 c=['/usr/bin/ffmpeg','/usr/local/bin/ffmpeg','/opt/conda/bin/ffmpeg']
 try:
  import imageio_ffmpeg;c.append(imageio_ffmpeg.get_ffmpeg_exe())
 except:pass
 o=''
 for p in c:
  if os.path.exists(p):
   f=X.run([p,'-hide_banner','-filters'],capture_output=1).stdout.decode('utf8','ignore')
   if ' subtitles ' in f:return p,1
   o=o or p
 return o or'ffmpeg',0
F,SS=pick()
WD='/kaggle/working' if os.path.isdir('/kaggle/working') else os.getcwd()
FD=WD+'/fonts';os.makedirs(FD,exist_ok=True)
def font():
 g=sorted(glob.glob(FD+'/*.ttf'))
 if not g:
  g=[p for p in glob.glob('/usr/share/fonts/**/*.ttf',recursive=1)if'miri'in p or'Naskh'in p or'Arabic'in p]
  g=sorted(g,key=lambda p:('miri'not in p,'Naskh'not in p))
 if not g:
  try:
   import urllib.request as RU
   d=RU.urlopen('https://github.com/google/fonts/raw/main/ofl/amiri/Amiri-Regular.ttf',None,60).read()
   open(FD+'/Amiri-Regular.ttf','wb').write(d);g=[FD+'/Amiri-Regular.ttf']
  except:pass
 if not g:return'',''
 a=g[0];b=os.path.basename(a).lower().replace('-','')
 if os.path.dirname(a)!=FD:
  shutil.copy(a,FD+'/'+os.path.basename(a));a=FD+'/'+os.path.basename(a)
 return a,'Amiri'if'miri'in b else'Noto Naskh Arabic'if'naskh'in b else'Noto Sans Arabic'if'sansarabic'in b else'DejaVu Sans'
AF,FN=font()
SF=32;MV=14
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
def vf(s,q):
 v=[]
 if q:v.append('scale=-2:%d'%q)
 if s:
  st='PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2,Shadow=0,FontSize=%d,MarginV=%d'%(SF,MV)
  if FN:st='FontName=%s,'%FN+st
  v.append("subtitles='%s':fontsdir='%s':force_style='%s'"%(s,FD,st))
 return ','.join(v)or'null'
def args(i,o,s,q,ac):
 a=[F,'-i',i,'-vf',vf(s,q),'-c:v','libx264']
 if q:a+=['-preset','ultrafast','-b:v','%dk'%Q[q][0],'-maxrate','%dk'%(Q[q][0]*3//2)]
 else:a+=['-preset','veryfast','-crf','20']
 a+=['-c:a']+(['copy']if ac else['aac','-b:a','%dk'%(Q[q][1]if q else 192)])
 return a+['-movflags','+faststart','-progress','pipe:1',o]
 # ===== OmarPOPe bot - part 2 of 2 =====

async def enc(i,o,d,s,q):
 for ac in([1,0]if not q else[0]):
  P[0]=f'{P[1]} 0%'
  r=await create_subprocess_exec(*args(i,o,s,q,ac),stdout=-1,stderr=-3)
  async for l in r.stdout:
   if l.startswith(b'out_time_us='):P[0]=f'{P[1]} {int(int(l[12:])/1e4/d)}%'
  if not await r.wait():return
 raise IOError('التحويل فشل (ffmpeg)')
async def send(c,chat,o,h,nm):
 d,w,e=info(o)
 X.run([F,'-ss',str(d/2),'-i',o,'-vframes','1','-vf','scale=320:-2',h],capture_output=1)
 P[1]='up'
 fh=await up(c,o,nm)
 await c.send_file(chat,fh,thumb=h,mime_type='video/mp4',attributes=[DocumentAttributeVideo(d,w,e,supports_streaming=True)])
async def job(c,m,chat,s,mode,qs):
 t='/tmp/j%d'%m.id;os.mkdir(t)
 try:
  i=t+'/i';n=(m.file.name or'v').split('.')[0];P[1]='dl'
  if not await dl(c,m.media,i,m.file.size):raise IOError('dl')
  du=info(i)[0]or 1
  if s:
   shutil.move(s,t+'/s.srt');s=t+'/s.srt'
  if mode=='b':
   o=t+'/o.mp4';h=t+'/t.jpg';P[1]='sub'
   await enc(i,o,du,s,0)
   await send(c,chat,o,h,'%s_sub.mp4'%n)
  else:
   for q in qs:
    o=t+'/%d.mp4'%q;h=t+'/%d.jpg'%q;P[1]=f'{q}p'
    await enc(i,o,du,(s if mode=='x'else''),q)
    await send(c,chat,o,h,'%s_%dp.mp4'%(n,q))
 finally:
  os.system('rm -rf '+t)
async def tk(s):
 while 1:
  await sleep(4)
  try:await s.edit(P[0])
  except:pass
async def run(s,m,chat,srt,mode,qs):
 async with L:
  z=ensure_future(tk(s))
  try:await job(B,m,chat,srt,mode,qs);P[0]='تم'
  except Exception as x:P[0]=str(x)
  z.cancel()
  try:await s.edit(P[0],buttons=ui(s.id)[1])
  except:pass
def ui(i):
 s=D.get(i,())
 return 'المختار: %s'%(', '.join('%dp'%q for q in sorted(s))or'مفيش'),[[U.inline('%dp'%q,b'%d'%q) for q in Q],[U.inline('حرق الترجمة',b'b'),U.inline('ضغط',b'c'),U.inline('الاتنين',b'x')]]
@B.on(V.NewMessage(func=lambda e:e.video and not e.out and(e.post or e.sender_id==O)))
async def h(e):
 t,b=ui(0)
 D[(await e.reply(t,buttons=b)).id]=set()
@B.on(V.CallbackQuery(func=lambda e:e.sender_id==O))
async def k(e):
 s=await e.get_message()
 if e.data in(b'%d'%q for q in Q):
  D[s.id]=D.get(s.id,set())^{int(e.data)}
  t,b=ui(s.id)
  await e.edit(t,buttons=b)
  return await e.answer()
 qs=sorted(D.get(s.id,()))
 if e.data==b'b':
  await e.answer()
  m=await s.get_reply_message()
  if not m or not m.video:return await e.answer('مش لاقي الفيديو',alert=1)
  W.clear();W.update(v=m.id,c=e.chat_id,b=s.id,mode='b',q=[])
  return await s.edit('ابعت ملف الترجمة .srt دلوقتي')
 if e.data in(b'c',b'x'):
  if not qs:return await e.answer('اختار الجودة الأول',alert=1)
  m=await s.get_reply_message()
  if not m or not m.video:return await e.answer('مش لاقي الفيديو',alert=1)
  await e.answer()
  if e.data==b'c':
   return await run(s,m,e.chat_id,'','c',qs)
  W.clear();W.update(v=m.id,c=e.chat_id,b=s.id,mode='x',q=qs)
  return await s.edit('%s\nابعت ملف الترجمة .srt دلوقتي'%(', '.join('%dp'%q for q in qs)))
 await e.answer()
@B.on(V.NewMessage(func=lambda e:e.document and not e.out and e.sender_id==O and(e.file.name or'').lower().endswith('.srt')))
async def r(e):
 if not W:return await e.reply('ابعت الفيديو الأول')
 if not SS:return await e.reply('ffmpeg اللي عندي مش فيه حرق ترجمة')
 w=dict(W);W.clear()
 p='/tmp/s%d.srt'%e.id
 await e.download_media(p)
 try:
  d=open(p,'rb').read()
  if d[:3]==b'\xef\xbb\xbf':d=d[3:]
  try:t=d.decode('utf8')
  except:t=d.decode('cp1256','ignore')
  if '-->' not in t:raise IOError('الملف مش ترجمة')
  open(p,'w',encoding='utf8').write(t)
 except Exception as x:return await e.reply('مشكلة في ملف الترجمة: %s'%x)
 m=await B.get_messages(w['c'],ids=w['v'])
 s=await B.get_messages(w['c'],ids=w['b'])
 if not(m and s):return await e.reply('الفيديو أو الزرار راح، ابعت تاني')
 await run(s,m,w['c'],p,w['mode'],w['q'])
print('ffmpeg',F,'subs',SS,'font',FN)
B.start(bot_token=sec('BOT_TOKEN'))
B.loop.run_until_complete(B.send_message(O,'البوت شغال. subs %d'%SS))
B.run_until_disconnected()
