import sys,re,zlib,hashlib
for fn in sys.argv[1:]:
    d=open(fn,'rb').read()
    print("=====",fn,len(d),"md5",hashlib.md5(d).hexdigest())
    print("header:",d[:20])
    i=d.rfind(b'trailer')
    print(d[i:].decode('latin1'))
    # info object
    m=re.search(rb'/Info (\d+) 0 R',d[i:])
    n=int(m.group(1))
    j=d.find(b'\n%d 0 obj'%n)
    print(d[j:d.find(b'endobj',j)+6])
    objs=re.findall(rb'\n(\d+) 0 obj',d)
    print("objects:",len(objs),"max",max(int(x) for x in objs))
    # xref
    k=d.rfind(b'xref')
    print(d[k:k+60])
    print("XMP:",b'<x:xmpmeta' in d, "Metadata key:", b'/Metadata' in d)
    # list all non-stream object dicts briefly
    for m in re.finditer(rb'\n(\d+) 0 obj\s*(.*?)(stream|endobj)',d,re.S):
        body=m.group(2)
        if len(body)<400: print(m.group(1).decode(),body.decode('latin1').replace('\n',' ')[:400])
        else: print(m.group(1).decode(),'(long)',body[:200].decode('latin1').replace('\n',' '))
