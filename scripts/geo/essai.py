import sys, datetime as dt, time
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent.parent / "news")]
import build_geo as bg, periods as pe
bg.bn.TIMEOUT = 40
t = time.time()
r = pe.build(dt.datetime.now(dt.timezone.utc), bg)
print("durée", round(time.time() - t))
for k in ("month", "year"):
    print("=====", k, len(r[k]))
    for f in r[k]:
        print(f"{f['score']:.1f} {f['cat']}/{f['kind']} {f['region']} {','.join(f['countries'])} {f['first'][:10]}>{f['date'][:10]} {f['days']}j {len(f['outlets'])}m langues={''.join(sorted(f['intro']))} | {f['title'].get('fr') or 'EN: ' + f['title']['en'][:110]}")
        print("      ", (f["intro"].get("fr") or "")[:160], "||", " / ".join(x["d"][5:10] + " " + x["t"][:70] for x in f["events"][:3]))
