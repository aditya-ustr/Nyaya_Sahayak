"""Drafting templates for the Advocate Co-Pilot and citizen self-help drafts.

Fields never ask for ID numbers (Aadhaar, PAN, passport, licence, card):
drafts use placeholders for any identity proof instead.
"""

from __future__ import annotations

from typing import Any

_PARTY = [
    {"id": "sender", "label": "Your name and address", "type": "textarea", "required": True},
    {"id": "recipient", "label": "Recipient's name and address", "type": "textarea", "required": True},
]

TEMPLATES: list[dict[str, Any]] = [
    {
        "id": "legal_notice",
        "label": "Legal notice (general)",
        "audience": ["citizen", "advocate"],
        "description": "Formal pre-litigation notice demanding payment, performance or remedy within a deadline.",
        "search": "legal notice demand breach of contract recovery",
        "guidance": "Use the customary 'Under instructions from and on behalf of my client' style when sent by an advocate, otherwise first person. Give a clear deadline (usually 15 days) and state the consequences.",
        "fields": _PARTY + [
            {"id": "facts", "label": "What happened (dates, amounts, agreement)", "type": "textarea", "required": True},
            {"id": "demand", "label": "What you demand", "type": "textarea", "required": True},
            {"id": "deadline", "label": "Deadline to comply (e.g. 15 days)", "type": "text"},
        ],
    },
    {
        "id": "cheque_bounce_notice",
        "label": "Cheque bounce demand notice (NI Act s.138)",
        "audience": ["citizen", "advocate"],
        "description": "Statutory notice to the drawer within 30 days of the bank's return memo, giving 15 days to pay.",
        "search": "dishonour of cheque notice section 138 negotiable instruments",
        "guidance": "Must mention cheque number, date, amount, bank, date of return memo and reason, and demand payment within 15 days of receipt of notice.",
        "fields": _PARTY + [
            {"id": "cheque", "label": "Cheque details (number, date, amount, bank)", "type": "textarea", "required": True},
            {"id": "debt", "label": "Debt or liability the cheque was given for", "type": "textarea", "required": True},
            {"id": "memo", "label": "Return memo date and reason (e.g. funds insufficient)", "type": "text", "required": True},
        ],
    },
    {
        "id": "police_complaint",
        "label": "Complaint to police (request to register FIR)",
        "audience": ["citizen", "advocate"],
        "description": "Written information of a cognizable offence to the Station House Officer under BNSS s.173.",
        "search": "information in cognizable cases FIR registration zero FIR",
        "guidance": "Address to the SHO of the police station. Narrate facts chronologically, name accused if known, list witnesses and evidence, and request registration of an FIR and a free copy (BNSS 173(2)).",
        "fields": [
            {"id": "sender", "label": "Your name and address", "type": "textarea", "required": True},
            {"id": "police_station", "label": "Police station", "type": "text", "required": True},
            {"id": "incident", "label": "What happened, when and where", "type": "textarea", "required": True},
            {"id": "accused", "label": "Accused (names / description), if known", "type": "textarea"},
            {"id": "evidence", "label": "Witnesses and evidence", "type": "textarea"},
        ],
    },
    {
        "id": "sp_complaint",
        "label": "Complaint to Superintendent of Police (FIR refused)",
        "audience": ["citizen", "advocate"],
        "description": "Complaint to the SP under BNSS s.173(4) when the police station refuses to register an FIR.",
        "search": "refusal to register FIR superintendent of police 173(4)",
        "guidance": "Mention the date the complaint was given to the police station and the refusal; attach the original complaint; mention Lalita Kumari v. Govt of U.P. on mandatory registration.",
        "fields": [
            {"id": "sender", "label": "Your name and address", "type": "textarea", "required": True},
            {"id": "district", "label": "District / SP office", "type": "text", "required": True},
            {"id": "incident", "label": "Offence complained of", "type": "textarea", "required": True},
            {"id": "refusal", "label": "When and how the police station refused", "type": "textarea", "required": True},
        ],
    },
    {
        "id": "consumer_complaint",
        "label": "Consumer complaint (District Commission)",
        "audience": ["citizen", "advocate"],
        "description": "Complaint under section 35 of the Consumer Protection Act, 2019 for defective goods or deficient service.",
        "search": "consumer complaint deficiency in service defect district commission",
        "guidance": "Cause title 'Before the District Consumer Disputes Redressal Commission, [District]'. Include jurisdiction, limitation (2 years), facts, deficiency, reliefs (refund, replacement, compensation, costs), list of documents and verification.",
        "fields": [
            {"id": "complainant", "label": "Complainant name and address", "type": "textarea", "required": True},
            {"id": "opposite_party", "label": "Opposite party (seller / company) and address", "type": "textarea", "required": True},
            {"id": "purchase", "label": "What was bought / booked, when and for how much", "type": "textarea", "required": True},
            {"id": "deficiency", "label": "Defect or deficiency and attempts to resolve", "type": "textarea", "required": True},
            {"id": "relief", "label": "Relief sought", "type": "textarea", "required": True},
            {"id": "district", "label": "District", "type": "text", "required": True},
        ],
    },
    {
        "id": "rti_application",
        "label": "RTI application",
        "audience": ["citizen", "advocate"],
        "description": "Request for information under section 6 of the Right to Information Act, 2005.",
        "search": "request for obtaining information section 6 RTI public information officer",
        "guidance": "Address to the Public Information Officer. Ask specific, numbered questions for information (not opinions). Mention fee payment (Rs 10 for central bodies) or BPL exemption. Ask for information within 30 days.",
        "fields": [
            {"id": "sender", "label": "Your name and address", "type": "textarea", "required": True},
            {"id": "authority", "label": "Public authority / department", "type": "text", "required": True},
            {"id": "information", "label": "Information you want (one per line)", "type": "textarea", "required": True},
            {"id": "period", "label": "Period the information relates to", "type": "text"},
        ],
    },
    {
        "id": "bail_application",
        "label": "Regular bail application",
        "audience": ["advocate"],
        "description": "Application for regular bail under BNSS s.480 (Magistrate) or s.483 (Sessions / High Court).",
        "search": "bail non-bailable offence section 480 483 BNSS",
        "guidance": "Cause title with FIR number and police station, sections invoked, date of arrest, custody period, grounds (parity, no antecedents, investigation complete, roots in society, health), undertakings, prayer, and affidavit that no other bail application is pending.",
        "fields": [
            {"id": "court", "label": "Court", "type": "text", "required": True},
            {"id": "accused", "label": "Applicant / accused name and address", "type": "textarea", "required": True},
            {"id": "fir", "label": "FIR number, police station and sections", "type": "text", "required": True},
            {"id": "arrest", "label": "Date of arrest and custody so far", "type": "text", "required": True},
            {"id": "grounds", "label": "Grounds for bail", "type": "textarea", "required": True},
        ],
    },
    {
        "id": "anticipatory_bail",
        "label": "Anticipatory bail application",
        "audience": ["advocate"],
        "description": "Application under BNSS s.482 before the Sessions Court or High Court.",
        "search": "anticipatory bail apprehension of arrest section 482 BNSS",
        "guidance": "Explain the reasonable apprehension of arrest, the nature of the dispute (often civil), cooperation with investigation, and conditions the applicant will accept. Cite Sibbia and Sushila Aggarwal.",
        "fields": [
            {"id": "court", "label": "Court", "type": "text", "required": True},
            {"id": "applicant", "label": "Applicant name and address", "type": "textarea", "required": True},
            {"id": "matter", "label": "FIR / complaint details and sections", "type": "textarea", "required": True},
            {"id": "grounds", "label": "Why arrest is apprehended and grounds", "type": "textarea", "required": True},
        ],
    },
    {
        "id": "maintenance_petition",
        "label": "Maintenance petition (BNSS s.144)",
        "audience": ["citizen", "advocate"],
        "description": "Petition by wife, child or parent for monthly maintenance.",
        "search": "order for maintenance of wives children parents section 144",
        "guidance": "Before the Family Court / Magistrate. Facts of relationship, neglect or refusal, applicant's inability to maintain, respondent's income, monthly needs, interim maintenance prayer, and Rajnesh v. Neha asset affidavit.",
        "fields": [
            {"id": "petitioner", "label": "Petitioner name, address and relationship", "type": "textarea", "required": True},
            {"id": "respondent", "label": "Respondent name and address", "type": "textarea", "required": True},
            {"id": "facts", "label": "Facts (marriage, separation, neglect)", "type": "textarea", "required": True},
            {"id": "needs", "label": "Monthly needs and respondent's income", "type": "textarea", "required": True},
        ],
    },
    {
        "id": "affidavit",
        "label": "General affidavit",
        "audience": ["citizen", "advocate"],
        "description": "Sworn statement of facts for submission to a court or authority.",
        "search": "affidavit oath verification",
        "guidance": "Deponent details, numbered statements of fact, verification clause stating which paragraphs are true to knowledge and which on information, place and date, and space for the notary / oath commissioner.",
        "fields": [
            {"id": "deponent", "label": "Deponent name, age and address", "type": "textarea", "required": True},
            {"id": "purpose", "label": "Purpose / court or authority", "type": "text", "required": True},
            {"id": "statements", "label": "Facts to be stated (one per line)", "type": "textarea", "required": True},
        ],
    },
    {
        "id": "posh_complaint",
        "label": "Workplace sexual harassment complaint (POSH)",
        "audience": ["citizen", "advocate"],
        "description": "Written complaint to the Internal Committee under section 9 of the POSH Act.",
        "search": "complaint of sexual harassment internal committee section 9",
        "guidance": "Address to the Presiding Officer, Internal Committee. Chronological incidents with dates, places, witnesses and evidence; impact; interim relief sought (transfer, leave, restraint).",
        "fields": [
            {"id": "complainant", "label": "Complainant name, designation and department", "type": "textarea", "required": True},
            {"id": "respondent", "label": "Respondent name and designation", "type": "text", "required": True},
            {"id": "incidents", "label": "Incidents with dates", "type": "textarea", "required": True},
            {"id": "relief", "label": "Interim relief sought", "type": "textarea"},
        ],
    },
]


def template_by_id(template_id: str) -> dict[str, Any] | None:
    return next((t for t in TEMPLATES if t["id"] == template_id), None)
