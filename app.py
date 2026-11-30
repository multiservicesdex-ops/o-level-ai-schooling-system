import os, json, sqlite3, secrets, uuid
from datetime import date
from contextlib import contextmanager
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, abort
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE=os.path.dirname(os.path.abspath(__file__))
DB=os.path.join(BASE,'school.db')
app=Flask(__name__)
app.secret_key=os.environ.get('SECRET_KEY') or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax', MAX_CONTENT_LENGTH=2 * 1024 * 1024)
UPLOAD_DIR=os.path.join(BASE,'static','uploads')
os.makedirs(UPLOAD_DIR, exist_ok=True)
ALLOWED_IMAGE_EXTENSIONS={'png','jpg','jpeg','gif','webp'}

DEFAULT_SUBJECTS=['Maths','English','Science','Computer']
SUBJECTS=DEFAULT_SUBJECTS
# 20 structured starter topics for every core subject in Classes 2-8.
# Topic titles are level-labelled so each class has its own lesson records.
TOPIC_BANK={
'Maths':[
'Number sense and place value','Comparing and ordering numbers','Addition strategies','Subtraction strategies','Multiplication concepts','Division and sharing','Fractions and equivalent parts','Decimals in everyday life','Patterns and sequences','Factors and multiples','Measurement: length','Measurement: mass and capacity','Time and calendars','Money and financial maths','2D shapes and properties','3D shapes and solids','Angles and turns','Perimeter and area','Tables, charts and graphs','Problem solving and mathematical reasoning'],
'English':[
'Reading fluency and comprehension','Vocabulary building and context clues','Nouns and noun phrases','Verbs and verb tenses','Adjectives and adverbs','Pronouns and determiners','Prepositions and conjunctions','Sentence types and structure','Capitalisation and punctuation','Paragraph organisation','Spelling patterns and word families','Prefixes, suffixes and root words','Listening for information','Speaking and presentation skills','Descriptive writing','Narrative and story writing','Informative and report writing','Persuasive writing and opinions','Poetry, rhyme and language','Inference, evidence and critical reading'],
'Science':[
'Living things and classification','Plants: structure and growth','Animals and life processes','Human body and health','Habitats and ecosystems','Food chains and food webs','Materials and their properties','Solids, liquids and gases','Changes of state and mixtures','Forces and motion','Light, shadows and reflection','Sound and hearing','Electricity and simple circuits','Magnets and magnetism','Energy and its uses','Earth, rocks and soil','Weather and climate','Sun, Earth and Moon','Environment and conservation','Scientific enquiry and experiments'],
'Computer':[
'Computer systems and main parts','Input, output and storage devices','Keyboard, mouse and touch skills','Operating systems and applications','Files, folders and organisation','Word processing and documents','Presentations and slide design','Spreadsheets and data tables','Internet and web browsers','Digital communication and email','Online safety and privacy','Passwords and cyber security','Algorithms and step-by-step instructions','Flowcharts and problem solving','Block-based programming','Text-based coding concepts','Sequence, selection and repetition','Data, databases and information','Networks and how the internet works','Responsible use of technology and AI']
}
LEVELS={
2:'(Class 2: beginner level)',3:'(Class 3: developing level)',4:'(Class 4: primary level)',
5:'(Class 5: upper primary level)',6:'(Class 6: lower secondary foundation)',
7:'(Class 7: lower secondary developing)',8:'(Class 8: lower secondary advanced)'
}
TOPICS={cl:{sub:[f'{topic} {LEVELS[cl]}' for topic in topics] for sub,topics in TOPIC_BANK.items()} for cl in range(2,9)}

def ensure_class_subjects(conn, class_no):
    """Make sure every student in Classes 2-8 inherits the four core subjects."""
    if class_no not in range(2, 9):
        raise ValueError('Class must be between 2 and 8')
    for subject in DEFAULT_SUBJECTS:
        conn.execute('INSERT OR IGNORE INTO subjects(class_no,name) VALUES(?,?)', (class_no, subject))

@contextmanager
def db():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
    try:
        yield c
        c.commit()
    except Exception:
        c.rollback(); raise
    finally:
        c.close()

def init_db():
    with db() as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, password TEXT NOT NULL, full_name TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('admin','student')), class_no INTEGER, active INTEGER NOT NULL DEFAULT 1, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS lessons(id INTEGER PRIMARY KEY, class_no INTEGER NOT NULL, subject TEXT NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL, urdu TEXT DEFAULT '', created_at TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE(class_no,subject,title));
        CREATE TABLE IF NOT EXISTS results(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), lesson_id INTEGER NOT NULL REFERENCES lessons(id), score INTEGER NOT NULL, total INTEGER NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE(user_id,lesson_id));
        CREATE TABLE IF NOT EXISTS subjects(id INTEGER PRIMARY KEY, class_no INTEGER NOT NULL, name TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE(class_no,name));
        CREATE TABLE IF NOT EXISTS resources(id INTEGER PRIMARY KEY, class_no INTEGER NOT NULL, subject TEXT NOT NULL, title TEXT NOT NULL, url TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'Website', created_at TEXT DEFAULT CURRENT_TIMESTAMP);''')
        user_columns={row['name'] for row in c.execute('PRAGMA table_info(users)').fetchall()}
        if 'profile_photo' not in user_columns: c.execute('ALTER TABLE users ADD COLUMN profile_photo TEXT DEFAULT NULL')
        if not c.execute("SELECT id FROM users WHERE role='admin'").fetchone():
            c.execute('INSERT INTO users(username,password,full_name,role) VALUES(?,?,?,?)',('admin',generate_password_hash('Admin@12345'),'School Administrator','admin'))
        for cl, subjects in TOPICS.items():
            ensure_class_subjects(c, cl)
            for sub, titles in subjects.items():
                c.execute('INSERT OR IGNORE INTO subjects(class_no,name) VALUES(?,?)',(cl,sub))
                for title in titles:
                    body=f"In this lesson we will learn about {title.lower()}. Read the explanation, think of an example from everyday life, and then complete the quiz."
                    urdu=f"اس سبق میں ہم {title} کے بارے میں سیکھیں گے۔ وضاحت پڑھیں، روزمرہ زندگی سے ایک مثال سوچیں، پھر کوئز حل کریں۔"
                    c.execute('INSERT OR IGNORE INTO lessons(class_no,subject,title,body,urdu) VALUES(?,?,?,?,?)',(cl,sub,title,body,urdu))

@app.before_request
def setup(): init_db()

def login_required(fn):
    @wraps(fn)
    def inner(*a,**kw):
        if not session.get('uid'): return redirect(url_for('login'))
        return fn(*a,**kw)
    return inner

def admin_required(fn):
    @wraps(fn)
    def inner(*a,**kw):
        if not session.get('uid'): return redirect(url_for('login'))
        if session.get('role')!='admin': abort(403)
        return fn(*a,**kw)
    return inner

@app.route('/')
def index(): return redirect(url_for('dashboard') if session.get('uid') else url_for('login'))
@app.route('/login',methods=['GET','POST'])
def login():
    if request.method=='POST':
        username=request.form.get('username','').strip(); password=request.form.get('password','')
        with db() as c: u=c.execute('SELECT * FROM users WHERE username=? AND active=1',(username,)).fetchone()
        if u and check_password_hash(u['password'],password):
            session.clear(); session.update(uid=u['id'],username=u['username'],name=u['full_name'],role=u['role'],class_no=u['class_no'])
            return redirect(url_for('dashboard'))
        flash('Username ya password ghalat hai, ya account inactive hai.','error')
    return render_template('login.html')
@app.route('/account/password',methods=['GET','POST'])
@login_required
def change_password():
    if request.method=='POST':
        old=request.form.get('old_password',''); new=request.form.get('new_password','')
        with db() as c: u=c.execute('SELECT password FROM users WHERE id=?',(session['uid'],)).fetchone()
        if not u or not check_password_hash(u['password'],old): flash('Current password ghalat hai.','error')
        elif len(new)<8: flash('Naya password kam az kam 8 characters ka ho.','error')
        else:
            with db() as c: c.execute('UPDATE users SET password=? WHERE id=?',(generate_password_hash(new),session['uid']))
            flash('Password successfully change ho gaya.','success'); return redirect(url_for('dashboard'))
    return render_template('password.html')

@app.route('/logout')
def logout(): session.clear(); return redirect(url_for('login'))
@app.route('/dashboard')
@login_required
def dashboard():
    with db() as c:
        if session['role']=='admin':
            stats={'students':c.execute("SELECT COUNT(*) n FROM users WHERE role='student'").fetchone()['n'],'lessons':c.execute('SELECT COUNT(*) n FROM lessons').fetchone()['n'],'results':c.execute('SELECT COUNT(*) n FROM results').fetchone()['n']}
            students=c.execute("SELECT u.id,u.username,u.full_name,u.class_no,u.active,COUNT(r.id) attempts FROM users u LEFT JOIN results r ON r.user_id=u.id WHERE u.role='student' GROUP BY u.id ORDER BY u.full_name").fetchall()
            subject_rows=c.execute('SELECT * FROM subjects ORDER BY class_no,name').fetchall()
            resource_rows=c.execute('SELECT * FROM resources ORDER BY class_no,subject,title').fetchall()
            return render_template('admin.html',stats=stats,students=students,subject_rows=subject_rows,resource_rows=resource_rows)
        # Re-check defaults on every student dashboard visit. This also upgrades
        # existing student accounts and older databases without manual subject entry.
        ensure_class_subjects(c, int(session['class_no']))
        lessons=c.execute('SELECT l.*,r.score,r.total FROM lessons l LEFT JOIN results r ON r.lesson_id=l.id AND r.user_id=? WHERE l.class_no=? ORDER BY l.subject,l.id',(session['uid'],session['class_no'])).fetchall()
        subject_rows=c.execute('SELECT name FROM subjects WHERE class_no=? ORDER BY name',(session['class_no'],)).fetchall()
        resources=c.execute('SELECT * FROM resources WHERE class_no=? ORDER BY subject,title',(session['class_no'],)).fetchall()
        student=c.execute('SELECT full_name,username,class_no,profile_photo,created_at FROM users WHERE id=?',(session['uid'],)).fetchone()
        completed=sum(1 for item in lessons if item['score'] is not None)
        total_lessons=len(lessons); pending=max(0,total_lessons-completed)
        marks=c.execute('SELECT COALESCE(SUM(score),0) earned,COALESCE(SUM(total),0) possible FROM results WHERE user_id=?',(session['uid'],)).fetchone()
        subject_progress=[]
        for subject_row in subject_rows:
            subject_name=subject_row['name']; subject_lessons=[x for x in lessons if x['subject']==subject_name]
            done=sum(1 for x in subject_lessons if x['score'] is not None)
            subject_progress.append({'name':subject_name,'total':len(subject_lessons),'done':done,'percent':round(done/len(subject_lessons)*100) if subject_lessons else 0})
        return render_template('student.html',lessons=lessons,subjects=[x['name'] for x in subject_rows],resources=resources,student=student,completed=completed,pending=pending,total_lessons=total_lessons,earned=marks['earned'],possible=marks['possible'],subject_progress=subject_progress)
@app.route('/admin/student',methods=['POST'])
@admin_required
def add_student():
    name=request.form.get('full_name','').strip(); username=request.form.get('username','').strip(); password=request.form.get('password',''); cl=request.form.get('class_no','')
    try:
        if not name or not username or len(password)<8 or int(cl) not in range(2,9): raise ValueError()
        with db() as c:
            ensure_class_subjects(c, int(cl))
            c.execute('INSERT INTO users(username,password,full_name,role,class_no) VALUES(?,?,?,?,?)',(username,generate_password_hash(password),name,'student',int(cl)))
        flash(f'Student account create ho gaya. Class {int(cl)} ke Maths, English, Science aur Computer automatically available hain.','success')
    except sqlite3.IntegrityError: flash('Ye username pehle se mojood hai.','error')
    except Exception: flash('Name, username, Class 2–8 aur kam az kam 8-character password dein.','error')
    return redirect(url_for('dashboard'))
@app.route('/admin/student/<int:uid>/toggle',methods=['POST'])
@admin_required
def toggle_student(uid):
    with db() as c: c.execute("UPDATE users SET active=CASE active WHEN 1 THEN 0 ELSE 1 END WHERE id=? AND role='student'",(uid,))
    return redirect(url_for('dashboard'))
@app.route('/admin/student/<int:uid>/password',methods=['POST'])
@admin_required
def reset_password(uid):
    pw=request.form.get('password','')
    if len(pw)<8: flash('Password kam az kam 8 characters ka hona chahiye.','error')
    else:
        with db() as c: c.execute("UPDATE users SET password=? WHERE id=? AND role='student'",(generate_password_hash(pw),uid))
        flash('Student password update ho gaya.','success')
    return redirect(url_for('dashboard'))
@app.route('/student/profile',methods=['POST'])
@login_required
def update_profile():
    if session.get('role')!='student': abort(403)
    name=request.form.get('full_name','').strip()
    if not name or len(name)>100:
        flash('Please enter a valid name (maximum 100 characters).','error')
        return redirect(url_for('dashboard'))
    photo=request.files.get('profile_photo')
    photo_name=None
    if photo and photo.filename:
        original=secure_filename(photo.filename)
        ext=original.rsplit('.',1)[-1].lower() if '.' in original else ''
        if ext not in ALLOWED_IMAGE_EXTENSIONS:
            flash('Profile photo must be PNG, JPG, JPEG, GIF or WEBP.','error')
            return redirect(url_for('dashboard'))
        photo_name=f"student_{session['uid']}_{uuid.uuid4().hex}.{ext}"
        photo.save(os.path.join(UPLOAD_DIR,photo_name))
    with db() as c:
        if photo_name:
            old=c.execute('SELECT profile_photo FROM users WHERE id=?',(session['uid'],)).fetchone()
            c.execute('UPDATE users SET full_name=?,profile_photo=? WHERE id=?',(name,photo_name,session['uid']))
            if old and old['profile_photo']:
                try: os.remove(os.path.join(UPLOAD_DIR,os.path.basename(old['profile_photo'])))
                except OSError: pass
        else:
            c.execute('UPDATE users SET full_name=? WHERE id=?',(name,session['uid']))
    session['name']=name
    flash('Student profile updated successfully.','success')
    return redirect(url_for('dashboard'))

@app.route('/student/certificate')
@login_required
def certificate():
    if session.get('role')!='student': abort(403)
    with db() as c:
        total=c.execute('SELECT COUNT(*) n FROM lessons WHERE class_no=?',(session['class_no'],)).fetchone()['n']
        done=c.execute('SELECT COUNT(*) n FROM results r JOIN lessons l ON l.id=r.lesson_id WHERE r.user_id=? AND l.class_no=?',(session['uid'],session['class_no'])).fetchone()['n']
        student=c.execute('SELECT full_name,class_no FROM users WHERE id=?',(session['uid'],)).fetchone()
    if total==0 or done<total:
        flash(f'Certificate unlock karne ke liye tamam lessons complete karein: {done}/{total}.','error')
        return redirect(url_for('dashboard'))
    return render_template('certificate.html',student=student,completed=done,award_date=date.today().strftime('%d %B %Y'))

@app.route('/lesson/<int:lid>')
@login_required
def lesson(lid):
    with db() as c:
        l=c.execute('SELECT * FROM lessons WHERE id=?',(lid,)).fetchone()
        if not l: abort(404)
        if session['role']=='student' and l['class_no']!=session['class_no']: abort(403)
        r=c.execute('SELECT * FROM results WHERE lesson_id=? AND user_id=?',(lid,session['uid'])).fetchone() if session['role']=='student' else None
    quiz=[{'q':f"Which option is the best way to practise {l['title']}?",'options':['Read, understand and try an example','Skip the lesson','Guess without reading','Close the book'],'answer':0,'explain':'Read carefully, understand the idea and practise with an example.'}, {'q':'What should you do if a step is difficult?','options':['Give up','Ask the AI teacher or review the example','Choose randomly','Stop learning'],'answer':1,'explain':'Asking questions and reviewing examples helps learning.'}]
    return render_template('lesson.html',lesson=l,quiz=quiz,result=r)
@app.route('/lesson/<int:lid>/result',methods=['POST'])
@login_required
def save_result(lid):
    if session['role']!='student': abort(403)
    try: score=int(request.form['score']); total=int(request.form['total'])
    except: abort(400)
    if total<1 or score<0 or score>total: abort(400)
    with db() as c:
        l=c.execute('SELECT * FROM lessons WHERE id=?',(lid,)).fetchone()
        if not l or l['class_no']!=session['class_no']: abort(403)
        c.execute('INSERT INTO results(user_id,lesson_id,score,total) VALUES(?,?,?,?) ON CONFLICT(user_id,lesson_id) DO UPDATE SET score=excluded.score,total=excluded.total,created_at=CURRENT_TIMESTAMP',(session['uid'],lid,score,total))
    return redirect(url_for('lesson',lid=lid))
@app.route('/admin/lesson',methods=['POST'])
@admin_required
def add_lesson():
    try:
        cl=int(request.form['class_no']); sub=request.form['subject']; title=request.form['title'].strip(); body=request.form['body'].strip(); urdu=request.form.get('urdu','').strip()
        if cl not in range(2,9) or not title or not body: raise ValueError()
        with db() as c:
            if not c.execute('SELECT id FROM subjects WHERE class_no=? AND name=?',(cl,sub)).fetchone(): raise ValueError()
            c.execute('INSERT INTO lessons(class_no,subject,title,body,urdu) VALUES(?,?,?,?,?)',(cl,sub,title,body,urdu))
        flash('Lesson add ho gaya.','success')
    except sqlite3.IntegrityError: flash('Is class mein ye lesson pehle se hai.','error')
    except: flash('Lesson details check karein.','error')
    return redirect(url_for('dashboard'))
@app.route('/admin/subject',methods=['POST'])
@admin_required
def add_subject():
    try:
        cl=int(request.form.get('class_no','')); name=request.form.get('name','').strip()
        if cl not in range(2,9) or not name or len(name)>60: raise ValueError()
        with db() as c: c.execute('INSERT INTO subjects(class_no,name) VALUES(?,?)',(cl,name))
        flash(f'Class {cl} mein {name} subject add ho gaya.','success')
    except sqlite3.IntegrityError: flash('Ye subject is class mein pehle se mojood hai.','error')
    except: flash('Class aur subject ka naam check karein.','error')
    return redirect(url_for('dashboard'))

@app.route('/admin/subject/<int:sid>/delete',methods=['POST'])
@admin_required
def delete_subject(sid):
    with db() as c:
        c.execute('DELETE FROM subjects WHERE id=?',(sid,))
    flash('Subject list se remove ho gaya. Existing lessons aur links delete nahi hue.','success')
    return redirect(url_for('dashboard'))

@app.route('/admin/resource',methods=['POST'])
@admin_required
def add_resource():
    try:
        cl=int(request.form.get('class_no','')); subject=request.form.get('subject','').strip()
        title=request.form.get('title','').strip(); url=request.form.get('url','').strip(); kind=request.form.get('kind','Website')
        from urllib.parse import urlparse
        parsed=urlparse(url)
        if cl not in range(2,9) or not subject or not title or len(title)>120 or parsed.scheme not in ('http','https') or not parsed.netloc: raise ValueError()
        with db() as c:
            if not c.execute('SELECT id FROM subjects WHERE class_no=? AND name=?',(cl,subject)).fetchone(): raise ValueError()
            c.execute('INSERT INTO resources(class_no,subject,title,url,kind) VALUES(?,?,?,?,?)',(cl,subject,title,url,kind if kind in ('Video','PDF','Website','Other') else 'Website'))
        flash(f'Class {cl} ke {subject} mein link add ho gaya.','success')
    except: flash('Class, subject, title aur valid http/https link check karein.','error')
    return redirect(url_for('dashboard'))

@app.route('/admin/resource/<int:rid>/delete',methods=['POST'])
@admin_required
def delete_resource(rid):
    with db() as c: c.execute('DELETE FROM resources WHERE id=?',(rid,))
    flash('Learning link delete ho gaya.','success')
    return redirect(url_for('dashboard'))

@app.route('/admin/results')
@admin_required
def results():
    with db() as c: rows=c.execute('SELECT u.full_name,u.username,u.class_no,l.subject,l.title,r.score,r.total,r.created_at FROM results r JOIN users u ON u.id=r.user_id JOIN lessons l ON l.id=r.lesson_id ORDER BY r.created_at DESC').fetchall()
    return render_template('results.html',rows=rows)
@app.route('/api/ask',methods=['POST'])
@login_required
def ask():
    data=request.get_json(silent=True) or {}
    question=(data.get('question') or '').strip()
    try: lesson_id=int(data.get('lesson_id') or 0)
    except (TypeError, ValueError): lesson_id=0
    if not question or len(question)>1000:
        return jsonify(error='Please enter a short question (maximum 1000 characters).'),400
    with db() as c:
        lesson_row=c.execute('SELECT * FROM lessons WHERE id=?',(lesson_id,)).fetchone()
    if not lesson_row:
        return jsonify(error='Lesson context not found. Please reopen the lesson.'),404
    if session.get('role')=='student' and lesson_row['class_no']!=session.get('class_no'):
        abort(403)
    key=os.environ.get('ANTHROPIC_API_KEY')
    if not key:
        return jsonify(error='AI Teacher connection abhi configure nahi hai. Admin ko server par ANTHROPIC_API_KEY set karni hogi. Filhal lesson ki English/Urdu explanation aur browser voice buttons use kar sakte hain.'),200
    try:
        import urllib.request
        prompt=(
            f"You are a patient, encouraging school teacher for Cambridge-style learning. "
            f"Teach Class {lesson_row['class_no']} students. Subject: {lesson_row['subject']}. "
            f"Current topic: {lesson_row['title']}. "
            f"Lesson context in English: {lesson_row['body'][:1800]}. "
            f"Lesson context in Urdu: {lesson_row['urdu'][:1800]}. "
            f"Student question: {question}. "
            "Answer the student's question specifically for this subject and topic. "
            "Explain the idea in simple child-friendly language, give one small relevant example, "
            "and do not invent facts. Return ONLY valid JSON with exactly two string keys: "
            "{\"english\":\"simple English explanation\",\"urdu\":\"سادہ اردو وضاحت\"}. "
            "Both explanations must teach the same correct idea; Urdu must be natural Urdu script."
        )
        payload={'model':os.environ.get('ANTHROPIC_MODEL','claude-3-5-haiku-latest'),'max_tokens':650,'messages':[{'role':'user','content':prompt}]}
        req=urllib.request.Request('https://api.anthropic.com/v1/messages',data=json.dumps(payload).encode(),headers={'x-api-key':key,'anthropic-version':'2023-06-01','content-type':'application/json'})
        with urllib.request.urlopen(req,timeout=30) as res:
            out=json.loads(res.read())
        raw=''.join(x.get('text','') for x in out.get('content',[])).strip()
        if raw.startswith('```'):
            raw=raw.strip('`')
            if raw.lower().startswith('json'): raw=raw[4:].strip()
        answer=json.loads(raw)
        english=str(answer.get('english','')).strip()
        urdu=str(answer.get('urdu','')).strip()
        if not english or not urdu: raise ValueError('Incomplete bilingual answer')
        return jsonify(english=english,urdu=urdu)
    except Exception:
        return jsonify(error='AI Teacher se filhal rabta nahi ho saka. Internet, API key aur AI account settings check karein.'),200

if __name__=='__main__':
    app.run(host='127.0.0.1',port=int(os.environ.get('PORT',5000)),debug=False)
