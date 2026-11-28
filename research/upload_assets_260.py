import json
import urllib.request
from pathlib import Path

ROOT = Path(r"C:\Users\biris\AppData\Local\Temp\opencode\atom-zero-clean")
TOKENS = Path(r"C:\Users\biris\Desktop\tokenlar.txt")
REPO = "byjameson/atom-zero"
TAG = "v2.6.0"

token = ""
for line in TOKENS.read_text(encoding="utf-8", errors="replace").splitlines():
    if line.lower().startswith("github") and ":" in line:
        token = line.split(":", 1)[1].strip()

request = urllib.request.Request(
    f"https://api.github.com/repos/{REPO}/releases/tags/{TAG}",
    headers={"Authorization": f"Bearer {token}",
             "Accept": "application/vnd.github+json",
             "User-Agent": "atomzero-release"})
with urllib.request.urlopen(request, timeout=60) as response:
    release = json.load(response)
release_id = release["id"]

for name in ("atomzero-2.6.0-py3-none-any.whl", "atomzero-2.6.0.tar.gz"):
    data = (ROOT / "dist" / name).read_bytes()
    request = urllib.request.Request(
        f"https://uploads.github.com/repos/{REPO}/releases/{release_id}/assets?name={name}",
        data=data, method="POST",
        headers={"Authorization": f"Bearer {token}",
                 "Accept": "application/vnd.github+json",
                 "Content-Type": "application/octet-stream",
                 "User-Agent": "atomzero-release"})
    with urllib.request.urlopen(request, timeout=120) as response:
        asset = json.load(response)
    print("asset", asset.get("name"), asset.get("size"))
