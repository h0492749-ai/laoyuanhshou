from pathlib import Path
from hashlib import file_digest
from urllib.request import urlopen
from shutil import copyfileobj
from time import sleep

base = 'https://huggingface.co/JustFrederik/nllb-200-distilled-600M-ct2-int8/resolve/302d78f00e6fdb50a1064059df7c392b735e9d05/'
root = Path(__file__).resolve().parent
folder = root / 'model'
folder.mkdir(exist_ok=True)

def valid(path, digest):
    if not path.is_file():
        return False
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest() == digest

for line in (root / 'offline.sha256').read_text().splitlines():
    name, checksum = line.split()
    dest = folder / name
    if valid(dest, checksum):
        continue
    print('Downloading NLLB (CC BY-NC 4.0):', name, flush=True)
    temp = dest.with_suffix('.part')
    for attempt in range(3):
        try:
            with urlopen(base + name, timeout=100) as response, temp.open('wb') as out:
                copyfileobj(response, out, 1024 * 1024)
            if not valid(temp, checksum):
                raise OSError('SHA-256 mismatch: ' + name)
            temp.replace(dest)
            break
        except OSError:
            if attempt == 2:
                raise
            sleep(3)
