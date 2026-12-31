"""Write translated plain resources into a new directory, keeping scripts intact."""
from collections import defaultdict
from pathlib import Path
from compile_text import read,sha,encode
import sys,re

def render(src,rows):
    target=[]
    inverse=[]
    pos=0
    total=0
    for row in sorted(rows,key=lambda x:x['at'][1]):
        file,start,end=row['at']
        if start<pos or end>len(src) or sha(src[start:end])!=row['source_sha256']:
            raise ValueError(row['id'])
        original=src[start:end]
        text=row['zh']
        addresses=re.findall(r'[\w.-]{2,}@[\w.-]+\.[A-Za-z]{2,}',original.decode())
        for i,address in enumerate(addresses):
            text=text.replace('{address_'+str(i)+'}',address)
        if file.endswith('.mc') and ('"' in text or text.endswith('\\') or re.findall(r'\r\n|\n|\r|\\.',text)!=row['layout']):
            raise ValueError('脚本文字的引号、换行或转义发生改变 '+row['id'])
        b=text.encode()
        target.extend((src[pos:start],b))
        total+=start-pos
        inverse.append((total,total+len(b),original))
        total+=len(b)
        pos=end
    result=b''.join(target)+src[pos:]
    recovery=[]
    pos=0
    for a,b,v in inverse:
        recovery.extend((result[pos:a],v))
        pos=b
    if b''.join(recovery)+result[pos:]!=src:
        raise ValueError('文本范围外的内容发生变化')
    return result

def build(source,target):
    root=source.resolve(strict=True)
    if target.exists() or target.resolve().is_relative_to(root):
        raise ValueError('请在输入目录之外新建输出')
    groups=defaultdict(list)
    for row in read():
        groups[row['at'][0]].append(row)
    result={}
    for path,rows in groups.items():
        p=root/path
        if not p.resolve(strict=True).is_relative_to(root) or p.suffix not in ('.config','.txt','.mc'):
            raise ValueError(path)
        src=p.read_bytes()
        if sha(src)!=rows[0]['asset_sha256']:
            raise ValueError('原版文件不符 '+path)
        result[path]=render(src,rows)
    target.mkdir()
    for name,b in result.items():
        f=target/name
        f.parent.mkdir(parents=True,exist_ok=True)
        with f.open('xb')as stream:
            stream.write(b)
        if f.read_bytes()!=b:
            raise ValueError(name)
    print(encode({'files':len(result),'rows':sum(map(len,groups.values()))}))

if __name__=='__main__':
    if len(sys.argv)!=3:
        raise SystemExit('python build.py 原版明文目录 输出目录')
    build(Path(sys.argv[1]),Path(sys.argv[2]))
