import sys,struct,datetime,hashlib,re
RT={1:'CURSOR',2:'BITMAP',3:'ICON',4:'MENU',5:'DIALOG',6:'STRING',7:'FONTDIR',8:'FONT',9:'ACCELERATOR',10:'RCDATA',11:'MESSAGETABLE',12:'GROUP_CURSOR',14:'GROUP_ICON',16:'VERSION',17:'DLGINCLUDE',19:'PLUGPLAY',20:'VXD',21:'ANICURSOR',22:'ANIICON',23:'HTML',24:'MANIFEST'}
def ts(t): return datetime.datetime.utcfromtimestamp(t).strftime('%Y-%m-%d %H:%M:%S UTC') if t else '0'
def parse(fn,full=True):
    d=open(fn,'rb').read()
    print('=====',fn,len(d),'sha256',hashlib.sha256(d).hexdigest()[:16])
    e=struct.unpack('<I',d[0x3c:0x40])[0]
    print('DOS stub bytes 0x40..e_lfanew:',e-0x40,'e_lfanew',hex(e),'Rich:',b'Rich' in d[:e], 'stub md5',hashlib.md5(d[0x40:e]).hexdigest())
    assert d[e:e+4]==b'PE\0\0'
    mach,nsec,tds,symptr,nsym,optsz,chars=struct.unpack('<HHIIIHH',d[e+4:e+24])
    print('Machine %#x nsec %d TimeDateStamp %#x = %s PtrSymTab %#x NSyms %d OptHdr %d Characteristics %#06x'%(mach,nsec,tds,ts(tds),symptr,nsym,optsz,chars))
    o=e+24
    magic,lmaj,lmin,codesz,idsz,udsz,ep,boc,bod,ib,sa,fa,osmaj,osmin,imaj,imin,ssmaj,ssmin,w32v,soi,soh,cks,subsys,dllch=struct.unpack('<HBBIIIIIIIIIHHHHHHIIIIHH',d[o:o+72])
    print('Magic %#x Linker %d.%d SizeCode %#x InitData %#x UninitData %#x EP %#x ImageBase %#x SectAlign %#x FileAlign %#x OSVer %d.%d ImageVer %d.%d SubsysVer %d.%d Win32Ver %d SizeOfImage %#x SizeOfHeaders %#x CheckSum %#x Subsystem %d DllChar %#x'%(magic,lmaj,lmin,codesz,idsz,udsz,ep,ib,sa,fa,osmaj,osmin,imaj,imin,ssmaj,ssmin,w32v,soi,soh,cks,subsys,dllch))
    srs,src,shr,shc,lf,nrva=struct.unpack('<IIIIII',d[o+72:o+96])
    print('StackRes %#x StackCommit %#x HeapRes %#x HeapCommit %#x LoaderFlags %#x NumRvaSizes %d'%(srs,src,shr,shc,lf,nrva))
    dd=[struct.unpack('<II',d[o+96+8*i:o+104+8*i]) for i in range(nrva)]
    names=['EXPORT','IMPORT','RESOURCE','EXCEPTION','SECURITY','BASERELOC','DEBUG','ARCH','GLOBALPTR','TLS','LOADCFG','BOUNDIMP','IAT','DELAYIMP','COMDESC','RES']
    print('DataDirs:',' '.join('%s=%#x/%#x'%(names[i],a,b) for i,(a,b) in enumerate(dd) if a or b))
    so=o+optsz
    secs=[]
    for i in range(nsec):
        nm,vs,va,rs,rp,rel,ln,nrel,nln,ch=struct.unpack('<8sIIIIIIHHI',d[so+40*i:so+40*i+40])
        secs.append((nm.rstrip(b'\0').decode('latin1'),vs,va,rs,rp,ch))
        print('  sec %-8s VSize %#9x VA %#9x RawSize %#9x RawPtr %#9x Char %#010x'%secs[-1])
    def off(rva):
        for nm,vs,va,rs,rp,ch in secs:
            if va<=rva<va+max(vs,rs): return rva-va+rp
        return None
    def cstr(o_):
        z=d.find(b'\0',o_); return d[o_:z].decode('latin1')
    end=max(rp+rs for nm,vs,va,rs,rp,ch in secs)
    print('overlay bytes after last section:',len(d)-end)
    # exports
    if dd[0][0]:
        x=off(dd[0][0]); ch_,tds_,maj,minv,nrva_,base,nf,nn,af,an,ao=struct.unpack('<IIHHIIIIIII',d[x:x+40])
        print('EXPORT dir: TimeDateStamp %s name %s nfuncs %d nnames %d ver %d.%d'%(ts(tds_),cstr(off(nrva_)),nf,nn,maj,minv))
    # imports
    if dd[1][0]:
        x=off(dd[1][0]); imps=[]
        while True:
            oft,tds_,fc,nrva_,ft=struct.unpack('<IIIII',d[x:x+20])
            if not (oft or nrva_ or ft): break
            dll=cstr(off(nrva_)); th=off(oft or ft); fns=[]
            while True:
                v=struct.unpack('<I',d[th:th+4])[0]
                if not v: break
                if v&0x80000000: fns.append('#%d'%(v&0xffff))
                else:
                    ho=off(v); fns.append('%s@%d'%(cstr(ho+2),struct.unpack('<H',d[ho:ho+2])[0]))
                th+=4
            imps.append((dll,tds_,fns)); x+=20
        for dll,t_,fns in imps:
            print('IMPORT %-14s tds=%d n=%d %s'%(dll,t_,len(fns),(' '.join(fns[:400]) if full else '')))
    # debug
    if dd[6][0]:
        x=off(dd[6][0])
        for i in range(dd[6][1]//28):
            c,t_,ma,mi,ty,sz,arva,ptr=struct.unpack('<IIHHIIII',d[x+28*i:x+28*i+28])
            print('DEBUG type %d tds %s size %d ptr %#x'%(ty,ts(t_),sz,ptr), d[ptr:ptr+min(sz,120)])
    # resources
    res=[]
    if dd[2][0]:
        rb=off(dd[2][0])
        def name(v):
            if v&0x80000000:
                p=rb+(v&0x7fffffff); n=struct.unpack('<H',d[p:p+2])[0]
                return d[p+2:p+2+2*n].decode('utf-16-le')
            return v
        def walk(o_,lvl,path):
            ch_,tds_,maj,minv,nn,ni=struct.unpack('<IIHHHH',d[rb+o_:rb+o_+16])
            print('  '*lvl+'RESDIR lvl%d %s Characteristics %#x TimeDateStamp %#x (%s) ver %d.%d named %d ids %d'%(lvl,path,ch_,tds_,ts(tds_),maj,minv,nn,ni))
            for i in range(nn+ni):
                nm,oo=struct.unpack('<II',d[rb+o_+16+8*i:rb+o_+24+8*i])
                n=name(nm)
                if lvl==0 and isinstance(n,int): n=RT.get(n,n)
                if oo&0x80000000: walk(oo&0x7fffffff,lvl+1,path+[n])
                else:
                    rva,sz,cp,rsv=struct.unpack('<IIII',d[rb+oo:rb+oo+16])
                    res.append((path+[n],rva,sz,cp))
        walk(0,0,[])
        for p,rva,sz,cp in res:
            dat=d[off(rva):off(rva)+sz]
            lang=p[2]
            print('RES type=%-12s name=%-22s LANG=%#06x (primary %#x sub %#x) size=%7d codepage=%d md5=%s head=%s'%(p[0],p[1],lang,lang&0x3ff,lang>>10,sz,cp,hashlib.md5(dat).hexdigest()[:12],dat[:16].hex()))
            if p[0] in ('MANIFEST','VERSION') or (p[0]=='RCDATA' and sz<3000):
                print('    ',repr(dat[:3000]))
    return d,secs,res,off
if __name__=='__main__':
    for fn in sys.argv[1:]:
        parse(fn, full=False)
