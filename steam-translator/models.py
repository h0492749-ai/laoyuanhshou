from pathlib import Path
from hashlib import sha256
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor
from time import sleep

root = Path(__file__).resolve().parent
data = root / 'data'
data.mkdir(exist_ok=True)

def install(line):
    name, digest = line.split()
    dest = data / name
    if dest.exists() and sha256(dest.read_bytes()).hexdigest() == digest:
        return
    for attempt in range(3):
        try:
            with urlopen('https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/' + name, timeout=45) as response:
                content = response.read()
            if sha256(content).hexdigest() != digest:
                raise ValueError('Unexpected SHA-256: ' + name)
            temp = dest.with_suffix('.part')
            temp.write_bytes(content)
            temp.replace(dest)
            print(name, flush=True)
            return
        except OSError:
            if attempt == 2:
                raise
            sleep(2)

with ThreadPoolExecutor(max_workers=4) as pool:
    list(pool.map(install, (root / 'models.sha256').read_text().splitlines()))
