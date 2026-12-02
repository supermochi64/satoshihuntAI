import sys,os,re
def stat(fn):
    d=open(fn,'rb').read()
    crlf=d.count(b'\r\n'); lf=d.count(b'\n')-crlf; cr=d.count(b'\r')-crlf
    bom=d[:3]==b'\xef\xbb\xbf' or d[:2] in (b'\xff\xfe',b'\xfe\xff')
    lines=re.split(rb'\r\n|\n|\r',d)
    tabl=sum(1 for l in lines if l.startswith(b'\t')); spl=sum(1 for l in lines if l.startswith(b' '))
    tabany=sum(1 for l in lines if b'\t' in l)
    trail=sum(1 for l in lines if l!=l.rstrip(b' \t'))
    trail_ws_only=sum(1 for l in lines if l and not l.strip(b' \t'))
    nonascii=[(i,b) for i,b in enumerate(d) if b>127]
    endnl = d.endswith(b'\n')
    ctrlz = d.endswith(b'\x1a')
    return dict(size=len(d),crlf=crlf,lf=lf,cr=cr,bom=bom,tab_lead=tabl,sp_lead=spl,tab_any=tabany,trail=trail,ws_only=trail_ws_only,nonascii=len(nonascii),na_bytes=sorted(set(hex(b) for i,b in nonascii))[:12],endnl=endnl,nlines=len(lines),ctrlz=ctrlz)
for root in sys.argv[1:]:
    print('=====',root)
    print('%-28s %7s %5s %5s %3s %3s %6s %6s %6s %6s %6s %5s %s'%('file','size','CRLF','LF','CR','BOM','tabLd','spLd','tabAny','trail','wsOnly','endNL','nonascii'))
    for dp,dn,fns in os.walk(root):
        for f in sorted(fns):
            p=os.path.join(dp,f)
            if re.search(r'\.(exe|dll|bmp|ico|png|jpg|gif|o|xpm)$',f,re.I): continue
            s=stat(p)
            print('%-28s %7d %5d %5d %3d %3s %6d %6d %6d %6d %6d %5s %s %s'%(os.path.relpath(p,root)[:28],s['size'],s['crlf'],s['lf'],s['cr'],'Y' if s['bom'] else '-',s['tab_lead'],s['sp_lead'],s['tab_any'],s['trail'],s['ws_only'],s['endnl'],s['nonascii'],' '.join(s['na_bytes'])))
