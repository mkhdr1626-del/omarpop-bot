# ===== OmarPOPe bot - part 1 of 4 =====
import os,glob,shutil,random,re,base64,subprocess as X,sys
X.run([sys.executable,'-m','pip','install','-q','telethon','imageio-ffmpeg','pillow'],capture_output=1)
from asyncio import*
from telethon import TelegramClient as T,events as V,Button as U
from telethon.tl.types import InputFileBig,DocumentAttributeVideo
from telethon.tl.functions.upload import SaveBigFilePartRequest as S
E=os.environ
def sec(k):
 try:
  from kaggle_secrets import UserSecretsClient as C
  return C().get_secret(k) or E.get(k,'')
 except:return E.get(k,'')
O=int(sec('OWNER_ID'));R=524288
set_event_loop(new_event_loop())
B=T('bot',int(sec('API_ID')),sec('API_HASH'))
L=Lock();P=['',''];D={};W={}
Q={240:(110,48),360:(220,64),480:(400,64),720:(800,96)}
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
def wm():
 c=[WD+'/watermark.png',WD+'/logo.png','watermark.png','logo.png']
 c+=[p for p in sorted(glob.glob(WD+'/*.png'))if re.search('water|logo',os.path.basename(p).lower())]
 c+=sorted(glob.glob('/kaggle/input/**/*atermark*.png',recursive=1))
 for p in c:
  if os.path.isfile(p) and os.path.getsize(p)>500:return p
 return''
def seed():
 w=wm()
 if not w and LG:
  open(WD+'/watermark.png','wb').write(base64.b64decode(LG));w=WD+'/watermark.png'
 try:
  from PIL import Image
  im=Image.open(w).convert('RGBA');b=im.getchannel('A').getbbox()
  if b and b[2]-b[0]>32 and b[3]-b[1]>8 and(b[2]-b[0],b[3]-b[1])!=im.size:
   im.crop(b).save(WD+'/wm_crop.png');w=WD+'/wm_crop.png'
 except Exception as e:print('crop skip',e)
 return w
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
LG=( 'iVBORw0KGgoAAAANSUhEUgAAAMAAAAAnCAYAAABZnUc9AAAVdElEQVR42u1df0wTWbt+24HitA1iMILerAr51MRUdCG3dBEE3KQxm2XjIt6gkoCokb0YN97LTfSPdT93//jIxi8bXc1K8EdNKpK1NuZjrzEk8mNBLN3ArtiYiDeIJB/YLxKQtB0ozPT+MX'
 '3LYXpmpgXv7r13OcnE0jk9c6bzvO/7vM95T9VotdokWG7L7Q/atMtfwXJbNoDlttyIdr2qzPdHuVfNYijQ5rJrvkHHEWPFTQ9HO2+vNLHYZxlO8X2vtPdNqSEBAMDZcDT5XV+zamOaf1dRQajYomNo59tdQV4zNcgfdg6sjHXMG6VZb+OZQzxj/64GsLns'
 'ms9ckhv5ou60RgeQmVtb2YqbHs5eaYr8u2wM6i1h2/dceV1B5G+zcUZQ+8zJfTmGpXj5apvD+PLKwYgTW8u5ovqNsZbI64yaJlZt3JdXDnIZNU0s/htLf9LYqm0O4/86AyCBf6dVCzO3tkbdWNKhZxzNGAAAKm56OHdLL79sBPKt9PjVKX2eJVHOqZQevz'
 'olfZ+MCJ7mywEAAFN5rT4Wj2/eU6w1TD7SpHS3xTQ/NkcfMYaOVk+Q9Novrxzk/Ck7Q+dPfxX68vSHWpohxdLGWAv4U3aGfv6hYfa3igoJsYD/xIEdmpP7TKwa4OWNQoATB3ZoLoFoSPZKE7sM+djahpnHvIkCfqk3dz9oF6ptDqOn+XJAzgiqNqb5vzz9'
 'oRYAIOXHr+OaB9cXgBRoAzZHD//8L/+eeAMa3r4LkHJ9gcjrFGiDtTkujcFq0d0AePtbGIE2Fs//H05Wi4DGI56L3GnVwsl9OYYTB3Zo3C29vFzu8EdtF+/2+WXBH+b/sSSs16vKfKbyWj1GA2m/XUUFIQAANa/P5uipBwL2T2N/1RRZTbrFJstcXyByUA'
 '2tuw2KrCZdvLnEO40AK9Yd48wluRHKo0RxYqFDSYeecW6fAOaSXHC39PLLsF/I5WkUZzHJ70RFOjc5+Yh6rtiiY+TAjwAfYy3AylAY0gjW5rig2GJhrkOZL6OmifU07wzEOkcchxYFyHykyGrRgXPg94kA06ONrL3SxNLAP3NrK7vfKkQpF/h65tZWlmYc'
    # ===== OmarPOPe bot - part 2 of 4 =====

 'd1q1YK80sabUkCCneKhFJDzeZd9Yx1nqWPEoP9iKrO8zNOPA98ikEV+ndLfByysHOfTQVRvT/OY9xVoa+NkcPUzm74Yx1gK3u4zBc/UPhZoLfuF2lzF4u8sYHGMtsOLUECsH4GKLjlGiXSS/xzHJY4y1RBkEaRRqUeBGadZb8nhnEQAVHBr48dyKdce4kR'
 '4XbC675jOlhgTP+PwDHXQcMcpFDmfD0eTNZdd8GPrdviSqIWKkIJWniEpS4uECPa5Z0jtKlRSyLzmeUjJOJvz2ShNL66uU1EuVMun9DD0PMplbdDz2MRtnhEtwzXe/xcV8Y31fuAMi3dww85j3zGi0RUREnh5tZPH1/Zbe+fvbU6x1P2gX5Hi/bdhr+HLy'
 'ESeX2GbUNLHhfivRaDo7uhIAADr7vcLLKwe5FTVN7PS3mZzUS4+xFnA/aBc8zZcD509/FZIDf0erJ9jZ702wDXsNOC8c3zbsNUx/m8lJI4GYTBupoC+ymnRUVclq4uJRlBLkQKAkcTrOXIAV645x6/Ms/KDjiPHEgRq/25eUaA6DBsegGUHSoWccRodLt3'
 '8NKYERlRE5yXW/1ZJYkSeC0ZQaEvR5lpjkWZosi8AVQa/8peE9KhmCNNHHvGfu6Wesuc7D4Rztt0T6MwLAyFAgBgDgm+9qhJP7GiPRmaSqABAB3ir7a3aiIp2TSo1S74/gP1f/UKjamOavqz+rqQMIGCYfaUSjOhsCADh/+qvQufqHVCMgqVBGeS2LoKa1'
 'w86BlZ7mywG8hj9lZ8hUXquv2pjmr9qY5h9jLZAC8rkJRhlUnGDyEazlXFT6xOboodhiYV5a1KXYBDkP9qqVHhXCXpT5qCR31tlwJBmBDAA8CXzRw8nr/+aSXMZx5kLkelLQ7rcKYK80sUk+esI9c2sra78lzinsTRka8EnDu9M6H9lKj1+dwuhBgj9WhU'
 'sE+dYFxk6CNnoMAcwluYy5ZB78/EBnXHkCUKKBmvSJia+cV95VVMBU2xzGXQ/aI1RMMzXIA3igyGrS1dWfjRiBGhXp7Peq3of7QbuA43uaLwfcD9qFnzq6NAhcEtBcXwD26gM6KM16S97jn8b+quH6AsCpKFaT+btBbT0iCjGDjiNG5P5RgKs0sSM9LmZ9'
 'noV3NhxNTjr0jMOHTx6lx69OmY0zAiZx0rGSDj3jSA9Jk0Vp9Es6hghqrazXl1OkAAA84xotUrATB3Zo4gU/9kUDRE7uGddoY7k+AACTVbgopYgEP/mapsrQaABy7s5+b0K1zWGUfu6wc2BlKHkz09HqCRomH2nq6s9qcPwx1rJAwaF5YCW1qtrmMIaSNz'
 'MAAP/049ca855i1QfX2e9NuF5V5sNIFus1U7rbYC3ngpdXDnJy0Ukrl5QlbPuekzuHZRByMp2z4WjyyX05hiLr+4zSBNfnWfih50EmViUpFlApJeFSQw9HLji5L8ewueyaj5RncQzpIZfYI/DlZMs7rdqoecpFgA0zj+NSyTzNlwNykiSN/gAAev8QSqbV'
 'NocRDxKoHa2eIEYS9NS0hqCWJrFSsHqaLweKLTomlLyZ+fvHX4SU1CA2Rw/3AmuCtmGvgaZgYQJPHnIKk1wk1KqBj1zNHelxMeiN7rRqQU2jRmApcrDxfsWHu98qwH6rEFGe1IC93ypE+LZSfxLsF+/2+ZECIdDxPKkAVdz0cLTxKm56OKRA8UiWTFYhqK'
 '2JKJU7YNQh6QHJ/+WSQFzRNe8p1prKa/Vy/dAIDJOPNHK1Qpis0s6TgBZpjzjXjJomFq9pKq/VY2Is115eOchJV5fJHAaPjJomlqYqpXS3gdz8FcMPLQpIvZTaA1czEjUwu1t6eUy6HWcuKAIG8wZpfxpokfJcvNvnP7kvx2A2zggI8s1l13w4xkiPixnp'
 'cTFDz4OM3HhY9xSrVIqGuWHmMW+vNLH3W3oTlb43Z8PR5I7WX/jS41en8MD3Se//6Vw3I1WAFJ+NinSJRpBR08T6U3aGFvscRU3fpHM/aBfI2h/8Wy5KKUUHVK92FRWEbMNew66iglDVxjT/ufqHAlm/JM1TYpZBYzGCpVQnEgk1KCW5Uh586XZvaMZxxE'
 'iTZ+23xARRTNCPJpcevzrlbunV0iIcCWIEFCbmAMCgwkUanLtFx7tbeqHipoe707p4oyaMKzJfDApS+oPJOu27xhII6fuT+bsj0ubvsbAnBSvXFwDIh4gXJo0gpbsN3jyZAtg+f3tvnkzBe9XpcLvLGJRbSJsk1iHAJr4uzE6b6+z3JsjlAwBr5FUg9IS0'
 'D/MDnQDWgkV9GciN+YFOyNyi418lfcDQjIEEFFIQd0svP9LjYr75rkZAvi6nKhH9I+sMRdYdGk/4c7KqhC9J62w4aiiy9vkDPa7Z6dHG5DDoGVw/IJUrecooH+g2zDzmh54HmfK6AggbGHzzXY1A0Jzk0uNXp2KhjHLJLnr/yfzd0O4K8krgX8u54LBz6J'
 '3W2bS7gjwAaJQS0jdPokua3kj/fjIFq7cnwxhrgc7+hwm7igpC0uiABoWGNG9QJqbIaoq+RnhMMU8ZoBtALKW16/MsPOYB8VR2Jh16xvEDnSAmvKIhAOQyOJY0KcSoM+g4Ygzr3DD0PMic3JfDyiaR1gIY6XExH5XkzurzPuccZy4AHNghqBmM2Tgj2MNS'
 'rrnEkggNQE1W5YxXqSHwhwAYJqsQAj09swCQOD3ayHa05k7RqM9ioqxmapAHPTCT+bujuP+XEK0Wcn0BiLVcOQIwsbwipDgHBUZBAz8NpKu3J8Nk/m5A2bXa5jB+WpHO4fmFHj2+hnmIIgUypYaEV77oRRlcbBoBYE7uyzEgNVCq7BQXsnIZaHnMDxELPa'
 '+SPmDMEo9JU0RwsQ0ANJlbdPyJP89HKVp/sW8o8vrkvhyjvLIienOsw9HniWsRCdu+58ixM7fo+FdZhcyrMD1B1Uo04vn7oUVN8p7F/ESkZc6GxgXAvni3z9/R+ktkvJEeFzM42miM1fOvcr42Fl05yNFWP9tdQf5gjp6hSYe4J0ANOBk1TWy4mA4yaprY'
 'F9v0HAlGkXN7qIBWAz4ARIA9mb9bXDGuFz2/kuoUy7jStlf/D91htSTY2XA0GcGCCk3CeD8MPQ8yuCq7Yt0xzl5pYmMpa7ZXmlia1GmvNLGkhh1Pi0UixSSSrKMZeh5k8CBzHKzDlwK/vK4AzCW5DCpQ5pJcpryuAJisQupYak2kZdG1PWT0HXQcMUq1fQ'
 'R+sUXHSI9V9tfs9aoy37n6hwINzNU2h1GaFL55MgUZNU1ssUXHxFLR6Wm+HPipo0tTbNExpMpEghBLl8mogufRs8sdAAD3AmuC6PVtw14Drg+Q83vzZCpqzPeq0+G96nTVa6CkqhgBcLHl0u1fQ5lbdPxIDzCkETSfByj/y+fgOHMhkpzhyirtYTsbjhhp'
 'SfR+qwDumWs+XFSzV5qMSsl2rG3oeZAx5SUKcuek7430uBhIzaZGIHNJLoM5CCpKGFn2l+QyzQP0a5CRIV5ZU6mtWHeMy6hZWAKBhvKvrauY6VEvSwMurT5n9fZkeBGmRjRaIG0//9Aw++XpD3UkjyfB39HqCV6vKvP91NElO8a9wJqgXIIqgl40oLr6sw'
 'Fw1kK4JCOE9E7af5X9tZjkd8eY53f7oTDbqCyDntyXY8AH9CrpA2YuDA5Ss3e39PLTo43s/ZbexM1l13zSrXso0w06RPAnjPcv0PoRIMj/TakhAT069iX7kxxeDTxyawpKESNzi46Xcv7MLToeV70/Ksmd/ea7GgEPWZFgCU1uP4CSnk8oR6AWSdtdQZ7N'
    # ===== OmarPOPe bot - part 3 of 4 =====

 '0Uc8KIJ37vI9OOwcWKkWBYqsJl1GTROrRDtiWdHFBSmULfF1Xf1ZDbmjbaIinVOSXcl5FGanzeFYeJDXIq9J22CTQHsYETViiw5GehZa30iPi0nY9j1XVlcAgR6XcOn2r1pULkjtGsFPgnMuNTviWafDHNfZ0EgFKFabyiaXMB+dpIZK6z8y3h+5D2l/6f'
 'mh59kMSQmdDfPfS1haBQjze7wvtbnbKz9j5RQeNGwpJ6/amOavtjkMNJDHkhy7H7QLtmGvETq6/MWWD2H19mgl5sU2PbfJ5ojs4b1eVebTTA3yoeTNDMqWKd1t8GKbnqNFknuBNeL2SGet6rpDuKRC89Ki4/wpO0OGyUcasInzXEB35roBqRAA+A8Pe1np'
 '9Scq0rmw4sWQxvfzDw2zhdlpEaN9Gc6NMCJK1z4S1EL0XGp2lGdNGO8Hx5l+mEvNTvwkL3GWPPe3ntnEhPF+qhyASsig42gyhvDS41en/tOnviKs5vntlZ/JGgw9UhTI0paE8X6Yi3jZ3ClyIUqfZ0kcOt+lON/S41enyHLl+fdcMecLcmDCe4wlfyKN6V'
 'z9Q+HbfHqd0ottei6luw0mKtK5VTZHeNwBmJgT1Zc3CokrelWkWxNhxQbbpqcBdmJ78oLFr2qbw1i18aHfNuzV0xLxTyvSOcPkI034nOFGadbb1fp/wJsnU7DpaYB9sU0vqkLQBtX210awORYoVhk1TeyLF//F4X1V218bb0gK6hQXwtDbrVh3jMvMs/BD'
 'z7MZ2gNPGO+H+y2QGMvK2vo8Cz94a6vRGf6bLO/dMPOYl5YDI4jCD1yQrlUsxWBILy2OY5ED2iyZSHvGNVoa+EmDWmpT86LxCgfXq8p85j3FGlN5rb4wO+vt3u2go+rx4fdIT6umtJzqDgme5stieXNYfrsXWBPMhyndpqcBVskosfyBRu/uBdYE93a36c'
 'wff6Gt6ujyd/Z7YW++RjS6pwHAsV8AcFJF6s3le2JUw+s/DYiGbR+gzkcrF5Iv3u3zT482siM9LiZzi44Py5GLaqHiU1HrBm5fkjbevcFL+RkQmpeOllAXtvstvYnkgXkLrS8pBKhVhMba1GpkYmkkwA47B1beC6wJkoCJt6Gqcqo7JNTVn9WYymv1WDCH'
 'UqOsMhdD6QUZVQyTjzS2Ya/BNuw1nOoW6TVpoJueBthNTwPsKvvryIHvkdFN6VqyD6qj9ReeNIKh50FmfZ6FV+PbUlCV/eXzKA3+4t0+f/P5rne5EBm1tVCNIyNISY+qZuRzqdlA23FGMyi57yPe+5JubllMO3/6q0jV52HnwMpT3SGBlCClDUEkBRNy/l'
 'PdIYE0TmklKC26KBmGnGqU0t0W+bkXNILV25NhoiKdUwP2i216bqIinVu9PRlW2V+ztB8KUGIsYQCJD3V6tJEtLbk6db/FlZiZZ+GRMshp4JFV05nH4DhzAaZHG43I+cV6HlFmNRtnNB0y4NDn5SaChEcj0Dzj0f3NJbnMSI9rQT/SCOT6k3RvfZ6FDxWf'
 'AnLBi8xfMmce883nuxgmq5DZkAf8wu/rSDJKuabUkAB5C2lV+H74WL3+REU6921+OrfK/pp9F5HEVl674LeDbMNicdje7aCTo0GkgdwLrAl2dnsTALwJuHvM/aBdQA7v2VMcsA17DUizSN6Pn/c0fxGIKwqUZr3d++PXOkxexWgwP++J7ckcjabhvFEqVd'
 'qzrPrDWOjZsLYfwYIekaZ7j/S4GNKzkmsGzee74JO8xAV7eeWSVxwDjUb8faL569P6Y6JK7hdWSo6nRxvZipsezmycEXBs2n3hPakl2jTRYCkcHvf0vqv8wjbsNeBOLKRH+P6N0qy3pKcmtXvbsNegtHKMIFPKYRZzHzinv3/8RWQLJbmvuDA7bY6kXpH1'
 'gbD8iQrRog1AzhA6Wn/hpbUs5KZtErxuX5IWKz9NqSEhnipS/Ly90sQqFeyRhoZbHBHU0mhA9i+yvs/825/d2k/yEmeLrO8zOL4U6OT9dLT+wsdzD3LXpwkP8Bu0cGKsXajKRBsa+R5GD9JwSJqGAJW73lJ+8hCNYDJ/N+BeYun8EPSxzHdRBiDlufhA5R'
 'Zx3L4kbaDHNesZ12hxxZcGfgSh3MMXKY9GSybRcqvPCE6yP0YEubINGneX28mG9TrSeyDXCGLV6H/vhj+RGMsilqm8Vh8LiOV4djwJsJLRVtscxhulWW9xg73SdcgtmErjahb7H2TI7YHFCs7p0UYWfy5FLTGVjoWf8YxrtHJGI732oOOIEa9H609TZtT6'
 'ij/1Mv85cl7S89KNP/i+0rzkNP7F0qWlyq60bYPxem7cdILUqTA7be5/4icO8TpkAr6YKKNZ6v8QI/V6aj/iulSq8C4+q+ap47mH/0te//9jWyq90iz/F0nL7Y/clv+HmOW2bADLbbktG8ByW25/wPbfAgLYLVu/2igAAAAASUVORK5CYII='
)
SF=26;MV=12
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
def cmd(i,o,q,s,w,p,h):
 br,ar=Q[q];g='[0:v]scale=-2:%d'%q
 # ===== OmarPOPe bot - part 4 of 4 =====

 if s and SS:
  st='FontSize=%d,Outline=1,Shadow=0,MarginV=%d'%(SF,MV)
  if FN:st='FontName=%s,'%FN+st
  g+=",subtitles='%s':fontsdir='%s':force_style='%s'"%(s,FD,st)
 if w:
  ow=2*round(p*q/h/2);ww=max(24,int(ow*.18))
  g+='[v];[1:v]scale=%d:-1,format=rgba,colorchannelmixer=aa=.65[w];[v][w]overlay=%d:%d[o]'%(ww,max(8,int(ow*.02)),max(8,int(q*.02)))
 else:g+='[o]'
 a=[F,'-i',i]
 if w:a+=['-i',w]
 return a+['-filter_complex',g,'-map','[o]','-map','0:a?','-c:v','libx264','-preset','ultrafast','-b:v',f'{br}k','-maxrate',f'{br*3//2}k','-c:a','aac','-b:a',f'{ar}k','-movflags','+faststart','-progress','pipe:1',o]
async def enc(i,o,q,d,s,w,p,h):
 r=await create_subprocess_exec(*cmd(i,o,q,s,w,p,h),stdout=-1,stderr=-3)
 async for l in r.stdout:
  if l.startswith(b'out_time_us='):P[0]=f'{P[1]} {int(int(l[12:])/1e4/d)}%'
 if await r.wait():raise IOError('ffmpeg')
async def job(c,m,qs,chat,s=''):
 w=seed()
 if not w:raise IOError('اللوجو مش موجود: حط watermark.png في فولدر النوتبوك')
 t='/tmp/j%d'%m.id;os.mkdir(t)
 try:
  i=t+'/i';n=(m.file.name or'v').split('.')[0];P[1]='dl'
  if not await dl(c,m.media,i,m.file.size):raise IOError('dl')
  du,p,h=info(i);du=du or 1
  if s:
   shutil.move(s,t+'/s.srt');s=t+'/s.srt'
  for q in qs:
   o=t+'/%d.mp4'%q;h2=t+'/%d.jpg'%q;P[1]=f'{q}p enc'
   await enc(i,o,q,du,s,w,p,h)
   d,w2,e=info(o)
   X.run([F,'-ss',str(d/2),'-i',o,'-vframes','1','-vf','scale=320:-2',h2],capture_output=1)
   P[1]=f'{q}p up'
   fh=await up(c,o,'%s_%dp.mp4'%(n,q))
   await c.send_file(chat,fh,thumb=h2,mime_type='video/mp4',attributes=[DocumentAttributeVideo(d,w2,e,supports_streaming=True)])
 finally:
  os.system('rm -rf '+t)
def ui(i):
 s=D.get(i,())
 return str(sorted(s))[1:-1]or'-',[[U.inline('%dp'%q,b'%d'%q) for q in Q],[U.inline('GO',b'g'),U.inline('GO+SUB',b's')]]
async def tk(s):
 while 1:
  await sleep(4)
  try:await s.edit(P[0])
  except:pass
async def run(s,m,qs,chat,srt=''):
 async with L:
  z=ensure_future(tk(s))
  try:await job(B,m,qs,chat,srt);P[0]='OK'
  except Exception as x:P[0]=str(x)
  z.cancel()
  try:await s.edit(P[0])
  except:pass
@B.on(V.NewMessage(func=lambda e:e.video and not e.out and(e.post or e.sender_id==O)))
async def h(e):
 t,b=ui(0)
 D[(await e.reply(t,buttons=b)).id]=set()
@B.on(V.CallbackQuery(func=lambda e:e.sender_id==O))
async def k(e):
 s=await e.get_message()
 if e.data not in(b'g',b's'):
  D[s.id]=D.get(s.id,set())^{int(e.data)}
  t,b=ui(s.id)
  await e.edit(t,buttons=b)
  await e.answer()
  return
 qs=sorted(D.pop(s.id,None)or())
 if not qs:return await e.answer('Choose',alert=1)
 await e.answer()
 m=await s.get_reply_message()
 if e.data==b's':
  W.clear();W.update(q=qs,v=m.id,c=e.chat_id,b=s.id)
  return await s.edit('%s\nSend the .srt file now'%', '.join('%dp'%q for q in qs))
 await run(s,m,qs,e.chat_id)
@B.on(V.NewMessage(func=lambda e:e.document and not e.out and e.sender_id==O and(e.file.name or'').lower().endswith('.srt')))
async def r(e):
 if not W:return await e.reply('Send the video first')
 if not SS:return await e.reply('No subtitle filter in this ffmpeg')
 w=dict(W);W.clear()
 p='/tmp/s%d.srt'%e.id
 await e.download_media(p)
 try:
  d=open(p,'rb').read()
  if d[:3]==b'\xef\xbb\xbf':d=d[3:]
  try:t=d.decode('utf8')
  except:t=d.decode('cp1256','ignore')
  if '-->' not in t:raise IOError('not srt')
  open(p,'w',encoding='utf8').write(t)
 except Exception as x:return await e.reply('Bad srt: %s'%x)
 m=await B.get_messages(w['c'],ids=w['v'])
 s=await B.get_messages(w['c'],ids=w['b'])
 if not(m and s):return await e.reply('Video or buttons gone, send again')
 await run(s,m,w['q'],w['c'],p)
print('ffmpeg',F,'subs',SS,'font',FN,'logo',seed())
B.start(bot_token=sec('BOT_TOKEN'))
B.loop.run_until_complete(B.send_message(O,'Bot is up. subs %d, logo %s'%(SS,os.path.basename(seed())or'-')))
B.run_until_disconnected()
