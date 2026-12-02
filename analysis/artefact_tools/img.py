import sys,struct,zlib,hashlib
def bmpinfo(d,off=0,tag=''):
    (sz,w,h,pl,bpp,comp,isz,xppm,yppm,clr,imp)=struct.unpack('<IiiHHIIiiII',d[off:off+40])
    return 'DIB hdr=%d %dx%d planes=%d bpp=%d comp=%d imgsize=%d xppm=%d yppm=%d clrUsed=%d clrImportant=%d'%(sz,w,h,pl,bpp,comp,isz,xppm,yppm,clr,imp)
for fn in sys.argv[1:]:
    d=open(fn,'rb').read()
    print('==',fn,len(d),hashlib.md5(d).hexdigest()[:12])
    if d[:2]==b'BM':
        fsz,r1,r2,offb=struct.unpack('<IHHI',d[2:14])
        print('  BMP filesize_field=%d (actual %d) reserved=%d,%d offBits=%d'%(fsz,len(d),r1,r2,offb), bmpinfo(d,14))
        n=(offb-54)//4
        pal=[d[54+4*i:58+4*i] for i in range(n)]
        used=set(d[offb:]) if struct.unpack('<H',d[28:30])[0]==8 else None
        print('  palette entries',n,'first16',' '.join(p[:3][::-1].hex() for p in pal[:16]), 'reserved bytes nonzero:',sum(1 for p in pal if p[3]), 'distinct idx used', len(used) if used else '-', 'trailing after pixel data', len(d)-offb-struct.unpack('<I',d[34:38])[0])
    elif d[:4]==b'\0\0\1\0':
        r,t,n=struct.unpack('<HHH',d[:6])
        for i in range(n):
            w,h,cc,rs,pl,bpp,sz,off=struct.unpack('<BBBBHHII',d[6+16*i:22+16*i])
            print('  ICO entry %d: %dx%d colors=%d reserved=%d planes=%d bpp=%d size=%d off=%d | '%(i,w or 256,h or 256,cc,rs,pl,bpp,sz,off), bmpinfo(d,off) if d[off:off+4]!=b'\x89PNG' else 'PNG')
    elif d[:8]==b'\x89PNG\r\n\x1a\n':
        p=8
        while p<len(d):
            ln,ty=struct.unpack('>I4s',d[p:p+8]); dat=d[p+8:p+8+ln]
            if ty==b'IHDR': print('  IHDR',struct.unpack('>IIBBBBB',dat))
            elif ty in (b'IDAT',):
                if not hasattr(bmpinfo,'x'): pass
            if ty!=b'IDAT': print('  chunk',ty.decode(),ln,dat[:120] if ty not in (b'PLTE',b'IHDR') else '')
            else: print('  chunk IDAT',ln,'zlib hdr',dat[:2].hex())
            p+=12+ln
        print('  trailing',len(d)-p)
    elif d[:2]==b'\xff\xd8':
        p=2
        while p<len(d):
            if d[p]!=0xff: break
            m=d[p+1]
            if m in (0xd8,0x01) or 0xd0<=m<=0xd7: p+=2; continue
            ln=struct.unpack('>H',d[p+2:p+4])[0]; seg=d[p+4:p+2+ln]
            desc=''
            if m==0xe0: desc='JFIF ver %d.%d units %d dens %dx%d thumb %dx%d'%(seg[5],seg[6],seg[7],struct.unpack('>H',seg[8:10])[0],struct.unpack('>H',seg[10:12])[0],seg[12],seg[13]) if seg[:4]==b'JFIF' else repr(seg[:30])
            elif 0xe1<=m<=0xef or m==0xfe: desc=repr(seg[:200])
            elif m==0xdb:
                q=seg; desc='DQT id %d first8 %s'%(q[0]&15,list(q[1:9]))
            elif m in (0xc0,0xc2): desc='SOF%d prec %d %dx%d comps %s'%(m-0xc0,seg[0],struct.unpack('>H',seg[3:5])[0],struct.unpack('>H',seg[1:3])[0],[(seg[6+3*i],hex(seg[7+3*i])) for i in range(seg[5])])
            print('  JPEG marker %02x len %d %s'%(m,ln,desc))
            if m==0xda: break
            p+=2+ln
    elif d[:3]==b'GIF':
        print('  GIF',d[:6],struct.unpack('<HHBBB',d[6:13]), 'comment ext:',b'\x21\xfe' in d, 'app ext:',[d[i+3:i+14] for i in range(len(d)) if d[i:i+3]==b'\x21\xff\x0b'])
    else: print('  unknown',d[:16].hex())
