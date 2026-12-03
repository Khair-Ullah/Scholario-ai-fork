from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Template

TEMPLATES = [
    {
        "slug": "statement-of-purpose-masters",
        "title": "Statement of Purpose · Master's",
        "category": "Essays",
        "description": "A focused statement connecting your preparation, academic interests, and plans after graduation.",
        "body_html": "<h2>Statement of Purpose</h2><p>My name is {{full_name}}, and I am applying to the {{program}} at {{university}}. My academic background in {{academic_background}} has prepared me to pursue advanced study in {{field}}.</p><p>My interest began when {{turning_point}}. Through {{project_or_experience}}, I learned {{lesson}} and became especially interested in {{academic_interest}}. I now hope to strengthen this foundation through rigorous graduate study.</p><p>The {{program}} is a strong fit because {{program_fit}}. I am particularly interested in {{course_or_faculty}}, and I would contribute {{contribution}} to the learning community.</p><p>After graduation, I plan to {{career_goal}}. This degree will help me build the knowledge and practical experience needed to {{long_term_impact}}. I would bring curiosity, persistence, and a clear sense of purpose to the program.</p><p>Thank you for considering my application.</p><p>Sincerely,<br>{{full_name}}</p>",
        "fields_json": [
            {"key": "full_name", "label": "Full name", "type": "text", "required": True},
            {"key": "program", "label": "Program", "type": "text", "required": True},
            {"key": "university", "label": "University", "type": "text", "required": True},
            {"key": "academic_background", "label": "Academic background", "type": "textarea", "required": True},
            {"key": "field", "label": "Field of study", "type": "text", "required": True},
            {"key": "turning_point", "label": "What sparked your interest?", "type": "textarea", "required": True},
            {
                "key": "project_or_experience",
                "label": "Relevant project or experience",
                "type": "textarea",
                "required": True,
            },
            {"key": "academic_interest", "label": "Academic interest", "type": "text", "required": True},
            {"key": "program_fit", "label": "Why this program?", "type": "textarea", "required": True},
            {"key": "course_or_faculty", "label": "Relevant course or faculty", "type": "text", "required": False},
            {"key": "contribution", "label": "What will you contribute?", "type": "textarea", "required": True},
            {"key": "career_goal", "label": "Career goal", "type": "textarea", "required": True},
            {"key": "long_term_impact", "label": "Long-term impact", "type": "textarea", "required": True},
        ],
        "recommended_word_range": [500, 800],
        "tips": [
            "Use one specific example to support each important claim.",
            "Name courses or research that genuinely connect to your goals.",
            "Do not repeat your CV line by line.",
        ],
    },
    {
        "slug": "statement-of-purpose-phd",
        "title": "Statement of Purpose · PhD",
        "category": "Research",
        "description": "Explain your research preparation, question, methods, supervisor fit, and scholarly direction.",
        "body_html": "<h2>Research Statement</h2><p>I am {{full_name}}, an applicant to the PhD program in {{field}} at {{university}}. My preparation in {{academic_background}} has led me to investigate {{research_area}}.</p><p>My interest developed through {{research_experience}}. In that work, I {{specific_contribution}} using {{methods_or_tools}}. The experience raised a question I now hope to examine: {{research_question}}.</p><p>At doctoral level, I would explore this question through {{proposed_approach}}. The work matters because {{research_significance}}, and I recognize that the scope and methods should be refined with faculty guidance.</p><p>{{university}} is a compelling setting because {{supervisor_or_lab_fit}}. I would value the opportunity to learn from this community and contribute my experience in {{skills}}.</p><p>My longer-term goal is to {{career_goal}}. Doctoral training will help me develop as a careful, collaborative researcher who can {{future_contribution}}.</p><p>Sincerely,<br>{{full_name}}</p>",
        "fields_json": [
            {"key": "full_name", "label": "Full name", "type": "text", "required": True},
            {"key": "field", "label": "Field", "type": "text", "required": True},
            {"key": "university", "label": "University", "type": "text", "required": True},
            {"key": "academic_background", "label": "Academic preparation", "type": "textarea", "required": True},
            {"key": "research_area", "label": "Research area", "type": "text", "required": True},
            {"key": "research_experience", "label": "Research experience", "type": "textarea", "required": True},
            {"key": "specific_contribution", "label": "Your contribution", "type": "textarea", "required": True},
            {"key": "methods_or_tools", "label": "Methods or tools", "type": "text", "required": True},
            {"key": "research_question", "label": "Research question", "type": "textarea", "required": True},
            {"key": "proposed_approach", "label": "Proposed approach", "type": "textarea", "required": True},
            {"key": "research_significance", "label": "Why the work matters", "type": "textarea", "required": True},
            {"key": "supervisor_or_lab_fit", "label": "Faculty or lab fit", "type": "textarea", "required": True},
            {"key": "skills", "label": "Research skills", "type": "text", "required": True},
            {"key": "career_goal", "label": "Career goal", "type": "textarea", "required": True},
            {"key": "future_contribution", "label": "Future contribution", "type": "textarea", "required": True},
        ],
        "recommended_word_range": [700, 1000],
        "tips": [
            "Keep the proposed question narrow enough to investigate.",
            "Show what you did in research, not only what the team did.",
            "Treat supervisor fit as evidence of alignment, not flattery.",
        ],
    },
    {
        "slug": "scholarship-motivation-letter",
        "title": "Scholarship Motivation Letter",
        "category": "Letters",
        "description": "Connect your goals, preparation, and the scholarship's purpose in a concise formal letter.",
        "body_html": "<p>{{date}}</p><p>Dear {{selection_committee}},</p><p>I am applying for the {{scholarship_name}} to support my study in {{program}} at {{university}}. My academic path in {{field}} has prepared me to take this next step.</p><p>One experience that reflects my commitment is {{achievement}}. I was responsible for {{your_role}}, and the experience taught me {{lesson}}. It strengthened my ability to {{skill}} and clarified how I hope to use my education.</p><p>This scholarship is important to me because {{funding_context}}. Its focus on {{scholarship_mission}} aligns with my goal to {{career_goal}}. I plan to use the knowledge gained to {{community_contribution}}.</p><p>I would bring diligence, openness to learning, and a collaborative outlook to the program. Thank you for considering my application.</p><p>Respectfully,<br>{{full_name}}<br>{{email}}</p>",
        "fields_json": [
            {"key": "date", "label": "Date", "type": "text", "required": True},
            {"key": "selection_committee", "label": "Committee or office", "type": "text", "required": True},
            {"key": "scholarship_name", "label": "Scholarship", "type": "text", "required": True},
            {"key": "program", "label": "Program", "type": "text", "required": True},
            {"key": "university", "label": "University", "type": "text", "required": True},
            {"key": "field", "label": "Field", "type": "text", "required": True},
            {"key": "achievement", "label": "Relevant achievement", "type": "textarea", "required": True},
            {"key": "your_role", "label": "Your role", "type": "textarea", "required": True},
            {"key": "lesson", "label": "What you learned", "type": "textarea", "required": True},
            {"key": "skill", "label": "Skill developed", "type": "text", "required": True},
            {"key": "funding_context", "label": "Why support matters", "type": "textarea", "required": True},
            {"key": "scholarship_mission", "label": "Scholarship purpose", "type": "text", "required": True},
            {"key": "career_goal", "label": "Career goal", "type": "textarea", "required": True},
            {"key": "community_contribution", "label": "Planned contribution", "type": "textarea", "required": True},
            {"key": "full_name", "label": "Full name", "type": "text", "required": True},
            {"key": "email", "label": "Email", "type": "text", "required": True},
        ],
        "recommended_word_range": [350, 600],
        "tips": [
            "Follow the scholarship's stated selection criteria.",
            "Explain your need without overstating or inventing circumstances.",
            "Use a clear, respectful formal tone.",
        ],
    },
    {
        "slug": "cold-email-professor",
        "title": "Cold Email to a Professor",
        "category": "Emails",
        "description": "A short, specific first message about research fit and possible supervision.",
        "body_html": "<p>Subject: Prospective PhD applicant — {{research_topic}}</p><p>Dear Professor {{professor_name}},</p><p>My name is {{full_name}}, and I am preparing an application to the {{program}} at {{university}}. I read your work on {{specific_publication_or_project}} and was especially interested in {{specific_connection}}.</p><p>My background is in {{academic_background}}. In {{research_experience}}, I worked on {{your_contribution}}, using {{methods}}. I hope to pursue doctoral research on {{research_interest}}, which appears closely related to {{professor_work}}.</p><p>Would you be available to discuss whether my interests may fit your group and whether you expect to consider new students for {{intake}}? I have attached my CV for context. I would be glad to send a brief research summary if useful.</p><p>Thank you for your time.</p><p>Best regards,<br>{{full_name}}<br>{{email}}<br>{{website_or_profile}}</p>",
        "fields_json": [
            {"key": "research_topic", "label": "Research topic", "type": "text", "required": True},
            {"key": "professor_name", "label": "Professor name", "type": "text", "required": True},
            {"key": "full_name", "label": "Full name", "type": "text", "required": True},
            {"key": "program", "label": "Program", "type": "text", "required": True},
            {"key": "university", "label": "University", "type": "text", "required": True},
            {
                "key": "specific_publication_or_project",
                "label": "Their publication or project",
                "type": "text",
                "required": True,
            },
            {"key": "specific_connection", "label": "What connected with you?", "type": "textarea", "required": True},
            {"key": "academic_background", "label": "Academic background", "type": "text", "required": True},
            {"key": "research_experience", "label": "Research experience", "type": "text", "required": True},
            {"key": "your_contribution", "label": "Your contribution", "type": "textarea", "required": True},
            {"key": "methods", "label": "Methods", "type": "text", "required": True},
            {"key": "research_interest", "label": "Research interest", "type": "textarea", "required": True},
            {"key": "professor_work", "label": "Related faculty work", "type": "text", "required": True},
            {"key": "intake", "label": "Intake", "type": "text", "required": True},
            {"key": "email", "label": "Email", "type": "text", "required": True},
            {"key": "website_or_profile", "label": "Website or profile", "type": "text", "required": False},
        ],
        "recommended_word_range": [150, 250],
        "tips": [
            "Refer to one specific piece of the professor's work.",
            "Keep the first message brief and attach only requested materials.",
            "Do not ask for guaranteed admission or funding.",
        ],
    },
    {
        "slug": "recommendation-request-email",
        "title": "Recommendation Request Email",
        "category": "Emails",
        "description": "Help a recommender decide with context, timing, and organized materials.",
        "body_html": "<p>Subject: Recommendation request for {{program_or_scholarship}}</p><p>Dear {{recommender_name}},</p><p>I hope you are well. I am applying to {{program_or_scholarship}}, with a deadline of {{deadline}}. I valued your guidance when I {{shared_context}}, and I wondered whether you would feel comfortable writing a detailed recommendation on my behalf.</p><p>The opportunity focuses on {{selection_focus}}, and I hope you could speak to my work in {{specific_course_or_project}}, particularly {{evidence}}. I have attached my CV, transcript, and a short summary of my goals to make the process easier.</p><p>Please let me know if the timing is not convenient or if you would like any additional information. If you are able to recommend me, I can send the submission link and all requirements right away.</p><p>Thank you for considering my request and for your support.</p><p>Best regards,<br>{{full_name}}</p>",
        "fields_json": [
            {"key": "recommender_name", "label": "Recommender name", "type": "text", "required": True},
            {"key": "program_or_scholarship", "label": "Program or scholarship", "type": "text", "required": True},
            {"key": "deadline", "label": "Deadline", "type": "text", "required": True},
            {"key": "shared_context", "label": "How you worked together", "type": "textarea", "required": True},
            {"key": "selection_focus", "label": "Selection focus", "type": "text", "required": True},
            {"key": "specific_course_or_project", "label": "Course or project", "type": "text", "required": True},
            {"key": "evidence", "label": "Specific evidence", "type": "textarea", "required": True},
            {"key": "full_name", "label": "Your name", "type": "text", "required": True},
        ],
        "recommended_word_range": [150, 250],
        "tips": [
            "Ask well before the deadline.",
            "Give the recommender a clear way to decline.",
            "Send organized context and a gentle reminder only if appropriate.",
        ],
    },
    {
        "slug": "academic-cv",
        "title": "Academic CV",
        "category": "CV",
        "description": "A clean structure for education, research, publications, awards, and academic service.",
        "body_html": "<h2>{{full_name}}</h2><p>{{email}} · {{phone}} · {{city_country}} · {{website_or_profile}}</p><h3>Education</h3><p><strong>{{degree_and_field}}</strong>, {{institution}} — {{dates}}<br>{{thesis_or_focus}}</p><h3>Research Experience</h3><p><strong>{{role}}</strong>, {{organization}} — {{dates}}<br>{{research_contribution}}<br>{{methods_and_tools}}</p><h3>Selected Projects</h3><p><strong>{{project_title}}</strong> — {{project_dates}}<br>{{project_summary}}</p><h3>Publications & Presentations</h3><p>{{publications}}</p><h3>Awards & Scholarships</h3><p>{{awards}}</p><h3>Teaching & Service</h3><p>{{teaching_service}}</p><h3>Skills</h3><p>{{skills}}</p><h3>References</h3><p>Available upon request, or list referees here with their permission.</p>",
        "fields_json": [
            {"key": "full_name", "label": "Full name", "type": "text", "required": True},
            {"key": "email", "label": "Email", "type": "text", "required": True},
            {"key": "phone", "label": "Phone", "type": "text", "required": False},
            {"key": "city_country", "label": "City and country", "type": "text", "required": True},
            {"key": "website_or_profile", "label": "Website or profile", "type": "text", "required": False},
            {"key": "degree_and_field", "label": "Degree and field", "type": "text", "required": True},
            {"key": "institution", "label": "Institution", "type": "text", "required": True},
            {"key": "dates", "label": "Dates", "type": "text", "required": True},
            {"key": "thesis_or_focus", "label": "Thesis or focus", "type": "textarea", "required": True},
            {"key": "role", "label": "Research role", "type": "text", "required": True},
            {"key": "organization", "label": "Organization", "type": "text", "required": True},
            {"key": "research_contribution", "label": "Research contribution", "type": "textarea", "required": True},
            {"key": "methods_and_tools", "label": "Methods and tools", "type": "text", "required": True},
            {"key": "project_title", "label": "Project title", "type": "text", "required": False},
            {"key": "project_dates", "label": "Project dates", "type": "text", "required": False},
            {"key": "project_summary", "label": "Project summary", "type": "textarea", "required": False},
            {"key": "publications", "label": "Publications", "type": "textarea", "required": False},
            {"key": "awards", "label": "Awards", "type": "textarea", "required": False},
            {"key": "teaching_service", "label": "Teaching and service", "type": "textarea", "required": False},
            {"key": "skills", "label": "Skills", "type": "text", "required": True},
        ],
        "recommended_word_range": [0, 0],
        "tips": [
            "Use reverse chronological order within each section.",
            "Use action verbs and specific contributions.",
            "Include only accurate, verifiable achievements.",
        ],
    },
    {
        "slug": "research-proposal-outline",
        "title": "Research Proposal Outline",
        "category": "Research",
        "description": "A concise framework for a question, rationale, methods, feasibility, and timeline.",
        "body_html": "<h2>{{proposal_title}}</h2><p><strong>Applicant:</strong> {{full_name}} · <strong>Field:</strong> {{field}}</p><h3>Background and rationale</h3><p>{{background}} The gap this project addresses is {{research_gap}}.</p><h3>Research question</h3><p>{{research_question}}</p><h3>Aims</h3><p>{{aims}}</p><h3>Methods</h3><p>{{methods}} Data or materials will come from {{sources}}, and I will analyze them using {{analysis_plan}}.</p><h3>Feasibility and ethics</h3><p>{{feasibility}} Potential ethical considerations include {{ethics}}.</p><h3>Expected contribution</h3><p>{{contribution}}</p><h3>Provisional timeline</h3><p>{{timeline}}</p><h3>Selected references</h3><p>{{references}}</p>",
        "fields_json": [
            {"key": "proposal_title", "label": "Working title", "type": "text", "required": True},
            {"key": "full_name", "label": "Full name", "type": "text", "required": True},
            {"key": "field", "label": "Field", "type": "text", "required": True},
            {"key": "background", "label": "Background", "type": "textarea", "required": True},
            {"key": "research_gap", "label": "Research gap", "type": "textarea", "required": True},
            {"key": "research_question", "label": "Question", "type": "textarea", "required": True},
            {"key": "aims", "label": "Aims", "type": "textarea", "required": True},
            {"key": "methods", "label": "Methods", "type": "textarea", "required": True},
            {"key": "sources", "label": "Sources or data", "type": "text", "required": True},
            {"key": "analysis_plan", "label": "Analysis plan", "type": "textarea", "required": True},
            {"key": "feasibility", "label": "Feasibility", "type": "textarea", "required": True},
            {"key": "ethics", "label": "Ethics", "type": "textarea", "required": True},
            {"key": "contribution", "label": "Contribution", "type": "textarea", "required": True},
            {"key": "timeline", "label": "Timeline", "type": "textarea", "required": True},
            {"key": "references", "label": "Selected references", "type": "textarea", "required": False},
        ],
        "recommended_word_range": [700, 1200],
        "tips": [
            "Align each method with a specific research question.",
            "Name scope limits and feasibility constraints.",
            "Check the program's own proposal length and citation rules.",
        ],
    },
    {
        "slug": "visa-study-plan",
        "title": "Visa Study Plan Letter",
        "category": "Visa",
        "description": "A formal, print-ready study plan covering your purpose, academic fit, funding, and ties after study.",
        "body_html": (
            "<p>{{date}}</p>"
            "<p><strong>To:</strong><br>{{embassy_or_consulate}}</p>"
            "<p><strong>Subject: Study Plan and Statement of Purpose — {{program}} at {{university}}</strong></p>"
            "<p>Dear Visa Officer,</p>"
            "<p>My name is {{full_name}}, a citizen of {{citizenship}}. I have been admitted to the {{program}} at "
            "{{university}} in {{destination_country}}, commencing {{start_date}} for {{program_duration}}. The "
            "purpose of this letter is to explain my academic intentions, financial preparation, and plans after "
            "graduation.</p>"
            "<p>I completed {{previous_study}}, where I developed {{relevant_skills}}. {{professional_background}} "
            "This background has prepared me for the academic demands of the {{program}} and connects directly to "
            "the knowledge and skills I aim to build.</p>"
            "<p>I have chosen the {{program}} at {{university}} because {{program_fit}}. The curriculum, teaching, "
            "and resources at the institution align with my academic interests and long-term career objectives.</p>"
            "<p>My tuition fees and living expenses will be funded by {{funding_sources}}. To demonstrate that "
            "sufficient and genuine funds are available for the full duration of my studies, I have attached "
            "{{financial_documents}}.</p>"
            "<p>After completing the programme, I intend to {{career_plan}}. I plan to return to {{home_country}}, "
            "where I have {{home_country_ties}}, and to use the knowledge and skills I gain to "
            "{{home_country_plan}}.</p>"
            "<p>I confirm that the information in this letter is true and complete, and I will comply with all "
            "applicable visa conditions and reporting requirements. Thank you for considering my application. I "
            "would be glad to provide any additional documentation you may require.</p>"
            "<p>Sincerely,</p>"
            "<p><br>{{full_name}}<br>{{phone_number}}<br>{{email_address}}</p>"
        ),
        "fields_json": [
            {"key": "full_name", "label": "Full name", "type": "text", "required": True},
            {
                "key": "citizenship",
                "label": "Nationality / citizenship",
                "type": "text",
                "required": True,
                "hint": "Example: Pakistani",
            },
            {"key": "date", "label": "Letter date", "type": "text", "required": True, "hint": "Example: 1 December 2026"},
            {
                "key": "embassy_or_consulate",
                "label": "Embassy or consulate",
                "type": "textarea",
                "required": True,
                "hint": "Office name and full address from your visa application",
            },
            {"key": "program", "label": "Programme", "type": "text", "required": True},
            {"key": "university", "label": "Institution", "type": "text", "required": True},
            {
                "key": "destination_country",
                "label": "Destination country",
                "type": "text",
                "required": True,
                "hint": "Country where you will study",
            },
            {"key": "start_date", "label": "Start date", "type": "text", "required": True, "hint": "Example: September 2027"},
            {
                "key": "program_duration",
                "label": "Programme duration",
                "type": "text",
                "required": True,
                "hint": "Example: 2 years, full-time",
            },
            {"key": "previous_study", "label": "Previous degree", "type": "text", "required": True},
            {
                "key": "relevant_skills",
                "label": "Relevant skills and experience",
                "type": "textarea",
                "required": True,
                "hint": "Knowledge, projects, or work that relates to the new programme",
            },
            {
                "key": "professional_background",
                "label": "Professional background",
                "type": "textarea",
                "required": True,
                "hint": "One or two sentences connecting your experience to the programme",
            },
            {
                "key": "program_fit",
                "label": "Why this course and university?",
                "type": "textarea",
                "required": True,
                "hint": "Curriculum, faculty, facilities, or research that genuinely fit your goals",
            },
            {
                "key": "funding_sources",
                "label": "Who is funding your studies?",
                "type": "textarea",
                "required": True,
                "hint": "For example: family sponsorship covering tuition and living costs",
            },
            {
                "key": "financial_documents",
                "label": "Supporting financial documents",
                "type": "textarea",
                "required": True,
                "hint": "Example: bank statements, sponsor letter, scholarship award, or education loan",
            },
            {"key": "career_plan", "label": "Career plan after graduation", "type": "textarea", "required": True},
            {
                "key": "home_country",
                "label": "Home country",
                "type": "text",
                "required": True,
                "hint": "Country you intend to return to",
            },
            {
                "key": "home_country_ties",
                "label": "Ties to your home country",
                "type": "textarea",
                "required": True,
                "hint": "Family, property, employment, or other long-term ties",
            },
            {
                "key": "home_country_plan",
                "label": "Plans after returning home",
                "type": "textarea",
                "required": True,
                "hint": "How the degree connects to your future in your home country",
            },
            {"key": "phone_number", "label": "Phone number", "type": "text", "required": True},
            {"key": "email_address", "label": "Email address", "type": "text", "required": True},
        ],
        "recommended_word_range": [550, 750],
        "tips": [
            "Keep names, dates, tuition, and funding consistent with your admission and financial documents.",
            "Use the exact document checklist and format required by the relevant visa authority.",
            "Write in a factual, formal tone and do not claim that a visa outcome is guaranteed.",
            "Export the finished letter as a PDF and check that it fits cleanly on A4 paper.",
        ],
    },
]


def seed_templates(session: Session) -> dict[str, int]:
    inserted = 0
    updated = 0
    for index, data in enumerate(TEMPLATES):
        template = session.scalar(select(Template).where(Template.slug == data["slug"]))
        if template is None:
            template = Template(**data, sort_order=index)
            session.add(template)
            inserted += 1
        else:
            for key, value in data.items():
                setattr(template, key, value)
            template.sort_order = index
            updated += 1
    session.commit()
    return {"inserted": inserted, "updated": updated}
