import base64, json, sys, copy
def ticks(b64):
    d=base64.b64decode(b64); n=int.from_bytes(d[2:4],'little'); p=d[4:4+n]; i=0; out=[]
    while i<len(p):
        v=p[i]; i+=1
        if v==0: v=int.from_bytes(p[i:i+2],'big'); i+=2
        out.append(v)
    return d[:2], out, d[4+n:]
def encode(head, t, tail):
    body=bytearray()
    for v in t:
        if v>255: body+=bytes([0])+v.to_bytes(2,'big')
        else: body.append(v)
    return base64.b64encode(bytes(head)+len(body).to_bytes(2,'little')+bytes(body)+tail).decode()
US=269/8192*1000
def parse(t):
    """return list of frames: each list of (space_index) per bit, and bytes"""
    frames=[];i=0;cur=None
    while i<len(t)-1:
        m,s=t[i]*US,t[i+1]*US
        if m>2800 and 1300<s<2200:
            cur=[];frames.append(cur);i+=2;continue
        if cur is not None and m<700:
            if s>5000: cur=None;i+=2;continue
            cur.append(i+1)
        i+=2
    out=[]
    for idx in frames:
        bits=[1 if t[j]*US>900 else 0 for j in idx]
        idx=idx[:len(bits)//8*8]
        by=[sum(bits[k*8+j]<<j for j in range(8)) for k in range(len(idx)//8)]
        out.append((idx,by))
    return out
def set_swing(b64, on):
    head,t,tail=ticks(b64)
    fr=parse(t)
    idx,by=fr[2]
    assert len(by)==19 and by[0]==0x11 and by[1]==0xda, by
    assert sum(by[:18])&0xff==by[18], "checksum mismatch in source"
    one=next(t[j] for j,b in zip(idx,[ (by[k//8]>>(k%8))&1 for k in range(len(idx))]) if b==1)
    zero=next(t[j] for j,b in zip(idx,[ (by[k//8]>>(k%8))&1 for k in range(len(idx))]) if b==0)
    nb=list(by); nb[8]=(nb[8]&0xF0)|(0x0F if on else 0x00); nb[18]=sum(nb[:18])&0xff
    for k in range(len(idx)):
        bit=(nb[k//8]>>(k%8))&1
        t[idx[k]]=one if bit else zero
    out=encode(head,t,tail)
    # verify round trip
    chk=parse(ticks(out)[1])[2][1]
    assert chk==nb, (chk,nb)
    return out
if __name__=="__main__":
    src,dst=sys.argv[1],sys.argv[2]
    d=json.load(open(src))
    c=d["commands"]; new={"off":c["off"]}
    n=0
    for mode,fans in c.items():
        if mode=="off": continue
        new[mode]={}
        for fan,temps in fans.items():
            new[mode][fan]={"off":{}, "vertical":{}}
            for temp,code in temps.items():
                new[mode][fan]["off"][temp]=set_swing(code,False)
                new[mode][fan]["vertical"][temp]=set_swing(code,True)
                n+=1
    out=dict(d); out["swingModes"]=["off","vertical"]; out["commands"]=new
    # keep key order: put swingModes after fanModes
    ordered={}
    for k,v in out.items():
        if k in ("swingModes","commands"): continue
        ordered[k]=v
        if k=="fanModes": ordered["swingModes"]=["off","vertical"]
    ordered["commands"]=new
    json.dump(ordered,open(dst,"w"),indent=2)
    print("codes",n,"->",n*2)
