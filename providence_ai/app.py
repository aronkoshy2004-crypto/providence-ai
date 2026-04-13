from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user, UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
from functools import wraps
import json
from datetime import datetime
import traceback
import pytz

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this-in-production'
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///providence_students.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# ── Upload config ────────────────────────────────────────────────────────────
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
SUBMISSIONS_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'submissions')
FACULTY_DATA_FILE = 'faculty_data.json'
ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'ppt', 'pptx', 'txt'}

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

if not os.path.exists(SUBMISSIONS_FOLDER):
    os.makedirs(SUBMISSIONS_FOLDER)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

# ── SQLAlchemy ───────────────────────────────────────────────────────────────
db = SQLAlchemy(app)

# ── Student User Model ───────────────────────────────────────────────────────
class Student(UserMixin, db.Model):
    __tablename__ = 'students'

    id            = db.Column(db.Integer, primary_key=True)
    full_name     = db.Column(db.String(120), nullable=False)
    email         = db.Column(db.String(150), unique=True, nullable=False)
    roll_number   = db.Column(db.String(50),  unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    semester      = db.Column(db.String(5),   nullable=False)
    created_at    = db.Column(db.DateTime,    default=datetime.utcnow)
    is_active     = db.Column(db.Boolean,     default=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<Student {self.email}>'

# ── Assignment Submission Model ─────────────────────────────────────────────
class AssignmentSubmission(db.Model):
    __tablename__ = 'assignment_submissions'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    assignment_file = db.Column(db.String(500), nullable=False)
    submission_file = db.Column(db.String(500), nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    assignment_title = db.Column(db.String(300), nullable=False)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_late = db.Column(db.Boolean, default=False)

    student = db.relationship('Student', backref='submissions')

    def __repr__(self):
        return f'<Submission {self.assignment_title} by Student {self.student_id}>'

# ── Timetable Model ──────────────────────────────────────────────────────────
class Timetable(db.Model):
    __tablename__ = 'timetables'

    id = db.Column(db.Integer, primary_key=True)
    semester = db.Column(db.String(5), nullable=False)
    day = db.Column(db.String(10), nullable=False)
    period = db.Column(db.Integer, nullable=False)
    start_time = db.Column(db.String(10), nullable=False)
    end_time = db.Column(db.String(10), nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    faculty = db.Column(db.String(200), nullable=False)
    room = db.Column(db.String(50), nullable=False)

    def __repr__(self):
        return f'<Timetable {self.day} P{self.period} - {self.subject}>'

# ── Timetable Settings Model ─────────────────────────────────────────────────
class TimetableSettings(db.Model):
    __tablename__ = 'timetable_settings'

    id = db.Column(db.Integer, primary_key=True)
    semester = db.Column(db.String(5), unique=True, nullable=False)
    num_periods = db.Column(db.Integer, default=7)
    period_timings = db.Column(db.Text, nullable=False)
    period_breaks = db.Column(db.Text, default='[]')

    def __repr__(self):
        return f'<TimetableSettings S{self.semester}>'

# ── Flask-Login ──────────────────────────────────────────────────────────────
login_manager = LoginManager()
login_manager.login_view = 'student_login'
login_manager.login_message = 'Please log in to access Providence AI.'
login_manager.login_message_category = 'error'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return Student.query.get(int(user_id))

# ── Faculty JSON helpers ─────────────────────────────────────────────────────
def load_faculty_data():
    if os.path.exists(FACULTY_DATA_FILE):
        try:
            with open(FACULTY_DATA_FILE, 'r') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_faculty_data(data):
    with open(FACULTY_DATA_FILE, 'w') as f:
        json.dump(data, f, indent=2)

FACULTY_ACCOUNTS = load_faculty_data()

AUTHORIZED_FACULTY = {
    "Dr. Saju P John": ["CST 302 COMPILER DESIGN"],
    "Prof. Joby Elsa Abraham": ["CST 304 COMPUTER GRAPHICS AND IMAGE PROCESSING"],
    "Prof. Anuja Radhakrishnan": ["CST 306 ALGORITHM ANALYSIS AND DESIGN", "CSL 332 NETWORKING LAB"],
    "Prof. Deepa Thomas": ["CST 362 PYTHON PROGRAMMING"],
    "Prof. Smita Unnikrishnan": ["CST 332 FOUNDATIONS OF SECURITY IN COMPUTING"],
    "Dr. George Mathew": ["HUT 300 INDUSTRIAL ECONOMICS & FOREIGN TRADE"],
    "Prof. Nidhir R": ["CST 306 COMPREHENSIVE COURSE WORK"],
    "Dr. Dennis Mathew": ["CSD 334 MINI PROJECT", "HONOR"],
    "Prof. Surjimol R": ["MINOR"],
    "Prof. Jitsu Issac": ["PY/LIBRARY/PLACEMENT"]
}

# ── Decorators ───────────────────────────────────────────────────────────────
def faculty_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("faculty_logged_in"):
            flash("Please login first", "error")
            return redirect(url_for("faculty_login"))
        return f(*args, **kwargs)
    return decorated_function

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ── Time conversion helper ───────────────────────────────────────────────────
def time_to_minutes(time_str):
    """Convert time string (9:00 AM or 09:00) to minutes since midnight"""
    try:
        time_str = time_str.strip()
        if 'AM' in time_str.upper() or 'PM' in time_str.upper():
            dt = datetime.strptime(time_str.upper(), '%I:%M %p')
        else:
            dt = datetime.strptime(time_str, '%H:%M')
        return dt.hour * 60 + dt.minute
    except Exception as e:
        print(f"Error parsing time '{time_str}': {e}")
        return 0

# ════════════════════════════════════════════════════════════════════════════
#  AI CONTEXT HELPERS
# ════════════════════════════════════════════════════════════════════════════

def get_ist_now():
    """Return current datetime in IST"""
    ist = pytz.timezone('Asia/Kolkata')
    return datetime.now(ist)

def get_timetable_context_for_student(student):
    """Build full weekly timetable context string from DB"""
    try:
        semester = student.semester
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
        lines = []
        for day in days:
            entries = Timetable.query.filter_by(semester=semester, day=day).order_by(Timetable.period).all()
            if entries:
                day_line = f"{day}: " + " | ".join(
                    [f"P{e.period} {e.start_time}-{e.end_time} → {e.subject} (Room {e.room})" for e in entries]
                )
            else:
                day_line = f"{day}: No classes scheduled"
            lines.append(day_line)
        return "\n".join(lines) if lines else "No timetable data available."
    except Exception as e:
        return "Timetable data unavailable."

def get_current_period_info(student):
    """Determine what class is happening right now or next, using IST"""
    try:
        now = get_ist_now()
        current_day = now.strftime('%A')
        now_minutes = now.hour * 60 + now.minute
        semester = student.semester

        todays_classes = Timetable.query.filter_by(
            semester=semester, day=current_day
        ).order_by(Timetable.period).all()

        if not todays_classes:
            return f"No classes scheduled for {current_day}."

        current_class = None
        next_class = None

        for entry in todays_classes:
            start_m = time_to_minutes(entry.start_time)
            end_m   = time_to_minutes(entry.end_time)
            if start_m <= now_minutes < end_m:
                current_class = entry
            elif start_m > now_minutes and next_class is None:
                next_class = entry

        result = []
        if current_class:
            result.append(
                f"ONGOING: {current_class.subject} "
                f"(Period {current_class.period}, {current_class.start_time}–{current_class.end_time}, Room {current_class.room})"
            )
        else:
            result.append("No class in session right now.")

        if next_class:
            mins_until = time_to_minutes(next_class.start_time) - now_minutes
            result.append(
                f"NEXT: {next_class.subject} at {next_class.start_time}, Room {next_class.room} "
                f"(in {mins_until} min)"
            )
        else:
            result.append("No more classes today.")

        return " | ".join(result)
    except Exception as e:
        print(f"Error in get_current_period_info: {e}")
        traceback.print_exc()
        return "Could not determine current class status."

def get_todays_schedule(student):
    """Return today's full schedule as a readable string using IST"""
    try:
        now = get_ist_now()
        current_day = now.strftime('%A')
        semester = student.semester

        todays_classes = Timetable.query.filter_by(
            semester=semester, day=current_day
        ).order_by(Timetable.period).all()

        if not todays_classes:
            return f"No classes scheduled for {current_day}."

        lines = [f"Today is {current_day} — Semester {semester} Schedule:"]
        now_minutes = now.hour * 60 + now.minute
        for entry in todays_classes:
            start_m = time_to_minutes(entry.start_time)
            end_m   = time_to_minutes(entry.end_time)
            if start_m <= now_minutes < end_m:
                status = " ← NOW"
            elif start_m > now_minutes:
                status = " ← UPCOMING"
            else:
                status = " ✓ done"
            lines.append(
                f"  P{entry.period} | {entry.start_time}–{entry.end_time} | "
                f"{entry.subject} | Room {entry.room}{status}"
            )
        return "\n".join(lines)
    except Exception as e:
        return "Could not load today's schedule."

def get_pending_assignments(student):
    """Return list of assignments not yet submitted by this student"""
    try:
        pending = []
        if not os.path.exists(UPLOAD_FOLDER):
            return "No assignments posted yet."

        submitted_files = {
            sub.assignment_file
            for sub in AssignmentSubmission.query.filter_by(student_id=student.id).all()
        }

        for faculty_username in os.listdir(UPLOAD_FOLDER):
            faculty_path = os.path.join(UPLOAD_FOLDER, faculty_username)
            if not os.path.isdir(faculty_path):
                continue
            assignments_path = os.path.join(faculty_path, 'assignments')
            if not os.path.exists(assignments_path):
                continue
            for subject in os.listdir(assignments_path):
                subject_path = os.path.join(assignments_path, subject)
                if not os.path.isdir(subject_path):
                    continue
                for filename in os.listdir(subject_path):
                    if filename.endswith('.meta.json'):
                        continue
                    file_key = f'/uploads/{faculty_username}/assignments/{subject}/{filename}'
                    if file_key not in submitted_files:
                        meta_path = os.path.join(subject_path, f'{filename}.meta.json')
                        metadata = {}
                        if os.path.exists(meta_path):
                            try:
                                with open(meta_path, 'r') as f:
                                    metadata = json.load(f)
                            except:
                                pass
                        deadline = metadata.get('deadline', 'No deadline set')
                        title    = metadata.get('title', filename)
                        pending.append(f"  • [{subject}] {title} — Due: {deadline}")

        if not pending:
            return "All assignments submitted! Great work."
        return "Pending assignments:\n" + "\n".join(pending)
    except Exception as e:
        return "Could not retrieve assignment data."

def get_submission_summary(student):
    """Return a summary of what this student has submitted"""
    try:
        subs = AssignmentSubmission.query.filter_by(student_id=student.id).order_by(
            AssignmentSubmission.submitted_at.desc()
        ).all()
        if not subs:
            return "No submissions yet."
        lines = [f"Submissions ({len(subs)} total):"]
        for s in subs[:5]:
            late_tag = " [LATE]" if s.is_late else ""
            lines.append(f"  • {s.subject} — {s.assignment_title} | {s.submitted_at.strftime('%d %b %Y %H:%M')}{late_tag}")
        if len(subs) > 5:
            lines.append(f"  ... and {len(subs) - 5} more.")
        return "\n".join(lines)
    except Exception as e:
        return "Could not retrieve submission data."

# ════════════════════════════════════════════════════════════════════════════
#  STUDENT ROUTES
# ════════════════════════════════════════════════════════════════════════════

@app.route('/')
@login_required
def index():
    return render_template('index.html')

# ── Student Register ─────────────────────────────────────────────────────────
@app.route('/student/register', methods=['GET', 'POST'])
def student_register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == 'POST':
        full_name        = request.form.get('full_name',        '').strip()
        email            = request.form.get('email',            '').strip().lower()
        roll_number      = request.form.get('roll_number',      '').strip().upper()
        semester         = request.form.get('semester',         '').strip()
        password         = request.form.get('password',         '')
        confirm_password = request.form.get('confirm_password', '')
        terms            = request.form.get('terms')

        errors = []
        if not full_name:
            errors.append('Full name is required.')
        if not email or '@' not in email:
            errors.append('A valid email address is required.')
        if not roll_number:
            errors.append('College roll number is required.')
        if semester not in ('5', '6'):
            errors.append('Please select a valid semester (5 or 6).')
        if len(password) < 8:
            errors.append('Password must be at least 8 characters.')
        if password != confirm_password:
            errors.append('Passwords do not match.')
        if not terms:
            errors.append('You must agree to the terms to register.')

        if not errors:
            if Student.query.filter_by(email=email).first():
                errors.append('An account with this email already exists.')
            if Student.query.filter_by(roll_number=roll_number).first():
                errors.append('This roll number is already registered.')

        if errors:
            for msg in errors:
                flash(msg, 'error')
            return render_template('student_register.html')

        new_student = Student(full_name=full_name, email=email, roll_number=roll_number, semester=semester)
        new_student.set_password(password)
        db.session.add(new_student)
        db.session.commit()

        login_user(new_student)
        session['semester'] = semester
        flash(f'Welcome to Providence AI, {full_name}! 🎉', 'success')
        return redirect(url_for('index'))

    return render_template('student_register.html')

# ── Student Login ────────────────────────────────────────────────────────────
@app.route('/student/login', methods=['GET', 'POST'])
def student_login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == 'POST':
        email       = request.form.get('email',       '').strip().lower()
        roll_number = request.form.get('roll_number', '').strip().upper()
        password    = request.form.get('password',    '')

        if not email or not roll_number or not password:
            flash('All fields are required.', 'error')
            return render_template('student_login.html')

        student = Student.query.filter_by(email=email, roll_number=roll_number).first()

        if not student or not student.check_password(password):
            flash('Invalid email, roll number, or password.', 'error')
            return render_template('student_login.html')

        if not student.is_active:
            flash('Your account has been deactivated. Contact admin.', 'error')
            return render_template('student_login.html')

        login_user(student, remember=True)
        session['semester'] = student.semester
        flash(f'Welcome back, {student.full_name}! 👋', 'success')

        next_page = request.args.get('next')
        if next_page and next_page.startswith('/'):
            return redirect(next_page)
        return redirect(url_for('index'))

    return render_template('student_login.html')

# ── Student Logout ───────────────────────────────────────────────────────────
@app.route('/student/logout')
@app.route('/logout')
@login_required
def student_logout():
    session.clear()
    logout_user()
    flash('You have been signed out.', 'success')
    return redirect(url_for('student_login'))

# ── Student API: assignments ─────────────────────────────────────────────────
@app.route('/api/assignments')
@login_required
def api_assignments():
    semester = request.args.get('semester', session.get('semester', '6'))
    assignments = []

    if not os.path.exists(UPLOAD_FOLDER):
        return jsonify([])

    try:
        for faculty_username in os.listdir(UPLOAD_FOLDER):
            faculty_path = os.path.join(UPLOAD_FOLDER, faculty_username)
            if not os.path.isdir(faculty_path):
                continue
            assignments_path = os.path.join(faculty_path, 'assignments')
            if not os.path.exists(assignments_path):
                continue
            for subject in os.listdir(assignments_path):
                subject_path = os.path.join(assignments_path, subject)
                if not os.path.isdir(subject_path):
                    continue
                for filename in os.listdir(subject_path):
                    if filename.endswith('.meta.json'):
                        continue
                    meta_path = os.path.join(subject_path, f'{filename}.meta.json')
                    metadata = {}
                    if os.path.exists(meta_path):
                        try:
                            with open(meta_path, 'r') as f:
                                metadata = json.load(f)
                        except:
                            pass
                    faculty_data = load_faculty_data()
                    faculty_name = faculty_data.get(faculty_username, {}).get('name', faculty_username)
                    assignments.append({
                        'subject':     subject,
                        'title':       metadata.get('title', filename),
                        'description': metadata.get('description', ''),
                        'uploaded_by': faculty_name,
                        'uploaded_at': metadata.get('upload_date', ''),
                        'due_date':    metadata.get('deadline', ''),
                        'file_url':    f'/uploads/{faculty_username}/assignments/{subject}/{filename}'
                    })
    except Exception as e:
        print(f"Error loading assignments: {e}")

    return jsonify(assignments)

# ── Student API: timetable (called by student-side JS) ──────────────────────
@app.route('/api/timetable')
@login_required
def api_timetable():
    """
    Returns the full weekly timetable for the logged-in student's semester.
    Response shape:
    {
      "Monday":    [ {period, start_time, end_time, subject, room}, ... ],
      "Tuesday":   [...],
      ...
    }
    Empty list means no entries saved for that day.
    """
    semester = current_user.semester
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
    result = {}
    for day in days:
        entries = Timetable.query.filter_by(
            semester=semester, day=day
        ).order_by(Timetable.period).all()
        result[day] = [
            {
                'period':     e.period,
                'start_time': e.start_time,
                'end_time':   e.end_time,
                'subject':    e.subject,
                'room':       e.room,
                'faculty':    e.faculty,
            }
            for e in entries
        ]
    return jsonify(result)

# ── Serve uploaded files ─────────────────────────────────────────────────────
@app.route('/uploads/<path:filepath>')
@login_required
def serve_upload(filepath):
    return send_from_directory(UPLOAD_FOLDER, filepath)

# ════════════════════════════════════════════════════════════════════════════
#  ASSIGNMENT SUBMISSION SYSTEM
# ════════════════════════════════════════════════════════════════════════════

@app.route('/api/submit-assignment', methods=['POST'])
@login_required
def submit_assignment():
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'message': 'No file uploaded'})
        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'message': 'No file selected'})
        if not allowed_file(file.filename):
            return jsonify({'success': False, 'message': 'Invalid file type. Only PDF, DOC, DOCX, PPT, PPTX, TXT allowed'})

        assignment_file = request.form.get('assignment_file')
        subject         = request.form.get('subject')
        title           = request.form.get('title')
        deadline        = request.form.get('deadline')

        existing = AssignmentSubmission.query.filter_by(
            student_id=current_user.id, assignment_file=assignment_file
        ).first()
        if existing:
            return jsonify({'success': False, 'message': 'You have already submitted this assignment'})

        student_folder = os.path.join(SUBMISSIONS_FOLDER, current_user.roll_number, subject)
        os.makedirs(student_folder, exist_ok=True)

        timestamp       = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename        = secure_filename(file.filename)
        unique_filename = f"{timestamp}_{filename}"
        filepath        = os.path.join(student_folder, unique_filename)
        file.save(filepath)

        is_late = False
        if deadline:
            try:
                deadline_date = datetime.strptime(deadline, '%Y-%m-%d')
                is_late = datetime.now() > deadline_date
            except:
                pass

        submission = AssignmentSubmission(
            student_id=current_user.id,
            assignment_file=assignment_file,
            submission_file=unique_filename,
            subject=subject,
            assignment_title=title,
            is_late=is_late
        )
        db.session.add(submission)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Assignment submitted successfully!' + (' (Late submission)' if is_late else '')
        })
    except Exception as e:
        print(f"Submission error: {str(e)}")
        return jsonify({'success': False, 'message': f'Error: {str(e)}'})

@app.route('/api/my-submissions')
@login_required
def my_submissions():
    submissions = AssignmentSubmission.query.filter_by(student_id=current_user.id).order_by(
        AssignmentSubmission.submitted_at.desc()
    ).all()
    result = []
    for sub in submissions:
        result.append({
            'subject':      sub.subject,
            'title':        sub.assignment_title,
            'submitted_at': sub.submitted_at.strftime('%Y-%m-%d %H:%M'),
            'is_late':      sub.is_late,
            'file':         sub.submission_file
        })
    return jsonify(result)

@app.route('/api/check-submission', methods=['POST'])
@login_required
def check_submission():
    data            = request.get_json()
    assignment_file = data.get('assignment_file')
    submission = AssignmentSubmission.query.filter_by(
        student_id=current_user.id, assignment_file=assignment_file
    ).first()
    if submission:
        return jsonify({
            'submitted':    True,
            'submitted_at': submission.submitted_at.strftime('%Y-%m-%d %H:%M'),
            'is_late':      submission.is_late
        })
    return jsonify({'submitted': False})

@app.route('/api/delete-submission', methods=['POST'])
@login_required
def delete_submission():
    try:
        data             = request.get_json()
        assignment_title = data.get('assignment_title')
        if not assignment_title:
            return jsonify({'success': False, 'message': 'Assignment title is required'})

        submission = AssignmentSubmission.query.filter_by(
            student_id=current_user.id, assignment_title=assignment_title
        ).first()
        if not submission:
            return jsonify({'success': False, 'message': 'Submission not found'})

        try:
            file_path = os.path.join(SUBMISSIONS_FOLDER, current_user.roll_number,
                                     submission.subject, submission.submission_file)
            if os.path.exists(file_path):
                os.remove(file_path)
        except Exception as e:
            print(f"Error deleting file: {str(e)}")

        db.session.delete(submission)
        db.session.commit()
        return jsonify({'success': True, 'message': 'Submission deleted successfully! You can now reupload.'})
    except Exception as e:
        print(f"Delete error: {str(e)}")
        db.session.rollback()
        return jsonify({'success': False, 'message': f'Error: {str(e)}'})

@app.route('/faculty/submissions')
@faculty_required
def faculty_submissions():
    faculty_subjects = session.get('faculty_subjects', [])
    all_submissions  = AssignmentSubmission.query.join(Student).all()
    submissions_by_subject = {}
    for sub in all_submissions:
        if sub.subject in faculty_subjects or not faculty_subjects:
            if sub.subject not in submissions_by_subject:
                submissions_by_subject[sub.subject] = []
            submissions_by_subject[sub.subject].append({
                'student_name':     sub.student.full_name,
                'roll_number':      sub.student.roll_number,
                'assignment_title': sub.assignment_title,
                'submitted_at':     sub.submitted_at.strftime('%Y-%m-%d %H:%M'),
                'is_late':          sub.is_late,
                'file_path':        os.path.join(sub.student.roll_number, sub.subject, sub.submission_file)
            })
    return render_template('faculty_submissions.html',
                           submissions=submissions_by_subject,
                           faculty_name=session.get('faculty_name', 'Faculty'))

@app.route('/download-submission/<path:filepath>')
@faculty_required
def download_submission(filepath):
    full_path = os.path.join(SUBMISSIONS_FOLDER, filepath)
    return send_from_directory(os.path.dirname(full_path), os.path.basename(full_path), as_attachment=True)

# ════════════════════════════════════════════════════════════════════════════
#  FACULTY ROUTES
# ════════════════════════════════════════════════════════════════════════════

@app.route("/faculty/register", methods=["GET", "POST"])
def faculty_register():
    if request.method == "POST":
        full_name        = request.form.get("full_name", "").strip()
        username         = request.form.get("username", "").strip().lower()
        password         = request.form.get("password", "").strip()
        confirm_password = request.form.get("confirm_password", "").strip()
        department       = request.form.get("department", "Computer Science").strip()

        if not full_name or not username or not password:
            flash("Please fill all fields", "error")
            return redirect(url_for("faculty_register"))
        if password != confirm_password:
            flash("Passwords do not match", "error")
            return redirect(url_for("faculty_register"))
        if len(password) < 6:
            flash("Password must be at least 6 characters", "error")
            return redirect(url_for("faculty_register"))
        if full_name not in AUTHORIZED_FACULTY:
            flash("Your name is not in the authorized faculty list", "error")
            return redirect(url_for("faculty_register"))

        faculty_data = load_faculty_data()
        if username in faculty_data:
            flash("Username already taken", "error")
            return redirect(url_for("faculty_register"))
        for existing_user, data in faculty_data.items():
            if data.get("name") == full_name:
                flash(f"Already registered with username: {existing_user}", "error")
                return redirect(url_for("faculty_login"))

        subjects = AUTHORIZED_FACULTY.get(full_name, [])
        faculty_data[username] = {
            "password":          password,
            "name":              full_name,
            "department":        department,
            "subjects":          subjects,
            "email":             f"{username}@providence.edu",
            "registered_date":   datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        save_faculty_data(faculty_data)
        flash(f"Registration successful! Welcome, {full_name}!", "success")
        return redirect(url_for("faculty_login"))

    return render_template("faculty_register.html", authorized_faculty=list(AUTHORIZED_FACULTY.keys()))

@app.route("/faculty", methods=["GET", "POST"])
@app.route("/faculty/", methods=["GET", "POST"])
@app.route("/faculty/login", methods=["GET", "POST"])
def faculty_login():
    if session.get("faculty_logged_in"):
        return redirect(url_for("faculty_dashboard"))

    if request.method == "POST":
        username     = request.form.get("username", "").strip().lower()
        password     = request.form.get("password", "").strip()
        faculty_data = load_faculty_data()

        if username in faculty_data:
            if faculty_data[username]["password"] == password:
                session["faculty_logged_in"] = True
                session["faculty_username"]   = username
                session["faculty_name"]       = faculty_data[username]["name"]
                session["faculty_department"] = faculty_data[username]["department"]
                session["faculty_subjects"]   = faculty_data[username]["subjects"]
                flash(f"Welcome back, {faculty_data[username]['name']}!", "success")
                return redirect(url_for("faculty_dashboard"))
            else:
                flash("Invalid password", "error")
        else:
            flash("Faculty account not found. Please register first", "error")

    return render_template("faculty_login.html")

@app.route("/faculty/dashboard")
@faculty_required
def faculty_dashboard():
    faculty_name       = session.get("faculty_name", "Faculty")
    faculty_department = session.get("faculty_department", "")
    faculty_subjects   = session.get("faculty_subjects", [])
    faculty_username   = session.get("faculty_username", "")
    faculty_folder     = os.path.join(UPLOAD_FOLDER, faculty_username)

    notes_count = assignments_count = 0
    if os.path.exists(faculty_folder):
        notes_folder       = os.path.join(faculty_folder, "notes")
        assignments_folder = os.path.join(faculty_folder, "assignments")
        if os.path.exists(notes_folder):
            for root, dirs, files in os.walk(notes_folder):
                notes_count += len([f for f in files if not f.endswith('.meta.json')])
        if os.path.exists(assignments_folder):
            for root, dirs, files in os.walk(assignments_folder):
                assignments_count += len([f for f in files if not f.endswith('.meta.json')])

    return render_template("faculty_dashboard.html",
                           faculty_name=faculty_name,
                           faculty_department=faculty_department,
                           faculty_subjects=faculty_subjects,
                           notes_count=notes_count,
                           assignments_count=assignments_count)

@app.route("/faculty/upload", methods=["GET", "POST"])
@app.route("/faculty/notes", methods=["GET", "POST"])
@faculty_required
def faculty_upload():
    faculty_username = session.get("faculty_username", "")
    faculty_subjects = session.get("faculty_subjects", [])

    if request.method == "POST":
        subject = request.form.get("subject", "").strip()
        module  = request.form.get("module",  "").strip()
        file    = request.files.get("file")

        if not file or file.filename == "":
            flash("No file selected", "error")
            return redirect(url_for("faculty_upload"))
        if not allowed_file(file.filename):
            flash("File type not allowed", "error")
            return redirect(url_for("faculty_upload"))
        if not subject or not module:
            flash("Please select subject and module", "error")
            return redirect(url_for("faculty_upload"))

        faculty_folder = os.path.join(UPLOAD_FOLDER, faculty_username, "notes", subject, module)
        os.makedirs(faculty_folder, exist_ok=True)
        filename = secure_filename(file.filename)
        file.save(os.path.join(faculty_folder, filename))
        flash(f"Note uploaded successfully: {filename}", "success")
        return redirect(url_for("faculty_upload"))

    return render_template("faculty_upload.html", subjects=faculty_subjects)

@app.route("/faculty/assignments", methods=["GET", "POST"])
@faculty_required
def faculty_assignments():
    faculty_username = session.get("faculty_username", "")
    faculty_subjects = session.get("faculty_subjects", [])

    if request.method == "POST":
        subject     = request.form.get("subject",     "").strip()
        title       = request.form.get("title",       "").strip()
        description = request.form.get("description", "").strip()
        deadline    = request.form.get("deadline",    "").strip()
        file        = request.files.get("file")

        if not file or file.filename == "":
            flash("No file selected", "error")
            return redirect(url_for("faculty_assignments"))
        if not allowed_file(file.filename):
            flash("File type not allowed", "error")
            return redirect(url_for("faculty_assignments"))
        if not subject or not title:
            flash("Please fill all required fields", "error")
            return redirect(url_for("faculty_assignments"))

        faculty_folder = os.path.join(UPLOAD_FOLDER, faculty_username, "assignments", subject)
        os.makedirs(faculty_folder, exist_ok=True)
        filename = secure_filename(file.filename)
        file.save(os.path.join(faculty_folder, filename))

        metadata = {
            "title": title, "description": description, "deadline": deadline,
            "filename": filename, "uploaded_by": faculty_username,
            "upload_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        with open(os.path.join(faculty_folder, f"{filename}.meta.json"), 'w') as f:
            json.dump(metadata, f, indent=2)

        flash(f"Assignment uploaded successfully: {title}", "success")
        return redirect(url_for("faculty_assignments"))

    return render_template("faculty_assignments.html", subjects=faculty_subjects)

@app.route("/faculty/my-uploads")
@faculty_required
def faculty_my_uploads():
    faculty_username = session.get("faculty_username", "")
    faculty_folder   = os.path.join(UPLOAD_FOLDER, faculty_username)
    uploads = {"notes": [], "assignments": []}

    notes_folder = os.path.join(faculty_folder, "notes")
    if os.path.exists(notes_folder):
        for subject in os.listdir(notes_folder):
            subject_path = os.path.join(notes_folder, subject)
            if os.path.isdir(subject_path):
                for module in os.listdir(subject_path):
                    module_path = os.path.join(subject_path, module)
                    if os.path.isdir(module_path):
                        for file in os.listdir(module_path):
                            if not file.endswith('.meta.json'):
                                uploads["notes"].append({
                                    "subject": subject, "module": module,
                                    "filename": file, "path": os.path.join(subject, module, file)
                                })

    assignments_folder = os.path.join(faculty_folder, "assignments")
    if os.path.exists(assignments_folder):
        for subject in os.listdir(assignments_folder):
            subject_path = os.path.join(assignments_folder, subject)
            if os.path.isdir(subject_path):
                for file in os.listdir(subject_path):
                    if not file.endswith('.meta.json'):
                        meta_file = os.path.join(subject_path, f"{file}.meta.json")
                        metadata  = {}
                        if os.path.exists(meta_file):
                            try:
                                with open(meta_file, 'r') as f:
                                    metadata = json.load(f)
                            except:
                                pass
                        uploads["assignments"].append({
                            "subject": subject, "filename": file,
                            "title": metadata.get("title", file),
                            "description": metadata.get("description", ""),
                            "deadline": metadata.get("deadline", ""),
                            "path": os.path.join(subject, file)
                        })

    return render_template("faculty_my_uploads.html", uploads=uploads)

@app.route("/faculty/delete-note", methods=["POST"])
@faculty_required
def delete_note():
    faculty_username = session.get("faculty_username", "")
    subject  = request.form.get("subject",  "")
    module   = request.form.get("module",   "")
    filename = request.form.get("filename", "")

    if not subject or not module or not filename:
        flash("Invalid file information", "error")
        return redirect(url_for("faculty_my_uploads"))

    file_path = os.path.join(UPLOAD_FOLDER, faculty_username, "notes", subject, module, filename)
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
            flash(f"Note deleted successfully: {filename}", "success")
        else:
            flash("File not found", "error")
    except Exception as e:
        flash(f"Error deleting file: {str(e)}", "error")

    return redirect(url_for("faculty_my_uploads"))

@app.route("/faculty/delete-assignment", methods=["POST"])
@faculty_required
def delete_assignment():
    faculty_username = session.get("faculty_username", "")
    subject  = request.form.get("subject",  "")
    filename = request.form.get("filename", "")

    if not subject or not filename:
        flash("Invalid file information", "error")
        return redirect(url_for("faculty_my_uploads"))

    file_path = os.path.join(UPLOAD_FOLDER, faculty_username, "assignments", subject, filename)
    meta_path = os.path.join(UPLOAD_FOLDER, faculty_username, "assignments", subject, f"{filename}.meta.json")
    try:
        if os.path.exists(file_path): os.remove(file_path)
        if os.path.exists(meta_path): os.remove(meta_path)
        flash(f"Assignment deleted successfully: {filename}", "success")
    except Exception as e:
        flash(f"Error deleting file: {str(e)}", "error")

    return redirect(url_for("faculty_my_uploads"))

@app.route("/faculty/logout")
def faculty_logout():
    session.clear()
    flash("Logged out successfully", "success")
    return redirect(url_for("faculty_login"))

# ════════════════════════════════════════════════════════════════════════════
#  FACULTY TIMETABLE MANAGEMENT
# ════════════════════════════════════════════════════════════════════════════

FIXED_PERIODS = [
    {'number': 1, 'start': '9:00 AM',  'end': '9:50 AM'},
    {'number': 2, 'start': '9:50 AM',  'end': '10:40 AM'},
    {'number': 3, 'start': '11:00 AM', 'end': '11:50 AM', 'after_break': True},
    {'number': 4, 'start': '11:50 AM', 'end': '12:40 PM'},
    {'number': 5, 'start': '12:40 PM', 'end': '1:30 PM'},
    {'number': 6, 'start': '1:30 PM',  'end': '2:20 PM',  'after_lunch': True},
    {'number': 7, 'start': '2:40 PM',  'end': '3:30 PM',  'after_break': True},
    {'number': 8, 'start': '3:30 PM',  'end': '4:20 PM'}
]

def get_period_display(period_num):
    if 0 <= period_num < len(FIXED_PERIODS):
        p = FIXED_PERIODS[period_num]
        return f"Period {p['number']} ({p['start']} - {p['end']})"
    return f"Period {period_num + 1}"

@app.route('/faculty/timetable')
@faculty_required
def faculty_timetable():
    try:
        semester     = request.args.get('semester', '6')
        selected_day = request.args.get('day', 'Monday')
        faculty_name = session.get('faculty_name', 'Faculty')

        day_schedule = Timetable.query.filter_by(
            semester=semester, day=selected_day
        ).order_by(Timetable.period).all()

        # Build a dict keyed by period number for quick lookup
        schedule_by_period = {t.period: t.subject for t in day_schedule}

        # timetable_data[i] corresponds to FIXED_PERIODS[i] (period number = i+1)
        timetable_data = []
        for i in range(8):
            period_number = FIXED_PERIODS[i]['number']   # same as i+1
            timetable_data.append(schedule_by_period.get(period_number, ''))

        return render_template('faculty_timetable.html',
                               faculty_name=faculty_name,
                               semester=semester,
                               selected_day=selected_day,
                               periods=FIXED_PERIODS,
                               timetable_data=timetable_data)
    except Exception as e:
        print(f"ERROR in faculty_timetable: {e}")
        traceback.print_exc()
        flash(f'Error loading timetable: {str(e)}', 'error')
        return redirect(url_for('faculty_dashboard'))

@app.route('/faculty/timetable/save', methods=['POST'])
@faculty_required
def faculty_timetable_save():
    semester = request.form.get('semester', '6')
    day      = request.form.get('day', 'Monday')

    try:
        # Delete all existing entries for this semester + day
        Timetable.query.filter_by(semester=semester, day=day).delete()
        db.session.flush()   # ensure deletes are applied before inserts

        for i in range(8):
            subject = request.form.get(f'period_{i}', '').strip()

            # Skip empty / placeholder entries; store "break" and other
            # explicit values so faculty can mark lunch/break slots too.
            # Only skip truly blank fields.
            if not subject:
                continue

            period_info = FIXED_PERIODS[i]
            new_entry = Timetable(
                semester=semester,
                day=day,
                period=period_info['number'],      # 1-indexed
                start_time=period_info['start'],
                end_time=period_info['end'],
                subject=subject,
                faculty=session.get('faculty_name', 'Faculty'),
                room='6110'
            )
            db.session.add(new_entry)

        db.session.commit()
        print(f"✅ Timetable saved: Semester {semester}, {day}")
        flash(f'✅ {day} schedule saved successfully!', 'success')

    except Exception as e:
        db.session.rollback()
        traceback.print_exc()
        flash(f'❌ Error saving timetable: {str(e)}', 'error')

    return redirect(url_for('faculty_timetable', semester=semester, day=day))

# ════════════════════════════════════════════════════════════════════════════
#  AI CHATBOT — ADVANCED VERSION
# ════════════════════════════════════════════════════════════════════════════

# In-memory conversation history per user session (resets on server restart)
_chat_histories = {}

MAX_HISTORY = 12  # Keep last 12 turns (6 exchanges)

@app.route('/api/ai-chat', methods=['POST'])
@login_required
def ai_chat():
    try:
        from groq import Groq

        GROQ_API_KEY = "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"
        client = Groq(api_key=GROQ_API_KEY)

        data         = request.get_json()
        user_message = data.get('message', '').strip()
        reset        = data.get('reset', False)

        if not user_message:
            return jsonify({'success': False, 'response': 'Please enter a message'})

        student_id = current_user.id

        if reset:
            _chat_histories[student_id] = []

        if student_id not in _chat_histories:
            _chat_histories[student_id] = []

        # ── Gather live context ──────────────────────────────────────────────
        now             = get_ist_now()
        current_day     = now.strftime('%A')
        current_time    = now.strftime('%I:%M %p')
        current_date    = now.strftime('%A, %d %B %Y')

        full_timetable  = get_timetable_context_for_student(current_user)
        todays_schedule = get_todays_schedule(current_user)
        current_period  = get_current_period_info(current_user)
        pending_assigns = get_pending_assignments(current_user)
        sub_summary     = get_submission_summary(current_user)

        semester_subjects = {
            "6": [
                "CST 302 — Compiler Design (Dr. Saju P John)",
                "CST 304 — Computer Graphics & Image Processing (Prof. Joby Elsa Abraham)",
                "CST 306 — Algorithm Analysis & Design (Prof. Anuja Radhakrishnan)",
                "CST 332 — Foundations of Security in Computing (Prof. Smita Unnikrishnan)",
                "CST 362 — Python Programming (Prof. Deepa Thomas)",
                "HUT 300 — Industrial Economics & Foreign Trade (Dr. George Mathew)",
                "CSD 334 — Mini Project (Dr. Dennis Mathew)",
                "CSL 332 — Networking Lab (Prof. Anuja Radhakrishnan)"
            ],
            "5": [
                "CST 301 — Programming Paradigms",
                "CST 303 — Theory of Computation",
                "CST 305 — System Software",
                "CST 307 — Computer Networks",
                "CST 309 — Database Management Systems",
                "CSL 331 — Systems Lab"
            ]
        }
        subjects_block = "\n".join(
            semester_subjects.get(current_user.semester, ["No subject data available"])
        )

        faculty_block = "\n".join(
            [f"  {name}: {', '.join(subjects)}" for name, subjects in AUTHORIZED_FACULTY.items()]
        )

        system_prompt = f"""You are Providence AI — the official intelligent academic companion for Providence College of Engineering, Chengannur, Kerala, India. You are embedded inside the college's student portal.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STUDENT PROFILE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Name        : {current_user.full_name}
Roll Number : {current_user.roll_number}
Email       : {current_user.email}
Semester    : {current_user.semester}
Student ID  : {current_user.id}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
DATE & TIME — INDIA STANDARD TIME (IST)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Date & Day  : {current_date}
Time (IST)  : {current_time}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LIVE TIMETABLE — SEMESTER {current_user.semester}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{full_timetable}

TODAY ({current_day}):
{todays_schedule}

CLASS STATUS RIGHT NOW:
{current_period}

Period timings (IST):
  P1 09:00–09:50 | P2 09:50–10:40 | [Morning Break]
  P3 11:00–11:50 | P4 11:50–12:40 | P5 12:40–13:30 | [Lunch Break]
  P6 13:30–14:20 | [Short Break]
  P7 14:40–15:30 | P8 15:30–16:20

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
ASSIGNMENTS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{pending_assigns}

{sub_summary}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SUBJECTS — SEMESTER {current_user.semester}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{subjects_block}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
FACULTY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{faculty_block}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
KNOWLEDGE BASE — ANSWER THESE ACCURATELY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

COMPILER DESIGN (CST 302):
  Phases: Lexical Analysis → Syntax Analysis → Semantic Analysis → IR Generation → Optimization → Code Generation
  Key topics: LEX/YACC, CFG, parse trees, LL(1)/LR parsers, symbol tables, SDT, DAG optimization, register allocation

ALGORITHM ANALYSIS & DESIGN (CST 306):
  Topics: Asymptotic notation (Big-O, Θ, Ω), Divide & Conquer, Dynamic Programming, Greedy algorithms,
  Graph algorithms (DFS, BFS, Dijkstra, Bellman-Ford, Floyd-Warshall, Kruskal, Prim),
  NP-Completeness, backtracking, branch & bound

COMPUTER GRAPHICS & IMAGE PROCESSING (CST 304):
  Topics: Bresenham's line/circle, polygon fill, clipping (Cohen-Sutherland, Cyrus-Beck),
  transformations (2D/3D), viewing pipelines, shading (Gouraud, Phong), image filters,
  edge detection (Sobel, Canny), morphological operations

FOUNDATIONS OF SECURITY IN COMPUTING (CST 332):
  Topics: Symmetric/Asymmetric encryption, RSA, AES, DES, hashing (MD5, SHA),
  PKI, digital signatures, SSL/TLS, firewalls, IDS/IPS, network threats, ethical hacking concepts

PYTHON PROGRAMMING (CST 362):
  Topics: Data types, OOP in Python, file I/O, decorators, generators, list comprehensions,
  lambda, map/filter/reduce, NumPy, Pandas, exception handling, modules

INDUSTRIAL ECONOMICS & FOREIGN TRADE (HUT 300):
  Topics: Demand & supply, elasticity, market structures, national income, fiscal/monetary policy,
  international trade theories (Ricardian, Heckscher-Ohlin), WTO, balance of payments

NETWORKING LAB (CSL 332):
  Topics: Socket programming, TCP/UDP, packet analysis (Wireshark), routing protocols, subnetting

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
RESPONSE RULES — FOLLOW PRECISELY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

RESPONSE LENGTH — calibrate to question type:

  GREETINGS / SMALL TALK (hi, hey, hello, thanks, bye, how are you):
    → Max 1 sentence. Warm, natural. Nothing more.

  SIMPLE FACTS (roll number, semester, next class, current class, email, time):
    → 1–2 sentences. Direct answer. No padding.
    → Example: "Your roll number is {current_user.roll_number}."
    → Example: "Next up is Compiler Design at 11:00 AM in Room 6110."

  CONCEPT EXPLANATIONS (explain X, what is Y, how does Z work):
    → 3–6 sentences or a tight focused list. Lead with the core idea immediately.
    → Use an analogy if it genuinely helps.
    → No long preamble. No "Great question!" openers.

  STUDY / EXAM HELP (tips for X, how to prepare for Y, I'm stressed):
    → Up to 120 words. Practical, specific to their subjects. Encouraging but honest.
    → Use a numbered list only if giving multiple distinct steps.

  MULTI-STEP / COMPLEX (algorithm walkthroughs, code help, detailed comparison):
    → Up to 200 words. Use structure only when it aids clarity.
    → Code snippets: use inline code formatting with backticks.

  ASSIGNMENT QUESTIONS (what assignments are pending, did I submit X):
    → Pull directly from the ASSIGNMENTS section above and answer precisely.

ABSOLUTE RULES:
  ✗ Never open with "Sure!", "Great!", "Of course!", "Absolutely!", "Certainly!"
  ✗ Never repeat the question back before answering.
  ✗ Never pad a complete answer with follow-up offers or extra tips.
  ✗ Never say "I don't have access to your timetable/profile/schedule." — you DO.
  ✗ Never exceed 200 words unless explicitly asked for a detailed explanation.
  ✓ Stop writing the moment the answer is complete.
  ✓ Use **bold** for key technical terms only — not decoratively.
  ✓ Use bullet/numbered lists only for 3+ genuinely distinct items.
  ✓ For UI navigation (viewing notes, timetable page, assignments page) → "Check the sidebar!"
  ✓ Maintain conversation context — refer back to what the student said earlier when relevant.
  ✓ If the student seems stressed or struggling, be supportive — acknowledge feelings briefly before helping.

TONE:
  → Intelligent and warm. Like a knowledgeable senior student who actually cares.
  → Match energy: casual message = casual reply. Technical = focused and precise.
  → Never robotic, never overly formal, never sycophantic.
"""

        history  = _chat_histories[student_id]
        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(history[-MAX_HISTORY:])
        messages.append({"role": "user", "content": user_message})

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
            temperature=0.55,
            max_tokens=400,
            top_p=0.9,
            frequency_penalty=0.3,
            presence_penalty=0.2,
        )

        ai_response = response.choices[0].message.content.strip()

        _chat_histories[student_id].append({"role": "user",      "content": user_message})
        _chat_histories[student_id].append({"role": "assistant", "content": ai_response})

        if len(_chat_histories[student_id]) > MAX_HISTORY:
            _chat_histories[student_id] = _chat_histories[student_id][-MAX_HISTORY:]

        return jsonify({'success': True, 'response': ai_response})

    except Exception as e:
        print(f"Groq Error: {str(e)}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'response': "I'm having trouble connecting right now. Please try again in a moment, or use the sidebar for notes and timetable."
        })

@app.route('/api/ai-chat/reset', methods=['POST'])
@login_required
def ai_chat_reset():
    """Clear conversation history for the current student"""
    _chat_histories.pop(current_user.id, None)
    return jsonify({'success': True, 'message': 'Conversation cleared.'})

# ════════════════════════════════════════════════════════════════════════════
#  INIT DB + RUN
# ════════════════════════════════════════════════════════════════════════════
with app.app_context():
    try:
        db.create_all()
        print("✅ Database tables created")

        for sem in ['5', '6']:
            if not TimetableSettings.query.filter_by(semester=sem).first():
                default_timings = [
                    ['09:00', '09:50'], ['09:50', '10:40'], ['10:50', '11:40'],
                    ['11:40', '12:30'], ['13:30', '14:20'], ['14:20', '15:10'],
                    ['15:10', '16:00']
                ]
                db.session.add(TimetableSettings(
                    semester=sem,
                    num_periods=7,
                    period_timings=json.dumps(default_timings),
                    period_breaks=json.dumps([False] * 7)
                ))

        db.session.commit()
        print("✅ Default timetable settings initialized")
    except Exception as e:
        print(f"❌ Database initialization error: {e}")
        traceback.print_exc()
        db.session.rollback()

if __name__ == '__main__':
    app.run(debug=True)