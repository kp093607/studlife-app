"""Development/Demo seed command for STUDLIFE. Never run automatically in production."""
from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.accounts.models import User
from apps.career.models import AptitudeQuestion, CodingChallenge, InterviewQuestion, JobOpportunity
from apps.examinations.models import Examination, ExamOption, ExamQuestion
from apps.institutions.models import AcademicCalendarEvent, Batch, Course, Department, Institution, Semester, Subject
from apps.library.models import ResourceCategory, StudyMaterial
from apps.quizzes.models import QuestionOption, Quiz, QuizQuestion


class Command(BaseCommand):
    help = "Seed realistic demo data for local development and evaluation."

    def handle(self, *args, **options):
        inst, _ = Institution.objects.get_or_create(
            code="STUDLIFE-DEMO",
            defaults={"name": "Crescent Institute of Technology", "city": "Chennai", "country": "India"},
        )
        dept, _ = Department.objects.get_or_create(institution=inst, code="CSE", defaults={"name": "Computer Science & Engineering"})
        course, _ = Course.objects.get_or_create(institution=inst, department=dept, code="BTECH-CSE", defaults={"name": "B.Tech Computer Science", "duration_semesters": 8})
        Batch.objects.get_or_create(institution=inst, course=course, name="2023-2027", defaults={"start_year": 2023, "end_year": 2027})
        sem, _ = Semester.objects.get_or_create(course=course, number=5, defaults={"title": "Semester 5", "is_current": True})
        Subject.objects.get_or_create(institution=inst, code="CS501", defaults={"course": course, "semester": sem, "name": "Operating Systems", "credits": 4})
        Subject.objects.get_or_create(institution=inst, code="CS502", defaults={"course": course, "semester": sem, "name": "Database Management Systems", "credits": 4})

        super_admin, _ = User.objects.get_or_create(
            email="superadmin@studlife.demo",
            defaults={"full_name": "Platform Super Admin", "role": "super_admin", "is_staff": True, "is_superuser": True, "is_email_verified": True, "is_profile_completed": True},
        )
        super_admin.set_password("DemoPass!2026")
        super_admin.save()

        inst_admin, _ = User.objects.get_or_create(
            email="instadmin@studlife.demo",
            defaults={"full_name": "Dr. Kavitha Raman", "role": "institution_admin", "institution": inst, "institution_name": inst.name, "is_email_verified": True, "is_profile_completed": True},
        )
        inst_admin.set_password("DemoPass!2026")
        inst_admin.save()

        teacher, _ = User.objects.get_or_create(
            email="teacher@studlife.demo",
            defaults={"full_name": "Prof. Arvind Narayanan", "role": "teacher", "institution": inst, "institution_name": inst.name, "department_name": "Computer Science", "is_email_verified": True, "is_profile_completed": True},
        )
        teacher.set_password("DemoPass!2026")
        teacher.save()

        student, _ = User.objects.get_or_create(
            email="student@studlife.demo",
            defaults={
                "full_name": "Ananya Krishnan", "role": "student", "institution": inst,
                "institution_name": inst.name, "department_name": "Computer Science",
                "course_name": "B.Tech CSE", "semester_number": 5,
                "academic_interests": ["Algorithms", "Distributed Systems", "AI"],
                "is_email_verified": True, "is_profile_completed": True,
            },
        )
        student.set_password("DemoPass!2026")
        student.save()

        categories = [
            ("Subject Notes", "subject-notes"),
            ("Previous-Year Question Papers", "previous-papers"),
            ("Lab Manuals", "lab-manuals"),
            ("Programming Resources", "programming"),
            ("Reference Books", "books"),
        ]
        cat_objs = {}
        for name, slug in categories:
            c, _ = ResourceCategory.objects.get_or_create(slug=slug, defaults={"name": name})
            cat_objs[slug] = c

        StudyMaterial.objects.get_or_create(
            title="Operating Systems Unit 1-3 Lecture Notes",
            defaults={
                "uploaded_by": teacher, "institution": inst, "category": cat_objs["subject-notes"],
                "department_name": "Computer Science", "subject_name": "Operating Systems",
                "semester_number": 5, "file_type": "pdf", "status": "approved",
                "is_copyright_attested": True,
                "text_excerpt": "Process scheduling algorithms include FCFS, SJF, Priority, and Round Robin. Deadlock requires mutual exclusion, hold and wait, no preemption, and circular wait.",
                "description": "Concise lecture notes covering process management, CPU scheduling, and deadlock handling.",
            },
        )
        StudyMaterial.objects.get_or_create(
            title="DBMS Normalization & Indexing Lab Manual",
            defaults={
                "uploaded_by": teacher, "institution": inst, "category": cat_objs["lab-manuals"],
                "department_name": "Computer Science", "subject_name": "Database Management Systems",
                "semester_number": 5, "file_type": "pdf", "status": "approved",
                "is_copyright_attested": True,
                "text_excerpt": "BCNF ensures every non-trivial functional dependency X -> Y has X as a superkey. B+ Trees keep balanced leaf links for range queries.",
                "description": "Hands-on SQL exercises for 3NF, BCNF, transactions, and B+ tree indexing.",
            },
        )

        # Sample Quiz
        quiz, created_q = Quiz.objects.get_or_create(
            title="OS Process & Deadlock Practice",
            defaults={
                "created_by": teacher, "institution": inst, "subject_name": "Operating Systems",
                "topic_name": "Deadlocks & Scheduling", "difficulty": "medium",
                "time_limit_minutes": 10, "negative_marking_enabled": True,
                "is_daily_challenge": True, "is_published": True,
                "description": "Test your grasp on CPU scheduling and Coffman deadlock conditions.",
            },
        )
        if created_q:
            q1 = QuizQuestion.objects.create(quiz=quiz, question_type="single_choice", prompt="Which scheduling algorithm gives every ready process a fixed time quantum?", marks=2, negative_marks=0.5, explanation="Round Robin cycles through ready processes using a fixed time quantum.")
            QuestionOption.objects.create(question=q1, text="Round Robin", is_correct=True)
            QuestionOption.objects.create(question=q1, text="First-Come First-Served", is_correct=False)
            QuestionOption.objects.create(question=q1, text="Shortest Job First", is_correct=False)

            q2 = QuizQuestion.objects.create(quiz=quiz, question_type="multiple_select", prompt="Select all Coffman conditions required for deadlock:", marks=2, negative_marks=0.5, explanation="All four Coffman conditions: Mutual Exclusion, Hold & Wait, No Preemption, Circular Wait.")
            QuestionOption.objects.create(question=q2, text="Mutual Exclusion", is_correct=True)
            QuestionOption.objects.create(question=q2, text="Circular Wait", is_correct=True)
            QuestionOption.objects.create(question=q2, text="Time Quantum", is_correct=False)

        # Sample Formal Examination
        now = timezone.now()
        exam, created_e = Examination.objects.get_or_create(
            title="CS502 DBMS Internal Assessment",
            defaults={
                "created_by": teacher, "institution": inst, "subject_name": "Database Management Systems",
                "instructions": "Answer all sections honestly. Server timer enforces the 30-minute window.",
                "duration_minutes": 30,
                "scheduled_start": now - timedelta(hours=1),
                "scheduled_end": now + timedelta(days=14),
                "max_attempts": 1, "access_mode": "public", "is_published": True,
            },
        )
        if created_e:
            eq1 = ExamQuestion.objects.create(examination=exam, question_type="single_choice", prompt="Which property guarantees all-or-nothing transaction execution?", marks=5)
            ExamOption.objects.create(question=eq1, text="Atomicity", is_correct=True)
            ExamOption.objects.create(question=eq1, text="Isolation", is_correct=False)
            ExamQuestion.objects.create(examination=exam, question_type="descriptive", prompt="Explain the difference between 3NF and BCNF with an example.", marks=5, rubric="Define superkey condition and provide a concrete relation example.")

        # Career Hub data
        InterviewQuestion.objects.get_or_create(
            question="Explain the difference between a process and a thread.",
            defaults={
                "category": "technical", "subject_name": "Operating Systems", "difficulty": "easy",
                "sample_answer": "A process has an isolated virtual address space and OS resources, while threads within a process share memory and code while maintaining separate registers and call stacks.",
                "explanation": "Highlight context-switch overhead and memory isolation tradeoffs.",
            },
        )
        InterviewQuestion.objects.get_or_create(
            question="Describe a challenging team conflict you resolved during a college project.",
            defaults={
                "category": "hr", "subject_name": "Behavioral", "difficulty": "medium",
                "sample_answer": "Use the STAR method: Situation, Task, Action (active listening and clear milestone split), and Result.",
                "explanation": "Keep focus on measurable collaboration outcomes.",
            },
        )
        AptitudeQuestion.objects.get_or_create(
            prompt="A train 150m long passes a pole in 15 seconds. What is its speed in km/h?",
            defaults={
                "area": "quantitative", "topic": "Time, Speed & Distance",
                "options": ["36 km/h", "45 km/h", "54 km/h", "30 km/h"],
                "correct_index": 0,
                "solution": "Speed = 150 / 15 = 10 m/s = 10 * 18/5 = 36 km/h.",
            },
        )
        CodingChallenge.objects.get_or_create(
            title="Two Sum",
            defaults={
                "topic": "Arrays & Hashing", "difficulty": "easy",
                "problem_statement": "Given an array of integers nums and an integer target, return indices of the two numbers such that they add up to target.",
                "constraints": "2 <= nums.length <= 10^4",
                "sample_test_cases": [{"input": "nums = [2,7,11,15], target = 9", "output": "[0, 1]"}],
                "reference_approach": "Use a hash map storing value -> index while scanning once in O(n) time and O(n) space.",
                "reference_solution": "def two_sum(nums, target):\n    seen = {}\n    for i, n in enumerate(nums):\n        if target - n in seen:\n            return [seen[target - n], i]\n        seen[n] = i",
            },
        )
        JobOpportunity.objects.get_or_create(
            company_name="Zoho Corp (External Listing)",
            role_title="Software Developer Intern",
            defaults={
                "opportunity_type": "internship", "location": "Chennai",
                "source_type": "external", "external_url": "https://www.zoho.com/careers/",
                "description": "External public listing — verify directly on company careers portal.",
            },
        )
        AcademicCalendarEvent.objects.get_or_create(
            institution=inst,
            title="Semester 5 End-Term Examination Window",
            defaults={"event_type": "exam", "start_date": (now + timedelta(days=21)).date(), "description": "Theory and practical examination schedule."},
        )

        self.stdout.write(self.style.SUCCESS("STUDLIFE demo data seeded successfully."))
