import io
import mimetypes
import os
from datetime import datetime
from functools import wraps
from pathlib import Path
from uuid import uuid4
from flask import Flask, flash, redirect, render_template, request, send_file, session, url_for, abort
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE = Path(__file__).resolve().parent
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-change-this-secret-before-deployment')
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024
STATUSES = ['Đã nộp', 'Đang xem xét', 'Mời phỏng vấn', 'Đạt', 'Không đạt']
STATUS_SUBMITTED, STATUS_REJECTED = STATUSES[0], STATUSES[4]
from database import db, init_db, IntegrityError

def login_required(role=None):
    def deco(fn):
        @wraps(fn)
        def inner(*args, **kwargs):
            if not session.get('uid'):
                flash('Vui lòng đăng nhập.', 'warning')
                return redirect(url_for('login'))
            if role and session.get('role') != role:
                abort(403)
            return fn(*args, **kwargs)
        return inner
    return deco

@app.context_processor
def inject():
    return {'statuses': STATUSES}

@app.route('/')
def index():
    q = request.args.get('q','').strip()
    loc = request.args.get('location','').strip()
    with db() as con:
        jobs = con.execute('SELECT jobs.*,users.name AS employer_name FROM jobs JOIN users ON users.id=jobs.employer_id WHERE (LOWER(jobs.title) LIKE LOWER(?) OR LOWER(jobs.company) LIKE LOWER(?) OR LOWER(jobs.description) LIKE LOWER(?)) AND LOWER(jobs.location) LIKE LOWER(?) ORDER BY jobs.id DESC', (*(f'%{q}%',)*3, f'%{loc}%')).fetchall()
    return render_template('index.html', jobs=jobs, q=q, loc=loc)

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name','').strip()
        email = request.form.get('email','').strip().lower()
        password = request.form.get('password','')
        role = request.form.get('role','candidate')
        if not name or '@' not in email or len(password)<8 or role not in ('candidate','employer'):
            flash('Thông tin không hợp lệ; mật khẩu phải có ít nhất 8 ký tự.', 'danger')
        else:
            try:
                with db() as con:
                    con.execute('INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)', (name,email,generate_password_hash(password),role))
                flash('Đăng ký thành công. Hãy đăng nhập.', 'success')
                return redirect(url_for('login'))
            except IntegrityError:
                flash('Email đã tồn tại.', 'danger')
    return render_template('auth.html', mode='register')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        with db() as con:
            user = con.execute('SELECT * FROM users WHERE email=?',(request.form.get('email','').strip().lower(),)).fetchone()
        if user and check_password_hash(user['password'],request.form.get('password','')):
            session.clear()
            session.update(uid=user['id'],name=user['name'],role=user['role'])
            return redirect(url_for('dashboard'))
        flash('Sai email hoặc mật khẩu.', 'danger')
    return render_template('auth.html', mode='login')

@app.route('/logout', methods=['POST'])
@login_required()
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/jobs/<int:job_id>')
def job_detail(job_id):
    with db() as con:
        job = con.execute('SELECT * FROM jobs WHERE id=?',(job_id,)).fetchone()
        applied = con.execute('SELECT id FROM applications WHERE job_id=? AND candidate_id=?',(job_id,session.get('uid',-1))).fetchone()
    if not job: abort(404)
    return render_template('job.html', job=job, applied=applied)

@app.route('/dashboard')
@login_required()
def dashboard():
    role = session['role']
    with db() as con:
        if role == 'candidate':
            rows = con.execute('SELECT applications.id,applications.status,applications.interview_at,applications.interview_location,applications.result_note,applications.created_at,jobs.title,jobs.company FROM applications JOIN jobs ON jobs.id=applications.job_id WHERE candidate_id=? ORDER BY applications.id DESC',(session['uid'],)).fetchall()
        elif role == 'employer':
            rows = con.execute('SELECT jobs.*, (SELECT COUNT(*) FROM applications WHERE job_id=jobs.id) AS applicant_count FROM jobs WHERE employer_id=? ORDER BY jobs.id DESC',(session['uid'],)).fetchall()
        else:
            rows = con.execute('SELECT users.id,users.name,users.email,users.role,users.created_at FROM users ORDER BY id DESC').fetchall()
            stats = {'users':con.execute('SELECT COUNT(*) AS n FROM users').fetchone()['n'], 'jobs':con.execute('SELECT COUNT(*) AS n FROM jobs').fetchone()['n'], 'applications':con.execute('SELECT COUNT(*) AS n FROM applications').fetchone()['n']}
    return render_template('dashboard.html', rows=rows, role=role, stats=stats if role=='admin' else None)

@app.route('/jobs/new', methods=['GET','POST'])
@login_required('employer')
def new_job():
    if request.method == 'POST':
        data = [request.form.get(x,'').strip() for x in ('title','company','location','salary','description','requirements','deadline')]
        if not all(data[i] for i in (0,1,2,4)):
            flash('Vui lòng nhập đầy đủ thông tin bắt buộc.', 'danger')
        else:
            with db() as con:
                con.execute('INSERT INTO jobs(employer_id,title,company,location,salary,description,requirements,deadline) VALUES(?,?,?,?,?,?,?,?)',(session['uid'],*data))
            flash('Đã đăng tin tuyển dụng.', 'success')
            return redirect(url_for('dashboard'))
    return render_template('job_form.html',job=None)

@app.route('/jobs/<int:job_id>/edit', methods=['GET','POST'])
@login_required('employer')
def edit_job(job_id):
    with db() as con:
        job=con.execute('SELECT * FROM jobs WHERE id=? AND employer_id=?',(job_id,session['uid'])).fetchone()
    if not job: abort(404)
    if request.method=='POST':
        data=[request.form.get(x,'').strip() for x in ('title','company','location','salary','description','requirements','deadline')]
        if not all(data[i] for i in (0,1,2,4)):
            flash('Thiếu thông tin bắt buộc.', 'danger')
        else:
            with db() as con:
                con.execute('UPDATE jobs SET title=?,company=?,location=?,salary=?,description=?,requirements=?,deadline=? WHERE id=? AND employer_id=?',(*data,job_id,session['uid']))
            return redirect(url_for('dashboard'))
    return render_template('job_form.html',job=job)

@app.route('/jobs/<int:job_id>/delete', methods=['POST'])
@login_required('employer')
def delete_job(job_id):
    with db() as con:
        job=con.execute('SELECT id FROM jobs WHERE id=? AND employer_id=?',(job_id,session['uid'])).fetchone()
        if not job: abort(404)
        con.execute('DELETE FROM jobs WHERE id=?',(job_id,))
    flash('Đã xóa tin.', 'success')
    return redirect(url_for('dashboard'))

@app.route('/jobs/<int:job_id>/apply', methods=['GET','POST'])
@login_required('candidate')
def apply(job_id):
    with db() as con:
        job=con.execute('SELECT * FROM jobs WHERE id=?',(job_id,)).fetchone()
        existing=con.execute('SELECT id FROM applications WHERE job_id=? AND candidate_id=?',(job_id,session['uid'])).fetchone()
    if not job: abort(404)
    if existing:
        flash('Bạn đã ứng tuyển công việc này.', 'warning')
        return redirect(url_for('dashboard'))
    if request.method=='POST':
        cv=request.files.get('cv')
        ext=Path(cv.filename).suffix.lower() if cv and cv.filename else ''
        if ext not in ('.pdf','.doc','.docx'):
            flash('Chỉ nhận CV định dạng PDF, DOC hoặc DOCX.', 'danger')
        else:
            data=cv.read()
            name=secure_filename(cv.filename)
            if not name.lower().endswith(ext): name=f'cv{ext}'
            if not data:
                flash('Tệp CV rỗng.', 'danger')
            else:
                try:
                    with db() as con:
                        con.execute('INSERT INTO applications(job_id,candidate_id,cv_file,cv_data,cover_letter) VALUES(?,?,?,?,?)',(job_id,session['uid'],name,data,request.form.get('cover_letter','').strip()))
                    flash('Ứng tuyển thành công!', 'success')
                    return redirect(url_for('dashboard'))
                except IntegrityError:
                    flash('Bạn đã ứng tuyển công việc này.', 'warning')
    return render_template('apply.html',job=job)

@app.route('/jobs/<int:job_id>/applications')
@login_required('employer')
def applicants(job_id):
    with db() as con:
        job=con.execute('SELECT * FROM jobs WHERE id=? AND employer_id=?',(job_id,session['uid'])).fetchone()
        if not job: abort(404)
        rows=con.execute('SELECT applications.id,applications.cover_letter,applications.status,applications.interview_at,applications.interview_location,applications.result_note,applications.created_at,users.name,users.email FROM applications JOIN users ON users.id=applications.candidate_id WHERE applications.job_id=? ORDER BY applications.id DESC',(job_id,)).fetchall()
    return render_template('applicants.html',job=job,rows=rows)

@app.route('/applications/<int:app_id>/update',methods=['POST'])
@login_required('employer')
def update_application(app_id):
    with db() as con:
        row=con.execute('SELECT applications.id,applications.job_id FROM applications JOIN jobs ON jobs.id=applications.job_id WHERE applications.id=? AND jobs.employer_id=?',(app_id,session['uid'])).fetchone()
        if not row: abort(404)
        status=request.form.get('status','')
        if status not in STATUSES: abort(400)
        interview=request.form.get('interview_at','').strip()
        if interview:
            try: datetime.strptime(interview,'%Y-%m-%dT%H:%M')
            except ValueError: abort(400)
        con.execute('UPDATE applications SET status=?,interview_at=?,interview_location=?,result_note=? WHERE id=?',(status,interview or None,request.form.get('interview_location','').strip(),request.form.get('result_note','').strip(),app_id))
    flash('Đã cập nhật hồ sơ và kết quả.', 'success')
    return redirect(url_for('applicants',job_id=row['job_id']))

@app.route('/applications/<int:app_id>/withdraw',methods=['POST'])
@login_required('candidate')
def withdraw_application(app_id):
    with db() as con:
        # Kiểm tra trạng thái và xóa trong CÙNG một câu lệnh: nếu nhà tuyển dụng vừa chuyển sang "Đang xem xét" thì không xóa được
        deleted=con.execute('DELETE FROM applications WHERE id=? AND candidate_id=? AND status=?',(app_id,session['uid'],STATUS_SUBMITTED)).rowcount
        mine=None if deleted else con.execute('SELECT id FROM applications WHERE id=? AND candidate_id=?',(app_id,session['uid'])).fetchone()
    if deleted:
        flash('Đã thu hồi hồ sơ ứng tuyển. Bạn có thể ứng tuyển lại.', 'success')
    elif mine:
        flash('Không thể thu hồi: nhà tuyển dụng đã bắt đầu xem xét hồ sơ này.', 'warning')
    else:
        abort(404)
    return redirect(url_for('dashboard'))

@app.route('/applications/<int:app_id>/delete',methods=['POST'])
@login_required('employer')
def delete_application(app_id):
    with db() as con:
        row=con.execute('SELECT applications.id,applications.job_id FROM applications JOIN jobs ON jobs.id=applications.job_id WHERE applications.id=? AND jobs.employer_id=?',(app_id,session['uid'])).fetchone()
        if not row: abort(404)
        deleted=con.execute('DELETE FROM applications WHERE id=? AND status=?',(app_id,STATUS_REJECTED)).rowcount
    if deleted:
        flash('Đã xóa hồ sơ không đạt.', 'success')
    else:
        flash('Chỉ xóa được hồ sơ có trạng thái "Không đạt".', 'warning')
    return redirect(url_for('applicants',job_id=row['job_id']))

@app.route('/applications/<int:app_id>/cv')
@login_required()
def download_cv(app_id):
    with db() as con:
        row=con.execute('SELECT applications.cv_file,applications.cv_data,applications.candidate_id,jobs.employer_id FROM applications JOIN jobs ON jobs.id=applications.job_id WHERE applications.id=?',(app_id,)).fetchone()
    if not row or row['cv_data'] is None: abort(404)
    if session['role']!='admin' and session['uid'] not in (row['candidate_id'],row['employer_id']): abort(403)
    mime=mimetypes.guess_type(row['cv_file'])[0] or 'application/octet-stream'
    return send_file(io.BytesIO(bytes(row['cv_data'])),as_attachment=True,download_name=row['cv_file'],mimetype=mime)

@app.route('/admin/users/<int:user_id>/delete',methods=['POST'])
@login_required('admin')
def delete_user(user_id):
    if user_id==session['uid']: abort(400)
    with db() as con:
        user=con.execute('SELECT * FROM users WHERE id=?',(user_id,)).fetchone()
        if not user or user['role']=='admin': abort(403)
        con.execute('DELETE FROM applications WHERE candidate_id=? OR job_id IN (SELECT id FROM jobs WHERE employer_id=?)',(user_id,user_id))
        con.execute('DELETE FROM jobs WHERE employer_id=?',(user_id,))
        con.execute('DELETE FROM users WHERE id=?',(user_id,))
    flash('Đã xóa tài khoản.', 'success')
    return redirect(url_for('dashboard'))

@app.route('/admin/jobs/<int:job_id>/delete',methods=['POST'])
@login_required('admin')
def admin_delete_job(job_id):
    with db() as con:
        con.execute('DELETE FROM jobs WHERE id=?',(job_id,))
    return redirect(url_for('admin_jobs'))

@app.route('/admin/jobs')
@login_required('admin')
def admin_jobs():
    with db() as con:
        rows=con.execute('SELECT jobs.*,users.name AS employer_name FROM jobs JOIN users ON users.id=jobs.employer_id ORDER BY jobs.id DESC').fetchall()
    return render_template('admin_jobs.html',rows=rows)

init_db()

if __name__=='__main__':
    app.run(debug=os.environ.get('FLASK_DEBUG')=='1')
