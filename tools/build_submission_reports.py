import html
import json
import math
import shutil
import re
import textwrap
import zipfile
from dataclasses import dataclass
from pathlib import Path

from lxml import etree as ET
from PIL import Image, ImageDraw, ImageFont


BASE_DIR = Path(__file__).resolve().parents[1]
WORKSPACE_DIR = BASE_DIR.parent
REPORT_DIR = BASE_DIR / "docs" / "report"
IMAGE_DIR = REPORT_DIR / "figures"
TEMPLATE_PATH = WORKSPACE_DIR / "Scaler Neovarsity _ Academy Project Report Template (Backend Specialization).docx"
DOCX_PATH = REPORT_DIR / "MediSlot_Final_Submission_Report.docx"
ROOT_DOCX_PATH = WORKSPACE_DIR / "MediSlot_Final_Submission_Report.docx"
TEX_PATH = REPORT_DIR / "MediSlot_Final_Submission_Report.tex"

SOURCE_FILES = [
    REPORT_DIR / "report_draft.md",
    REPORT_DIR / "database_schema.md",
    REPORT_DIR / "api_reference.md",
    REPORT_DIR / "feature_development_process.md",
    REPORT_DIR / "testing_evidence.md",
    REPORT_DIR / "references.md",
]

SECTION_FIGURES = {
    "Project Description": (
        "system_context.png",
        "System Context and Project Development Flow",
    ),
    "Requirement Gathering": (
        "use_case_diagram.png",
        "Use Case Diagram for MediSlot",
    ),
    "Class Diagrams": (
        "class_diagram.png",
        "Class Diagram for Core Backend Entities",
    ),
    "Database Schema Design": (
        "database_relationships.png",
        "Database Relationship Diagram",
    ),
    "Feature Development Process": (
        "booking_sequence.png",
        "Concurrency-Safe Appointment Booking Flow",
    ),
    "Deployment Flow": (
        "deployment_flow.png",
        "AWS Deployment Flow",
    ),
}


@dataclass
class Caption:
    number: str
    title: str


class ReportBuilder:
    def __init__(self):
        self.table_captions: list[Caption] = []
        self.figure_captions: list[Caption] = []
        self.relationships: list[tuple[str, str, str]] = []
        self.media_files: list[Path] = []
        self.image_counter = 1
        self.current_chapter = 0
        self.current_heading = "Report"
        self.table_count_by_chapter: dict[int, int] = {}
        self.figure_count_by_chapter: dict[int, int] = {}

    def build(self):
        IMAGE_DIR.mkdir(parents=True, exist_ok=True)
        create_diagram_images()

        source = build_source_markdown()
        body_xml = self.markdown_to_docx_blocks(source)
        front_xml = self.front_matter_xml()
        document_xml = document_template(front_xml + body_xml)

        write_template_based_docx(
            output_path=DOCX_PATH,
            document_xml=document_xml,
            relationships=self.relationships,
            media_files=self.media_files,
        )
        shutil.copyfile(DOCX_PATH, ROOT_DOCX_PATH)

        latex = self.build_latex(source)
        TEX_PATH.write_text(latex, encoding="utf-8")

        print(
            json.dumps(
                {
                    "docx": str(DOCX_PATH),
                    "root_docx_copy": str(ROOT_DOCX_PATH),
                    "latex": str(TEX_PATH),
                    "figures": [str(path) for path in sorted(IMAGE_DIR.glob("*.png"))],
                },
                indent=2,
            )
        )

    def front_matter_xml(self):
        blocks = []
        blocks.append(paragraph("Applied Software Project Report", style="CoverTitle"))
        blocks.append(paragraph("MediSlot: Smart Healthcare Appointment, Queue, and Waitlist Management Backend", style="CoverSubtitle"))
        blocks.append(paragraph("By", style="Center"))
        blocks.append(paragraph("<Full Name of the Student>", style="CenterBold"))
        blocks.append(paragraph("A Master's Project Report submitted to Scaler Neovarsity - Woolf in partial fulfillment of the requirements for the degree of Master of Science in Computer Science", style="Center"))
        blocks.append(paragraph("<Month of Submission, e.g., June 2026>", style="Center"))
        blocks.append(paragraph(""))
        blocks.append(paragraph("Scaler Mentee Email ID: <Registered Scaler Email ID>", style="Center"))
        blocks.append(paragraph("Thesis Supervisor: Naman Bhalla", style="Center"))
        blocks.append(paragraph("Date of Submission: <DD/MM/YYYY>", style="Center"))
        blocks.append(page_break())

        blocks.append(paragraph("Certification", style="Heading1"))
        blocks.append(paragraph("I confirm that I have overseen / reviewed this applied project and, in my judgment, it adheres to the appropriate standards of academic presentation. I believe it satisfactorily meets the criteria, in terms of both quality and breadth, to serve as an applied project report for the attainment of Master of Science in Computer Science degree. This applied project report has been submitted to Woolf and is deemed sufficient to fulfill the prerequisites for the Master of Science in Computer Science degree."))
        blocks.append(paragraph(""))
        blocks.append(paragraph("Naman Bhalla", style="Normal"))
        blocks.append(paragraph("...............................", style="Normal"))
        blocks.append(paragraph("Project Guide / Supervisor", style="Normal"))
        blocks.append(page_break())

        blocks.append(paragraph("DECLARATION", style="Heading1"))
        blocks.append(paragraph("I confirm that this project report, submitted to fulfill the requirements for the Master of Science in Computer Science degree, completed by me from <Project Module start date> to <Module end date>, is the result of my own individual endeavor. The project has been made on my own under the guidance of my supervisor with proper acknowledgement and without plagiarism. Any contributions from external sources or individuals, including the use of AI tools, are appropriately acknowledged through citation. By making this declaration, I acknowledge that any violation of this statement constitutes academic misconduct. I understand that such misconduct may lead to expulsion from the program and/or disqualification from receiving the degree."))
        blocks.append(paragraph(""))
        blocks.append(paragraph("<Full Name of the Candidate>", style="Normal"))
        blocks.append(paragraph("<Signature of the Candidate>                                      Date: <DD Month YYYY>", style="Normal"))
        blocks.append(page_break())

        blocks.append(paragraph("ACKNOWLEDGMENT", style="Heading1"))
        blocks.append(paragraph("I would like to express my sincere gratitude to Scaler Neovarsity, Woolf, my instructors, mentors, and project supervisor for their guidance throughout the program. I am also thankful to my family and peers for their support and encouragement during the development of this applied backend project. Their motivation helped me complete the MediSlot backend system and prepare this project report."))
        blocks.append(page_break())

        blocks.append(paragraph("Table of Contents", style="Heading1"))
        blocks.append(
            table_xml(
                [
                    ["Section", "Page No."],
                    ["Abstract", ""],
                    ["Project Description", ""],
                    ["Requirement Gathering", ""],
                    ["Class Diagrams", ""],
                    ["Database Schema Design", ""],
                    ["Feature Development Process", ""],
                    ["Deployment Flow", ""],
                    ["Technologies Used", ""],
                    ["Conclusion", ""],
                    ["References", ""],
                ],
                header=True,
            )
        )
        blocks.append(page_break())

        blocks.append(paragraph("List of Tables", style="Heading1"))
        blocks.append(table_xml([["Table No.", "Title", "Page No."]] + [[c.number, c.title, ""] for c in self.table_captions], header=True))
        blocks.append(page_break())

        blocks.append(paragraph("List of Figures", style="Heading1"))
        blocks.append(table_xml([["Figure No.", "Title", "Page No."]] + [[c.number, c.title, ""] for c in self.figure_captions], header=True))
        blocks.append(page_break())
        blocks.append(paragraph("Applied Software Project", style="Heading1"))
        blocks.append(paragraph("MediSlot: Smart Healthcare Appointment, Queue, and Waitlist Management Backend", style="CenterBold"))
        return "\n".join(blocks)

    def markdown_to_docx_blocks(self, markdown):
        blocks = []
        lines = markdown.splitlines()
        i = 0
        in_code = False
        code_lines = []

        while i < len(lines):
            line = lines[i].rstrip()

            if line.startswith("```"):
                if in_code:
                    blocks.append(paragraph("\n".join(code_lines), style="Code"))
                    code_lines = []
                    in_code = False
                else:
                    in_code = True
                i += 1
                continue

            if in_code:
                code_lines.append(line)
                i += 1
                continue

            if self.is_table_start(lines, i):
                rows, next_i = self.collect_table(lines, i)
                caption = self.next_table_caption()
                blocks.append(paragraph(f"Table {caption.number}: {caption.title}", style="CaptionAbove"))
                blocks.append(table_xml(rows, header=True))
                i = next_i
                continue

            heading_match = re.match(r"^(#{1,4})\s+(.+)$", line)
            if heading_match:
                level = len(heading_match.group(1))
                title = clean_inline(heading_match.group(2))
                if level == 1:
                    self.current_chapter += 1
                    self.current_heading = title
                    blocks.append(page_break() if self.current_chapter > 1 else "")
                    blocks.append(paragraph(title, style="Heading1"))
                    if title in SECTION_FIGURES:
                        image_name, figure_title = SECTION_FIGURES[title]
                        blocks.append(self.figure_xml(image_name, figure_title))
                elif level == 2:
                    self.current_heading = title
                    blocks.append(paragraph(title, style="Heading2"))
                elif level == 3:
                    self.current_heading = title
                    blocks.append(paragraph(title, style="Heading3"))
                else:
                    self.current_heading = title
                    blocks.append(paragraph(title, style="Heading4"))
                i += 1
                continue

            if not line.strip():
                blocks.append(paragraph(""))
            elif line.startswith("- "):
                blocks.append(paragraph(clean_inline(line[2:]), style="Bullet"))
            elif re.match(r"^\d+\.\s+", line):
                blocks.append(paragraph(clean_inline(line), style="Numbered"))
            else:
                blocks.append(paragraph(clean_inline(line)))
            i += 1

        if code_lines:
            blocks.append(paragraph("\n".join(code_lines), style="Code"))

        return "\n".join(block for block in blocks if block)

    def is_table_start(self, lines, index):
        if index + 1 >= len(lines):
            return False
        return lines[index].strip().startswith("|") and re.match(r"^\s*\|?\s*:?-{3,}", lines[index + 1])

    def collect_table(self, lines, index):
        rows = []
        i = index
        while i < len(lines) and lines[i].strip().startswith("|"):
            if not re.match(r"^\s*\|?\s*:?-{3,}", lines[i]):
                cells = [clean_inline(cell.strip()) for cell in lines[i].strip().strip("|").split("|")]
                rows.append(cells)
            i += 1
        return rows, i

    def next_table_caption(self):
        chapter = max(self.current_chapter, 1)
        count = self.table_count_by_chapter.get(chapter, 0) + 1
        self.table_count_by_chapter[chapter] = count
        number = f"{chapter}.{count:02d}"
        title = f"{self.current_heading} Details"
        caption = Caption(number, title)
        self.table_captions.append(caption)
        return caption

    def figure_xml(self, image_name, title):
        chapter = max(self.current_chapter, 1)
        count = self.figure_count_by_chapter.get(chapter, 0) + 1
        self.figure_count_by_chapter[chapter] = count
        number = f"{chapter}.{count:02d}"
        caption = Caption(number, title)
        self.figure_captions.append(caption)

        image_path = IMAGE_DIR / image_name
        rel_id = f"rIdImage{self.image_counter}"
        self.image_counter += 1
        self.relationships.append((rel_id, "image", f"media/{image_name}"))
        self.media_files.append(image_path)

        image_xml = image_inline_xml(rel_id, image_path, self.image_counter)
        caption_xml = paragraph(f"Figure {number}: {title}", style="CaptionBelow")
        return image_xml + "\n" + caption_xml

    def build_latex(self, markdown):
        parser = LatexBuilder()
        body = parser.markdown_to_latex(markdown)
        return latex_template(body, parser.table_captions, parser.figure_captions)


class LatexBuilder:
    def __init__(self):
        self.current_chapter = 0
        self.current_heading = "Report"
        self.table_count_by_chapter = {}
        self.figure_count_by_chapter = {}
        self.table_captions = []
        self.figure_captions = []

    def markdown_to_latex(self, markdown):
        out = []
        lines = markdown.splitlines()
        i = 0
        in_code = False
        code_lines = []

        while i < len(lines):
            line = lines[i].rstrip()

            if line.startswith("```"):
                if in_code:
                    out.append("\\begin{verbatim}\n" + "\n".join(code_lines) + "\n\\end{verbatim}")
                    code_lines = []
                    in_code = False
                else:
                    in_code = True
                i += 1
                continue

            if in_code:
                code_lines.append(line)
                i += 1
                continue

            if self.is_table_start(lines, i):
                rows, next_i = self.collect_table(lines, i)
                caption = self.next_table_caption()
                out.append(latex_table(rows, caption))
                i = next_i
                continue

            heading_match = re.match(r"^(#{1,4})\s+(.+)$", line)
            if heading_match:
                level = len(heading_match.group(1))
                title = clean_inline(heading_match.group(2))
                if level == 1:
                    self.current_chapter += 1
                    self.current_heading = title
                    out.append(f"\\chapter{{{latex_escape(title)}}}")
                    if title in SECTION_FIGURES:
                        image_name, figure_title = SECTION_FIGURES[title]
                        out.append(self.latex_figure(image_name, figure_title))
                elif level == 2:
                    self.current_heading = title
                    out.append(f"\\section{{{latex_escape(title)}}}")
                elif level == 3:
                    self.current_heading = title
                    out.append(f"\\subsection{{{latex_escape(title)}}}")
                else:
                    self.current_heading = title
                    out.append(f"\\subsubsection{{{latex_escape(title)}}}")
                i += 1
                continue

            if not line.strip():
                out.append("")
            elif line.startswith("- "):
                out.append(f"\\begin{{itemize}}\\item {latex_escape(clean_inline(line[2:]))}\\end{{itemize}}")
            else:
                out.append(latex_escape(clean_inline(line)) + "\n")
            i += 1

        return "\n".join(out)

    def is_table_start(self, lines, index):
        if index + 1 >= len(lines):
            return False
        return lines[index].strip().startswith("|") and re.match(r"^\s*\|?\s*:?-{3,}", lines[index + 1])

    def collect_table(self, lines, index):
        rows = []
        i = index
        while i < len(lines) and lines[i].strip().startswith("|"):
            if not re.match(r"^\s*\|?\s*:?-{3,}", lines[i]):
                cells = [clean_inline(cell.strip()) for cell in lines[i].strip().strip("|").split("|")]
                rows.append(cells)
            i += 1
        return rows, i

    def next_table_caption(self):
        chapter = max(self.current_chapter, 1)
        count = self.table_count_by_chapter.get(chapter, 0) + 1
        self.table_count_by_chapter[chapter] = count
        number = f"{chapter}.{count:02d}"
        caption = Caption(number, f"{self.current_heading} Details")
        self.table_captions.append(caption)
        return caption

    def latex_figure(self, image_name, title):
        chapter = max(self.current_chapter, 1)
        count = self.figure_count_by_chapter.get(chapter, 0) + 1
        self.figure_count_by_chapter[chapter] = count
        number = f"{chapter}.{count:02d}"
        caption = Caption(number, title)
        self.figure_captions.append(caption)
        image_path = f"figures/{image_name}"
        return textwrap.dedent(
            f"""
            \\begin{{figure}}[H]
            \\centering
            \\includegraphics[width=0.9\\textwidth]{{{image_path}}}
            \\caption*{{Figure {number}: {latex_escape(title)}}}
            \\end{{figure}}
            """
        ).strip()


def build_source_markdown():
    draft = (REPORT_DIR / "report_draft.md").read_text(encoding="utf-8")
    database_schema = strip_first_heading((REPORT_DIR / "database_schema.md").read_text(encoding="utf-8"))
    api_reference = strip_first_heading((REPORT_DIR / "api_reference.md").read_text(encoding="utf-8"))
    feature_process = strip_first_heading((REPORT_DIR / "feature_development_process.md").read_text(encoding="utf-8"))
    testing_evidence = strip_first_heading((REPORT_DIR / "testing_evidence.md").read_text(encoding="utf-8"))
    deployment_guide = strip_first_heading((BASE_DIR / "docs" / "deployment_aws.md").read_text(encoding="utf-8"))
    deployment_checklist = strip_first_heading((BASE_DIR / "docs" / "deployment_checklist.md").read_text(encoding="utf-8"))
    references = strip_first_heading((REPORT_DIR / "references.md").read_text(encoding="utf-8"))

    class_diagram_detail = """
## Low Level Design Overview

The class design follows the Django app boundaries used in the implementation. The accounts app owns the custom User model and role information. The doctors app owns Department and DoctorProfile. The appointments app owns the time based domain objects: DoctorSchedule, AppointmentSlot, AppointmentQueueCounter, Appointment, and WaitlistEntry. The analytics app does not introduce a separate persisted model because the report metrics are calculated from transactional appointment, slot, and waitlist tables.

The design intentionally separates recurring availability from concrete bookable slots. DoctorSchedule is a rule such as Monday 09:00 to 12:00. AppointmentSlot is a real date and time created from that rule. This separation allows the system to keep a stable audit trail, block individual slots, search by actual dates, and lock a single slot row during booking.

## Main Classes and Responsibilities

| Class | App | Responsibility |
| --- | --- | --- |
| User | accounts | Stores authentication data, role, email, and phone number |
| Department | doctors | Groups doctors by medical department |
| DoctorProfile | doctors | Stores doctor specific business information |
| DoctorSchedule | appointments | Stores recurring availability windows |
| AppointmentSlot | appointments | Stores concrete bookable time slots |
| AppointmentQueueCounter | appointments | Generates safe queue tokens per doctor/date |
| Appointment | appointments | Stores confirmed booking records |
| WaitlistEntry | appointments | Stores patients waiting for booked slots |

## Relationship Notes

User and DoctorProfile have a one-to-one relationship because a doctor is also an authenticated user. Department and DoctorProfile have a one-to-many relationship. DoctorProfile owns schedules, slots, appointments, queue counters, and waitlist entries. Patient users own appointments and waitlist entries. WaitlistEntry optionally links to the Appointment created when the patient is promoted.
""".strip()

    technology_detail = """
## Technology Selection Rationale

The project uses Django because it provides a mature ORM, authentication foundation, migration system, testing framework, and clean settings structure. Django REST Framework was selected because it maps naturally to backend-only API development and includes serializers, viewsets, routers, authentication support, and permission hooks. MySQL was chosen because the project depends on relational integrity and InnoDB row-level locking, both of which are important for appointment booking correctness.

Docker and Docker Compose were added to make the backend easier to run in repeatable environments. Production settings were separated from development settings so that DEBUG, SSL, hosts, secrets, and renderer behavior can be controlled safely. AWS is used in the deployment design because the template expects a clear flow involving EC2 or managed compute, VPC, security groups, RDS, cache considerations, and monitoring.

## Technology Usage Matrix

| Technology | Used For | Real Life Relevance |
| --- | --- | --- |
| Python | Backend language | Common in healthcare, automation, APIs, analytics, and cloud services |
| Django | Web framework and ORM | Rapid development of secure business applications |
| Django REST Framework | API layer | Production REST APIs with serializers and permissions |
| MySQL | Relational persistence | Transactional systems such as booking, billing, inventory, and healthcare records |
| InnoDB transactions | Booking consistency | Prevents race conditions around limited resources |
| Docker | Environment packaging | Repeatable local and production deployment |
| AWS RDS | Managed database deployment | Backups, network isolation, and operational durability |
| CloudWatch | Logs and monitoring | Centralized runtime visibility for production systems |
""".strip()

    project_description_expansion = """
## Business Context and Motivation

Appointment booking is a deceptively complex backend problem because the object being booked is scarce, time-bound, and visible to many users at once. A doctor slot cannot be treated like ordinary content that many people can read simultaneously. Once a patient books a 10:00 AM consultation, the same doctor cannot accept another patient for the same time window. In real clinics this problem is often hidden behind reception staff, phone calls, physical registers, and manual queue tokens. Those approaches can work at very small scale, but they become unreliable when patients book remotely, doctors maintain different schedules, cancellations happen frequently, and administrators need utilization reports.

MediSlot is designed as the backend foundation for this real operational workflow. The system does not attempt to be a generic CRUD application. Its core value is the coordination of several business rules: a doctor belongs to a department, a doctor declares recurring availability, concrete slots are generated for real calendar dates, patients book only available slots, queue numbers are issued in correct order, and waitlisted patients are promoted when a confirmed appointment is cancelled. These rules make the project backend-heavy and suitable for an applied software report because the most important work happens in models, services, transactions, permissions, and database constraints rather than in page styling.

The project is intentionally built as API-only. A backend-only scope keeps the implementation focused on durable business logic and makes it possible for multiple frontends to use the same system later. A clinic could attach a patient mobile app, a doctor dashboard, an admin web portal, or an internal reception counter UI to the same REST endpoints. This separation also improves testability because each workflow can be validated using automated tests, Postman, curl, or a future frontend without changing the domain layer.

## Project Boundary

The current project includes authentication, role management, doctors, departments, schedules, slots, booking, waitlist, analytics, seed data, MySQL persistence, and deployment readiness. It deliberately excludes payment collection, prescription generation, electronic medical record storage, and live notifications. Those features are realistic future enhancements, but adding them in the first version would dilute the main backend design problem. The selected scope is large enough to demonstrate database design, permissions, transactions, API design, and reporting while still being understandable and testable.

The system also avoids storing sensitive medical diagnosis details. The symptoms field is intentionally lightweight and optional so the report can focus on scheduling rather than clinical records. In a real production healthcare product, privacy, audit logging, consent, data retention, and regulatory obligations would be expanded significantly.

## Request Lifecycle

Every protected request follows the same backend path. The client sends an HTTP request with a DRF token. Authentication middleware identifies the user. The view or viewset checks permissions and delegates validation to a serializer. The service layer performs business logic when the operation has multi-step rules. The ORM writes to MySQL inside transactions where necessary. The response serializer returns a predictable JSON object. This path keeps responsibilities separated and helps prevent business logic from becoming scattered across views.

For example, booking an appointment is not performed directly in the serializer. The serializer validates the shape of the request, but the service function owns the transaction, row locks, queue counter increment, appointment creation, and slot status update. This decision makes the critical behavior easier to reason about and easier to test.
""".strip()

    requirements_expansion = """
## Requirement Analysis Method

The requirements were derived from the daily workflow of a medium-size clinic. The actors are patients, doctors, administrators, and the system itself. Patients need discovery and booking. Doctors need control over their own availability. Administrators need master data management and visibility across all doctors. The system actor is included because waitlist promotion is automatic: it is triggered by cancellation and does not require a human to manually assign the next patient.

The requirements also distinguish between functional requirements and quality requirements. Functional requirements describe what the backend must do. Non-functional requirements describe how safely and reliably it must behave. In this project the most important non-functional requirement is transactional correctness. Without it, the booking feature could appear to work during normal testing but fail under simultaneous requests.

## Detailed User Stories

| User Story ID | Actor | Story | Acceptance Criteria |
| --- | --- | --- | --- |
| US-01 | Patient | As a patient, I want to register and log in so that I can access protected booking APIs | Registration creates a patient user; login returns a reusable token |
| US-02 | Patient | As a patient, I want to search doctors by department or specialization | Doctor list supports filters and returns only active profiles |
| US-03 | Patient | As a patient, I want to view open slots for a date | Slot search supports date and availability filters |
| US-04 | Patient | As a patient, I want to book an available slot | Appointment is created, slot becomes booked, and a queue token is returned |
| US-05 | Patient | As a patient, I want to join the waitlist for a booked slot | Waitlist entry is created only when slot is booked |
| US-06 | Patient | As a patient, I want to cancel my appointment | Appointment status changes to cancelled and slot is released or promoted |
| US-07 | Doctor | As a doctor, I want to create schedules for my own profile | Doctor can create schedules only for their own doctor profile |
| US-08 | Doctor | As a doctor, I want to block unavailable slots | Slot cannot be booked while blocked |
| US-09 | Admin | As an admin, I want to create departments and doctor profiles | Admin endpoints allow master data creation |
| US-10 | Admin | As an admin, I want utilization analytics | Analytics return appointment, slot, cancellation, and waitlist metrics |

## Permission Requirements

Role separation is a central part of the backend. Patients can book appointments but cannot create doctors or schedules. Doctors can manage their own schedules and view their own analytics, but cannot manage other doctors. Admin users can manage all operational data. This design prevents privilege leakage and makes the API safer for future frontend integration.

| Operation | Patient | Doctor | Admin |
| --- | --- | --- | --- |
| Register/login | Yes | Yes | Yes |
| View departments | Yes | Yes | Yes |
| Create departments | No | No | Yes |
| View doctors | Yes | Yes | Yes |
| Create doctor profile | No | No | Yes |
| Create own schedule | No | Yes | Yes |
| Generate slots | No | Own profile only | Yes |
| Book appointment | Yes | No | No |
| Cancel own appointment | Yes | Own related appointment | Yes |
| Join waitlist | Yes | No | No |
| View analytics | No | Own profile only | Yes |

## Business Rules

The following rules control the correctness of the appointment domain. A slot can be AVAILABLE, BOOKED, or BLOCKED. Patients can book only AVAILABLE slots. Patients can join a waitlist only for BOOKED slots. BLOCKED slots do not accept bookings or waitlist entries because the clinic has intentionally removed that time from service. A patient cannot book overlapping appointments for the same time window. Queue tokens are unique per doctor and appointment date. A cancelled appointment remains stored for history and analytics. If cancellation frees a slot and a waiting patient exists, the first waiting entry is promoted before the slot is made generally available.

These rules are deliberately enforced in the backend rather than depending on the client. A frontend may hide buttons or show warnings, but the API remains the final authority. This is important because APIs can be called from Postman, scripts, mobile apps, or future systems.

## Non-Functional Detail

Security is handled through token authentication and role-based permissions. Reliability is handled through database constraints, transactions, and tests. Maintainability is supported by modular Django apps and service functions. Performance is supported by indexes on common lookup fields such as doctor, date, status, patient, and appointment status. Deployability is supported by environment variables, production settings, Docker assets, and AWS deployment documentation.
""".strip()

    database_expansion = """
## Normalization and Integrity

The schema is normalized around domain ownership. User data is stored once in accounts_user. Doctor-specific fields are stored in doctors_doctorprofile instead of being mixed into the user table. Department data is stored separately so multiple doctors can belong to the same department without duplicating department names. Recurring availability is stored separately from generated slots because one schedule can produce many future slots. Appointments and waitlist entries are separated because a waitlisted patient does not yet have a confirmed appointment.

Foreign keys protect relational integrity. A doctor profile cannot point to a missing department or user. A slot cannot point to a missing doctor profile. An appointment cannot point to a missing patient, doctor profile, or slot. These constraints are important because the backend has multiple workflows that depend on connected data. For example, analytics joins appointments to doctors and departments; booking joins slots to doctors and queue counters; waitlist promotion joins waitlist entries to patients and slots.

## Constraint Rationale

Unique constraints are used where the business domain requires identity. User email is unique because it is used for login. Doctor license number is unique because it identifies an individual doctor. A schedule is unique by doctor, weekday, start time, end time, and valid-from date so duplicate recurring windows are not created accidentally. A slot is unique by doctor, date, start time, and end time so duplicate bookable rows cannot represent the same time window. A queue token is unique by doctor and appointment date so two patients cannot receive the same queue number for the same doctor on the same day.

The appointment slot status is stored as a controlled choice. This makes the state machine simple: AVAILABLE can become BOOKED or BLOCKED; BOOKED can become available through cancellation or remain booked; BLOCKED can become AVAILABLE when unblocked. The report focuses on the implemented state transitions, but the same structure can later support additional states such as EXPIRED or MAINTENANCE if needed.

## Index Rationale

The most common read operation is slot search. Patients and staff search slots by doctor, date, department, specialization, availability, and status. Indexes on doctor/date/status and date/status help MySQL reduce the number of rows scanned. Appointment indexes support patient history, doctor calendars, and analytics. Waitlist indexes support finding the first waiting patient for a slot and listing waitlist entries by patient or doctor.

Indexes were not added blindly to every field. Each index has a reason tied to a query pattern. This matters because indexes improve reads but add cost to writes. In MediSlot, the selected indexes support the expected production workflows without turning every insert or update into an unnecessarily heavy operation.

## Transaction Design

The database is not used only as storage. It is also used as a consistency mechanism. The booking service locks the slot row before deciding whether it can be booked. It then locks or creates the queue counter row before assigning the next token. These locks are short-lived and scoped to one transaction. This is the correct place to solve race conditions because MySQL InnoDB can coordinate concurrent writers more reliably than application code running in separate processes.

The schema therefore works together with the service layer. Unique constraints catch invalid duplicates, foreign keys protect relationships, indexes support query performance, and row locks protect the critical booking path.
""".strip()

    feature_expansion = """
## Booking Algorithm in Plain English

The booking algorithm starts by confirming that the caller is a patient. This prevents doctors and admins from accidentally using the patient booking workflow. The service then retrieves the requested slot with a row lock. If the slot is no longer available, the request is rejected. If it is available, the service checks whether the same patient already has another scheduled appointment overlapping the requested time. The queue counter for the doctor and date is then locked, incremented, and saved. Only after those checks pass does the system create the Appointment record and mark the slot as BOOKED.

The important detail is that the check and write steps are inside the same transaction. Without this, the backend could check that a slot is available, get interrupted by another request, and then write an appointment based on stale information. With a row lock, the second request waits until the first request commits. When it continues, it sees the new BOOKED state and fails with a clear validation error.

## Pseudocode

```text
function book_appointment(patient, slot_id, symptoms):
    require patient.role == PATIENT
    begin transaction
        slot = select AppointmentSlot where id = slot_id for update
        require slot.status == AVAILABLE
        require doctor is accepting appointments
        require patient has no overlapping scheduled appointment
        counter = select QueueCounter where doctor/date for update
        counter.last_token = counter.last_token + 1
        appointment = insert Appointment(reference, patient, doctor, slot, token)
        update slot.status = BOOKED
    commit transaction
    return appointment
```

## Waitlist Promotion Flow

Waitlist promotion is the second major backend workflow. When an appointment is cancelled, the slot is locked and the system looks for waiting entries ordered by joined_at and id. The first valid waiting patient is promoted by reusing the appointment creation logic against the locked slot. The waitlist entry is updated to PROMOTED and linked to the new appointment. If no waiting patient can be promoted, the slot becomes AVAILABLE.

This design has two benefits. First, it preserves fairness because the earliest waiting patient is considered first. Second, it keeps cancellation and promotion in one atomic operation. A slot is not briefly exposed as generally available before the waiting patient is handled.

## Failure Modes Covered

| Failure Mode | Backend Protection |
| --- | --- |
| Two users book the same slot | Slot row lock and status re-check |
| Two users receive same queue token | Doctor/date queue counter row lock |
| Patient books overlapping appointments | Overlap query before appointment creation |
| Patient joins waitlist for available slot | Service rejects because direct booking is possible |
| Patient joins waitlist for blocked slot | Service rejects because slot is unavailable by policy |
| Doctor accesses another doctor analytics | Analytics permission check restricts doctor ids |
| Public user creates admin account | Registration serializer blocks admin role creation |

## Performance Discussion

The selected optimization is correctness-first. A booking system is valuable only if it never overbooks a scarce slot. Row locking adds a small amount of waiting under simultaneous booking, but that waiting is intentional and acceptable because it protects data integrity. The lock scope is narrow: the service locks one slot row and one queue counter row, performs a few checks, writes the appointment, and commits. It does not lock an entire table.

For read-heavy slot search, indexes reduce scanning. A future production version could add Redis caching for popular search results such as all available cardiology slots for a date. The current design leaves that option open because slot search is separated from booking. Cached search results would still need booking to re-check availability against MySQL before writing.

## Testing Strategy for the Feature

Automated tests verify successful booking, duplicate booking rejection, queue token sequencing, cancellation, and waitlist promotion. Manual API smoke tests verify the same behavior from the outside of the application. This combination is important because unit-level and service-level tests protect logic, while API tests prove that authentication, routing, serializers, and responses work together.
""".strip()

    deployment_expansion = """
## Deployment Architecture Rationale

The recommended deployment separates public traffic, application execution, and database storage. The load balancer is public and receives HTTPS traffic. The Django application runs behind it in an application security group. The RDS MySQL instance remains private and accepts traffic only from the application server security group. This is a standard layered approach because the database should never be directly reachable from the public internet.

Production settings enforce a different risk posture from development settings. DEBUG is false, allowed hosts are explicit, secure cookies and SSL redirection can be enabled, and the API renderer is limited to JSON. Secrets are not hard-coded in source code. They are provided through environment variables or managed secret storage. This makes the same codebase usable across local development, staging, and production.

## Operational Flow

Deployment begins by preparing environment variables, installing dependencies, running migrations, collecting static files, and starting Gunicorn. Health checks call /api/health/ so the load balancer can remove unhealthy instances from rotation. Logs should be sent to CloudWatch or an equivalent service. Database backups should be enabled at the RDS layer. The seed command is useful for local demos but should not be run in production unless the environment is intentionally a demo environment.

## Cache Consideration

The template asks for cache discussion, so Redis or ElastiCache is included as a future enhancement. Slot search is a good cache candidate because many patients may search the same department and date repeatedly. Booking itself should not rely on cached availability. Even if a slot appears available in cache, the final booking service must lock and validate the MySQL row before creating an appointment. This maintains correctness while allowing future read optimization.
""".strip()

    conclusion_expansion = """
## Learning Outcomes

The most important learning outcome from MediSlot is that backend projects become interesting when they model real operational rules. Authentication, CRUD, and routing are necessary, but the core engineering value appears in the transaction boundary, the queue token design, the waitlist promotion flow, and the permission model. The project also shows why database design should be connected to application behavior. Tables, constraints, indexes, and service functions should be designed together rather than independently.

## Practical Significance

The same backend pattern can be applied beyond healthcare. Any system that allocates scarce time-bound resources needs similar guarantees: salon appointments, visa appointment slots, interview scheduling, equipment booking, training session seats, or service center queues. The exact models would change, but the architectural idea remains the same: expose APIs, validate roles, model resources carefully, and use database-level consistency for critical writes.

## Future Scope

The strongest future additions would be notifications, Redis-backed search caching, doctor leave calendars, Swagger/OpenAPI documentation, frontend dashboards, and load testing. Payment integration could also be added if the product moves from appointment management to paid consultation booking. Audit logs and stronger privacy controls would be important in a real healthcare production environment.
""".strip()

    source_sections = [
        ("Abstract", extract_section(draft, "Abstract")),
        ("Project Description", extract_section(draft, "Project Description") + "\n\n" + project_description_expansion),
        ("Requirement Gathering", extract_section(draft, "Requirement Gathering") + "\n\n" + requirements_expansion),
        ("Class Diagrams", class_diagram_detail),
        ("Database Schema Design", database_schema + "\n\n" + database_expansion),
        (
            "Feature Development Process",
            "\n\n".join(
                [
                    feature_process,
                    feature_expansion,
                    "## API Surface Used During Feature Testing\n\n" + api_reference,
                    "## Testing and Validation Evidence\n\n" + testing_evidence,
                ]
            ),
        ),
        (
            "Deployment Flow",
            "\n\n".join(
                [
                    deployment_guide,
                    deployment_expansion,
                    "## Deployment Readiness Checklist\n\n" + deployment_checklist,
                ]
            ),
        ),
        ("Technologies Used", extract_section(draft, "Technologies Used") + "\n\n" + technology_detail),
        ("Conclusion", extract_section(draft, "Conclusion") + "\n\n" + conclusion_expansion),
        ("References", references),
    ]

    return "\n\n".join(f"# {title}\n\n{body.strip()}" for title, body in source_sections if body.strip())


def extract_section(markdown, title):
    pattern = re.compile(rf"^# {re.escape(title)}\s*$", re.MULTILINE)
    match = pattern.search(markdown)
    if not match:
        return ""
    start = match.end()
    next_match = re.search(r"^# .+$", markdown[start:], re.MULTILINE)
    end = start + next_match.start() if next_match else len(markdown)
    return markdown[start:end].strip()


def strip_first_heading(markdown):
    lines = markdown.splitlines()
    if lines and lines[0].startswith("# "):
        return "\n".join(lines[1:]).strip()
    return markdown.strip()


def create_diagram_images():
    draw_system_context(IMAGE_DIR / "system_context.png")
    draw_use_case_diagram(IMAGE_DIR / "use_case_diagram.png")
    draw_class_diagram(IMAGE_DIR / "class_diagram.png")
    draw_database_relationships(IMAGE_DIR / "database_relationships.png")
    draw_booking_sequence(IMAGE_DIR / "booking_sequence.png")
    draw_deployment_flow(IMAGE_DIR / "deployment_flow.png")


def diagram_fonts():
    fonts_dir = Path("C:/Windows/Fonts")

    def load(name, size):
        try:
            return ImageFont.truetype(str(fonts_dir / name), size=size)
        except OSError:
            return ImageFont.load_default()

    return {
        "title": load("arialbd.ttf", 42),
        "section": load("arialbd.ttf", 28),
        "box_title": load("arialbd.ttf", 24),
        "body": load("arial.ttf", 21),
        "small": load("arial.ttf", 18),
        "tiny": load("arial.ttf", 16),
        "mono": load("consola.ttf", 17),
    }


def new_canvas(width, height, title):
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)
    fonts = diagram_fonts()
    draw.rectangle([24, 24, width - 24, height - 24], outline="#334155", width=3)
    draw.text((width // 2, 52), title, fill="#0f172a", font=fonts["title"], anchor="mm")
    draw.line([70, 94, width - 70, 94], fill="#94a3b8", width=2)
    return image, draw, fonts


def save_diagram(image, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, quality=95)


def wrapped_lines(text, chars):
    return textwrap.wrap(str(text), width=chars) or [""]


def draw_centered(draw, box, text, font, fill="#0f172a", max_chars=24):
    x1, y1, x2, y2 = box
    lines = wrapped_lines(text, max_chars)
    line_height = font.size + 5 if hasattr(font, "size") else 18
    total_height = line_height * len(lines)
    y = y1 + ((y2 - y1) - total_height) / 2
    for line in lines:
        draw.text(((x1 + x2) / 2, y), line, font=font, fill=fill, anchor="ma")
        y += line_height


def rounded_box(draw, box, title, rows=None, fill="#f8fafc", outline="#2563eb", title_fill="#dbeafe", fonts=None):
    rows = rows or []
    fonts = fonts or diagram_fonts()
    x1, y1, x2, y2 = box
    draw.rounded_rectangle(box, radius=18, fill=fill, outline=outline, width=3)
    draw.rounded_rectangle([x1, y1, x2, y1 + 42], radius=18, fill=title_fill, outline=outline, width=3)
    draw.rectangle([x1, y1 + 24, x2, y1 + 44], fill=title_fill)
    draw.line([x1, y1 + 44, x2, y1 + 44], fill=outline, width=2)
    draw.text(((x1 + x2) / 2, y1 + 23), title, fill="#0f172a", font=fonts["box_title"], anchor="mm")
    y = y1 + 56
    for row in rows:
        for line in wrapped_lines(row, max(18, int((x2 - x1) / 13))):
            draw.text((x1 + 14, y), line, fill="#1e293b", font=fonts["small"])
            y += 23
        y += 2


def ellipse_node(draw, box, text, fonts, fill="#f8fafc", outline="#2563eb"):
    draw.ellipse(box, fill=fill, outline=outline, width=3)
    draw_centered(draw, box, text, fonts["small"], max_chars=22)


def actor(draw, x, y, label, fonts):
    draw.ellipse([x - 20, y - 58, x + 20, y - 18], fill="#ffffff", outline="#0f172a", width=3)
    draw.line([x, y - 18, x, y + 44], fill="#0f172a", width=3)
    draw.line([x - 36, y + 4, x + 36, y + 4], fill="#0f172a", width=3)
    draw.line([x, y + 44, x - 32, y + 92], fill="#0f172a", width=3)
    draw.line([x, y + 44, x + 32, y + 92], fill="#0f172a", width=3)
    draw_centered(draw, [x - 95, y + 104, x + 95, y + 154], label, fonts["small"], max_chars=18)


def arrow(draw, start, end, fill="#334155", width=4, label=None, font=None, label_offset=(0, -24)):
    draw.line([start, end], fill=fill, width=width)
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    head_len = 18
    head_angle = math.pi / 7
    points = [
        end,
        (
            end[0] - head_len * math.cos(angle - head_angle),
            end[1] - head_len * math.sin(angle - head_angle),
        ),
        (
            end[0] - head_len * math.cos(angle + head_angle),
            end[1] - head_len * math.sin(angle + head_angle),
        ),
    ]
    draw.polygon(points, fill=fill)
    if label:
        font = font or diagram_fonts()["tiny"]
        mid = ((start[0] + end[0]) / 2 + label_offset[0], (start[1] + end[1]) / 2 + label_offset[1])
        bbox = draw.textbbox((0, 0), label, font=font)
        pad = 5
        draw.rounded_rectangle(
            [mid[0] - (bbox[2] - bbox[0]) / 2 - pad, mid[1] - pad, mid[0] + (bbox[2] - bbox[0]) / 2 + pad, mid[1] + (bbox[3] - bbox[1]) + pad],
            radius=6,
            fill="#ffffff",
            outline="#cbd5e1",
        )
        draw.text(mid, label, fill="#0f172a", font=font, anchor="ma")


def poly_arrow(draw, points, fill="#334155", width=4, label=None, font=None, label_at=0.5):
    for start, end in zip(points, points[1:]):
        draw.line([start, end], fill=fill, width=width)
    start = points[-2]
    end = points[-1]
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    head_len = 18
    head_angle = math.pi / 7
    arrow_points = [
        end,
        (
            end[0] - head_len * math.cos(angle - head_angle),
            end[1] - head_len * math.sin(angle - head_angle),
        ),
        (
            end[0] - head_len * math.cos(angle + head_angle),
            end[1] - head_len * math.sin(angle + head_angle),
        ),
    ]
    draw.polygon(arrow_points, fill=fill)
    if label:
        font = font or diagram_fonts()["tiny"]
        flat = []
        for start, end in zip(points, points[1:]):
            flat.append((start, end, math.dist(start, end)))
        total = sum(length for _, _, length in flat)
        target = total * label_at
        walked = 0
        label_point = points[len(points) // 2]
        for start, end, length in flat:
            if walked + length >= target:
                ratio = (target - walked) / max(length, 1)
                label_point = (
                    start[0] + (end[0] - start[0]) * ratio,
                    start[1] + (end[1] - start[1]) * ratio,
                )
                break
            walked += length
        bbox = draw.textbbox((0, 0), label, font=font)
        pad = 5
        draw.rounded_rectangle(
            [
                label_point[0] - (bbox[2] - bbox[0]) / 2 - pad,
                label_point[1] - 18,
                label_point[0] + (bbox[2] - bbox[0]) / 2 + pad,
                label_point[1] + 8,
            ],
            radius=6,
            fill="#ffffff",
            outline="#cbd5e1",
        )
        draw.text((label_point[0], label_point[1] - 12), label, fill="#0f172a", font=font, anchor="ma")


def line(draw, start, end, fill="#64748b", width=3, label=None, font=None):
    draw.line([start, end], fill=fill, width=width)
    if label:
        font = font or diagram_fonts()["tiny"]
        mid = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2 - 20)
        draw.text(mid, label, fill="#0f172a", font=font, anchor="mm")


def uml_class(draw, box, title, fields, methods=None, fonts=None):
    fonts = fonts or diagram_fonts()
    x1, y1, x2, y2 = box
    draw.rectangle(box, fill="#ffffff", outline="#1e40af", width=3)
    draw.rectangle([x1, y1, x2, y1 + 42], fill="#dbeafe", outline="#1e40af", width=2)
    draw.text(((x1 + x2) / 2, y1 + 22), title, font=fonts["box_title"], fill="#0f172a", anchor="mm")
    y = y1 + 54
    for field in fields:
        draw.text((x1 + 12, y), field, font=fonts["tiny"], fill="#1e293b")
        y += 21
    if methods:
        draw.line([x1, y + 4, x2, y + 4], fill="#1e40af", width=2)
        y += 12
        for method in methods:
            draw.text((x1 + 12, y), method, font=fonts["tiny"], fill="#1e293b")
            y += 21


def draw_system_context(path):
    image, draw, fonts = new_canvas(1800, 1120, "MediSlot System Context and Backend Module Flow")

    rounded_box(draw, [80, 190, 360, 330], "Patient Client", ["Search doctors", "Book slots", "Join waitlist"], "#fff7ed", "#c2410c", "#ffedd5", fonts)
    rounded_box(draw, [80, 440, 360, 580], "Doctor Client", ["Manage own schedule", "Block/unblock slots", "View own analytics"], "#f0fdf4", "#15803d", "#dcfce7", fonts)
    rounded_box(draw, [80, 690, 360, 830], "Admin/Postman", ["Manage departments", "Create doctors", "Monitor utilization"], "#fef2f2", "#b91c1c", "#fee2e2", fonts)

    draw.rounded_rectangle([470, 155, 1250, 895], radius=24, fill="#f8fafc", outline="#475569", width=3)
    draw.text((860, 185), "Django REST API Boundary", font=fonts["section"], fill="#0f172a", anchor="mm")
    modules = [
        ([540, 250, 820, 390], "Accounts App", ["Custom User model", "Token login/logout", "Role permissions"]),
        ([900, 250, 1180, 390], "Doctors App", ["Department", "DoctorProfile", "Doctor search filters"]),
        ([540, 500, 820, 680], "Appointments App", ["Schedules", "Slots", "Bookings", "Waitlist promotion"]),
        ([900, 500, 1180, 680], "Analytics App", ["Summary metrics", "Daily bookings", "Utilization"]),
        ([720, 735, 1000, 845], "Core App", ["Health check", "Seed demo data"]),
    ]
    for box, title, rows in modules:
        rounded_box(draw, box, title, rows, "#ffffff", "#2563eb", "#dbeafe", fonts)

    rounded_box(draw, [1390, 295, 1690, 500], "MySQL Database", ["accounts_user", "doctor profiles", "slots and appointments", "queue counters", "waitlist entries"], "#f0f9ff", "#0369a1", "#e0f2fe", fonts)
    rounded_box(draw, [1390, 620, 1690, 785], "Deployment Assets", ["Dockerfile", "docker-compose.yml", "production settings", "AWS deployment docs"], "#f8fafc", "#334155", "#e2e8f0", fonts)

    for y, label in [(260, "REST + Token Auth"), (510, "REST + Role Checks"), (760, "Admin APIs")]:
        arrow(draw, (360, y), (470, y), label=label, font=fonts["tiny"])
    arrow(draw, (1180, 330), (1390, 360), label="ORM reads/writes", font=fonts["tiny"])
    arrow(draw, (1180, 590), (1390, 430), label="transactions + locks", font=fonts["tiny"])
    arrow(draw, (1000, 790), (1390, 710), label="migrate / seed / health", font=fonts["tiny"])
    line(draw, (820, 320), (900, 320), label="doctor profile link", font=fonts["tiny"])
    line(draw, (820, 585), (900, 585), label="analytics queries", font=fonts["tiny"])
    save_diagram(image, path)


def draw_use_case_diagram(path):
    image, draw, fonts = new_canvas(1800, 1120, "MediSlot Use Case Diagram")
    draw.rounded_rectangle([360, 145, 1450, 940], radius=26, fill="#f8fafc", outline="#475569", width=3)
    draw.text((905, 180), "MediSlot Backend API", font=fonts["section"], fill="#0f172a", anchor="mm")

    actor(draw, 160, 280, "Patient", fonts)
    actor(draw, 160, 560, "Doctor", fonts)
    actor(draw, 160, 820, "Admin", fonts)

    use_cases = {
        "Register / Login": [470, 240, 710, 320],
        "Search Doctors": [470, 380, 710, 460],
        "Search Slots": [470, 520, 710, 600],
        "Book Appointment": [470, 660, 740, 745],
        "Join Waitlist": [470, 805, 710, 885],
        "Manage Schedule": [860, 295, 1130, 380],
        "Generate Slots": [860, 445, 1130, 530],
        "Block / Unblock Slot": [860, 595, 1150, 680],
        "Cancel Appointment": [860, 745, 1150, 830],
        "Manage Doctors": [1220, 375, 1410, 455],
        "View Analytics": [1220, 570, 1410, 650],
        "Manage Departments": [1190, 760, 1430, 840],
    }
    for title, box in use_cases.items():
        ellipse_node(draw, box, title, fonts)

    patient_anchor = (250, 335)
    doctor_anchor = (250, 615)
    admin_anchor = (250, 875)
    for target in ["Register / Login", "Search Doctors", "Search Slots", "Book Appointment", "Join Waitlist", "Cancel Appointment"]:
        box = use_cases[target]
        line(draw, patient_anchor, (box[0], (box[1] + box[3]) // 2), width=2)
    for target in ["Register / Login", "Manage Schedule", "Generate Slots", "Block / Unblock Slot", "Cancel Appointment", "View Analytics"]:
        box = use_cases[target]
        line(draw, doctor_anchor, (box[0], (box[1] + box[3]) // 2), width=2)
    for target in ["Manage Doctors", "Manage Departments", "Manage Schedule", "Generate Slots", "Block / Unblock Slot", "View Analytics"]:
        box = use_cases[target]
        line(draw, admin_anchor, (box[0], (box[1] + box[3]) // 2), width=2)

    arrow(draw, (720, 705), (860, 785), label="may trigger", font=fonts["tiny"])
    arrow(draw, (710, 845), (860, 785), label="promoted after cancel", font=fonts["tiny"])
    save_diagram(image, path)


def draw_class_diagram(path):
    image, draw, fonts = new_canvas(2200, 1700, "MediSlot UML Class Diagram")
    boxes = {
        "User": [80, 150, 500, 395],
        "DoctorProfile": [700, 135, 1195, 465],
        "Department": [1420, 150, 1840, 360],
        "DoctorSchedule": [80, 620, 570, 915],
        "AppointmentSlot": [710, 620, 1220, 925],
        "AppointmentQueueCounter": [1420, 635, 1920, 855],
        "Appointment": [390, 1110, 980, 1450],
        "WaitlistEntry": [1180, 1085, 1840, 1450],
    }
    uml_class(draw, boxes["User"], "User", ["id: BigAutoField", "email: EmailField unique", "username: CharField unique", "role: PATIENT | DOCTOR | ADMIN", "phone_number: CharField", "is_active: Boolean"], ["__str__()"], fonts)
    uml_class(draw, boxes["Department"], "Department", ["id: BigAutoField", "name: CharField unique", "description: TextField", "is_active: Boolean", "created_at / updated_at"], ["__str__()"], fonts)
    uml_class(draw, boxes["DoctorProfile"], "DoctorProfile", ["id: BigAutoField", "user: OneToOne(User)", "department: FK(Department)", "specialization: CharField", "license_number: unique", "qualification: CharField", "experience_years: Integer", "consultation_fee: Decimal", "is_accepting_appointments: Boolean"], ["__str__()"], fonts)
    uml_class(draw, boxes["DoctorSchedule"], "DoctorSchedule", ["doctor_profile: FK(DoctorProfile)", "weekday: IntegerChoices", "start_time / end_time", "slot_duration_minutes", "buffer_minutes", "valid_from / valid_to", "is_active: Boolean"], ["clean()", "__str__()"], fonts)
    uml_class(draw, boxes["AppointmentSlot"], "AppointmentSlot", ["doctor_profile: FK(DoctorProfile)", "schedule: FK(DoctorSchedule)", "slot_date: DateField", "start_time / end_time", "status: AVAILABLE | BOOKED | BLOCKED"], ["clean()", "__str__()"], fonts)
    uml_class(draw, boxes["AppointmentQueueCounter"], "AppointmentQueueCounter", ["doctor_profile: FK(DoctorProfile)", "appointment_date: DateField", "last_token: PositiveInteger", "unique doctor/date"], ["__str__()"], fonts)
    uml_class(draw, boxes["Appointment"], "Appointment", ["appointment_reference: unique", "patient: FK(User)", "doctor_profile: FK(DoctorProfile)", "slot: FK(AppointmentSlot)", "appointment_date: DateField", "queue_token: PositiveInteger", "status: SCHEDULED | CANCELLED | COMPLETED | NO_SHOW", "symptoms / cancellation_reason"], ["__str__()"], fonts)
    uml_class(draw, boxes["WaitlistEntry"], "WaitlistEntry", ["patient: FK(User)", "doctor_profile: FK(DoctorProfile)", "slot: FK(AppointmentSlot)", "status: WAITING | PROMOTED | CANCELLED | EXPIRED", "promoted_appointment: FK(Appointment)", "joined_at / promoted_at / cancelled_at"], ["__str__()"], fonts)

    arrow(draw, (500, 255), (700, 255), label="1 to 0..1", font=fonts["tiny"])
    arrow(draw, (1420, 260), (1195, 260), label="1 to many", font=fonts["tiny"])
    poly_arrow(draw, [(820, 465), (820, 545), (330, 545), (330, 620)], label="has schedules", font=fonts["tiny"], label_at=0.45)
    poly_arrow(draw, [(950, 465), (950, 620)], label="has slots", font=fonts["tiny"], label_at=0.5)
    poly_arrow(draw, [(1110, 465), (1110, 545), (1665, 545), (1665, 635)], label="has queue counters", font=fonts["tiny"], label_at=0.5)
    arrow(draw, (570, 770), (710, 770), label="generates", font=fonts["tiny"])
    poly_arrow(draw, [(965, 925), (965, 1015), (690, 1015), (690, 1110)], label="booked as", font=fonts["tiny"], label_at=0.58)
    poly_arrow(draw, [(1090, 925), (1090, 1015), (1470, 1015), (1470, 1085)], label="waitlist for slot", font=fonts["tiny"], label_at=0.58)
    arrow(draw, (1180, 1345), (980, 1345), label="promotion creates", font=fonts["tiny"])

    rounded_box(
        draw,
        [80, 1535, 1960, 1670],
        "Relationship note",
        [
            "Appointment.patient and WaitlistEntry.patient store patient ownership. doctor_profile fields store doctor ownership across schedules, slots, appointments, counters, and waitlists.",
        ],
        "#ffffff",
        "#64748b",
        "#e2e8f0",
        fonts,
    )
    save_diagram(image, path)


def database_table(draw, box, title, columns, fonts=None):
    fonts = fonts or diagram_fonts()
    x1, y1, x2, y2 = box
    draw.rectangle(box, fill="#ffffff", outline="#0f766e", width=3)
    draw.rectangle([x1, y1, x2, y1 + 42], fill="#ccfbf1", outline="#0f766e", width=2)
    draw.text(((x1 + x2) / 2, y1 + 22), title, font=fonts["box_title"], fill="#0f172a", anchor="mm")
    y = y1 + 55
    for column in columns:
        draw.text((x1 + 12, y), column, font=fonts["mono"], fill="#1e293b")
        y += 22


def draw_database_relationships(path):
    image, draw, fonts = new_canvas(2400, 1760, "MediSlot MySQL Entity Relationship Diagram")
    boxes = {
        "accounts_user": [60, 150, 560, 460],
        "doctors_doctorprofile": [760, 140, 1460, 520],
        "doctors_department": [1660, 150, 2220, 390],
        "appointments_doctorschedule": [60, 700, 690, 1045],
        "appointments_appointmentslot": [840, 700, 1480, 1075],
        "appointments_queuecounter": [1660, 710, 2260, 970],
        "appointments_appointment": [440, 1240, 1160, 1610],
        "appointments_waitlistentry": [1340, 1220, 2260, 1610],
    }
    database_table(draw, boxes["accounts_user"], "accounts_user", ["PK id", "username unique", "email unique", "password", "first_name, last_name", "role", "phone_number", "is_staff, is_superuser, is_active", "date_joined"], fonts)
    database_table(draw, boxes["doctors_department"], "doctors_department", ["PK id", "name unique", "description", "is_active", "created_at", "updated_at"], fonts)
    database_table(draw, boxes["doctors_doctorprofile"], "doctors_doctorprofile", ["PK id", "FK user_id -> accounts_user.id unique", "FK department_id -> doctors_department.id", "specialization", "license_number unique", "qualification", "experience_years", "consultation_fee", "average_consultation_minutes", "bio", "is_accepting_appointments", "created_at, updated_at"], fonts)
    database_table(draw, boxes["appointments_doctorschedule"], "appointments_doctorschedule", ["PK id", "FK doctor_profile_id", "weekday", "start_time", "end_time", "slot_duration_minutes", "buffer_minutes", "valid_from", "valid_to", "is_active", "UNIQUE doctor/week/window/from"], fonts)
    database_table(draw, boxes["appointments_appointmentslot"], "appointments_appointmentslot", ["PK id", "FK doctor_profile_id", "FK schedule_id nullable", "slot_date", "start_time", "end_time", "status", "created_at, updated_at", "UNIQUE doctor/date/start/end", "IDX doctor/date/status", "IDX slot_date/status"], fonts)
    database_table(draw, boxes["appointments_queuecounter"], "appointments_appointmentqueuecounter", ["PK id", "FK doctor_profile_id", "appointment_date", "last_token", "created_at, updated_at", "UNIQUE doctor/date", "IDX doctor/date"], fonts)
    database_table(draw, boxes["appointments_appointment"], "appointments_appointment", ["PK id", "appointment_reference unique", "FK patient_id -> accounts_user.id", "FK doctor_profile_id", "FK slot_id", "appointment_date", "queue_token", "status", "symptoms", "cancellation_reason", "booked_at, cancelled_at", "UNIQUE doctor/date/token"], fonts)
    database_table(draw, boxes["appointments_waitlistentry"], "appointments_waitlistentry", ["PK id", "FK patient_id -> accounts_user.id", "FK doctor_profile_id", "FK slot_id", "status", "symptoms", "FK promoted_appointment_id nullable", "joined_at, promoted_at, cancelled_at", "IDX slot/status", "IDX patient/status", "IDX doctor/status"], fonts)

    arrow(draw, (560, 285), (760, 285), label="user_id unique", font=fonts["tiny"])
    arrow(draw, (1660, 285), (1460, 285), label="department_id", font=fonts["tiny"])
    poly_arrow(draw, [(1000, 520), (1000, 610), (370, 610), (370, 700)], label="doctor_profile_id", font=fonts["tiny"], label_at=0.45)
    poly_arrow(draw, [(1120, 520), (1120, 700)], label="doctor_profile_id", font=fonts["tiny"], label_at=0.5)
    poly_arrow(draw, [(1320, 520), (1320, 610), (1960, 610), (1960, 710)], label="doctor/date counter", font=fonts["tiny"], label_at=0.5)
    arrow(draw, (690, 870), (840, 870), label="schedule_id", font=fonts["tiny"])
    poly_arrow(draw, [(1160, 1075), (1160, 1160), (800, 1160), (800, 1240)], label="slot_id", font=fonts["tiny"], label_at=0.58)
    poly_arrow(draw, [(1320, 1075), (1320, 1160), (1680, 1160), (1680, 1220)], label="slot_id", font=fonts["tiny"], label_at=0.58)
    arrow(draw, (1340, 1510), (1160, 1510), label="promoted_appointment_id", font=fonts["tiny"])

    rounded_box(
        draw,
        [60, 1635, 2260, 1725],
        "Additional foreign keys",
        [
            "Patient foreign keys point to accounts_user.id. Appointment and waitlist rows also store doctor_profile_id for direct doctor/date analytics.",
        ],
        "#ffffff",
        "#64748b",
        "#e2e8f0",
        fonts,
    )
    save_diagram(image, path)


def draw_booking_sequence(path):
    image, draw, fonts = new_canvas(1900, 1300, "Concurrency-Safe Appointment Booking Sequence")
    lifelines = [
        ("Patient", 190),
        ("DRF AppointmentViewSet", 520),
        ("Booking Service", 870),
        ("MySQL InnoDB", 1250),
        ("AppointmentSlot / Counter", 1620),
    ]
    top = 170
    bottom = 1150
    for title, x in lifelines:
        rounded_box(draw, [x - 140, top, x + 140, top + 70], title, [], "#ffffff", "#2563eb", "#dbeafe", fonts)
        draw.line([x, top + 70, x, bottom], fill="#94a3b8", width=3)

    messages = [
        (260, 190, 520, "POST /api/appointments/bookings/"),
        (350, 520, 520, "Token auth + serializer validation"),
        (440, 520, 870, "book_appointment(patient, slot_id)"),
        (535, 870, 1250, "BEGIN transaction.atomic()"),
        (630, 870, 1620, "SELECT slot FOR UPDATE"),
        (725, 1620, 870, "Locked current slot row"),
        (815, 870, 1620, "Check status == AVAILABLE"),
        (905, 870, 1620, "Lock/create queue counter row"),
        (995, 870, 1620, "INSERT appointment + UPDATE slot BOOKED"),
        (1085, 1250, 870, "COMMIT"),
        (1175, 870, 520, "Appointment reference + queue token"),
        (1225, 520, 190, "201 Created response"),
    ]
    for y, x1, x2, label in messages:
        if x2 >= x1:
            arrow(draw, (x1 + 120, y), (x2 - 120, y), label=label, font=fonts["tiny"], label_offset=(0, -28))
        else:
            arrow(draw, (x1 - 120, y), (x2 + 120, y), label=label, font=fonts["tiny"], label_offset=(0, -28))

    rounded_box(draw, [1120, 560, 1800, 705], "Critical Consistency Point", ["The slot row is locked before checking availability.", "A second request waits until the first transaction commits.", "After commit it sees BOOKED and fails safely."], "#fff7ed", "#c2410c", "#ffedd5", fonts)
    rounded_box(draw, [1115, 850, 1805, 970], "Queue Token Rule", ["One counter row exists per doctor and date.", "The row is locked before incrementing last_token.", "This prevents duplicate queue numbers."], "#f0fdf4", "#15803d", "#dcfce7", fonts)
    save_diagram(image, path)


def draw_deployment_flow(path):
    image, draw, fonts = new_canvas(2000, 1250, "MediSlot AWS Deployment Flow")
    rounded_box(draw, [80, 520, 360, 650], "API Client", ["Postman", "Future web/mobile UI", "HTTPS requests"], "#fff7ed", "#c2410c", "#ffedd5", fonts)

    draw.rounded_rectangle([470, 160, 1760, 1010], radius=26, fill="#f8fafc", outline="#475569", width=3)
    draw.text((1115, 195), "AWS VPC", font=fonts["section"], fill="#0f172a", anchor="mm")

    draw.rounded_rectangle([540, 260, 960, 880], radius=18, fill="#eef2ff", outline="#4338ca", width=3)
    draw.text((750, 295), "Public Subnet", font=fonts["box_title"], fill="#0f172a", anchor="mm")
    rounded_box(draw, [600, 360, 900, 505], "Application Load Balancer", ["Terminates HTTPS", "Health check: /api/health/", "Forwards to app SG"], "#ffffff", "#4338ca", "#e0e7ff", fonts)

    draw.rounded_rectangle([1050, 260, 1690, 880], radius=18, fill="#f0fdf4", outline="#15803d", width=3)
    draw.text((1370, 295), "Private Subnet", font=fonts["box_title"], fill="#0f172a", anchor="mm")
    rounded_box(draw, [1110, 350, 1380, 520], "EC2 / Elastic Beanstalk", ["Gunicorn", "Django REST API", "config.production_settings"], "#ffffff", "#15803d", "#dcfce7", fonts)
    rounded_box(draw, [1430, 350, 1645, 520], "RDS MySQL", ["InnoDB tables", "Backups", "Private access"], "#ffffff", "#0f766e", "#ccfbf1", fonts)
    rounded_box(draw, [1110, 640, 1380, 795], "CloudWatch", ["App logs", "Deployment logs", "Alarms"], "#ffffff", "#0369a1", "#e0f2fe", fonts)
    rounded_box(draw, [1430, 640, 1645, 795], "Secrets Manager", ["DB password", "Django secret key", "Allowed hosts"], "#ffffff", "#7c3aed", "#ede9fe", fonts)

    rounded_box(draw, [520, 965, 1710, 1115], "Security Group Rules", ["ALB allows inbound 443 from internet.", "Application server allows inbound only from ALB security group.", "RDS allows inbound 3306 only from application security group.", "Production DEBUG is false and secrets are read from environment variables."], "#ffffff", "#334155", "#e2e8f0", fonts)

    arrow(draw, (360, 585), (600, 435), label="HTTPS 443", font=fonts["tiny"])
    arrow(draw, (900, 435), (1110, 435), label="HTTP/Gunicorn", font=fonts["tiny"])
    arrow(draw, (1380, 435), (1430, 435), label="MySQL 3306", font=fonts["tiny"])
    arrow(draw, (1250, 520), (1250, 640), label="logs", font=fonts["tiny"])
    arrow(draw, (1510, 640), (1290, 520), label="env secrets", font=fonts["tiny"], label_offset=(0, -28))
    save_diagram(image, path)


def clean_inline(text):
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda match: f"{match.group(1)} ({match.group(2).strip('<>')})", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = text.replace("**", "")
    text = text.replace("*", "")
    return text


def paragraph(text, style="Normal"):
    align_by_style = {
        "CoverTitle": "center",
        "CoverSubtitle": "center",
        "Center": "center",
        "CenterBold": "center",
        "Heading1": "center",
        "CaptionBelow": "center",
        "Code": "left",
    }
    size_by_style = {
        "CoverTitle": 40,
        "CoverSubtitle": 32,
        "Heading1": 28,
        "Heading2": 26,
        "Heading3": 24,
        "Heading4": 24,
        "CaptionAbove": 22,
        "CaptionBelow": 22,
        "Note": 22,
        "Code": 20,
    }
    bold_styles = {
        "CoverTitle",
        "CoverSubtitle",
        "CenterBold",
        "Heading1",
        "Heading2",
        "Heading3",
        "Heading4",
        "CaptionAbove",
        "CaptionBelow",
    }
    font_name = "Courier New" if style == "Code" else "Times New Roman"
    align = align_by_style.get(style, "both" if style == "Normal" else None)
    size = size_by_style.get(style, 24)

    p_props = []
    if style != "Normal":
        p_props.append(f'<w:pStyle w:val="{style}"/>')
    if align:
        p_props.append(f'<w:jc w:val="{align}"/>')
    if style in {"Code", "CaptionAbove", "CaptionBelow", "Note"}:
        p_props.append('<w:spacing w:line="240" w:lineRule="auto" w:after="100"/>')
    else:
        p_props.append('<w:spacing w:line="360" w:lineRule="auto" w:after="120"/>')
    p_pr = f"<w:pPr>{''.join(p_props)}</w:pPr>"

    r_props = [
        f'<w:rFonts w:ascii="{font_name}" w:hAnsi="{font_name}"/>',
        f'<w:sz w:val="{size}"/>',
        '<w:color w:val="000000"/>',
    ]
    if style in bold_styles:
        r_props.append("<w:b/>")
    if style == "Note":
        r_props.append("<w:i/>")
    r_pr = f"<w:rPr>{''.join(r_props)}</w:rPr>"
    runs = []
    for index, part in enumerate(str(text).split("\n")):
        if index:
            runs.append(f"<w:r>{r_pr}<w:br/></w:r>")
        runs.append(
            f'<w:r>{r_pr}<w:t xml:space="preserve">{html.escape(part)}</w:t></w:r>'
        )
    return f'<w:p>{p_pr}{"".join(runs)}</w:p>'


def escape_preserving_breaks(text):
    return "<w:br/>".join(html.escape(part) for part in text.split("\n"))


def page_break():
    return '<w:p><w:r><w:br w:type="page"/></w:r></w:p>'


def toc_field():
    return (
        '<w:p><w:r><w:fldChar w:fldCharType="begin"/></w:r>'
        '<w:r><w:instrText xml:space="preserve">TOC \\o "1-3" \\h \\z \\u</w:instrText></w:r>'
        '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
        '<w:r><w:t>Right-click and update field to generate table of contents.</w:t></w:r>'
        '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>'
    )


def table_xml(rows, header=False):
    if not rows:
        return ""
    max_cols = max(len(row) for row in rows)
    normalized = [row + [""] * (max_cols - len(row)) for row in rows]
    grid = "".join('<w:gridCol w:w="3000"/>' for _ in range(max_cols))
    row_xml = []
    for r_index, row in enumerate(normalized):
        cells = []
        for cell in row:
            shade = '<w:shd w:fill="D9EAF7"/>' if header and r_index == 0 else ""
            bold = "<w:b/>" if header and r_index == 0 else ""
            cells.append(
                f'<w:tc><w:tcPr>{shade}<w:tcW w:w="3000" w:type="dxa"/></w:tcPr>'
                f'<w:p><w:r><w:rPr>{bold}</w:rPr><w:t xml:space="preserve">{html.escape(str(cell))}</w:t></w:r></w:p></w:tc>'
            )
        row_xml.append("<w:tr>" + "".join(cells) + "</w:tr>")

    return (
        '<w:tbl><w:tblPr><w:tblStyle w:val="TableGrid"/>'
        '<w:tblW w:w="0" w:type="auto"/>'
        '<w:tblBorders><w:top w:val="single" w:sz="6" w:space="0" w:color="8EA9DB"/>'
        '<w:left w:val="single" w:sz="6" w:space="0" w:color="8EA9DB"/>'
        '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="8EA9DB"/>'
        '<w:right w:val="single" w:sz="6" w:space="0" w:color="8EA9DB"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="B4C6E7"/>'
        '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="B4C6E7"/>'
        '</w:tblBorders></w:tblPr><w:tblGrid>'
        + grid
        + "</w:tblGrid>"
        + "".join(row_xml)
        + "</w:tbl>"
    )


def image_inline_xml(rel_id, image_path, doc_pr_id):
    with Image.open(image_path) as img:
        width_px, height_px = img.size
    max_width_emu = int(6.25 * 914400)
    ratio = height_px / width_px
    cx = max_width_emu
    cy = int(cx * ratio)
    return f'''
<w:p>
  <w:pPr><w:jc w:val="center"/></w:pPr>
  <w:r>
    <w:drawing>
      <wp:inline distT="0" distB="0" distL="0" distR="0" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">
        <wp:extent cx="{cx}" cy="{cy}"/>
        <wp:docPr id="{doc_pr_id}" name="{html.escape(image_path.stem)}"/>
        <a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
          <a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">
            <pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">
              <pic:nvPicPr><pic:cNvPr id="{doc_pr_id}" name="{html.escape(image_path.name)}"/><pic:cNvPicPr/></pic:nvPicPr>
              <pic:blipFill><a:blip r:embed="{rel_id}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>
              <pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>
            </pic:pic>
          </a:graphicData>
        </a:graphic>
      </wp:inline>
    </w:drawing>
  </w:r>
</w:p>'''


def document_template(body):
    section_properties = template_section_properties_xml()
    return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:wpc="http://schemas.microsoft.com/office/word/2010/wordprocessingCanvas"
    xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"
    xmlns:o="urn:schemas-microsoft-com:office:office"
    xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"
    xmlns:v="urn:schemas-microsoft-com:vml"
    xmlns:wp14="http://schemas.microsoft.com/office/word/2010/wordprocessingDrawing"
    xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
    xmlns:w10="urn:schemas-microsoft-com:office:word"
    xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml"
    xmlns:wpg="http://schemas.microsoft.com/office/word/2010/wordprocessingGroup"
    xmlns:wpi="http://schemas.microsoft.com/office/word/2010/wordprocessingInk"
    xmlns:wne="http://schemas.microsoft.com/office/word/2006/wordml"
    xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape"
    xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
    xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"
    mc:Ignorable="w14 wp14">
  <w:body>
    {body}
    {section_properties}
  </w:body>
</w:document>'''


def template_section_properties_xml():
    with zipfile.ZipFile(TEMPLATE_PATH) as docx:
        root = ET.fromstring(docx.read("word/document.xml"))
    namespaces = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    section_properties = root.xpath("//w:sectPr", namespaces=namespaces)[-1]
    return ET.tostring(section_properties, encoding="unicode")


def styles_xml():
    return '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:line="360" w:lineRule="auto" w:after="120"/><w:jc w:val="both"/></w:pPr><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz w:val="24"/><w:color w:val="000000"/></w:rPr></w:style>
  <w:style w:type="paragraph" w:styleId="CoverTitle"><w:name w:val="Cover Title"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:jc w:val="center"/><w:spacing w:after="360"/></w:pPr><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:b/><w:sz w:val="40"/></w:rPr></w:style>
  <w:style w:type="paragraph" w:styleId="CoverSubtitle"><w:name w:val="Cover Subtitle"/><w:basedOn w:val="Normal"/><w:pPr><w:jc w:val="center"/><w:spacing w:after="360"/></w:pPr><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:b/><w:sz w:val="32"/></w:rPr></w:style>
  <w:style w:type="paragraph" w:styleId="Center"><w:name w:val="Center"/><w:basedOn w:val="Normal"/><w:pPr><w:jc w:val="center"/></w:pPr></w:style>
  <w:style w:type="paragraph" w:styleId="CenterBold"><w:name w:val="Center Bold"/><w:basedOn w:val="Center"/><w:pPr><w:jc w:val="center"/></w:pPr><w:rPr><w:b/></w:rPr></w:style>
  <w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="Heading 1"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:jc w:val="center"/><w:spacing w:before="240" w:after="180"/></w:pPr><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:b/><w:sz w:val="28"/></w:rPr></w:style>
  <w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="Heading 2"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:before="180" w:after="120"/></w:pPr><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:b/><w:sz w:val="26"/></w:rPr></w:style>
  <w:style w:type="paragraph" w:styleId="Heading3"><w:name w:val="Heading 3"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:before="120" w:after="120"/></w:pPr><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:b/><w:sz w:val="24"/></w:rPr></w:style>
  <w:style w:type="paragraph" w:styleId="Heading4"><w:name w:val="Heading 4"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:before="120" w:after="120"/></w:pPr><w:rPr><w:b/></w:rPr></w:style>
  <w:style w:type="paragraph" w:styleId="Bullet"><w:name w:val="Bullet"/><w:basedOn w:val="Normal"/><w:pPr><w:ind w:left="360" w:hanging="180"/><w:spacing w:line="360" w:lineRule="auto"/></w:pPr></w:style>
  <w:style w:type="paragraph" w:styleId="Numbered"><w:name w:val="Numbered"/><w:basedOn w:val="Normal"/><w:pPr><w:ind w:left="360"/><w:spacing w:line="360" w:lineRule="auto"/></w:pPr></w:style>
  <w:style w:type="paragraph" w:styleId="Code"><w:name w:val="Code"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:line="240" w:lineRule="auto" w:after="120"/><w:jc w:val="left"/></w:pPr><w:rPr><w:rFonts w:ascii="Courier New" w:hAnsi="Courier New"/><w:sz w:val="20"/></w:rPr></w:style>
  <w:style w:type="paragraph" w:styleId="CaptionAbove"><w:name w:val="Caption Above"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:before="120" w:after="80"/></w:pPr><w:rPr><w:b/><w:sz w:val="22"/></w:rPr></w:style>
  <w:style w:type="paragraph" w:styleId="CaptionBelow"><w:name w:val="Caption Below"/><w:basedOn w:val="Normal"/><w:pPr><w:jc w:val="center"/><w:spacing w:before="80" w:after="160"/></w:pPr><w:rPr><w:b/><w:sz w:val="22"/></w:rPr></w:style>
  <w:style w:type="paragraph" w:styleId="Note"><w:name w:val="Note"/><w:basedOn w:val="Normal"/><w:rPr><w:i/><w:sz w:val="22"/></w:rPr></w:style>
</w:styles>'''


def content_types_xml():
    return '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Default Extension="png" ContentType="image/png"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
</Types>'''


def package_rels_xml():
    return '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>'''


def write_template_based_docx(output_path, document_xml, relationships, media_files):
    if not TEMPLATE_PATH.exists():
        raise FileNotFoundError(f"Template not found: {TEMPLATE_PATH}")

    replacements = {
        "word/document.xml",
        "word/_rels/document.xml.rels",
        "word/styles.xml",
    }

    with zipfile.ZipFile(TEMPLATE_PATH, "r") as template_docx:
        with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as output_docx:
            for item in template_docx.infolist():
                if item.filename in replacements:
                    continue
                output_docx.writestr(item, template_docx.read(item.filename))

            output_docx.writestr("word/document.xml", document_xml)
            output_docx.writestr("word/styles.xml", merged_styles_xml())
            output_docx.writestr("word/_rels/document.xml.rels", document_rels_xml(relationships))

            written_media = set()
            for media in media_files:
                archive_name = f"word/media/{media.name}"
                if archive_name not in written_media:
                    output_docx.write(media, archive_name)
                    written_media.add(archive_name)


def merged_styles_xml():
    namespaces = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    with zipfile.ZipFile(TEMPLATE_PATH) as docx:
        template_root = ET.fromstring(docx.read("word/styles.xml"))

    custom_root = ET.fromstring(styles_xml().encode("utf-8"))
    existing_style_ids = {
        style.get("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}styleId")
        for style in template_root.xpath("//w:style", namespaces=namespaces)
    }

    for style in custom_root.xpath("//w:style", namespaces=namespaces):
        style_id = style.get("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}styleId")
        if style_id and style_id not in existing_style_ids:
            template_root.append(style)
            existing_style_ids.add(style_id)

    return ET.tostring(
        template_root,
        xml_declaration=True,
        encoding="UTF-8",
        standalone=True,
    )


def document_rels_xml(relationships):
    with zipfile.ZipFile(TEMPLATE_PATH) as docx:
        root = ET.fromstring(docx.read("word/_rels/document.xml.rels"))

    package_ns = "http://schemas.openxmlformats.org/package/2006/relationships"
    existing_ids = {rel.get("Id") for rel in root}

    for rel_id, rel_type, target in relationships:
        if rel_type == "image":
            if rel_id in existing_ids:
                continue
            ET.SubElement(
                root,
                f"{{{package_ns}}}Relationship",
                Id=rel_id,
                Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image",
                Target=target,
            )
            existing_ids.add(rel_id)

    return ET.tostring(
        root,
        xml_declaration=True,
        encoding="UTF-8",
        standalone=True,
    )


def latex_escape(text):
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(replacements.get(ch, ch) for ch in text)


def latex_table(rows, caption):
    if not rows:
        return ""
    cols = len(rows[0])
    spec = "|".join(["p{0.28\\textwidth}"] * cols)
    lines = [
        f"\\begin{{longtable}}{{|{spec}|}}",
        f"\\caption*{{Table {caption.number}: {latex_escape(caption.title)}}}\\\\",
        "\\hline",
    ]
    for index, row in enumerate(rows):
        escaped = [latex_escape(cell) for cell in row]
        lines.append(" & ".join(escaped) + r" \\")
        lines.append("\\hline")
    lines.append("\\end{longtable}")
    return "\n".join(lines)


def latex_template(body, table_captions, figure_captions):
    tables = "\n".join(f"{c.number} & {latex_escape(c.title)} & Update \\\\" for c in table_captions)
    figures = "\n".join(f"{c.number} & {latex_escape(c.title)} & Update \\\\" for c in figure_captions)
    return textwrap.dedent(
        f"""
        \\documentclass[12pt,a4paper]{{report}}
        \\usepackage[margin=1in,left=1.25in,right=1.25in]{{geometry}}
        \\usepackage{{times}}
        \\usepackage{{setspace}}
        \\usepackage{{longtable}}
        \\usepackage{{array}}
        \\usepackage{{graphicx}}
        \\usepackage{{float}}
        \\usepackage{{hyperref}}
        \\usepackage{{xcolor}}
        \\setstretch{{1.5}}
        \\hypersetup{{colorlinks=true, linkcolor=black, urlcolor=blue}}

        \\begin{{document}}
        \\begin{{titlepage}}
        \\centering
        {{\\Large\\bfseries Applied Software Project Report\\par}}
        \\vspace{{1cm}}
        {{\\Large\\bfseries MediSlot: Smart Healthcare Appointment, Queue, and Waitlist Management Backend\\par}}
        \\vspace{{1cm}}
        By\\\\[0.5cm]
        {{\\bfseries \\textless Full Name of the Student\\textgreater\\par}}
        \\vspace{{1cm}}
        A Master's Project Report submitted to Scaler Neovarsity - Woolf in partial fulfillment of the requirements for the degree of Master of Science in Computer Science
        \\vfill
        Scaler Mentee Email ID: \\textless Registered Scaler Email ID\\textgreater\\\\
        Thesis Supervisor: Naman Bhalla\\\\
        Date of Submission: \\textless DD/MM/YYYY\\textgreater
        \\end{{titlepage}}

        \\chapter*{{Certification}}
        I confirm that I have overseen / reviewed this applied project and, in my judgment, it adheres to the appropriate standards of academic presentation. I believe it satisfactorily meets the criteria, in terms of both quality and breadth, to serve as an applied project report for the attainment of Master of Science in Computer Science degree.

        \\vspace{{1cm}}
        Naman Bhalla\\\\
        ...............................\\\\
        Project Guide / Supervisor

        \\chapter*{{Declaration}}
        I confirm that this project report, submitted to fulfill the requirements for the Master of Science in Computer Science degree, completed by me from \\textless Project Module start date\\textgreater\\ to \\textless Module end date\\textgreater, is the result of my own individual endeavor. The project has been made on my own under the guidance of my supervisor with proper acknowledgement and without plagiarism. Any contributions from external sources or individuals, including the use of AI tools, are appropriately acknowledged through citation.

        \\vspace{{1cm}}
        \\textless Full Name of the Candidate\\textgreater\\\\
        \\textless Signature of the Candidate\\textgreater \\hfill Date: \\textless DD Month YYYY\\textgreater

        \\chapter*{{Acknowledgment}}
        I would like to express my sincere gratitude to Scaler Neovarsity, Woolf, my instructors, mentors, and project supervisor for their guidance throughout the program. I am also thankful to my family and peers for their support and encouragement during the development of this applied backend project.

        \\tableofcontents

        \\chapter*{{List of Tables}}
        \\begin{{longtable}}{{|p{{0.2\\textwidth}}|p{{0.6\\textwidth}}|p{{0.15\\textwidth}}|}}
        \\hline
        Table No. & Title & Page No.\\\\
        \\hline
        {tables}
        \\hline
        \\end{{longtable}}

        \\chapter*{{List of Figures}}
        \\begin{{longtable}}{{|p{{0.2\\textwidth}}|p{{0.6\\textwidth}}|p{{0.15\\textwidth}}|}}
        \\hline
        Figure No. & Title & Page No.\\\\
        \\hline
        {figures}
        \\hline
        \\end{{longtable}}

        {body}

        \\end{{document}}
        """
    ).strip()


if __name__ == "__main__":
    ReportBuilder().build()
