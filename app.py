"""HireDesk • local recruitment portal."""
import os, sqlite3, secrets, re
from pathlib import Path
from datetime import datetime, timedelta, timezone
from flask import Flask, request, session, abort, g, Response
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.exceptions import HTTPException

app = Flask(__name__)
app.config.update(SECRET_KEY=secrets.token_hex(32), MAX_CONTENT_LENGTH=2200000,
                  SESSION_COOKIE_SAMESITE='Strict', SESSION_COOKIE_HTTPONLY=True)
DB = os.getenv('HIRE_DB', str(Path(__file__).with_name('hire.db')))
IST = timezone(timedelta(hours=5, minutes=30))

def connect():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    return db

def setup():
    db = connect()
    with db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users(
          id INTEGER PRIMARY KEY, name TEXT, email TEXT UNIQUE, password TEXT, role TEXT);
        CREATE TABLE IF NOT EXISTS jobs(
          id INTEGER PRIMARY KEY, owner INTEGER REFERENCES users, title TEXT, company TEXT,
          city TEXT, mode TEXT, description TEXT, active INTEGER DEFAULT 1);
        CREATE TABLE IF NOT EXISTS applications(
          id INTEGER PRIMARY KEY, job INTEGER REFERENCES jobs, candidate INTEGER REFERENCES users,
          resume BLOB, note TEXT, status TEXT DEFAULT 'Applied', slot TEXT DEFAULT '',
          venue TEXT DEFAULT '', submitted TEXT, UNIQUE(job,candidate));
        """)
        if not db.execute('SELECT 1 FROM users').fetchone():
            for name,role in [('Asha Rao','candidate'),('Kiran Das','recruiter'),('Portal Admin','admin')]:
                db.execute('INSERT INTO users VALUES(NULL,?,?,?,?)',
                           (name,role+'@demo.test',generate_password_hash('Team3Demo!'),role))
            db.executemany("""INSERT INTO jobs(owner,title,company,city,mode,description)
                              VALUES(2,?,?,?,?,?)""",[
                ('Frontend Developer','Cedar Labs','Bengaluru','Hybrid','Build accessible interfaces using HTML, CSS and JavaScript. Share a project you built and explain one design decision.'),
                ('Python Intern','Cedar Labs','Mysuru','On-site','Develop Flask endpoints, write SQL queries and test integrations. Open to final-year students.'),
                ('QA Analyst','Cedar Labs','Hyderabad','Remote','Design test cases, reproduce defects and automate regression checks using Python.'),
                ('Data Analyst','Cedar Labs','Bengaluru','On-site','Prepare sales reports using SQL and Excel. Present monthly trends to operations teams.')])
    db.close()

setup()

@app.errorhandler(HTTPException)
def error(e):
    return {'error':e.description},e.code

@app.before_request
def begin():
    if not request.path.startswith('/api/'):
        return
    if request.method!='GET' and request.headers.get('X-Hire')!='1':
        abort(403)
    g.db=connect()
    g.user=g.db.execute('SELECT id,name,email,role FROM users WHERE id=?',(session.get('uid'),)).fetchone()
    if not g.user and request.path not in ('/api/login','/api/register','/api/data'):
        abort(401,'Sign in again')

@app.after_request
def finish(response):
    if 'db' in g:
        if response.status_code<400:
            g.db.commit()
        response.headers['Cache-Control']='no-store'
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['X-Frame-Options']='DENY'
    return response

@app.teardown_request
def close(exc):
    if 'db' in g:
        g.db.close()

def field(key,limit=100,required=True):
    s=request.form.get(key,'').strip()
    if (required and not s) or len(s)>limit:
        abort(400,'Check '+key)
    return s

def require(*roles):
    if g.user['role'] not in roles:
        abort(403,'Access denied')

@app.get('/')
def home():
    return app.send_static_file('index.html')

@app.post('/api/login')
@app.post('/api/register')
def signin():
    email=field('email',200).lower()
    password=request.form.get('password','')
    if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',email) or not 8<=len(password)<=128:
        abort(400,'Enter a valid email and an 8–128 character password')
    if request.path.endswith('register'):
        role=field('role')
        if role not in ('candidate','recruiter'):
            abort(403)
        try:
            g.db.execute('INSERT INTO users VALUES(NULL,?,?,?,?)',
                         (field('name'),email,generate_password_hash(password),role))
        except sqlite3.IntegrityError:
            abort(409,'Email already registered')
    u=g.db.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
    if not u or not check_password_hash(u['password'],password):
        abort(401,'Incorrect credentials')
    session.clear()
    session['uid']=u['id']
    return {'ok':True}

@app.post('/api/logout')
def logout():
    session.clear()
    return {'ok':True}

@app.get('/api/data')
def data():
    if not g.user:
        return {'user':None}
    uid,role=g.user['id'],g.user['role']
    def rows(sql,args=()):
        return [dict(r) for r in g.db.execute(sql,args)]
    jobs=rows('SELECT * FROM jobs '+{'candidate':'WHERE active=1','recruiter':'WHERE owner=?','admin':''}[role]
              +' ORDER BY id DESC',(uid,) if role=='recruiter' else ())
    records=rows("""SELECT a.id,a.job,a.note,a.status,a.slot,a.venue,a.submitted,j.title,j.company,u.name,u.email
        FROM applications a JOIN jobs j ON j.id=a.job JOIN users u ON u.id=a.candidate """
        +{'candidate':'WHERE a.candidate=?','recruiter':'WHERE j.owner=?','admin':''}[role]
        +' ORDER BY a.id DESC',() if role=='admin' else (uid,))
    users=rows('SELECT name,email,role FROM users ORDER BY id DESC') if role=='admin' else []
    return dict(user=dict(g.user),jobs=jobs,records=records,users=users)

@app.post('/api/jobs')
@app.post('/api/jobs/<int:jid>')
def job(jid=None):
    require('recruiter')
    values=(field('title'),field('company'),field('city'),field('mode'),field('description',3000),g.user['id'])
    if values[3] not in ('Remote','Hybrid','On-site'):
        abort(400)
    if jid is None:
        g.db.execute('INSERT INTO jobs(title,company,city,mode,description,owner) VALUES(?,?,?,?,?,?)',values)
    elif not g.db.execute('UPDATE jobs SET title=?,company=?,city=?,mode=?,description=? WHERE owner=? AND id=?',values+(jid,)).rowcount:
        abort(403)
    return {'ok':True}

@app.post('/api/toggle/<int:jid>')
def toggle(jid):
    require('admin','recruiter')
    if not g.db.execute("UPDATE jobs SET active=1-active WHERE id=? AND (owner=? OR ?='admin')",
                        (jid,g.user['id'],g.user['role'])).rowcount:
        abort(403)
    return {'ok':True}

@app.post('/api/apply/<int:jid>')
def apply(jid):
    require('candidate')
    f=request.files.get('resume')
    pdf=f.read() if f else b''
    if not pdf.startswith(b'%PDF-') or b'%%EOF' not in pdf[-1024:] or len(pdf)>2097152:
        abort(400,'Attach a PDF up to 2 MiB')
    try:
        result=g.db.execute("""INSERT INTO applications(job,candidate,resume,note,submitted)
            SELECT id,?,?,?,? FROM jobs WHERE id=? AND active=1""",
            (g.user['id'],pdf,field('note',600,False),datetime.now(IST).date().isoformat(),jid))
        if not result.rowcount:
            abort(409,'Job unavailable')
    except sqlite3.IntegrityError:
        abort(409,'Already applied')
    return {'ok':True}

@app.get('/api/resume/<int:aid>')
def resume(aid):
    row=g.db.execute("""SELECT resume FROM applications a JOIN jobs j ON j.id=a.job
        WHERE a.id=? AND (a.candidate=? OR j.owner=?)""",(aid,g.user['id'],g.user['id'])).fetchone()
    if not row:
        abort(403)
    return Response(row[0],mimetype='application/pdf',headers={'Content-Disposition':f'attachment; filename=resume-{aid}.pdf'})

@app.post('/api/status/<int:aid>')
def status(aid):
    require('recruiter')
    stage=field('status')
    if stage not in ('Shortlisted','Interview','Hired','Rejected'):
        abort(400)
    slot=venue=''
    if stage=='Interview':
        slot,venue=field('slot'),field('venue',250)
        try:
            when=datetime.strptime(slot,'%Y-%m-%dT%H:%M').replace(tzinfo=IST)
        except ValueError:
            abort(400,'Invalid interview date')
        if when<=datetime.now(IST):
            abort(400,'Choose a future time in IST')
    if not g.db.execute("""UPDATE applications SET status=?,slot=?,venue=? WHERE id=?
        AND job IN (SELECT id FROM jobs WHERE owner=?)""",(stage,slot,venue,aid,g.user['id'])).rowcount:
        abort(403)
    return {'ok':True}

if __name__=='__main__':
    app.run(port=8003,host='127.0.0.1')
