# Independent ATR(H1) recompute from the Twelve Data connector (bars stamped UTC+11), own code.
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
NY=ZoneInfo("America/New_York"); now=datetime(2026,12,14,21,18,tzinfo=timezone.utc)
bars=[]
for l in open(sys.argv[1]):
    d,o,h,lo,c=l.strip().split(";")
    t=datetime.fromisoformat(d).replace(tzinfo=timezone(timedelta(hours=11))).astimezone(timezone.utc)
    bars.append((t,float(o),float(h),float(lo),float(c)))
bars.sort()
def closed(t):
    n=t.astimezone(NY); return n.hour==17 or (n.weekday()==4 and n.hour>=17) or n.weekday()==5 or (n.weekday()==6 and n.hour<18)
k=[b for b in bars if b[0]+timedelta(hours=1)<=now and not closed(b[0]) and not (b[1]==b[2]==b[3]==b[4])]
print("received",len(bars),"kept",len(k),"first kept",k[0][0],"last kept",k[-1][0])
atr=None
for i,b in enumerate(k):
    tr=b[2]-b[3] if i==0 else max(b[2]-b[3],abs(b[2]-k[i-1][4]),abs(b[3]-k[i-1][4]))
    if i<14: atr=(0 if i==0 else atr)+tr/14 if True else None
    else: atr=(atr*13+tr)/14
last=k[-1]
print("bar open",last[0],"O/H/L/C",last[1:],"ATR $%.4f"%atr,"ATR %% %.4f"%(100*atr/last[4]))
