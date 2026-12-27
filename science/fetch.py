"""Get the pinned research data, only by explicit request. No overwrites."""
import argparse
import hashlib
from pathlib import Path
from urllib.request import urlopen
from current import source
from telex import DIGEST

def get(path, url, size, digest):
    if path.exists():
        data=path.read_bytes()
    else:
        with urlopen(url,timeout=60) as r:
            data=r.read(size+1)
    if len(data)!=size or hashlib.sha256(data).hexdigest()!=digest:
        raise ValueError(f'Unexpected content for {path}')
    if not path.exists():
        with path.open('xb') as f:
            f.write(data)
    print('verified',path)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    dest=parser.parse_args().directory
    dest.mkdir(exist_ok=True,parents=True)
    base='https://zenodo.org/api/records/'
    get(dest/'TELEX_raw.zip',base+'17048214/files/TELEX_raw.zip/content',1895931,DIGEST)
    source(dest,True)
    get(dest/'Santis-observation.mp4',base+'14035777/files/2021-07-24_162404,898636817.mp4/content',
        1297169,'4166d98639d37884da47919f65c6a473c8e43c3b90a9d05e1f45791f4baa1312')
