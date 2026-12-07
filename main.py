import json,time,urllib.request,urllib.error

TOKEN='8639905690:AAFYufUwPpLXs2EwK9lsdkuwCXEs-l2DREA'
CHANNEL=''

API='https://api.telegram.org/bot'+TOKEN+'/'

ALL=[
 '5334665890656954850',
 '5206607081334906820',
 '5375129357373165375',
 '5359586068297425068',
 '5951891646445523477',
 '5915873784413296476',
 '6037172504189995680',
 '5856971825526870753',
 '5859331411839816022',
 '4907073609685533708',
]

EMOJI={
 '😐':'5334665890656954850',
 '✔️':'5206607081334906820',
 '🔗':'5375129357373165375',
 '🎵':'5359586068297425068',
 '📰':'5951891646445523477',
 '🧡':'5915873784413296476',
 '🪴':'6037172504189995680',
 '❤️':'5856971825526870753',
 '😠':'4907073609685533708',
}

def call(m,**p):
    d=json.dumps(p).encode('utf8')
    q=urllib.request.Request(API+m,d,{'Content-Type':'application/json'})
    try:
        return json.loads(urllib.request.urlopen(q,timeout=70).read().decode('utf8'))
    except urllib.error.HTTPError as e:
        b=e.read().decode('utf8','ignore')
        try:desc=json.loads(b).get('description',b)
        except Exception:desc=b
        raise RuntimeError(str(e.code)+' '+desc)

def say(chat,txt):
    try:call('sendMessage',chat_id=chat,text=txt)
    except Exception:pass

def clean(t):
    t=t.strip()
    for k in EMOJI:
        if t.startswith(k):t=t[len(k):].strip()
    return t

def learn(m):
    global CHANNEL
    f=m.get('forward_from_chat') or {}
    if f.get('type')=='channel':
        CHANNEL=str(f['id']);return True
    c=m.get('chat') or {}
    if c.get('type')=='channel':
        CHANNEL=str(c['id']);return True
    return False

off=0
print('البوت شغال.')
while True:
    try:
        u=call('getUpdates',offset=off,timeout=50)
    except Exception:
        time.sleep(3);continue
    for up in u.get('result',[]):
        off=up['update_id']+1
        m=up.get('message') or up.get('channel_post') or {}
        if not m:continue
        if learn(m):
            if m.get('chat',{}).get('type')!='channel':
                say(m['chat']['id'],'عرفت القناة '+CHANNEL)
            continue
        txt=(m.get('text') or m.get('caption') or '').strip()
        if not txt:continue
        cid=m['chat']['id']
        if not CHANNEL:
            say(cid,'ابعت فوروارد لأي رسالة من القناة الأول.')
            continue
        eid=None
        for ent in (m.get('entities') or []):
            if ent.get('type')=='custom_emoji':eid=ent.get('custom_emoji_id')
        if not eid:
            for k,v in EMOJI.items():
                if txt.startswith(k):eid=v;break
        if not eid:eid=ALL[int(time.time())%len(ALL)]
        body=clean(txt)
        if not body:
            say(cid,'مفيش كلام أنشره.');continue
        try:
            r=call('sendMessage',chat_id=CHANNEL,text=body)
            mid=r['result']['message_id']
        except Exception as e:
            say(cid,'النشر فشل: '+str(e)[:200]);continue
        try:
            call('setMessageReaction',chat_id=CHANNEL,message_id=mid,
                 reaction=[{'type':'custom_emoji','custom_emoji_id':eid}])
            say(cid,'نشرت في القناة مع التفاعل.')
        except Exception as e:
            say(cid,'نشرت، بس التفاعل مرفوض: '+str(e)[:200])
