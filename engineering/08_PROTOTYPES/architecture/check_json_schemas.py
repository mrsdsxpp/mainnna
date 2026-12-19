"""Optional supplemental in-memory offline schema check; never installs dependencies."""
from copy import deepcopy
import json
from pathlib import Path
import sys
try:
    from jsonschema import Draft202012Validator, FormatChecker
except ImportError:
    print("SKIP: optional jsonschema unavailable")
    sys.exit(0)
root = Path(__file__).resolve().parent
schema=json.loads((root/"spec-core.schema.json").read_text())
Draft202012Validator.check_schema(schema)
v=Draft202012Validator(schema,format_checker=FormatChecker())
items=json.loads((root/"samples.json").read_text())
for item in items: v.validate(item)
mut=deepcopy(items)
mut[0]["id"]="not-uuid"; mut[1]["payload"]["clock"]="source"; mut[2]["payload"]["seed"]=-1
mut[3]["payload"]["clip_ref"]=None; mut[3]["payload"]["motion_ref"]=None
mut[4]["revision"]=0
assert all(not v.is_valid(x) for x in mut)
print("PASS: schema self-check, 5 positive + 5 negative in-memory fixtures; not full production validation.")
