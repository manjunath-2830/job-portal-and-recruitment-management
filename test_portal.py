import os, sys, tempfile, io
from pathlib import Path
from datetime import datetime,timedelta
sys.path.insert(0,str(Path(__file__).resolve().parent))
with tempfile.NamedTemporaryFile(dir='.',suffix='.db',delete=False) as tmp:
    os.environ['HIRE_DB']=tmp.name
from app import app, IST
app.testing=True
a,b,c,d,e=[app.test_client() for _ in range(5)]
pdf=Path(__file__).with_name('SampleResume.pdf').read_bytes()

def post(client,path,expected=200,**data):
    r=client.post('/api/'+path,data=data,headers={'X-Hire':'1'})
    assert r.status_code==expected,(path,r.status_code,r.data)

def data(client):
    return client.get('/api/data').json

def upload(blob=pdf):
    return (io.BytesIO(blob),'resume.pdf')

try:
    assert a.get('/').status_code==200
    for name in ['app.js','style.css']:
        assert a.get('/static/'+name).status_code==200
    post(a,'jobs',401)
    for client,role in [(a,'candidate'),(b,'recruiter'),(c,'admin')]:
        post(client,'login',email=role+'@demo.test',password='Team3Demo!')
    post(d,'register',403,name='Bad',role='admin',email='x@test.local',password='password')
    for client,role in [(d,'recruiter'),(e,'candidate')]:
        post(client,'register',name='Test',role=role,email=role+'@test.local',password='password')
    assert len(data(c)['users'])==5 and not data(a)['users']
    job=dict(title='Developer',company='Example',city='Mysuru',description='Build APIs',mode='Remote')
    post(a,'jobs',403,**job)
    post(b,'jobs',**job)
    jid=str(data(b)['jobs'][0]['id'])
    job['title']='Python Developer'
    post(b,'jobs/'+jid,**job)
    post(d,'jobs/'+jid,403,**job)
    assert data(a)['jobs'][0]['title']==job['title']
    post(a,'apply/'+jid,400,resume=upload(b'no'))
    post(a,'apply/'+jid,400,resume=upload(b'%PDF-'+b'a'*2097152+b'%%EOF'))
    post(a,'apply/'+jid,resume=upload(),note='Interested')
    post(a,'apply/'+jid,409,resume=upload())
    aid=str(data(b)['records'][0]['id'])
    assert not data(d)['records'] and not data(e)['records']
    for client in [a,b]:
        assert client.get('/api/resume/'+aid).data==pdf
    for client in [c,d,e]:
        assert client.get('/api/resume/'+aid).status_code==403
    post(d,'status/'+aid,403,status='Rejected')
    post(b,'status/'+aid,status='Shortlisted')
    assert data(a)['records'][0]['status']=='Shortlisted'
    post(b,'status/'+aid,400,status='Interview',slot='2020-01-01T10:30',venue='Office')
    slot=(datetime.now(IST)+timedelta(days=1)).strftime('%Y-%m-%dT%H:%M')
    post(b,'status/'+aid,status='Interview',slot=slot,venue='Office')
    assert data(a)['records'][0]['slot']==slot
    post(b,'status/'+aid,status='Hired')
    assert data(a)['records'][0]['status']=='Hired'
    post(e,'apply/'+jid,resume=upload())
    post(b,'status/'+str(data(e)['records'][0]['id']),status='Rejected')
    assert data(e)['records'][0]['status']=='Rejected'
    post(c,'toggle/'+jid)
    assert all(str(x['id'])!=jid for x in data(a)['jobs'])
    post(a,'apply/'+jid,409,resume=upload())
    post(b,'toggle/'+jid)
    post(a,'logout')
    assert data(a)['user'] is None
    print('All recruitment API checks passed')
finally:
    os.unlink(tmp.name)
