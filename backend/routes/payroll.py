from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from bson import ObjectId
from datetime import datetime
import calendar

payroll_bp = Blueprint('payroll', __name__, url_prefix='/payroll')

@payroll_bp.route('/')
@login_required
def index():
    from app import mongo
    employees = list(mongo.db.employees.find({'active': True}))
    today = datetime.now().date()
    attendances = {}
    for emp in employees:
        att = mongo.db.attendance.find_one({
            'employee_id': str(emp['_id']),
            'date': str(today)
        })
        attendances[str(emp['_id'])] = att
    return render_template('payroll/index.html', employees=employees, attendances=attendances, today=today)

@payroll_bp.route('/add-employee', methods=['GET', 'POST'])
@login_required
def add_employee():
    from app import mongo
    if request.method == 'POST':
        employee = {
            'name': request.form.get('name'),
            'phone': request.form.get('phone'),
            'role': request.form.get('role'),
            'basic_salary': float(request.form.get('basic_salary', 0)),
            'attendance_allowance': float(request.form.get('attendance_allowance', 0)),
            'service_allowance': float(request.form.get('service_allowance', 0)),
            'active': True,
            'joined_date': datetime.now()
        }
        mongo.db.employees.insert_one(employee)
        flash('Employee added!', 'success')
        return redirect(url_for('payroll.index'))
    return render_template('payroll/add_employee.html')

@payroll_bp.route('/attendance/<employee_id>', methods=['POST'])
@login_required
def mark_attendance(employee_id):
    from app import mongo
    action = request.form.get('action')
    today = str(datetime.now().date())
    existing = mongo.db.attendance.find_one({'employee_id': employee_id, 'date': today})
    if action == 'start':
        if not existing:
            mongo.db.attendance.insert_one({
                'employee_id': employee_id,
                'date': today,
                'day_start': datetime.now().strftime('%H:%M'),
                'day_end': None,
                'present': True
            })
            flash('Day started!', 'success')
    elif action == 'end':
        if existing:
            mongo.db.attendance.update_one(
                {'employee_id': employee_id, 'date': today},
                {'$set': {'day_end': datetime.now().strftime('%H:%M')}}
            )
            flash('Day ended!', 'success')
    return redirect(url_for('payroll.index'))

@payroll_bp.route('/salary/<employee_id>', methods=['GET', 'POST'])
@login_required
def salary_sheet(employee_id):
    from app import mongo
    employee = mongo.db.employees.find_one({'_id': ObjectId(employee_id)})
    month = request.args.get('month', datetime.now().strftime('%Y-%m'))
    year, mon = map(int, month.split('-'))

    attendance_count = mongo.db.attendance.count_documents({
        'employee_id': employee_id,
        'date': {'$regex': f'^{month}'},
        'present': True
    })

    working_days = calendar.monthrange(year, mon)[1]
    basic = employee['basic_salary']
    att_allowance = employee['attendance_allowance'] * attendance_count
    svc_allowance = employee.get('service_allowance', 0)
    extra = 0

    if request.method == 'POST' and current_user.is_super_admin():
        extra = float(request.form.get('extra', 0))
        total = basic + att_allowance + svc_allowance + extra
        paysheet = {
            'employee_id': employee_id,
            'employee_name': employee['name'],
            'month': month,
            'basic_salary': basic,
            'attendance_count': attendance_count,
            'working_days': working_days,
            'attendance_allowance': att_allowance,
            'service_allowance': svc_allowance,
            'extra_allowance': extra,
            'total_salary': total,
            'generated_at': datetime.now(),
            'generated_by': current_user.name
        }
        mongo.db.paysheets.insert_one(paysheet)
        flash(f'Pay sheet generated! Total: Rs. {total:,.2f}', 'success')
        return redirect(url_for('payroll.salary_sheet', employee_id=employee_id, month=month))

    total = basic + att_allowance + svc_allowance + extra
    att_records = list(mongo.db.attendance.find({
        'employee_id': employee_id,
        'date': {'$regex': f'^{month}'}
    }).sort('date', 1))

    return render_template('payroll/salary_sheet.html',
        employee=employee, month=month, attendance_count=attendance_count,
        working_days=working_days, basic=basic, att_allowance=att_allowance,
        svc_allowance=svc_allowance, total=total, att_records=att_records,
        is_super_admin=current_user.is_super_admin())
