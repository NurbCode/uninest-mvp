from __future__ import annotations
import hashlib, hmac, json, os, re, secrets, socket, sqlite3, time, urllib.error, urllib.request
from contextlib import asynccontextmanager, contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Literal
from fastapi import FastAPI, Depends, HTTPException, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE=Path(__file__).resolve().parent

def load_local_env():
 path=BASE/'.env'
 if not path.is_file():return
 for line in path.read_text(encoding='utf-8').splitlines():
  line=line.strip()
  if not line or line.startswith('#') or '=' not in line:continue
  key,value=line.split('=',1);key=key.strip();value=value.strip().strip('"').strip("'")
  if key:os.environ.setdefault(key,value)

load_local_env()
DB_PATH=Path(os.getenv('UNINEST_DB',str(BASE/'data'/'uninest.sqlite3')))
DB_PATH.parent.mkdir(parents=True,exist_ok=True)
COOKIE='un_session'; SESSION_DAYS=14; ROUNDS=310_000

def now(): return datetime.now(timezone.utc).replace(microsecond=0).isoformat()
def connect():
 c=sqlite3.connect(DB_PATH,timeout=10); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON'); return c
@contextmanager
def db():
 c=connect()
 try: yield c; c.commit()
 except Exception: c.rollback(); raise
 finally: c.close()
def pw_hash(s):
 salt=secrets.token_bytes(16); digest=hashlib.pbkdf2_hmac('sha256',s.encode(),salt,ROUNDS)
 return f'pbkdf2_sha256${ROUNDS}${salt.hex()}${digest.hex()}'
def pw_check(s,encoded):
 try:
  _,r,salt,expected=encoded.split('$'); actual=hashlib.pbkdf2_hmac('sha256',s.encode(),bytes.fromhex(salt),int(r)).hex(); return hmac.compare_digest(actual,expected)
 except (ValueError,TypeError): return False
def thash(s): return hashlib.sha256(s.encode()).hexdigest()
def email_norm(s): return s.strip().lower()
def public_user(row):
 d=dict(row); d.pop('password_hash',None); d.pop('email',None); return d

DEMO_VERSION='2026-12-v2'
DEMO=[
 {'key':'sdu-room-1','campus':'SDU','title':'Светлая отдельная комната у SDU','kind':'room','area':'Каскелен · 1-й микрорайон','rent':72000,'utilities':9000,'deposit':45000,'fee':0,'minutes':12,'rooms':'3 комнаты','floor':'3 этаж','occupancy':3,'share':1,'wifi':1,'fresh':0,'amenities':['desk','washer'],'description':'Отдельная меблированная комната в трёхкомнатной квартире. У окна стоит рабочий стол, в общей кухне есть стиральная машина. До кампуса — примерно 12 минут пешком.','rules':'Тихие часы после 23:00; уборку общей зоны жильцы распределяют по очереди.'},
 {'key':'sdu-share-2','campus':'SDU','title':'Два места в комнате для друзей','kind':'room','area':'Каскелен · центральная часть','rent':48000,'utilities':7000,'deposit':30000,'fee':0,'minutes':15,'rooms':'2 комнаты','floor':'2 этаж','occupancy':4,'share':1,'wifi':1,'fresh':0,'amenities':['furnished','bus_stop'],'description':'В одной комнате предусмотрены две отдельные кровати, поэтому вариант подойдёт друзьям. Кухня общая, рядом остановка автобуса. Коммунальные расходы делятся между жильцами.','rules':'Можно въехать вдвоём; заранее договориться о гостях и графике уборки.'},
 {'key':'sdu-flat-3','campus':'SDU','title':'Двухкомнатная квартира для пары студентов','kind':'apartment','area':'Каскелен · жилой квартал у кампуса','rent':94000,'utilities':12000,'deposit':60000,'fee':0,'minutes':19,'rooms':'2 комнаты','floor':'5 этаж','occupancy':2,'share':1,'wifi':1,'fresh':1,'amenities':['balcony','washer'],'description':'Две отдельные комнаты позволяют разделить пространство для сна и занятий. В квартире есть балкон и стиральная машина; ежемесячная сумма коммунальных указана отдельно.','rules':'Подходит двум студентам; курение в квартире запрещено.'},
 {'key':'kbtu-room-1','campus':'KBTU','title':'Комната с рабочим местом в центре','kind':'room','area':'Алматы · центральный район','rent':118000,'utilities':12000,'deposit':70000,'fee':0,'minutes':11,'rooms':'2 комнаты','floor':'4 этаж','occupancy':2,'share':1,'wifi':1,'fresh':1,'amenities':['desk','furnished'],'description':'Отдельная комната в квартире с общей кухней. В комнате есть письменный стол и шкаф, интернет входит в бытовые удобства. По схеме до KBTU около 11 минут пешком.','rules':'Небольшие вечеринки не подходят; кухню и ванную жильцы убирают по очереди.'},
 {'key':'kbtu-share-2','campus':'KBTU','title':'Место в квартире рядом с остановкой','kind':'room','area':'Алматы · район Толе би','rent':88000,'utilities':11000,'deposit':50000,'fee':10000,'minutes':16,'rooms':'3 комнаты','floor':'2 этаж','occupancy':3,'share':1,'wifi':1,'fresh':0,'amenities':['bus_stop','washer'],'description':'Свободное место в меблированной трёхкомнатной квартире. Общая кухня и стиральная машина; остановка общественного транспорта находится неподалёку. Разовый сбор указан отдельно.','rules':'Оплата коммунальных делится между жильцами; гости — по предварительной договорённости.'},
 {'key':'kbtu-flat-3','campus':'KBTU','title':'Две отдельные комнаты для совместной аренды','kind':'apartment','area':'Алматы · ближе к деловому центру','rent':142000,'utilities':18000,'deposit':90000,'fee':0,'minutes':20,'rooms':'2 комнаты','floor':'6 этаж','occupancy':2,'share':1,'wifi':1,'fresh':1,'amenities':['balcony','desk'],'description':'Двухкомнатная квартира с отдельной кухней: жильцы могут пользоваться комнатами как личными спальнями или рабочими местами. Интернет подключён, коммунальные оплачиваются отдельно.','rules':'В квартире живут два человека; ночная тишина после 22:30.'},
 {'key':'kaznu-room-1','campus':'KazNU','title':'Комната для одного студента у КазНУ','kind':'room','area':'Алматы · КазГУгородок','rent':90000,'utilities':10000,'deposit':50000,'fee':0,'minutes':13,'rooms':'3 комнаты','floor':'3 этаж','occupancy':3,'share':0,'wifi':1,'fresh':0,'amenities':['desk','washer'],'description':'Комната рассчитана на одного жильца, в ней есть кровать, шкаф и место для занятий. Кухня и стиральная машина общие для квартиры; время до кампуса указано ориентировочно.','rules':'Один жилец в комнате; общую кухню оставлять чистой после использования.'},
 {'key':'kaznu-share-2','campus':'KazNU','title':'Комната с двумя отдельными кроватями','kind':'room','area':'Алматы · Бостандыкский район','rent':76000,'utilities':9000,'deposit':40000,'fee':0,'minutes':18,'rooms':'2 комнаты','floor':'1 этаж','occupancy':4,'share':1,'wifi':1,'fresh':1,'amenities':['furnished','bus_stop'],'description':'Комната с двумя отдельными кроватями и общей кухней в квартире. Вариант рассчитан на совместное проживание; до университета можно дойти пешком примерно за 18 минут.','rules':'Подходит друзьям; график сна и гостей нужно согласовать с соседями.'},
 {'key':'kaznu-flat-3','campus':'KazNU','title':'Небольшая квартира с балконом','kind':'apartment','area':'Алматы · рядом с КазГУгородком','rent':126000,'utilities':15000,'deposit':80000,'fee':0,'minutes':14,'rooms':'1 комната','floor':'7 этаж','occupancy':2,'share':1,'wifi':1,'fresh':1,'amenities':['balcony','washer'],'description':'Компактная квартира с отдельной кухней и небольшим балконом. Удобна для одного жильца или пары; стоимость коммунальных платежей не включена в аренду.','rules':'Не курить; при совместной аренде заранее согласовать распределение ежемесячных платежей.'}
]

def init_db():
 with db() as c:
  c.executescript('''
  CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT NOT NULL,email TEXT UNIQUE NOT NULL,password_hash TEXT NOT NULL,account_type TEXT NOT NULL DEFAULT 'student',university TEXT NOT NULL DEFAULT '',monthly_budget INTEGER,student_status TEXT NOT NULL DEFAULT 'self_reported',student_status_checked_at TEXT,student_status_scope TEXT NOT NULL DEFAULT '',created_at TEXT NOT NULL);
  CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,expires_at TEXT NOT NULL,created_at TEXT NOT NULL);
  CREATE TABLE IF NOT EXISTS listings(id INTEGER PRIMARY KEY,owner_id INTEGER REFERENCES users(id) ON DELETE SET NULL,title TEXT NOT NULL,description TEXT NOT NULL,listing_type TEXT NOT NULL,campus TEXT NOT NULL,area TEXT NOT NULL,rent INTEGER NOT NULL,utilities INTEGER,deposit INTEGER,fee INTEGER NOT NULL DEFAULT 0,commute_minutes INTEGER,commute_mode TEXT NOT NULL DEFAULT 'walk',rooms TEXT NOT NULL DEFAULT '',floor TEXT NOT NULL DEFAULT '',occupancy INTEGER,share_allowed INTEGER NOT NULL DEFAULT 0,wifi INTEGER NOT NULL DEFAULT 0,fresh_repair INTEGER NOT NULL DEFAULT 0,availability_status TEXT NOT NULL DEFAULT 'available',available_from TEXT,owner_confirmed_at TEXT,independent_checked_at TEXT,independent_check_note TEXT NOT NULL DEFAULT '',photo_url TEXT NOT NULL DEFAULT '',amenities TEXT NOT NULL DEFAULT '[]',household_rules TEXT NOT NULL DEFAULT '',demo_key TEXT NOT NULL DEFAULT '',is_demo INTEGER NOT NULL DEFAULT 0,active INTEGER NOT NULL DEFAULT 1,created_at TEXT NOT NULL);
  CREATE TABLE IF NOT EXISTS profiles(user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,looking_for TEXT NOT NULL DEFAULT '',budget INTEGER,campus TEXT NOT NULL DEFAULT 'SDU',move_in_date TEXT,stay_length TEXT NOT NULL DEFAULT '',payment_style TEXT NOT NULL DEFAULT '',cleanliness TEXT NOT NULL DEFAULT '',sleep_schedule TEXT NOT NULL DEFAULT '',privacy TEXT NOT NULL DEFAULT '',guest_policy TEXT NOT NULL DEFAULT '',visible INTEGER NOT NULL DEFAULT 1,updated_at TEXT NOT NULL);
  CREATE TABLE IF NOT EXISTS threads(id INTEGER PRIMARY KEY,low_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,high_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,listing_id INTEGER NOT NULL DEFAULT 0,created_at TEXT NOT NULL,last_at TEXT NOT NULL,UNIQUE(low_id,high_id,listing_id));
  CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY,thread_id INTEGER NOT NULL REFERENCES threads(id) ON DELETE CASCADE,sender_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,body TEXT NOT NULL,created_at TEXT NOT NULL,read_at TEXT);
  CREATE TABLE IF NOT EXISTS demo_contacts(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,listing_id INTEGER NOT NULL REFERENCES listings(id) ON DELETE CASCADE,body TEXT NOT NULL,created_at TEXT NOT NULL);
  CREATE TABLE IF NOT EXISTS favorites(user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,listing_id INTEGER NOT NULL REFERENCES listings(id) ON DELETE CASCADE,created_at TEXT NOT NULL,PRIMARY KEY(user_id,listing_id));
  CREATE TABLE IF NOT EXISTS blocks(blocker_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,blocked_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,created_at TEXT NOT NULL,PRIMARY KEY(blocker_id,blocked_id));
  CREATE TABLE IF NOT EXISTS reports(id INTEGER PRIMARY KEY,reporter_id INTEGER NOT NULL REFERENCES users(id),target_id INTEGER REFERENCES users(id),listing_id INTEGER REFERENCES listings(id),reason TEXT NOT NULL,created_at TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'open');
  CREATE TABLE IF NOT EXISTS feedback(id INTEGER PRIMARY KEY,user_id INTEGER REFERENCES users(id),satisfaction INTEGER NOT NULL,search_minutes INTEGER,would_return INTEGER NOT NULL,willingness_to_pay TEXT NOT NULL DEFAULT 'unsure',note TEXT NOT NULL DEFAULT '',created_at TEXT NOT NULL);
  CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,user_id INTEGER REFERENCES users(id),event_name TEXT NOT NULL,listing_id INTEGER,created_at TEXT NOT NULL);
  CREATE INDEX IF NOT EXISTS idx_listings_active ON listings(active,campus,rent); CREATE INDEX IF NOT EXISTS idx_messages_thread ON messages(thread_id,id);
  ''')
  listing_columns={r[1] for r in c.execute('PRAGMA table_info(listings)')}
  if 'photo_url' not in listing_columns:c.execute("ALTER TABLE listings ADD COLUMN photo_url TEXT NOT NULL DEFAULT ''")
  if 'demo_key' not in listing_columns:c.execute("ALTER TABLE listings ADD COLUMN demo_key TEXT NOT NULL DEFAULT ''")
  c.execute('CREATE TABLE IF NOT EXISTS app_meta(key TEXT PRIMARY KEY,value TEXT NOT NULL)')
  if 'willingness_to_pay' not in {r[1] for r in c.execute('PRAGMA table_info(feedback)')}:c.execute("ALTER TABLE feedback ADD COLUMN willingness_to_pay TEXT NOT NULL DEFAULT 'unsure'")
  seeded=c.execute("SELECT value FROM app_meta WHERE key='demo_seed_version'").fetchone()
  if not seeded or seeded['value']!=DEMO_VERSION:
   c.execute('DELETE FROM listings WHERE is_demo=1')
   for item in DEMO:
    desc=item['description']+' Учебный пример: вымышленное объявление, наличие и владелец не подтверждены.'
    c.execute('''INSERT INTO listings(demo_key,title,description,listing_type,campus,area,rent,utilities,deposit,fee,commute_minutes,commute_mode,rooms,floor,occupancy,share_allowed,wifi,fresh_repair,amenities,household_rules,is_demo,active,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1,1,?)''',(
     item['key'],item['title'],desc,item['kind'],item['campus'],item['area'],item['rent'],item['utilities'],item['deposit'],item['fee'],item['minutes'],'walk',item['rooms'],item['floor'],item['occupancy'],item['share'],item['wifi'],item['fresh'],json.dumps(item['amenities'],ensure_ascii=False),item['rules'],now()))
   c.execute("INSERT OR REPLACE INTO app_meta(key,value) VALUES('demo_seed_version',?)",(DEMO_VERSION,))
  admin=email_norm(os.getenv('UNINEST_ADMIN_EMAIL','')); secret=os.getenv('UNINEST_ADMIN_PASSWORD','')
  if admin and len(secret)>=12:
   existing=c.execute('SELECT id FROM users WHERE email=?',(admin,)).fetchone()
   if not existing:c.execute("INSERT INTO users(name,email,password_hash,account_type,student_status,created_at) VALUES('UniNest Moderator',?,?,'admin','not_applicable',?)",(admin,pw_hash(secret),now()))
   else:c.execute("UPDATE users SET account_type='admin' WHERE email=?",(admin,))

class Signup(BaseModel):
 name:str=Field(min_length=2,max_length=80); email:str=Field(min_length=5,max_length=254); password:str=Field(min_length=10,max_length=200); account_type:str='student'; university:str=Field(default='',max_length=100); monthly_budget:int|None=Field(default=None,ge=0,le=10000000); looking_for:str=Field(default='',max_length=1000); visible:bool=False
class Login(BaseModel): email:str; password:str
class ListingIn(BaseModel):
 title:str=Field(min_length=5,max_length=120); description:str=Field(min_length=20,max_length=4000); listing_type:str; campus:str=Field(default='SDU',max_length=100); area:str=Field(min_length=2,max_length=120); rent:int=Field(ge=0,le=50000000); utilities:int|None=Field(default=None,ge=0,le=10000000); deposit:int|None=Field(default=None,ge=0,le=50000000); fee:int=Field(default=0,ge=0,le=10000000); commute_minutes:int|None=Field(default=None,ge=0,le=1440); commute_mode:str='walk'; rooms:str=''; floor:str=''; occupancy:int|None=None; share_allowed:bool=False; wifi:bool=False; fresh_repair:bool=False; availability_status:str='available'; available_from:str|None=None; amenities:list[str]=[]; household_rules:str=''; photo_url:str|None=Field(default=None,max_length=500)
class MessageIn(BaseModel): to_user_id:int; listing_id:int|None=None; body:str=Field(min_length=1,max_length=2000)
class DemoContactIn(BaseModel): listing_id:int; body:str=Field(min_length=1,max_length=2000)
class BodyIn(BaseModel): body:str=Field(min_length=1,max_length=2000)
class ProfileIn(BaseModel): name:str|None=None; university:str|None=None; monthly_budget:int|None=None; looking_for:str|None=None; campus:str|None=None; move_in_date:str|None=None; stay_length:str|None=None; payment_style:str|None=None; cleanliness:str|None=None; sleep_schedule:str|None=None; privacy:str|None=None; guest_policy:str|None=None; visible:bool|None=None
class FeedbackIn(BaseModel): satisfaction:int=Field(ge=1,le=5); search_minutes:int|None=None; would_return:bool; willingness_to_pay:str='unsure'; note:str=Field(default='',max_length=1000)
class SurveyIn(BaseModel):
 university:Literal['SDU','KBTU','KazNU','other']; university_other:str=Field(default='',max_length=80)
 housing_stage:Literal['searching','recent','planning','exploring']
 budget_band:Literal['under_75000','75000_100000','100000_150000','over_150000','not_sure']
 main_challenge:Literal['price','distance','trust','roommates','availability','other']
 useful_feature:Literal['total_cost','campus_route','verified_listings','roommate_search','chat']
 try_service:Literal['yes','maybe','no']; comment:str=Field(default='',max_length=700)
 consent:bool; website:str=Field(default='',max_length=120)
class ReportIn(BaseModel): target_id:int|None=None; listing_id:int|None=None; reason:str=Field(min_length=8,max_length=1000)

@asynccontextmanager
async def lifespan(app):
 init_db()
 yield
app=FastAPI(title='UniNest MVP',version='1.0',lifespan=lifespan); app.mount('/static',StaticFiles(directory=BASE/'static'),name='static')
_survey_hits={}

def user_from(request:Request):
 token=request.cookies.get(COOKIE)
 if not token:return None
 with db() as c:
  row=c.execute('SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=? AND s.expires_at>?',(thash(token),now())).fetchone()
  return public_user(row) if row else None
def need_user(user=Depends(user_from)):
 if not user:raise HTTPException(401,'Требуется войти в аккаунт')
 return user
def need_admin(user=Depends(need_user)):
 if user['account_type']!='admin':raise HTTPException(403,'Доступ модератора')
 return user
def log_event(uid,name,lid=None):
 with db() as c:c.execute('INSERT INTO events(user_id,event_name,listing_id,created_at) VALUES(?,?,?,?)',(uid,name,lid,now()))
def list_dict(row,uid=None):
 d=dict(row); d['amenities']=json.loads(d.get('amenities') or '[]')
 for k in ('share_allowed','wifi','fresh_repair','is_demo','active'):d[k]=bool(d[k])
 d['total_monthly']=None if d['utilities'] is None else d['rent']+d['utilities']
 d['availability_label']='демо · не подтверждено' if d['is_demo'] else ('владелец подтвердил' if d['owner_confirmed_at'] else 'не подтверждалось')
 d['independently_checked']=bool(d.get('independent_checked_at'))
 d.pop('independent_check_note',None)
 d['is_favorite']=False
 if uid:
  with db() as c:d['is_favorite']=bool(c.execute('SELECT 1 FROM favorites WHERE user_id=? AND listing_id=?',(uid,d['id'])).fetchone())
 d.pop('email',None);return d

@app.get('/')
def root():return FileResponse(BASE/'index.html')
@app.get('/{page}.html')
def page(page:str):
 allowed={'catalog','listing','roommates','messages','account','favorites','auth','new-listing','guide','survey','admin'}
 if page not in allowed:raise HTTPException(404,'Страница не найдена')
 return FileResponse(BASE/f'{page}.html')
@app.get('/api/health')
def health():return {'ok':True,'app':'UniNest MVP'}
@app.get('/api/me')
def me(user=Depends(user_from)):
 if not user:return {'authenticated':False,'user':None,'email':None,'profile':None}
 with db() as c:
  p=c.execute('SELECT * FROM profiles WHERE user_id=?',(user['id'],)).fetchone(); e=c.execute('SELECT email FROM users WHERE id=?',(user['id'],)).fetchone()
 return {'authenticated':True,'user':user,'email':e['email'] if e else None,'profile':dict(p) if p else None}
@app.post('/api/signup')
def signup(data:Signup,response:Response):
 email=email_norm(data.email)
 if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email):raise HTTPException(400,'Укажите корректный email')
 if data.account_type not in {'student','owner','both'}:raise HTTPException(400,'Выберите тип аккаунта')
 with db() as c:
  if c.execute('SELECT id FROM users WHERE email=?',(email,)).fetchone():raise HTTPException(409,'Аккаунт с таким email уже есть')
  cur=c.execute('INSERT INTO users(name,email,password_hash,account_type,university,monthly_budget,created_at) VALUES(?,?,?,?,?,?,?)',(data.name.strip(),email,pw_hash(data.password),data.account_type,data.university.strip(),data.monthly_budget,now()));uid=cur.lastrowid
  c.execute('INSERT INTO profiles(user_id,looking_for,budget,campus,visible,updated_at) VALUES(?,?,?,?,?,?)',(uid,data.looking_for.strip(),data.monthly_budget,data.university.strip() or 'SDU',int(data.visible),now()))
 token=secrets.token_urlsafe(36)
 with db() as c:c.execute('INSERT INTO sessions(token_hash,user_id,expires_at,created_at) VALUES(?,?,?,?)',(thash(token),uid,(datetime.now(timezone.utc)+timedelta(days=14)).isoformat(),now()))
 response.set_cookie(COOKIE,token,httponly=True,samesite='lax',max_age=14*86400,secure=os.getenv('UNINEST_HTTPS','0')=='1',path='/')
 with db() as c:row=c.execute('SELECT * FROM users WHERE id=?',(uid,)).fetchone()
 return {'user':public_user(row),'message':'Аккаунт создан. Email и статус студента не проверялись.'}
@app.post('/api/login')
def login(data:Login,response:Response):
 with db() as c:row=c.execute('SELECT * FROM users WHERE email=?',(email_norm(data.email),)).fetchone()
 if not row or not pw_check(data.password,row['password_hash']):raise HTTPException(401,'Неверный email или пароль')
 token=secrets.token_urlsafe(36)
 with db() as c:c.execute('INSERT INTO sessions(token_hash,user_id,expires_at,created_at) VALUES(?,?,?,?)',(thash(token),row['id'],(datetime.now(timezone.utc)+timedelta(days=14)).isoformat(),now()))
 response.set_cookie(COOKIE,token,httponly=True,samesite='lax',max_age=14*86400,secure=os.getenv('UNINEST_HTTPS','0')=='1',path='/')
 return {'user':public_user(row)}
@app.post('/api/logout')
def logout(request:Request,response:Response):
 token=request.cookies.get(COOKIE)
 if token:
  with db() as c:c.execute('DELETE FROM sessions WHERE token_hash=?',(thash(token),))
 response.delete_cookie(COOKIE,path='/');return {'ok':True}
@app.patch('/api/profile')
def update_profile(data:ProfileIn,user=Depends(need_user)):
 fields=data.model_dump(exclude_unset=True);basic={k:fields.pop(k) for k in list(fields) if k in {'name','university','monthly_budget'}}
 allowed={'looking_for','campus','move_in_date','stay_length','payment_style','cleanliness','sleep_schedule','privacy','guest_policy','visible'}
 fields={k:v for k,v in fields.items() if k in allowed}
 with db() as c:
  for k,v in basic.items():
   c.execute(f'UPDATE users SET {k}=? WHERE id=?',(v,user['id']))
   if k=='monthly_budget':c.execute('UPDATE profiles SET budget=?,updated_at=? WHERE user_id=?',(v,now(),user['id']))
  if fields:
   c.execute('INSERT OR IGNORE INTO profiles(user_id,updated_at) VALUES(?,?)',(user['id'],now()))
   for k,v in fields.items():c.execute(f'UPDATE profiles SET {k}=?,updated_at=? WHERE user_id=?',(int(v) if isinstance(v,bool) else v,now(),user['id']))
 return {'ok':True}

@app.get('/api/listings')
def listings(campus:str='',kind:str='',budget:int|None=None,max_minutes:int|None=None,wifi:bool=False,fresh:bool=False,share:bool=False,available_from:str='',favorites:bool=False,user=Depends(user_from)):
 sql='SELECT l.*,u.name AS owner_name FROM listings l LEFT JOIN users u ON u.id=l.owner_id WHERE l.active=1';args=[]
 if campus and campus.lower() not in {'any','all'}:sql+=' AND l.campus=?';args.append(campus)
 if kind:
  type_aliases={'room':['room','Комната','Room','Бөлме'],'apartment':['apartment','Квартира','Apartment','Пәтер'],'dorm':['dorm','Общежитие','Dormitory','Жатақхана']}
  values=type_aliases.get(kind,[kind])
  sql+=' AND l.listing_type IN ('+','.join('?' for _ in values)+')';args.extend(values)
 if budget is not None:sql+=' AND l.utilities IS NOT NULL AND l.rent+l.utilities<=?';args.append(budget)
 if max_minutes is not None:sql+=' AND l.commute_minutes<=?';args.append(max_minutes)
 for flag,col in ((wifi,'wifi'),(fresh,'fresh_repair'),(share,'share_allowed')):
  if flag:sql+=f' AND l.{col}=1'
 if available_from:sql+=' AND l.available_from IS NOT NULL AND l.available_from<=?';args.append(available_from)
 if favorites:
  if not user:raise HTTPException(401,'Войдите, чтобы открыть избранное')
  sql+=' AND EXISTS(SELECT 1 FROM favorites f WHERE f.user_id=? AND f.listing_id=l.id)';args.append(user['id'])
 sql+=' ORDER BY l.is_demo ASC,l.created_at DESC LIMIT 100'
 with db() as c:rows=c.execute(sql,args).fetchall()
 return [list_dict(r,user['id'] if user else None) for r in rows]
@app.get('/api/listings/{lid}')
def listing(lid:int,user=Depends(user_from)):
 with db() as c:r=c.execute('SELECT l.*,u.name AS owner_name FROM listings l LEFT JOIN users u ON u.id=l.owner_id WHERE l.id=? AND l.active=1',(lid,)).fetchone()
 if not r:raise HTTPException(404,'Объявление не найдено')
 d=list_dict(r,user['id'] if user else None);d['contact_enabled']=bool(d['owner_id'] and not d['is_demo'] and user and d['owner_id']!=user['id']);log_event(user['id'] if user else None,'listing_view',lid);return d
@app.post('/api/listings')
def create_listing(data:ListingIn,user=Depends(need_user)):
 if user['account_type'] not in {'owner','both'}:raise HTTPException(403,'Для публикации нужен аккаунт владельца')
 if data.photo_url and not data.photo_url.startswith('https://'):raise HTTPException(400,'Ссылка на фото должна начинаться с https://')
 if data.listing_type not in {'room','apartment','dorm','Комната','Квартира','Общежитие','Room','Apartment','Dormitory','Бөлме','Пәтер','Жатақхана'}:raise HTTPException(400,'Выберите тип жилья')
 if data.availability_status not in {'available','coming_soon','unavailable'}:raise HTTPException(400,'Неверный статус')
 with db() as c:
  cur=c.execute('''INSERT INTO listings(owner_id,title,description,listing_type,campus,area,rent,utilities,deposit,fee,commute_minutes,commute_mode,rooms,floor,occupancy,share_allowed,wifi,fresh_repair,availability_status,available_from,amenities,household_rules,photo_url,active,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',(user['id'],data.title.strip(),data.description.strip(),data.listing_type,data.campus,data.area.strip(),data.rent,data.utilities,data.deposit,data.fee,data.commute_minutes,data.commute_mode,data.rooms,data.floor,data.occupancy,int(data.share_allowed),int(data.wifi),int(data.fresh_repair),data.availability_status,data.available_from,json.dumps(data.amenities,ensure_ascii=False),data.household_rules.strip(),data.photo_url or '',int(data.availability_status!='unavailable'),now()));lid=cur.lastrowid
 log_event(user['id'],'listing_created',lid);return {'id':lid,'message':'Объявление создано. Данные пока предоставлены владельцем и не прошли независимую проверку.'}
@app.patch('/api/listings/{lid}/confirm')
def confirm_listing(lid:int,user=Depends(need_user)):
 with db() as c:
  r=c.execute('SELECT owner_id,is_demo FROM listings WHERE id=?',(lid,)).fetchone()
  if not r:raise HTTPException(404,'Объявление не найдено')
  if r['is_demo'] or r['owner_id']!=user['id']:raise HTTPException(403,'Подтвердить наличие может только владелец')
  c.execute('UPDATE listings SET owner_confirmed_at=? WHERE id=?',(now(),lid))
 return {'ok':True,'scope':'подтверждение владельца, не независимая проверка'}
@app.patch('/api/listings/{lid}/availability')
def availability(lid:int,status:str,user=Depends(need_user)):
 if status not in {'available','coming_soon','unavailable'}:raise HTTPException(400,'Неверный статус')
 with db() as c:
  r=c.execute('SELECT owner_id,is_demo FROM listings WHERE id=?',(lid,)).fetchone()
  if not r:raise HTTPException(404,'Объявление не найдено')
  if r['is_demo'] or (r['owner_id']!=user['id'] and user['account_type']!='admin'):raise HTTPException(403,'Нет прав на изменение')
  c.execute('UPDATE listings SET availability_status=?,active=? WHERE id=?',(status,0 if status=='unavailable' else 1,lid))
 return {'ok':True}
@app.patch('/api/listings/{lid}/verify')
def verify(lid:int,note:str,user=Depends(need_admin)):
 if len(note.strip())<8:raise HTTPException(400,'Укажите область проверки')
 with db() as c:
  cur=c.execute('UPDATE listings SET independent_checked_at=?,independent_check_note=? WHERE id=? AND is_demo=0',(now(),note.strip(),lid))
  if not cur.rowcount:raise HTTPException(404,'Реальное объявление не найдено')
 return {'ok':True,'note':note.strip()}
@app.put('/api/favorites/{lid}')
def favorite(lid:int,user=Depends(need_user)):
 with db() as c:
  if not c.execute('SELECT id FROM listings WHERE id=? AND active=1',(lid,)).fetchone():raise HTTPException(404,'Объявление не найдено')
  c.execute('INSERT OR IGNORE INTO favorites(user_id,listing_id,created_at) VALUES(?,?,?)',(user['id'],lid,now()))
 return {'ok':True}
@app.delete('/api/favorites/{lid}')
def unfavorite(lid:int,user=Depends(need_user)):
 with db() as c:c.execute('DELETE FROM favorites WHERE user_id=? AND listing_id=?',(user['id'],lid))
 return {'ok':True}

@app.get('/api/roommates')
def roommates(campus:str='',budget:int|None=None,user=Depends(user_from)):
 sql='SELECT u.id AS user_id,u.name,u.university,u.monthly_budget,u.student_status,p.* FROM profiles p JOIN users u ON u.id=p.user_id WHERE p.visible=1';args=[]
 if campus and campus.lower() not in {'any','all'}:sql+=' AND p.campus=?';args.append(campus)
 if budget is not None:sql+=' AND (p.budget IS NULL OR p.budget<=?)';args.append(budget)
 if user:sql+=' AND u.id<>?';args.append(user['id'])
 sql+=' ORDER BY p.updated_at DESC LIMIT 60'
 with db() as c:rows=c.execute(sql,args).fetchall()
 keys=('user_id','name','university','monthly_budget','student_status','looking_for','budget','campus','move_in_date','stay_length','payment_style','cleanliness','sleep_schedule','privacy','guest_policy','updated_at')
 return [{k:r[k] for k in keys} for r in rows]

@app.post('/api/messages')
def start_message(data:MessageIn,user=Depends(need_user)):
 if data.to_user_id==user['id']:raise HTTPException(400,'Нельзя написать самому себе')
 lid=data.listing_id or 0
 with db() as c:
  recipient=c.execute('SELECT id FROM users WHERE id=?',(data.to_user_id,)).fetchone()
  if not recipient:raise HTTPException(404,'Пользователь не найден')
  if lid:
   l=c.execute('SELECT owner_id,is_demo,active FROM listings WHERE id=?',(lid,)).fetchone()
   if not l or not l['active']:raise HTTPException(404,'Объявление недоступно')
   if l['is_demo']:raise HTTPException(400,'Демо-объявления не принимают сообщения')
   if l['owner_id'] not in {user['id'],data.to_user_id}:raise HTTPException(403,'Контакт не связан с объявлением')
  if c.execute('SELECT 1 FROM blocks WHERE (blocker_id=? AND blocked_id=?) OR (blocker_id=? AND blocked_id=?)',(user['id'],data.to_user_id,data.to_user_id,user['id'])).fetchone():raise HTTPException(403,'Переписка недоступна')
  low,high=sorted([user['id'],data.to_user_id]);c.execute('INSERT OR IGNORE INTO threads(low_id,high_id,listing_id,created_at,last_at) VALUES(?,?,?,?,?)',(low,high,lid,now(),now()))
  tid=c.execute('SELECT id FROM threads WHERE low_id=? AND high_id=? AND listing_id=?',(low,high,lid)).fetchone()['id']
  c.execute('INSERT INTO messages(thread_id,sender_id,body,created_at) VALUES(?,?,?,?)',(tid,user['id'],data.body.strip(),now()));c.execute('UPDATE threads SET last_at=? WHERE id=?',(now(),tid))
 log_event(user['id'],'contact_started',lid or None);return {'thread_id':tid}
@app.get('/api/messages')
def inbox(user=Depends(need_user)):
 with db() as c:rows=c.execute('''SELECT t.*,CASE WHEN t.low_id=? THEN b.id ELSE a.id END AS other_id,CASE WHEN t.low_id=? THEN b.name ELSE a.name END AS other_name,l.title AS listing_title,(SELECT body FROM messages m WHERE m.thread_id=t.id ORDER BY m.id DESC LIMIT 1) AS last_body,(SELECT COUNT(*) FROM messages m WHERE m.thread_id=t.id AND m.sender_id<>? AND m.read_at IS NULL) AS unread FROM threads t JOIN users a ON a.id=t.low_id JOIN users b ON b.id=t.high_id LEFT JOIN listings l ON l.id=t.listing_id WHERE t.low_id=? OR t.high_id=? ORDER BY t.last_at DESC''',(user['id'],user['id'],user['id'],user['id'],user['id'])).fetchall()
 return [dict(r) for r in rows]
@app.post('/api/demo-contacts')
def create_demo_contact(data:DemoContactIn,user=Depends(need_user)):
 body=data.body.strip()
 if not body:raise HTTPException(422,'Сообщение не может быть пустым')
 with db() as c:
  listing=c.execute('SELECT id FROM listings WHERE id=? AND active=1 AND is_demo=1',(data.listing_id,)).fetchone()
  if not listing:raise HTTPException(404,'Учебное объявление не найдено')
  cur=c.execute('INSERT INTO demo_contacts(user_id,listing_id,body,created_at) VALUES(?,?,?,?)',(user['id'],data.listing_id,body,now()))
  contact_id=cur.lastrowid
 log_event(user['id'],'contact_started',data.listing_id)
 return {'id':contact_id,'saved':True}

@app.get('/api/demo-contacts')
def demo_contacts(user=Depends(need_user)):
 with db() as c:rows=c.execute('''SELECT d.id,d.listing_id,d.body,d.created_at,l.title AS listing_title,l.campus FROM demo_contacts d JOIN listings l ON l.id=d.listing_id WHERE d.user_id=? ORDER BY d.created_at DESC''',(user['id'],)).fetchall()
 return [dict(r) for r in rows]

@app.get('/api/messages/{tid}')
def conversation(tid:int,user=Depends(need_user)):
 with db() as c:
  t=c.execute('SELECT * FROM threads WHERE id=? AND (low_id=? OR high_id=?)',(tid,user['id'],user['id'])).fetchone()
  if not t:raise HTTPException(404,'Переписка не найдена')
  oid=t['high_id'] if t['low_id']==user['id'] else t['low_id'];other=c.execute('SELECT id,name FROM users WHERE id=?',(oid,)).fetchone();title=c.execute('SELECT title FROM listings WHERE id=?',(t['listing_id'],)).fetchone() if t['listing_id'] else None
  msgs=c.execute('SELECT id,sender_id,body,created_at,read_at FROM messages WHERE thread_id=? ORDER BY id',(tid,)).fetchall();c.execute('UPDATE messages SET read_at=? WHERE thread_id=? AND sender_id<>? AND read_at IS NULL',(now(),tid,user['id']))
 return {'thread_id':tid,'other_user':dict(other),'listing_title':title['title'] if title else None,'messages':[dict(m) for m in msgs]}
@app.post('/api/messages/{tid}')
def reply(tid:int,data:BodyIn,user=Depends(need_user)):
 with db() as c:
  t=c.execute('SELECT * FROM threads WHERE id=? AND (low_id=? OR high_id=?)',(tid,user['id'],user['id'])).fetchone()
  if not t:raise HTTPException(404,'Переписка не найдена')
  oid=t['high_id'] if t['low_id']==user['id'] else t['low_id']
  if c.execute('SELECT 1 FROM blocks WHERE (blocker_id=? AND blocked_id=?) OR (blocker_id=? AND blocked_id=?)',(user['id'],oid,oid,user['id'])).fetchone():raise HTTPException(403,'Переписка недоступна')
  c.execute('INSERT INTO messages(thread_id,sender_id,body,created_at) VALUES(?,?,?,?)',(tid,user['id'],data.body.strip(),now()));c.execute('UPDATE threads SET last_at=? WHERE id=?',(now(),tid))
 return {'ok':True}
@app.post('/api/blocks/{oid}')
def block(oid:int,user=Depends(need_user)):
 if oid==user['id']:raise HTTPException(400,'Нельзя заблокировать себя')
 with db() as c:c.execute('INSERT OR IGNORE INTO blocks(blocker_id,blocked_id,created_at) VALUES(?,?,?)',(user['id'],oid,now()))
 return {'ok':True}
@app.post('/api/reports')
def report(data:ReportIn,user=Depends(need_user)):
 if not data.target_id and not data.listing_id:raise HTTPException(400,'Выберите объявление или пользователя')
 with db() as c:c.execute('INSERT INTO reports(reporter_id,target_id,listing_id,reason,created_at) VALUES(?,?,?,?,?)',(user['id'],data.target_id,data.listing_id,data.reason.strip(),now()))
 return {'ok':True,'message':'Жалоба отправлена модератору'}
@app.post('/api/feedback')
def feedback(data:FeedbackIn,user=Depends(user_from)):
 if data.willingness_to_pay not in {'free_only','one_time','monthly','provider_pays','none','unsure'}:raise HTTPException(400,'Выберите вариант оплаты')
 with db() as c:c.execute('INSERT INTO feedback(user_id,satisfaction,search_minutes,would_return,willingness_to_pay,note,created_at) VALUES(?,?,?,?,?,?,?)',(user['id'] if user else None,data.satisfaction,data.search_minutes,int(data.would_return),data.willingness_to_pay,data.note.strip(),now()))
 log_event(user['id'] if user else None,'feedback_submitted');return {'ok':True}

@app.get('/api/survey/status')
def survey_status():
 return {'enabled':bool(os.getenv('UNINEST_SHEETS_WEB_APP_URL','').strip() and os.getenv('UNINEST_SURVEY_SHARED_SECRET','').strip())}

def check_survey_rate(request:Request):
 address=request.headers.get('cf-connecting-ip','').strip() or (request.client.host if request.client else 'unknown')
 current=time.monotonic();recent=[stamp for stamp in _survey_hits.get(address,[]) if current-stamp<1800]
 if len(recent)>=8:raise HTTPException(429,'Слишком много ответов. Попробуйте позже.')
 recent.append(current);_survey_hits[address]=recent

@app.post('/api/survey')
def submit_survey(data:SurveyIn,request:Request):
 check_survey_rate(request)
 if data.website.strip():return {'ok':True}
 if not data.consent:raise HTTPException(400,'Нужно согласие на использование анонимных ответов.')
 endpoint=os.getenv('UNINEST_SHEETS_WEB_APP_URL','').strip();secret=os.getenv('UNINEST_SURVEY_SHARED_SECRET','').strip()
 if not endpoint or not secret:raise HTTPException(503,'Google Sheets ещё не подключён к опросу.')
 payload=data.model_dump(exclude={'website'});payload['comment']=data.comment.strip();payload.update({'created_at':now(),'source':'UniNest MVP','token':secret})
 request_body=json.dumps(payload,ensure_ascii=False).encode('utf-8')
 outgoing=urllib.request.Request(endpoint,data=request_body,headers={'Content-Type':'application/json; charset=utf-8'},method='POST')
 try:
  with urllib.request.urlopen(outgoing,timeout=15) as response:result=json.loads(response.read(4096).decode('utf-8'))
 except (urllib.error.URLError,TimeoutError,OSError,ValueError):
  raise HTTPException(502,'Не удалось отправить ответ в Google Sheets. Попробуйте позже.')
 if not isinstance(result,dict) or result.get('ok') is not True:raise HTTPException(502,'Google Sheets не подтвердил сохранение ответа.')
 return {'ok':True}

@app.get('/api/admin/survey')
def admin_survey(user=Depends(need_admin)):
 endpoint=os.getenv('UNINEST_SHEETS_WEB_APP_URL','').strip();secret=os.getenv('UNINEST_SURVEY_SHARED_SECRET','').strip()
 if not endpoint or not secret:raise HTTPException(503,'Google Sheets ещё не подключён к опросу.')
 payload=json.dumps({'action':'read_responses','token':secret}).encode('utf-8')
 outgoing=urllib.request.Request(endpoint,data=payload,headers={'Content-Type':'application/json; charset=utf-8'},method='POST')
 try:
  with urllib.request.urlopen(outgoing,timeout=20) as response:result=json.loads(response.read(1_500_000).decode('utf-8'))
 except (urllib.error.URLError,TimeoutError,OSError,ValueError):
  raise HTTPException(502,'Не удалось загрузить ответы из Google Sheets.')
 if not isinstance(result,dict) or result.get('ok') is not True or not isinstance(result.get('responses'),list):
  raise HTTPException(502,'Google Sheets не вернул данные опроса.')
 responses=result['responses'][:500]
 return {'responses':responses,'total':int(result.get('total',len(responses)))}

@app.post('/api/events')
def event(event_name:str,listing_id:int|None=None,user=Depends(user_from)):
 if event_name not in {'search','filter_used','repeat_visit'}:raise HTTPException(400,'Недопустимое событие')
 log_event(user['id'] if user else None,event_name,listing_id);return {'ok':True}
@app.get('/api/admin/metrics')
def metrics(user=Depends(need_admin)):
 with db() as c:
  counts={'users':c.execute("SELECT COUNT(*) FROM users WHERE account_type<>'admin'").fetchone()[0],'active_listings':c.execute('SELECT COUNT(*) FROM listings WHERE active=1 AND is_demo=0').fetchone()[0],'messages':c.execute('SELECT COUNT(*) FROM messages').fetchone()[0],'contacts':c.execute("SELECT COUNT(*) FROM events WHERE event_name='contact_started'").fetchone()[0],'repeat_users':c.execute('SELECT COUNT(*) FROM (SELECT user_id FROM events WHERE user_id IS NOT NULL GROUP BY user_id HAVING COUNT(DISTINCT date(created_at))>1)').fetchone()[0],'feedback_count':c.execute('SELECT COUNT(*) FROM feedback').fetchone()[0],'average_satisfaction':c.execute('SELECT ROUND(AVG(satisfaction),1) FROM feedback').fetchone()[0],'open_reports':c.execute("SELECT COUNT(*) FROM reports WHERE status='open'").fetchone()[0]}
  rows=c.execute('SELECT id,title,campus,area,owner_confirmed_at,independent_checked_at,created_at FROM listings WHERE active=1 AND is_demo=0 ORDER BY created_at DESC').fetchall()
 return {'metrics':counts,'listings':[dict(r) for r in rows]}
@app.get('/api/admin/reports')
def admin_reports(user=Depends(need_admin)):
 with db() as c:rows=c.execute("SELECT r.*,u.name AS reporter,l.title AS listing_title FROM reports r JOIN users u ON u.id=r.reporter_id LEFT JOIN listings l ON l.id=r.listing_id WHERE r.status='open' ORDER BY r.created_at").fetchall()
 return [dict(r) for r in rows]
@app.get('/api/admin/feedback')
def admin_feedback(user=Depends(need_admin)):
 with db() as c:rows=c.execute('SELECT f.*,u.name FROM feedback f LEFT JOIN users u ON u.id=f.user_id ORDER BY f.created_at DESC LIMIT 200').fetchall()
 return [dict(r) for r in rows]

def local_ip():
 try:
  s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);s.connect(('192.0.2.1',80));ip=s.getsockname()[0];s.close();return ip
 except OSError:return '<IP ноутбука>'
if __name__=='__main__':
 import uvicorn
 print(f'Local: http://127.0.0.1:8000 | LAN: http://{local_ip()}:8000')
 uvicorn.run('app:app',host='0.0.0.0',port=int(os.getenv('PORT','8000')),reload=False)

@app.get('/api/my/listings')
def my_listings(user=Depends(need_user)):
 with db() as c:rows=c.execute('SELECT * FROM listings WHERE owner_id=? ORDER BY created_at DESC',(user['id'],)).fetchall()
 return [list_dict(r,user['id']) for r in rows]


@app.get('/api/admin/users')
def admin_users(user=Depends(need_admin)):
 with db() as c:rows=c.execute("SELECT id,name,email,university,student_status,student_status_checked_at,student_status_scope,created_at FROM users WHERE account_type<>'admin' ORDER BY created_at DESC").fetchall()
 return [dict(r) for r in rows]
@app.patch('/api/admin/users/{uid}/student-check')
def student_check(uid:int,scope:str,user=Depends(need_admin)):
 if len(scope.strip())<8:raise HTTPException(400,'Опишите, что именно проверено')
 with db() as c:
  cur=c.execute("UPDATE users SET student_status='manually_checked',student_status_checked_at=?,student_status_scope=? WHERE id=? AND account_type<>'admin'",(now(),scope.strip(),uid))
  if not cur.rowcount:raise HTTPException(404,'Аккаунт не найден')
 return {'ok':True,'scope':scope.strip()}

@app.get('/api/my/listings/{lid}')
def my_listing_detail(lid:int,user=Depends(need_user)):
 with db() as c:r=c.execute('SELECT * FROM listings WHERE id=? AND owner_id=? AND is_demo=0',(lid,user['id'])).fetchone()
 if not r:raise HTTPException(404,'Объявление не найдено')
 return list_dict(r,user['id'])
@app.patch('/api/listings/{lid}')
def edit_listing(lid:int,data:ListingIn,user=Depends(need_user)):
 if data.photo_url and not data.photo_url.startswith('https://'):raise HTTPException(400,'Ссылка на фото должна начинаться с https://')
 with db() as c:
  row=c.execute('SELECT id FROM listings WHERE id=? AND owner_id=? AND is_demo=0',(lid,user['id'])).fetchone()
  if not row:raise HTTPException(404,'Объявление не найдено')
  c.execute('''UPDATE listings SET title=?,description=?,listing_type=?,campus=?,area=?,rent=?,utilities=?,deposit=?,fee=?,commute_minutes=?,commute_mode=?,rooms=?,floor=?,occupancy=?,share_allowed=?,wifi=?,fresh_repair=?,availability_status=?,available_from=?,amenities=?,household_rules=?,photo_url=?,active=?,owner_confirmed_at=NULL,independent_checked_at=NULL,independent_check_note='',created_at=? WHERE id=? AND owner_id=?''',(data.title.strip(),data.description.strip(),data.listing_type,data.campus,data.area.strip(),data.rent,data.utilities,data.deposit,data.fee,data.commute_minutes,data.commute_mode,data.rooms,data.floor,data.occupancy,int(data.share_allowed),int(data.wifi),int(data.fresh_repair),data.availability_status,data.available_from,json.dumps(data.amenities,ensure_ascii=False),data.household_rules.strip(),data.photo_url or '',int(data.availability_status!='unavailable'),now(),lid,user['id']))
 return {'ok':True,'message':'Изменения сохранены; независимая проверка и подтверждение наличия сброшены.'}

@app.patch('/api/admin/reports/{rid}/close')
def close_report(rid:int,user=Depends(need_admin)):
 with db() as c:
  cur=c.execute("UPDATE reports SET status='closed' WHERE id=? AND status='open'",(rid,))
  if not cur.rowcount:raise HTTPException(404,'Открытая жалоба не найдена')
 return {'ok':True}
