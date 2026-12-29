"""Private settings and local usage counters."""
from pathlib import Path
import os, sqlite3, time
from contextlib import closing
from dotenv import load_dotenv, dotenv_values, set_key
from fastapi import HTTPException

root=Path(__file__).resolve().parent
env=root/'.env'
load_dotenv(env)
db=root/'.private'/'usage.sqlite3'
defaults=dict(MAX_TURNS_PER_HOUR=20, DAILY_TURN_CAP=300, MAX_AUDIO_BYTES=2000000,
              MAX_TEXT_CHARS=500, PORT=8000, TTS_TIMEOUT=90)

def number(key):
    value=os.getenv(key) or str(defaults[key])
    if not value.isascii() or not value.isdigit() or not 1<=int(value)<=(65535 if key=='PORT' else 2147483647):
        raise ValueError('Check positive integer setting '+key)
    return int(value)

def lang():
    return {'hi':'hi-IN','hinglish':'hi-IN','en':'en-IN'}.get(os.getenv('TTS_LANG'),os.getenv('TTS_LANG') or 'hi-IN')

def reserve():
    db.parent.mkdir(exist_ok=True)
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute('BEGIN IMMEDIATE')
        now=time.time()
        conn.execute('CREATE TABLE IF NOT EXISTS usage (stamp REAL)')
        conn.execute('DELETE FROM usage WHERE stamp<=?',(now-86400,))
        for window,key in [(3600,'MAX_TURNS_PER_HOUR'),(86400,'DAILY_TURN_CAP')]:
            used=conn.execute('SELECT COUNT(*) FROM usage WHERE stamp>?',(now-window,)).fetchone()[0]
            if used>=number(key):
                raise HTTPException(429,'Local limit reached. Check '+key+'.')
        conn.execute('INSERT INTO usage VALUES (?)',(now,))

def edit():
    import getpass, tempfile
    template=root/'.env.example'
    current=dotenv_values(env,interpolate=False)
    changes={}
    print('Enter keeps the current value. A single dash clears an optional field. Private input is hidden.')
    for key,default in dotenv_values(template).items():
        value=current.get(key,default)
        if not default:
            answer=getpass.getpass(key+(' [set]' if value else ' [blank]')+' > ')
        else:
            answer=input(f'{key} [{value or default}] > ')
        choice=answer.strip() or value or default
        if choice=='-':choice=default
        if key in defaults:
            os.environ[key]=choice
            number(key)
        if key=='SARVAM_BASE_URL' and not choice.startswith('https://'):
            raise ValueError('Use a trusted HTTPS API endpoint.')
        if key.endswith('_PATH') and not choice.startswith('/'):
            raise ValueError('Paths must start with /')
        changes[key]=choice
    if input('Save to private .env? [y/N] ').lower()!='y':return
    with tempfile.NamedTemporaryFile(dir=root,delete=False,prefix='.env.',mode='wb') as f:
        tmp=Path(f.name)
        f.write((env if env.exists() else template).read_bytes())
    try:
        for key,value in changes.items():set_key(str(tmp),key,value,quote_mode='always')
        tmp.chmod(0o600)
        tmp.replace(env)
    finally:tmp.unlink(missing_ok=True)
    print('Saved. Restart Kaam to apply changes.')

if __name__=='__main__':
    import sys
    if '--port' in sys.argv:print(number('PORT'))
    else:edit()
