import sys,struct,zlib
HOST={0:'MS-DOS',1:'OS/2',2:'Win32',3:'Unix',4:'MacOS',5:'BeOS'}
def dos(t):
    d=t>>16; tm=t&0xffff
    return '%04d-%02d-%02d %02d:%02d:%02d'%(((d>>9)&0x7f)+1980,(d>>5)&0xf,d&0x1f,(tm>>11)&0x1f,(tm>>5)&0x3f,(tm&0x1f)*2)
def parse(fn,verbose=True):
    d=open(fn,'rb').read()
    print('=====',fn,len(d))
    p=d.find(b'Rar!\x1a\x07\x00')
    print('marker at',p)
    p+=7
    rows=[]
    while p<len(d):
        crc,typ,flags,size=struct.unpack('<HBHH',d[p:p+7])
        hdr=d[p:p+size]
        add=0
        if flags&0x8000 or typ==0x74 or typ==0x7a:
            add=struct.unpack('<I',d[p+7:p+11])[0]
        okcrc=(zlib.crc32(d[p+2:p+size])&0xffff)==crc
        if typ==0x73:
            r1,r2=struct.unpack('<HI',hdr[7:13])
            print('MAIN_HEAD flags=0x%04x size=%d crc_ok=%s reserved=%04x %08x'%(flags,size,okcrc,r1,r2),
                  'volume' if flags&1 else '', 'comment' if flags&2 else '','lock' if flags&4 else '','SOLID' if flags&8 else 'non-solid','newnum' if flags&0x10 else '','AV' if flags&0x20 else '','RECOVERY' if flags&0x40 else '','pwd' if flags&0x80 else '','firstvol' if flags&0x100 else '', 'extra:',hdr[13:].hex())
            add=0
        elif typ==0x74:
            pack,unp,host,fcrc,ftime,unpver,method,nsize,attr=struct.unpack('<IIBIIBBHI',hdr[7:32])
            q=32
            if flags&0x100: q+=8
            name=hdr[q:q+nsize]; q+=nsize
            if flags&0x200:
                z=name.find(b'\0'); name=name[:z] if z>=0 else name
            if flags&0x400: q+=8
            ext={}
            raw_ext=hdr[q:]
            if flags&0x1000:
                ef=struct.unpack('<H',hdr[q:q+2])[0]; q+=2
                for i,nm in enumerate(('mtime','ctime','atime','arctime')):
                    nib=(ef>>((3-i)*4))&0xf
                    if not nib&8: continue
                    if i==0: base=ftime
                    else: base=struct.unpack('<I',hdr[q:q+4])[0]; q+=4
                    cnt=nib&3
                    rem=0
                    for j in range(cnt):
                        rem|=hdr[q]<<((j+3-cnt)*8); q+=1
                    sec1=1 if nib&4 else 0
                    ext[nm]=(dos(base),sec1,rem)  # rem in 100ns units
            def fmt(e):
                b,s,r=e
                # add s seconds + r*100ns
                import datetime
                t=datetime.datetime.strptime(b,'%Y-%m-%d %H:%M:%S')+datetime.timedelta(seconds=s,microseconds=r/10)
                return t.strftime('%Y-%m-%d %H:%M:%S.')+'%07d'%( (t.microsecond*10)+ (r%10))
            dictbits=(flags>>5)&7
            dic={0:'64K',1:'128K',2:'256K',3:'512K',4:'1024K',5:'2048K',6:'4096K',7:'DIR'}[dictbits]
            rows.append(dict(name=name.decode('latin1'),pack=pack,unp=unp,host=host,crc=fcrc,ftime=dos(ftime),unpver=unpver,method=method,attr=attr,flags=flags,dic=dic,ext={k:fmt(v) for k,v in ext.items()},hcrc=okcrc,hsize=size,extraw=raw_ext.hex()))
            if verbose:
                print('%-34s unp=%8d pk=%8d host=%s ver=%d m=0x%02x dict=%s attr=0x%08x fl=0x%04x crc=%08X hcrc=%s'%(name.decode('latin1'),unp,pack,HOST.get(host,host),unpver,method,dic,attr,flags,fcrc,okcrc))
                print('      dos=%s  %s'%(dos(ftime),'  '.join(f'{k}={v}' for k,v in rows[-1]['ext'].items())))
        else:
            print('BLOCK type=0x%02x flags=0x%04x size=%d add=%d crc_ok=%s data=%s'%(typ,flags,size,add,okcrc,hdr[7:40].hex()))
        p+=size+add
        if typ==0x7b: break
    print('trailing bytes after end:',len(d)-p)
    return rows
if __name__=='__main__':
    for fn in sys.argv[1:]: parse(fn)
