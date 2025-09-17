from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///clinic.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# ----------------- MODELS -----------------
class Patient(db.Model):
    __tablename__ = 'patients'
    patient_id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    gender = db.Column(db.String(10))
    birthdate = db.Column(db.Date)
    phone_number = db.Column(db.String(20))
    email_address = db.Column(db.String(150))
    address = db.Column(db.Text)

class Doctor(db.Model):
    __tablename__ = 'doctors'
    doctor_id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    specialization = db.Column(db.String(100))
    phone_number = db.Column(db.String(20))
    email_address = db.Column(db.String(150))

class Appointment(db.Model):
    __tablename__ = 'appointments'
    appointment_id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.patient_id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors.doctor_id'), nullable=False)
    appointment_date = db.Column(db.DateTime, nullable=False)
    reason = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Prescription(db.Model):
    __tablename__ = 'prescriptions'
    prescription_id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.patient_id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors.doctor_id'), nullable=False)
    medication = db.Column(db.String(200), nullable=False)
    dosage = db.Column(db.String(100))
    instructions = db.Column(db.Text)
    prescribed_at = db.Column(db.DateTime, default=datetime.utcnow)

class PatientNote(db.Model):
    __tablename__ = 'patient_notes'
    note_id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.patient_id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors.doctor_id'))
    note_text = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# ----------------- ROUTES -----------------
@app.route('/')
def index():
    patients = Patient.query.order_by(Patient.last_name, Patient.first_name).all()
    return render_template('index.html', patients=patients)

# View patient and latest records
@app.route('/patient/<int:patient_id>')
def view_patient(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    last_note = PatientNote.query.filter_by(patient_id=patient_id).order_by(PatientNote.created_at.desc()).first()
    last_prescription = Prescription.query.filter_by(patient_id=patient_id).order_by(Prescription.prescribed_at.desc()).first()
    last_appointment = Appointment.query.filter_by(patient_id=patient_id).order_by(Appointment.created_at.desc()).first()
    return render_template('patient.html', patient=patient, note=last_note, prescription=last_prescription, appointment=last_appointment)

# Add patient
@app.route('/add_patient', methods=['POST'])
def add_patient():
    bd = request.form.get('birthdate') or None
    birthdate = None
    if bd:
        try:
            birthdate = datetime.strptime(bd, '%Y-%m-%d').date()
        except ValueError:
            birthdate = None
    new_patient = Patient(
        first_name=request.form['first_name'].strip(),
        last_name=request.form['last_name'].strip(),
        gender=request.form.get('gender'),
        birthdate=birthdate,
        phone_number=request.form.get('phone'),
        email_address=request.form.get('email'),
        address=request.form.get('address')
    )
    db.session.add(new_patient)
    db.session.commit()
    return redirect(url_for('index'))

# Doctors: list + add
@app.route('/doctors')
def doctors():
    doctors = Doctor.query.order_by(Doctor.last_name).all()
    return render_template('doctors.html', doctors=doctors)

@app.route('/add_doctor', methods=['POST'])
def add_doctor():
    doc = Doctor(
        first_name=request.form['first_name'].strip(),
        last_name=request.form['last_name'].strip(),
        specialization=request.form.get('specialization'),
        phone_number=request.form.get('phone'),
        email_address=request.form.get('email')
    )
    db.session.add(doc)
    db.session.commit()
    return redirect(url_for('doctors'))

# Appointments: list + add
@app.route('/appointments')
def appointments():
    appointments = Appointment.query.order_by(Appointment.appointment_date.desc()).all()
    patients = Patient.query.order_by(Patient.last_name).all()
    doctors = Doctor.query.order_by(Doctor.last_name).all()
    return render_template('appointments.html', appointments=appointments, patients=patients, doctors=doctors)

@app.route('/add_appointment', methods=['POST'])
def add_appointment():
    ad = request.form.get('appointment_date')
    try:
        # HTML datetime-local format: "YYYY-MM-DDTHH:MM" (no seconds)
        appointment_dt = datetime.strptime(ad, '%Y-%m-%dT%H:%M')
    except Exception:
        appointment_dt = datetime.utcnow()
    appt = Appointment(
        patient_id=int(request.form['patient_id']),
        doctor_id=int(request.form['doctor_id']),
        appointment_date=appointment_dt,
        reason=request.form.get('reason')
    )
    db.session.add(appt)
    db.session.commit()
    return redirect(url_for('appointments'))

# Prescriptions: list + add
@app.route('/prescriptions')
def prescriptions():
    prescriptions = Prescription.query.order_by(Prescription.prescribed_at.desc()).all()
    patients = Patient.query.order_by(Patient.last_name).all()
    doctors = Doctor.query.order_by(Doctor.last_name).all()
    return render_template('prescriptions.html', prescriptions=prescriptions, patients=patients, doctors=doctors)

@app.route('/add_prescription', methods=['POST'])
def add_prescription():
    pr = Prescription(
        patient_id=int(request.form['patient_id']),
        doctor_id=int(request.form['doctor_id']),
        medication=request.form['medication'].strip(),
        dosage=request.form.get('dosage'),
        instructions=request.form.get('instructions')
    )
    db.session.add(pr)
    db.session.commit()
    return redirect(url_for('prescriptions'))

# Notes: list + add
@app.route('/notes')
def notes():
    notes = PatientNote.query.order_by(PatientNote.created_at.desc()).all()
    patients = Patient.query.order_by(Patient.last_name).all()
    doctors = Doctor.query.order_by(Doctor.last_name).all()
    return render_template('notes.html', notes=notes, patients=patients, doctors=doctors)

@app.route('/add_note', methods=['POST'])
def add_note():
    note = PatientNote(
        patient_id=int(request.form['patient_id']),
        doctor_id=int(request.form['doctor_id']) if request.form.get('doctor_id') else None,
        note_text=request.form['note_text'].strip()
    )
    db.session.add(note)
    db.session.commit()
    return redirect(url_for('notes'))

# ----------------- RUN -----------------
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
