import sys,hashlib,re
for fn in sys.argv[1:]:
    d=open(fn,'rb').read()
    i=d.rfind(b'trailer')
    m=re.search(rb'/DocChecksum /([0-9A-F]+)',d[i:])
    idm=re.search(rb'/ID \[ <([0-9A-F]+)>',d[i:])
    print(fn.split('/')[-1],len(d),'ID',idm and idm.group(1).decode(),'DocChecksum',m and m.group(1).decode())
    if m:
        for name,end in (('upto trailer',i),('upto xref',d.rfind(b'xref\n0 ')), ('whole',len(d))):
            print('   md5',name,end,hashlib.md5(d[:end]).hexdigest().upper(), hashlib.md5(d[:end]).hexdigest().upper()==m.group(1).decode())
    print('   tail after %%EOF:',d[d.rfind(b'%%EOF'):])
    print('   Lang',re.findall(rb'/Lang\(([^)]*)\)',d), 'CreationDate',re.findall(rb'/CreationDate\(([^)]*)\)',d), 'ModDate',re.findall(rb'/ModDate\(([^)]*)\)',d),'Title/Author keys',[k for k in (b'/Title',b'/Author',b'/Subject',b'/Keywords') if k in d])
