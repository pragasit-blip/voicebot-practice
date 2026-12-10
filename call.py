import sys, webbrowser
from app.rules import precheck

cid = sys.argv[1].upper()
r = precheck(cid)
if not r["ok"]:
    print(f"{cid}: ไม่โทร ({r['reason']})")
    sys.exit(0)
print(f"{cid}: โทรได้ ขออนุญาตก่อนเสนอขาย = {r['needs_permission']}")
webbrowser.open(f"http://127.0.0.1:8000/call/{cid}")