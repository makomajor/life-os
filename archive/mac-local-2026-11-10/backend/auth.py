import hashlib,hmac,json,secrets,time
from .store import DATA
COOKIE='life_os_session'
def config():
    return json.loads((DATA/'auth.json').read_text())
def set_password(password):
    if len(password)<10:raise ValueError('Bitte mindestens 10 Zeichen verwenden.')
    DATA.mkdir(mode=0o700,parents=True,exist_ok=True)
    salt=secrets.token_hex(16)
    token=secrets.token_urlsafe(32)
    data={'salt':salt,'hash':hashlib.scrypt(password.encode(),salt=salt.encode(),n=16384,r=8,p=1).hex(),'secret':secrets.token_hex(32),'mcp_token_hash':hashlib.sha256(token.encode()).hexdigest()}
    path=DATA/'auth.json';path.write_text(json.dumps(data));path.chmod(0o600)
    path=DATA/'mcp-token.txt';path.write_text(token);path.chmod(0o600)
def verify(password):
    c=config();value=hashlib.scrypt(password.encode(),salt=c['salt'].encode(),n=16384,r=8,p=1).hex()
    return hmac.compare_digest(value,c['hash'])
def session():
    exp=str(int(time.time())+86400)
    return exp+'.'+hmac.new(bytes.fromhex(config()['secret']),exp.encode(),'sha256').hexdigest()
def authenticated(request):
    raw=request.cookies.get(COOKIE,'')
    try:
        exp,signature=raw.split('.')
        expected=hmac.new(bytes.fromhex(config()['secret']),exp.encode(),'sha256').hexdigest()
        return int(exp)>time.time() and hmac.compare_digest(signature,expected)
    except (ValueError,FileNotFoundError,KeyError):return False

def bearer(request):
    value=request.headers.get('authorization','')
    if not value.startswith('Bearer '):return False
    try:return hmac.compare_digest(hashlib.sha256(value[7:].encode()).hexdigest(),config()['mcp_token_hash'])
    except FileNotFoundError:return False
