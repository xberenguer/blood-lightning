"""Retrieve only the selected RAR members of Rachidi & Rubinstein, Zenodo 1208637."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import time
from urllib.request import Request,urlopen

URL='https://zenodo.org/api/records/1208637/files/data.rar/content'
FILES=[
    ('2016-08-04_23.52.46.786364296',83637057,170628654,0xc2a4bceb),
    ('2016-08-04_23.57.00.251191306',572108773,663387814,0x966ca513),
    ('2016-08-10_17.39.08.204241926',1029936575,1123290169,0x7d7ac1b1),
]
def resources(directory):
    if shutil.disk_usage(directory).free < 8.5*2**30:
        raise RuntimeError('Defer archive while storage is low')
    mem=Path('/proc/meminfo')
    if mem.exists() and int(mem.read_text().split('MemAvailable:')[1].split()[0])<2400000:
        raise RuntimeError('Defer archive while memory is low')

def fetch(a,b):
    span=f'bytes={a}-{b}'
    for delay in (0,4,15):
        time.sleep(delay)
        try:
            req=Request(URL,headers={'Range':span,'Accept-Encoding':'identity'})
            with urlopen(req,timeout=50) as stream:
                if stream.status!=206 or stream.getheader('Content-Range')!=f'bytes {a}-{b}/1448157783':
                    raise ValueError('Unexpected response or archive version')
                raw=stream.read(b-a+2)
            if len(raw)!=b-a+1:
                raise ValueError('Truncated response')
            return raw
        except (OSError,ValueError) as err:
            print('Range failed',span,err,flush=True)
            if delay==15:raise

def download(dest):
    dest.mkdir(exist_ok=True,parents=True)
    prefix=fetch(0,19)
    if not prefix.startswith(b'Rar!\x1a\x07\x00'):
        raise ValueError('Unexpected archive header')
    for event,lo,hi,_ in FILES:
        filename=dest/(event+'.rar')
        if not filename.exists():
            part=filename.with_suffix('.rar.part')
            if not part.exists():
                part.write_bytes(prefix)
            with part.open('rb') as f:
                if f.read(20)!=prefix:raise ValueError(part)
            at=lo+part.stat().st_size-20
            with part.open('ab') as f:
                while at<=hi:
                    resources(dest)
                    raw=fetch(at,min(hi,at+7999999))
                    f.write(raw)
                    f.flush()
                    at+=len(raw)
                    print(event,at-lo,'of',hi-lo+1,flush=True)
            if part.stat().st_size!=hi-lo+21:raise ValueError(part)
            part.rename(filename)
        with filename.open('rb') as f:
            print(filename.name,hashlib.file_digest(f,'sha256').hexdigest(),flush=True)
        contents=subprocess.check_output(['bsdtar','-tf',str(filename)],timeout=10).decode().strip().replace('\\','/')
        if contents!='current data/'+event+'/dgtz1_ch1.dat':
            raise ValueError(contents)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    download(parser.parse_args().directory)
