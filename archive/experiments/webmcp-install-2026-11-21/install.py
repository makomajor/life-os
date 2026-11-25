"""Install the reviewed browser API bridge, preserving unrelated working changes."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent
expected=json.loads((ROOT/'install-manifest.json').read_text())['sha256']
for file,digest in expected.items():
 p=Path(file)
 if hashlib.sha256(p.read_bytes()).hexdigest()!=digest:raise SystemExit('Changed since preparation: '+file)
base=Path('/Users/mako/Workspace/Code/apps/life-os')
p=base/'web_workspace/server-client.js';s=p.read_text();start='/* ALPHA_LIFEOS_WEBMCP_BEGIN */'
if start in s:s=s.split(start)[0]
s=s.rstrip()+'\n\n'+start+'\n'+(ROOT/'webmcp.js').read_text()+'\n/* ALPHA_LIFEOS_WEBMCP_END */\n'
p.write_text(s)
(base/'web_workspace/workspace.js').write_bytes((ROOT/'workspace.updated.js').read_bytes())
test=(ROOT/'tests/webmcp.test.cjs').read_text().replace("path.join(__dirname,'../webmcp.js')", "path.join(__dirname,'../web_workspace/server-client.js')")
(base/'tests/test_webmcp.cjs').write_text(test)
(base/'docs/ALPHA_COMMANDS.md').write_text((ROOT/'INSTALLATION.md').read_text())
assert p.read_text()==s
print('Installed WebMCP bridge, draft-safe UI notification, tests and API documentation; no backend/auth changes')
