"""
Management command to seed CTMS with demo data for pilot testing.
Creates sample data across all modules in Vietnamese.
"""
import random
from datetime import date, time, timedelta
from decimal import Decimal

from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()


class Command(BaseCommand):
    help = 'Tạo dữ liệu demo cho CTMS'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Xóa dữ liệu cũ trước khi tạo mới',
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE('🚀 Bắt đầu tạo dữ liệu demo CTMS...'))

        # ========================================
        # 1. System Config
        # ========================================
        self.stdout.write('📋 Tạo cấu hình hệ thống...')
        from apps.accounts.models import SystemConfig

        configs = [
            ('class.target_size', '6', 'int', 'Sĩ số mục tiêu mỗi lớp'),
            ('class.max_size', '7', 'int', 'Sĩ số tối đa mỗi lớp'),
            ('class.min_open_size', '4', 'int', 'Sĩ số tối thiểu để mở lớp'),
            ('trial.free_sessions', '1', 'int', 'Số buổi học thử miễn phí'),
            ('invoice.issue_day', '25', 'int', 'Ngày phát hành hóa đơn (tháng trước)'),
            ('invoice.due_day', '5', 'int', 'Ngày đến hạn thanh toán'),
            ('invoice.grace_day', '10', 'int', 'Ngày ân hạn'),
            ('payment.max_installments', '3', 'int', 'Số lần trả tối đa cho một khoản'),
            ('attendance.risk_percent', '70', 'int', 'Ngưỡng cảnh báo chuyên cần (%)'),
            ('attendance.consecutive_absence_alert', '2', 'int', 'Số buổi vắng liên tiếp để cảnh báo'),
            ('preservation.max_months', '3', 'int', 'Thời gian bảo lưu tối đa (tháng)'),
            ('document.max_mb', '20', 'int', 'Kích thước file tối đa (MB)'),
            ('document.allowed_extensions', 'pdf,jpg,png,docx,xlsx', 'str', 'Định dạng file cho phép'),
        ]
        admin_user = User.objects.filter(is_superuser=True).first()
        for key, value, vtype, desc in configs:
            SystemConfig.objects.update_or_create(
                key=key,
                defaults={'value': value, 'value_type': vtype, 'description': desc, 'updated_by': admin_user}
            )

        # ========================================
        # 2. Users
        # ========================================
        self.stdout.write('👤 Tạo tài khoản người dùng...')

        users_data = [
            ('nguyenvan_a', 'Nguyễn Văn An', 'OWNER', 'owner@ctms.local', '0901234567'),
            ('admin_sys', 'Trần Thị Bình', 'ADMIN', 'admin@ctms.local', '0901234568'),
            ('tuyensinh_01', 'Lê Văn Cường', 'ADMISSION', 'admission@ctms.local', '0901234569'),
            ('daotao_01', 'Phạm Thị Dung', 'TRAINING', 'training@ctms.local', '0901234570'),
            ('ketoan_01', 'Hoàng Văn Em', 'ACCOUNTING', 'accounting@ctms.local', '0901234571'),
            ('giaovien_01', 'Vương Tiểu Minh', 'TEACHER', 'teacher1@ctms.local', '0901234572'),
            ('giaovien_02', 'Trần Lệ Hoa', 'TEACHER', 'teacher2@ctms.local', '0901234573'),
            ('giaovien_03', 'Lý Quốc Huy', 'TEACHER', 'teacher3@ctms.local', '0901234574'),
        ]

        created_users = {}
        for username, full_name, role, email, phone in users_data:
            user, created = User.objects.update_or_create(
                username=username,
                defaults={
                    'full_name': full_name,
                    'role': role,
                    'email': email,
                    'phone': phone,
                    'is_staff': role in ('OWNER', 'ADMIN', 'ADMISSION', 'TRAINING', 'ACCOUNTING'),
                }
            )
            if created:
                user.set_password('ctms2026')
                user.save()
            created_users[username] = user

        # ========================================
        # 3. HSK Levels & Courses
        # ========================================
        self.stdout.write('📚 Tạo cấp độ HSK và khóa học...')
        from apps.academics.models import HSKLevel, Course, Class, ClassEnrollment, ClassSession, Student

        hsk_data = [
            (1, 'HSK 1', 'Trình độ sơ cấp 1 - 150 từ vựng cơ bản'),
            (2, 'HSK 2', 'Trình độ sơ cấp 2 - 300 từ vựng'),
            (3, 'HSK 3', 'Trình độ trung cấp 1 - 600 từ vựng'),
            (4, 'HSK 4', 'Trình độ trung cấp 2 - 1200 từ vựng'),
            (5, 'HSK 5', 'Trình độ cao cấp 1 - 2500 từ vựng'),
        ]
        hsk_levels = {}
        for level, name, desc in hsk_data:
            obj, _ = HSKLevel.objects.update_or_create(
                level=level,
                defaults={'name': name, 'description': desc, 'order': level}
            )
            hsk_levels[level] = obj

        courses_data = [
            ('CRS-HSK1-A', 'Tiếng Trung HSK 1 - Cơ bản', 1, 48, 2, 90, Decimal('14400000'), Decimal('3600000')),
            ('CRS-HSK1-B', 'Tiếng Trung HSK 1 - Nâng cao', 1, 48, 2, 90, Decimal('14400000'), Decimal('3600000')),
            ('CRS-HSK2-A', 'Tiếng Trung HSK 2', 2, 48, 2, 90, Decimal('16800000'), Decimal('4200000')),
            ('CRS-HSK3-A', 'Tiếng Trung HSK 3', 3, 60, 3, 90, Decimal('22500000'), Decimal('4500000')),
            ('CRS-HSK4-A', 'Tiếng Trung HSK 4', 4, 60, 3, 90, Decimal('27000000'), Decimal('5400000')),
        ]
        courses = {}
        for code, name, hsk, total, per_week, duration, total_fee, monthly in courses_data:
            obj, _ = Course.objects.update_or_create(
                code=code,
                defaults={
                    'name': name, 'hsk_level': hsk_levels[hsk],
                    'total_sessions': total, 'sessions_per_week': per_week,
                    'duration_minutes': duration, 'tuition_total': total_fee,
                    'monthly_fee': monthly, 'status': 'ACTIVE',
                }
            )
            courses[code] = obj

        # ========================================
        # 4. Teachers
        # ========================================
        self.stdout.write('👨‍🏫 Tạo hồ sơ giáo viên...')
        from apps.teachers.models import Teacher, TeacherAvailability, TeacherAssignment

        teachers_data = [
            ('GV-001', 'Vương Tiểu Minh', '0901234572', 'Trung Quốc',
             'Cử nhân Sư phạm Tiếng Trung - ĐH Bắc Kinh, HSK 6, HSKK Cao cấp',
             'HSK1,HSK2,HSK3', Decimal('300000'), 'giaovien_01'),
            ('GV-002', 'Trần Lệ Hoa', '0901234573', 'Việt Nam',
             'Thạc sĩ Ngôn ngữ Trung - ĐH Sư phạm HN, HSK 6',
             'HSK1,HSK2,HSK3,HSK4', Decimal('350000'), 'giaovien_02'),
            ('GV-003', 'Lý Quốc Huy', '0901234574', 'Trung Quốc',
             'Tiến sĩ Văn học Trung Quốc - ĐH Phúc Đán, HSK Native',
             'HSK3,HSK4,HSK5', Decimal('450000'), 'giaovien_03'),
        ]
        teachers = {}
        for code, name, phone, nat, qual, levels, rate, username in teachers_data:
            obj, _ = Teacher.objects.update_or_create(
                code=code,
                defaults={
                    'full_name': name, 'phone': phone, 'nationality': nat,
                    'qualification': qual, 'teaching_levels': levels,
                    'hourly_rate': rate, 'account': created_users.get(username),
                    'status': 'ACTIVE',
                }
            )
            teachers[code] = obj

        # Teacher availability
        for teacher_code, teacher in teachers.items():
            TeacherAvailability.objects.filter(teacher=teacher).delete()
            for day in range(5):  # Mon-Fri
                TeacherAvailability.objects.create(
                    teacher=teacher, day_of_week=day,
                    start_time=time(18, 0), end_time=time(21, 30),
                    is_available=True
                )
            # Saturday
            TeacherAvailability.objects.create(
                teacher=teacher, day_of_week=5,
                start_time=time(8, 0), end_time=time(12, 0),
                is_available=True
            )

        # ========================================
        # 5. Classes
        # ========================================
        self.stdout.write('🏫 Tạo lớp học...')

        today = date.today()
        classes_data = [
            ('LOP-HSK1-01', 'HSK 1 - Lớp A (Tối T2-T5)', 'CRS-HSK1-A', 'GV-001',
             today - timedelta(days=30), 'T2,T5 19:30-21:00', 'IN_PROGRESS'),
            ('LOP-HSK1-02', 'HSK 1 - Lớp B (Tối T3-T6)', 'CRS-HSK1-B', 'GV-002',
             today - timedelta(days=15), 'T3,T6 19:30-21:00', 'IN_PROGRESS'),
            ('LOP-HSK2-01', 'HSK 2 - Lớp A (Tối T2-T5)', 'CRS-HSK2-A', 'GV-002',
             today + timedelta(days=14), 'T2,T5 20:00-21:30', 'RECRUITING'),
            ('LOP-HSK3-01', 'HSK 3 - Lớp A (T2-T4-T6)', 'CRS-HSK3-A', 'GV-003',
             today - timedelta(days=60), 'T2,T4,T6 19:00-20:30', 'IN_PROGRESS'),
            ('LOP-HSK4-01', 'HSK 4 - Lớp A (T3-T5-T7)', 'CRS-HSK4-A', 'GV-003',
             today + timedelta(days=30), 'T3,T5,T7 09:00-10:30', 'DRAFT'),
        ]
        classes = {}
        for code, name, course_code, teacher_code, start, schedule, status in classes_data:
            obj, _ = Class.objects.update_or_create(
                code=code,
                defaults={
                    'name': name, 'course': courses[course_code],
                    'main_teacher': teachers[teacher_code],
                    'start_date': start, 'schedule_text': schedule,
                    'max_students': 7, 'target_students': 6,
                    'meeting_link': 'https://zoom.us/j/123456789',
                    'meeting_platform': 'ZOOM',
                    'status': status,
                }
            )
            classes[code] = obj

        # ========================================
        # 6. Students
        # ========================================
        self.stdout.write('🎓 Tạo học viên...')

        students_data = [
            ('HV-001', 'Nguyễn Minh Tuấn', '0912345001', 'tuannm@gmail.com', date(2000, 3, 15), '', '', ''),
            ('HV-002', 'Trần Thị Hương', '0912345002', 'huongtt@gmail.com', date(1998, 7, 22), '', '', ''),
            ('HV-003', 'Lê Hoàng Nam', '0912345003', 'namlh@gmail.com', date(2001, 11, 5), 'Lê Văn Hải', '0901112233', 'Bố'),
            ('HV-004', 'Phạm Thị Mai', '0912345004', 'maipham@gmail.com', date(1999, 1, 30), '', '', ''),
            ('HV-005', 'Đỗ Quốc Bảo', '0912345005', 'baodq@gmail.com', date(2002, 5, 18), 'Đỗ Văn Thành', '0901112234', 'Bố'),
            ('HV-006', 'Vũ Thị Lan', '0912345006', 'lanvu@gmail.com', date(1997, 9, 12), '', '', ''),
            ('HV-007', 'Hoàng Đức Anh', '0912345007', 'anhhoang@gmail.com', date(2003, 2, 28), 'Hoàng Minh', '0901112235', 'Mẹ'),
            ('HV-008', 'Bùi Thanh Hà', '0912345008', 'habui@gmail.com', date(2000, 8, 10), '', '', ''),
            ('HV-009', 'Ngô Văn Đạt', '0912345009', 'datnv@gmail.com', date(1996, 4, 7), '', '', ''),
            ('HV-010', 'Đinh Thị Ngọc', '0912345010', 'ngocdinh@gmail.com', date(2001, 12, 25), '', '', ''),
            ('HV-011', 'Trịnh Quang Minh', '0912345011', 'minhtq@gmail.com', date(1999, 6, 14), '', '', ''),
            ('HV-012', 'Lý Thị Thu', '0912345012', 'thuly@gmail.com', date(2000, 10, 3), '', '', ''),
        ]
        students = {}
        for code, name, phone, email, dob, gname, gphone, grel in students_data:
            obj, _ = Student.objects.update_or_create(
                code=code,
                defaults={
                    'full_name': name, 'phone': phone, 'email': email,
                    'date_of_birth': dob, 'guardian_name': gname,
                    'guardian_phone': gphone, 'guardian_relation': grel,
                    'status': 'ACTIVE',
                }
            )
            students[code] = obj

        # ========================================
        # 7. Enrollments
        # ========================================
        self.stdout.write('📝 Tạo đăng ký lớp...')

        enrollments_data = [
            ('HV-001', 'LOP-HSK1-01', 'ACTIVE'),
            ('HV-002', 'LOP-HSK1-01', 'ACTIVE'),
            ('HV-003', 'LOP-HSK1-01', 'ACTIVE'),
            ('HV-004', 'LOP-HSK1-01', 'ACTIVE'),
            ('HV-005', 'LOP-HSK1-01', 'ACTIVE'),
            ('HV-006', 'LOP-HSK1-02', 'ACTIVE'),
            ('HV-007', 'LOP-HSK1-02', 'ACTIVE'),
            ('HV-008', 'LOP-HSK1-02', 'ACTIVE'),
            ('HV-009', 'LOP-HSK3-01', 'ACTIVE'),
            ('HV-010', 'LOP-HSK3-01', 'ACTIVE'),
            ('HV-011', 'LOP-HSK3-01', 'ACTIVE'),
            ('HV-012', 'LOP-HSK3-01', 'ACTIVE'),
        ]
        enrollments = {}
        for student_code, class_code, status in enrollments_data:
            obj, _ = ClassEnrollment.objects.update_or_create(
                student=students[student_code],
                class_obj=classes[class_code],
                defaults={'status': status, 'entry_session': 1}
            )
            enrollments[(student_code, class_code)] = obj

        # ========================================
        # 8. Class Sessions (last 2 weeks + next 2 weeks)
        # ========================================
        self.stdout.write('📅 Tạo buổi học...')

        def generate_sessions(class_obj, teacher, start_date, num_sessions):
            """Generate sessions based on schedule."""
            sessions = []
            current_date = start_date
            session_num = 1
            schedule = class_obj.schedule_text.lower()

            day_map = {'t2': 0, 't3': 1, 't4': 2, 't5': 3, 't6': 4, 't7': 5, 'cn': 6}
            schedule_days = []
            for key, val in day_map.items():
                if key in schedule:
                    schedule_days.append(val)

            if not schedule_days:
                schedule_days = [0, 3]  # default Mon, Thu

            # Extract time from schedule
            s_time = time(19, 30)
            e_time = time(21, 0)
            if '19:00' in schedule:
                s_time = time(19, 0)
                e_time = time(20, 30)
            elif '20:00' in schedule:
                s_time = time(20, 0)
                e_time = time(21, 30)
            elif '09:00' in schedule:
                s_time = time(9, 0)
                e_time = time(10, 30)

            while session_num <= num_sessions:
                if current_date.weekday() in schedule_days:
                    status = 'COMPLETED' if current_date < today else 'SCHEDULED'
                    obj, _ = ClassSession.objects.update_or_create(
                        class_obj=class_obj,
                        session_number=session_num,
                        defaults={
                            'study_date': current_date,
                            'start_time': s_time,
                            'end_time': e_time,
                            'planned_teacher': teacher,
                            'actual_teacher': teacher if status == 'COMPLETED' else None,
                            'planned_content': f'Bài {session_num}: Nội dung buổi {session_num}',
                            'actual_content': f'Đã hoàn thành bài {session_num}' if status == 'COMPLETED' else '',
                            'status': status,
                        }
                    )
                    sessions.append(obj)
                    session_num += 1
                current_date += timedelta(days=1)
                if current_date > today + timedelta(days=60):
                    break

            return sessions

        class_sessions = {}
        for code, cls in classes.items():
            if cls.status == 'IN_PROGRESS':
                num = min(12, cls.course.total_sessions)
                sessions = generate_sessions(cls, cls.main_teacher, cls.start_date, num)
                class_sessions[code] = sessions

        # ========================================
        # 9. Attendance
        # ========================================
        self.stdout.write('✅ Tạo điểm danh...')
        from apps.learning.models import Attendance

        attendance_statuses = ['PRESENT'] * 7 + ['LATE'] * 2 + ['EXCUSED_ABSENCE']

        for class_code, sessions in class_sessions.items():
            class_enrollments = ClassEnrollment.objects.filter(
                class_obj=classes[class_code], status='ACTIVE'
            )
            for session in sessions:
                if session.status == 'COMPLETED':
                    for enrollment in class_enrollments:
                        status = random.choice(attendance_statuses)
                        Attendance.objects.update_or_create(
                            session=session,
                            student=enrollment.student,
                            defaults={
                                'status': status,
                                'late_minutes': random.randint(5, 15) if status == 'LATE' else 0,
                                'teacher_note': 'Tốt' if status == 'PRESENT' else '',
                            }
                        )

        # ========================================
        # 10. Leads (CRM)
        # ========================================
        self.stdout.write('📋 Tạo lead tuyển sinh...')
        from apps.crm.models import Lead, ContactHistory, PlacementTest, TrialRegistration

        leads_data = [
            ('LD-001', 'Cao Thị Yến', '0987654001', 'FACEBOOK', 'CONSULTING', 'Chưa học', 'HSK2', 'Muốn học giao tiếp cơ bản'),
            ('LD-002', 'Trương Văn Kiệt', '0987654002', 'ZALO', 'TEST_SCHEDULED', 'HSK1', 'HSK3', 'Chuẩn bị du học Trung Quốc'),
            ('LD-003', 'Nguyễn Thị Linh', '0987654003', 'REFERRAL', 'TRIAL_BOOKED', 'Chưa học', 'HSK1', 'Học để đi làm'),
            ('LD-004', 'Phan Quốc Đại', '0987654004', 'WEBSITE', 'NEW', '', 'HSK2', 'Quan tâm đến tiếng Trung thương mại'),
            ('LD-005', 'Đặng Minh Châu', '0987654005', 'WALK_IN', 'CONTACTED', 'HSK2', 'HSK4', 'Muốn thi HSK 4'),
            ('LD-006', 'Hồ Anh Tú', '0987654006', 'FACEBOOK', 'CONVERTED', 'Chưa học', 'HSK1', 'Học cho vui'),
            ('LD-007', 'Lương Thị Mai', '0987654007', 'ZALO', 'FOLLOW_UP', 'Chưa học', 'HSK2', 'Học để đọc truyện'),
            ('LD-008', 'Tạ Quang Hùng', '0987654008', 'REFERRAL', 'LOST', '', '', 'Hỏi giá'),
            ('LD-009', 'Bạch Thị Xuân', '0987654009', 'FACEBOOK', 'TRIAL_COMPLETED', 'Chưa học', 'HSK1', 'Muốn giao tiếp cơ bản'),
            ('LD-010', 'Mã Văn Long', '0987654010', 'WEBSITE', 'CONSULTING', 'HSK1', 'HSK3', 'Chuẩn bị đi công tác TQ'),
            ('LD-011', 'Tôn Nữ Huyền', '0987654011', 'WALK_IN', 'NEW', '', '', 'Đến hỏi lịch học'),
            ('LD-012', 'Âu Dương Phong', '0987654012', 'FACEBOOK', 'TESTED', 'HSK2', 'HSK4', 'Đã test trình độ'),
            ('LD-013', 'Công Tôn Hạnh', '0987654013', 'REFERRAL', 'CONSULTING', 'Chưa học', 'HSK2', 'Bạn giới thiệu'),
            ('LD-014', 'Trịnh Thị Huệ', '0987654014', 'ZALO', 'UNRESPONSIVE', '', '', 'Không trả lời tin nhắn'),
            ('LD-015', 'Dương Hải Nam', '0987654015', 'FACEBOOK', 'NEW', '', 'HSK1', 'Mới inbox hỏi'),
            ('LD-016', 'Lâm Mỹ Duyên', '0987654016', 'WEBSITE', 'CONTACTED', 'Chưa học', 'HSK2', 'Đã tư vấn sơ bộ'),
            ('LD-017', 'Quách Văn Trí', '0987654017', 'ZALO', 'FOLLOW_UP', 'HSK1', 'HSK3', 'Cần thêm thời gian suy nghĩ'),
            ('LD-018', 'Tống Thị Thanh', '0987654018', 'WALK_IN', 'CONSULTING', 'Chưa học', 'HSK1', 'Đến trung tâm tham quan'),
            ('LD-019', 'Văn Công Minh', '0987654019', 'REFERRAL', 'TEST_SCHEDULED', 'HSK2', 'HSK4', 'Đã hẹn test thứ 7'),
            ('LD-020', 'Kiều Thị Nhung', '0987654020', 'FACEBOOK', 'CONSULTING', '', 'HSK1', 'Muốn học cho con'),
        ]
        admission_user = created_users.get('tuyensinh_01')
        leads = {}
        for code, name, phone, source, status, curr, target, goal in leads_data:
            obj, _ = Lead.objects.update_or_create(
                code=code,
                defaults={
                    'full_name': name, 'phone': phone, 'source': source,
                    'status': status, 'current_level': curr, 'target_level': target,
                    'goal': goal, 'owner': admission_user,
                    'next_followup': today + timedelta(days=random.randint(1, 14)) if status not in ('CONVERTED', 'LOST', 'UNRESPONSIVE') else None,
                    'lost_reason': 'Giá cao, chưa sắp xếp được thời gian' if status == 'LOST' else '',
                    'note': '',
                }
            )
            leads[code] = obj

        # Đảm bảo lead demo đã chuyển đổi luôn có hồ sơ học viên liên kết.
        from apps.crm.services import convert_lead_to_student
        convert_lead_to_student(leads['LD-006'], admission_user)

        # Contact history for some leads
        for code in ['LD-001', 'LD-002', 'LD-005', 'LD-006', 'LD-007']:
            ContactHistory.objects.get_or_create(
                lead=leads[code],
                contacted_by=admission_user,
                contact_type='CALL',
                defaults={
                    'content': f'Gọi điện tư vấn cho {leads[code].full_name} về khóa học tiếng Trung.',
                    'result': 'Quan tâm, hẹn gọi lại',
                    'next_action': 'Gửi thêm thông tin khóa học qua Zalo',
                }
            )

        # Placement test for tested leads
        for code in ['LD-002', 'LD-012']:
            PlacementTest.objects.get_or_create(
                lead=leads[code],
                defaults={
                    'test_date': timezone.now() - timedelta(days=3),
                    'tester': created_users.get('giaovien_01'),
                    'listening_score': Decimal(random.randint(50, 90)),
                    'reading_score': Decimal(random.randint(50, 90)),
                    'speaking_score': Decimal(random.randint(40, 85)),
                    'writing_score': Decimal(random.randint(40, 85)),
                    'total_score': Decimal(random.randint(200, 350)),
                    'recommended_level': 'HSK2',
                    'note': 'Phát âm tốt, cần cải thiện viết chữ Hán',
                }
            )

        # Trial registrations
        for code in ['LD-003', 'LD-009']:
            TrialRegistration.objects.get_or_create(
                lead=leads[code],
                defaults={
                    'trial_class': classes['LOP-HSK1-01'],
                    'trial_date': timezone.now() - timedelta(days=5),
                    'status': 'ATTENDED' if code == 'LD-009' else 'REGISTERED',
                    'teacher_feedback': 'Học viên tiếp thu nhanh, nhiệt tình' if code == 'LD-009' else '',
                    'student_feedback': 'Rất thích cách dạy của cô' if code == 'LD-009' else '',
                    'fit_level': 'GOOD' if code == 'LD-009' else '',
                }
            )

        # ========================================
        # 11. Invoices & Payments
        # ========================================
        self.stdout.write('💰 Tạo hóa đơn và thanh toán...')
        from apps.finance.models import Invoice, Payment, PaymentAllocation

        current_month = today.strftime('%Y-%m')
        last_month = (today.replace(day=1) - timedelta(days=1)).strftime('%Y-%m')

        invoice_num = 1
        payment_num = 1
        accounting_user = created_users.get('ketoan_01')

        for (student_code, class_code), enrollment in enrollments.items():
            student = students[student_code]
            cls = classes[class_code]
            monthly_fee = cls.course.monthly_fee

            # Last month invoice (PAID)
            inv_code = f'INV-{last_month}-{invoice_num:04d}'
            inv, _ = Invoice.objects.update_or_create(
                code=inv_code,
                defaults={
                    'student': student, 'enrollment': enrollment,
                    'class_obj': cls, 'period': last_month,
                    'original_amount': monthly_fee,
                    'discount_amount': Decimal('0'),
                    'adjustment_amount': Decimal('0'),
                    'amount_due': monthly_fee,
                    'amount_paid': monthly_fee,
                    'balance': Decimal('0'),
                    'due_date': date(today.year, today.month, 5) - timedelta(days=30),
                    'status': 'PAID',
                    'description': f'Học phí tháng {last_month} - {cls.name}',
                    'created_by': accounting_user,
                }
            )
            invoice_num += 1

            # Payment for last month
            pay_code = f'PAY-{last_month}-{payment_num:04d}'
            pay, _ = Payment.objects.update_or_create(
                code=pay_code,
                defaults={
                    'student': student,
                    'amount': monthly_fee,
                    'paid_at': timezone.now() - timedelta(days=25),
                    'method': random.choice(['BANK_TRANSFER', 'CASH', 'MOMO']),
                    'bank_ref': f'VCB{random.randint(100000, 999999)}' if random.random() > 0.3 else '',
                    'confirmed_by': accounting_user,
                    'confirmed_at': timezone.now() - timedelta(days=24),
                    'status': 'CONFIRMED',
                    'created_by': accounting_user,
                }
            )
            PaymentAllocation.objects.update_or_create(
                payment=pay, invoice=inv,
                defaults={'amount': monthly_fee}
            )
            payment_num += 1

            # Current month invoice (various statuses)
            inv_code2 = f'INV-{current_month}-{invoice_num:04d}'
            statuses_pool = ['PAID', 'PAID', 'PARTIAL', 'DUE', 'OVERDUE']
            inv_status = random.choice(statuses_pool)

            if inv_status == 'PAID':
                paid = monthly_fee
                balance = Decimal('0')
            elif inv_status == 'PARTIAL':
                paid = monthly_fee // 2
                balance = monthly_fee - paid
            else:
                paid = Decimal('0')
                balance = monthly_fee

            inv2, _ = Invoice.objects.update_or_create(
                code=inv_code2,
                defaults={
                    'student': student, 'enrollment': enrollment,
                    'class_obj': cls, 'period': current_month,
                    'original_amount': monthly_fee,
                    'discount_amount': Decimal('0'),
                    'adjustment_amount': Decimal('0'),
                    'amount_due': monthly_fee,
                    'amount_paid': paid,
                    'balance': balance,
                    'due_date': date(today.year, today.month, 5),
                    'status': inv_status,
                    'description': f'Học phí tháng {current_month} - {cls.name}',
                    'created_by': accounting_user,
                }
            )
            invoice_num += 1

            if paid > 0:
                pay_code2 = f'PAY-{current_month}-{payment_num:04d}'
                pay2, _ = Payment.objects.update_or_create(
                    code=pay_code2,
                    defaults={
                        'student': student,
                        'amount': paid,
                        'paid_at': timezone.now() - timedelta(days=random.randint(1, 5)),
                        'method': random.choice(['BANK_TRANSFER', 'CASH', 'MOMO']),
                        'confirmed_by': accounting_user if inv_status == 'PAID' else None,
                        'confirmed_at': timezone.now() - timedelta(days=1) if inv_status == 'PAID' else None,
                        'status': 'CONFIRMED' if inv_status == 'PAID' else 'PENDING',
                        'created_by': accounting_user,
                    }
                )
                PaymentAllocation.objects.update_or_create(
                    payment=pay2, invoice=inv2,
                    defaults={'amount': paid}
                )
                payment_num += 1

        # ========================================
        # 12. Teacher Assignments
        # ========================================
        self.stdout.write('📌 Tạo phân công giáo viên...')

        for code, cls in classes.items():
            if cls.main_teacher and cls.status in ('IN_PROGRESS', 'RECRUITING'):
                TeacherAssignment.objects.update_or_create(
                    teacher=cls.main_teacher,
                    class_obj=cls,
                    defaults={
                        'role': 'MAIN',
                        'start_date': cls.start_date or today,
                        'rate_snapshot': cls.main_teacher.hourly_rate,
                        'status': 'CONFIRMED',
                    }
                )

        # ========================================
        # 13. Notifications
        # ========================================
        self.stdout.write('🔔 Tạo mẫu thông báo...')
        from apps.notifications.models import NotificationTemplate

        templates = [
            ('TUITION_REMINDER', 'Nhắc thanh toán học phí', 'EMAIL',
             'Nhắc nhở thanh toán học phí tháng {period}',
             'Kính gửi {student_name},\n\nHọc phí tháng {period} của bạn là {amount} VNĐ, hạn thanh toán ngày {due_date}.\n\nVui lòng thanh toán đúng hạn.\n\nTrân trọng,\nTrung tâm Tiếng Trung'),
            ('ENROLLMENT_CONFIRM', 'Xác nhận đăng ký lớp', 'BOTH',
             'Xác nhận đăng ký lớp {class_name}',
             'Kính gửi {student_name},\n\nBạn đã được xếp vào lớp {class_name}.\nLịch học: {schedule}\nGiáo viên: {teacher_name}\n\nChúc bạn học tập tốt!'),
            ('ATTENDANCE_ALERT', 'Cảnh báo chuyên cần', 'IN_APP',
             'Cảnh báo: Tỷ lệ chuyên cần thấp',
             'Học viên {student_name} lớp {class_name} có tỷ lệ chuyên cần {rate}%, dưới ngưỡng {threshold}%.'),
            ('TRIAL_CONFIRM', 'Xác nhận học thử', 'EMAIL',
             'Xác nhận lịch học thử tiếng Trung',
             'Kính gửi {student_name},\n\nBạn đã đăng ký học thử lớp {class_name} vào ngày {trial_date}.\nLink: {meeting_link}\n\nHẹn gặp bạn!'),
        ]
        for code, name, channel, subject, body in templates:
            NotificationTemplate.objects.update_or_create(
                code=code,
                defaults={
                    'name': name, 'channel': channel,
                    'subject_template': subject, 'body_template': body,
                    'is_active': True,
                }
            )

        # Đồng bộ quyền để các tài khoản staff dùng được đúng module nghiệp vụ.
        call_command('sync_role_permissions')

        # ========================================
        # Summary
        # ========================================
        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS('✅ Đã tạo xong dữ liệu demo CTMS!'))
        self.stdout.write(self.style.SUCCESS('=' * 50))
        self.stdout.write(f'  📋 Cấu hình hệ thống: {len(configs)}')
        self.stdout.write(f'  👤 Người dùng: {len(users_data)}')
        self.stdout.write(f'  📚 Cấp độ HSK: {len(hsk_data)}')
        self.stdout.write(f'  📖 Khóa học: {len(courses_data)}')
        self.stdout.write(f'  👨‍🏫 Giáo viên: {len(teachers_data)}')
        self.stdout.write(f'  🏫 Lớp học: {len(classes_data)}')
        self.stdout.write(f'  🎓 Học viên: {len(students_data)}')
        self.stdout.write(f'  📝 Đăng ký lớp: {len(enrollments_data)}')
        self.stdout.write(f'  📋 Lead tuyển sinh: {len(leads_data)}')
        self.stdout.write(f'  💰 Hóa đơn & thanh toán: đã tạo')
        self.stdout.write(f'  🔔 Mẫu thông báo: {len(templates)}')
        self.stdout.write(self.style.SUCCESS('=' * 50))
        self.stdout.write('')
        self.stdout.write(self.style.NOTICE('🔑 Đăng nhập admin: admin / admin123'))
        self.stdout.write(self.style.NOTICE('🔑 Tài khoản staff: [username] / ctms2026'))
        self.stdout.write(self.style.NOTICE('🌐 Truy cập: http://localhost:8000/admin/'))
