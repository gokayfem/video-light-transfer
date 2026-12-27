"""Install the model and optionally two example clips. Assets are pinned to v2.0.0."""
from pathlib import Path
import argparse, hashlib, subprocess, tempfile

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://github.com/gokayfem/video-light-transfer/releases/download/v2.0.0/'
FILES = {
    'system/depth.onnx': 'afb6a5c28f3b6bf1618c6e43f02073ef9dfdc70e937502d51603e57b0a1df10c',
    'data/peony.mp4': '7245d4059bc8d9cf54309894154d3b413bb2464e857a92f2be71ac6eb1ac7fd4',
    'data/jellyfish.mp4': '5bb323b4987d3b73a5e5d477e09ebc4a0088c85a5a2e332daa4cac65ce6e00a3',
}

def check(path, digest):
    with path.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != digest:
            raise ValueError(f'Checksum mismatch for {path.name}. Existing files are never overwritten.')

def install(path, digest):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        check(path, digest)
    else:
        with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
            asset = Path(tmp) / path.name
            subprocess.run(['curl', '-fL', '--retry', '3', '--proto', '=https',
                            BASE + path.name, '-o', str(asset)], check=True)
            check(asset, digest)
            path.hardlink_to(asset)
    print('Verified', path.name)

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--demo', action='store_true', help='Also download jellyfish.mp4 and peony.mp4')
    args = p.parse_args()
    for name, digest in FILES.items():
        if args.demo or name.endswith('.onnx'):
            install(ROOT / name, digest)
