import sys,re,zlib,struct,hashlib
def objs(d):
    out={}
    for m in re.finditer(rb'\n(\d+) 0 obj\n',d):
        n=int(m.group(1)); s=m.end(); e=d.find(b'endobj',s)
        out[n]=(s,e)
    return out
for fn in sys.argv[1:]:
    d=open(fn,'rb').read(); O=objs(d)
    print('=====',fn.split('/')[-1])
    def stream(n):
        s,e=O[n]; body=d[s:e]
        i=body.find(b'stream\n'); hdr=body[:i]
        m=re.search(rb'/Length (\d+) 0 R',hdr)
        if m:
            ls,le=O[int(m.group(1))]; L=int(d[ls:le].split()[0])
        else: L=int(re.search(rb'/Length (\d+)',hdr).group(1))
        raw=body[i+7:i+7+L]
        return hdr,raw
    for n in sorted(O):
        s,e=O[n]; body=d[s:e]
        m=re.search(rb'/FontName/(\S+).*?/FontFile2 (\d+) 0 R',body,re.S)
        if not m: continue
        hdr,raw=stream(int(m.group(2)))
        ttf=zlib.decompress(raw)
        print(m.group(1).decode(),'ttf bytes',len(ttf),'md5',hashlib.md5(ttf).hexdigest(), 'zlib hdr',raw[:2].hex())
        nt=struct.unpack('>H',ttf[4:6])[0]
        tabs={}
        for i in range(nt):
            tag,cs,off,ln=struct.unpack('>4sIII',ttf[12+16*i:28+16*i]); tabs[tag.decode()]=(off,ln)
        print('   tables',' '.join(f'{k}:{v[1]}' for k,v in tabs.items()))
        if 'head' in tabs:
            off,ln=tabs['head']; h=ttf[off:off+ln]
            ver,rev,cksum,magic,flags,upem=struct.unpack('>IIIIHH',h[:20])
            cr,mo=struct.unpack('>qq',h[20:36])
            import datetime
            ep=datetime.datetime(1904,1,1)
            def dt(x):
                try: return (ep+datetime.timedelta(seconds=x)).isoformat()
                except Exception as ex: return hex(x)
            print('   head fontRevision %.4f'%(rev/65536),'upem',upem,'created',dt(cr),'modified',dt(mo),'flags',hex(flags))
        if 'name' in tabs:
            off,ln=tabs['name']; nm=ttf[off:off+ln]
            fmt,cnt,so=struct.unpack('>HHH',nm[:6])
            for i in range(cnt):
                pid,eid,lid,nid,l,o=struct.unpack('>6H',nm[6+12*i:18+12*i])
                s=nm[so+o:so+o+l]
                try: t=s.decode('utf-16-be') if pid in (0,3) else s.decode('latin1')
                except: t=repr(s)
                print('   name',pid,eid,hex(lid),nid,repr(t[:120]))
    # content stream stats
    for n in sorted(O):
        s,e=O[n]; body=d[s:e]
        if b'/Filter/FlateDecode' in body[:60] and b'/Length1' not in body[:80]:
            try:
                hdr,raw=stream(n); c=zlib.decompress(raw)
                if n<30: print('  content obj',n,'raw',len(raw),'dec',len(c),'zhdr',raw[:2].hex(), c[:60])
            except Exception as ex: print('  obj',n,'ERR',ex)
