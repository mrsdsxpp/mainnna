"""Model-free four-hour FEATURE timeline spike only; no video decoding."""
import json, platform, time
from rank import SECOND,rank
n=4*3600; db=[-54.]*n
indices=[180,3300,7500,14389]
for i in indices: db[i]=-11
t=time.perf_counter(); result=rank(n*SECOND,db,length=16,limit=10,source="4h-synthetic"); elapsed=time.perf_counter()-t
found=[p["peak_us"]//SECOND for p in result["candidates"]]
if sorted(found)!=indices: raise AssertionError(found)
print(json.dumps(dict(status="PASS",test="all four injected peaks across four-hour synthetic feature array",cpu_wall_seconds=round(elapsed,4),observed_s=found,python=platform.python_version(),scope="Not a multi-hour source decode/Windows/UI benchmark"),indent=2))
