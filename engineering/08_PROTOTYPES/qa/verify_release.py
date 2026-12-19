"""Verify engineering ZIP path safety, inventory/hashes, UTF-8 docs and local links. No network."""
from pathlib import PurePosixPath,Path
import hashlib, re, sys, zipfile
from posixpath import normpath,dirname,join
from urllib.parse import urlsplit,unquote
def inspect(fname):
    with zipfile.ZipFile(fname) as z:
        names=z.namelist(); assert len(names)==len(set(names)) and z.testzip() is None
        for n in names:
            p=PurePosixPath(n)
            assert not (p.is_absolute() or '..' in p.parts or '\\' in n or ':' in n or p.name.startswith('.') or any(part.startswith('.') for part in p.parts)),n
            assert p.suffix.lower() in {'.md','.py','.sql','.json','.html','.cjs','.txt','.mp4'},n
            assert not z.getinfo(n).is_dir() and z.getinfo(n).file_size>0,n
        raw=z.read('16_MANIFEST.md').decode('utf-8')
        entries=re.findall(r'^([0-9a-f]{64})  (\d+)  (.+)$',raw,re.M)
        assert sorted(n for _,_,n in entries)==sorted(n for n in names if n!='16_MANIFEST.md'), 'manifest mismatch'
        for h,s,n in entries:
            b=z.read(n);assert len(b)==int(s) and hashlib.sha256(b).hexdigest()==h,n
        count=0
        for n in names:
            if not n.endswith('.md'):continue
            val=z.read(n).decode('utf-8')
            for link in re.findall(r'\[[^\]\n]+\]\(([^)\s]+)\)',val):
                if link.startswith(('#','<')) or urlsplit(link).scheme: continue
                actual=normpath(join(dirname(n),unquote(urlsplit(link).path)))
                assert actual in names,(n,link,actual)
                count+=1
        return len(names),count
if __name__=='__main__':
    items,links=inspect(Path(sys.argv[1]));print('PASS: archive CRC, unique clean paths, UTF-8, verified hashes/sizes,',items,'files and',links,'relative markdown links')
