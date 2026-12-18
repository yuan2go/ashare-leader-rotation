"""Run from the directory containing this file. Standard library only."""
from pathlib import Path
import hashlib, csv, tarfile, io, ast, zipfile
root=Path(__file__).resolve().parent
def digest(data):return hashlib.sha256(data).hexdigest()
def check():
    total=code=0
    for line in (root/'SHA256SUMS').read_text().splitlines():
        h,name=line.split('  ',1)
        if digest((root/name).read_bytes())!=h:raise ValueError(name)
    for i in range(1,35):
        d=root/f'R{i:02}'
        with zipfile.ZipFile(d/'results.xlsx') as book:
            if book.testzip():raise ValueError(d)
        entries=list(csv.DictReader((d/'manifest.tsv').open(encoding='utf8'),delimiter='\t'))
        expected={r['path']:r['sha256'] for r in entries if r['role'] not in ('workbook','external')}
        pieces=sorted(d.glob('evidence.tar.xz.0*')) or [d/'evidence.tar.xz']
        b=b''.join(p.read_bytes() for p in pieces)
        with tarfile.open(fileobj=io.BytesIO(b),mode='r:xz') as t:
            for member in t:
                if not member.isfile() or member.name.startswith('/') or '..' in Path(member.name).parts:raise ValueError(member.name)
                data=t.extractfile(member).read()
                if digest(data)!=expected.pop(member.name):raise ValueError(member.name)
                if member.name.endswith('.py'):ast.parse(data);code+=1
                total+=1
        if expected:raise ValueError(expected)
        print(d.name,len(entries),'verified')
    print('verified',total,'members and',code,'Python sources')
if __name__=='__main__':check()
