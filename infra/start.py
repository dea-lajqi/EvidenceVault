from pathlib import Path
from subprocess import run
import time, urllib.request, json
root = Path(__file__).resolve().parent
src = root / "upstream"
if not src.exists():
    run(["git","clone","--depth","1","--branch","v0.0.9","https://github.com/compellio/DCAP.Web",src],check=True)
run(["docker","compose","-f",src/"docker-compose.yml","-f",root/"compose.yaml","up","-d","registry-api"],check=True)
for _ in range(60):
    try:
        with urllib.request.urlopen("http://127.0.0.1:8080/swagger/v1/swagger.json",timeout=2) as r:
            paths=json.load(r)["paths"]
        if "/api/v1/TAR" in paths:
            print("Registry ready")
            break
    except OSError:
        pass
    time.sleep(1)
else:
    raise SystemExit("Check Docker and Swagger on port 8080")
