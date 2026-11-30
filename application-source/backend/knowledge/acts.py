"""Metadata for the acts in the corpus: short names, categories and aliases."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ActInfo:
    act_id: str
    short: str
    name: str
    category: str
    unit: str = "Section"  # "Article" for the Constitution
    status: str = "in_force"  # in_force | repealed
    replaced_by: str | None = None
    description: str = ""
    aliases: tuple[str, ...] = field(default_factory=tuple)


CATEGORIES = [
    "Criminal law",
    "Constitution",
    "Family & personal law",
    "Civil & property",
    "Consumer & commercial",
    "Cyber & technology",
    "Labour & social security",
    "Rights & welfare",
    "Repealed (pre-2024)",
]

ACTS: dict[str, ActInfo] = {
    a.act_id: a
    for a in [
        ActInfo("bns_2023", "BNS", "Bharatiya Nyaya Sanhita, 2023", "Criminal law",
                description="Substantive criminal law: offences and punishments. Replaced the IPC from 1 July 2024.",
                aliases=("bns", "bharatiya nyaya sanhita", "nyaya sanhita")),
        ActInfo("bnss_2023", "BNSS", "Bharatiya Nagarik Suraksha Sanhita, 2023", "Criminal law",
                description="Criminal procedure: FIR, arrest, bail, investigation, trial. Replaced the CrPC from 1 July 2024.",
                aliases=("bnss", "bharatiya nagarik suraksha sanhita", "nagarik suraksha sanhita")),
        ActInfo("bsa_2023", "BSA", "Bharatiya Sakshya Adhiniyam, 2023", "Criminal law",
                description="Law of evidence for all courts. Replaced the Indian Evidence Act from 1 July 2024.",
                aliases=("bsa", "bharatiya sakshya adhiniyam", "sakshya adhiniyam")),
        ActInfo("constitution_1950", "Constitution", "Constitution of India", "Constitution", unit="Article",
                description="Fundamental rights, directive principles, Union and State structure, courts.",
                aliases=("constitution", "constitution of india", "coi")),
        ActInfo("pocso_2012", "POCSO", "Protection of Children from Sexual Offences Act, 2012", "Criminal law",
                description="Sexual offences against children, child-friendly procedure, Special Courts.",
                aliases=("pocso", "pocso act")),
        ActInfo("jj_act_2015", "JJ Act", "Juvenile Justice (Care and Protection of Children) Act, 2015", "Criminal law",
                description="Children in conflict with law and children in need of care; adoption.",
                aliases=("jj act", "juvenile justice act")),
        ActInfo("dpa_1961", "DP Act", "Dowry Prohibition Act, 1961", "Criminal law",
                description="Prohibits giving or taking dowry.", aliases=("dowry prohibition act", "dp act")),
        ActInfo("hma_1955", "HMA", "Hindu Marriage Act, 1955", "Family & personal law",
                description="Marriage, divorce, judicial separation and maintenance for Hindus, Sikhs, Jains and Buddhists.",
                aliases=("hma", "hindu marriage act")),
        ActInfo("sma_1954", "SMA", "Special Marriage Act, 1954", "Family & personal law",
                description="Civil marriage for any two persons irrespective of religion.",
                aliases=("sma", "special marriage act")),
        ActInfo("ida_1869", "IDA", "Indian Divorce Act, 1869", "Family & personal law",
                description="Divorce and matrimonial relief for Christians.", aliases=("indian divorce act", "divorce act")),
        ActInfo("dv_act_2005", "DV Act", "Protection of Women from Domestic Violence Act, 2005", "Family & personal law",
                description="Protection, residence, monetary and custody orders for women facing domestic violence.",
                aliases=("dv act", "pwdva", "domestic violence act")),
        ActInfo("hsa_1956", "HSA", "Hindu Succession Act, 1956", "Family & personal law",
                description="Inheritance and coparcenary rights among Hindus.", aliases=("hsa", "hindu succession act")),
        ActInfo("hama_1956", "HAMA", "Hindu Adoptions and Maintenance Act, 1956", "Family & personal law",
                description="Adoption and maintenance among Hindus.", aliases=("hama", "hindu adoptions and maintenance act")),
        ActInfo("hmga_1956", "HMGA", "Hindu Minority and Guardianship Act, 1956", "Family & personal law",
                description="Natural guardianship of Hindu minors.", aliases=("hmga", "hindu minority and guardianship act")),
        ActInfo("gwa_1890", "GWA", "Guardians and Wards Act, 1890", "Family & personal law",
                description="Appointment of guardians and child custody (all communities).", aliases=("gwa", "guardians and wards act")),
        ActInfo("isa_1925", "ISA", "Indian Succession Act, 1925", "Family & personal law",
                description="Wills, probate and intestate succession for non-Hindus.", aliases=("isa", "indian succession act", "succession act")),
        ActInfo("mwpsc_2007", "Senior Citizens Act", "Maintenance and Welfare of Parents and Senior Citizens Act, 2007", "Family & personal law",
                description="Maintenance for parents and senior citizens through Maintenance Tribunals.",
                aliases=("senior citizens act", "mwpsc", "maintenance and welfare of parents and senior citizens act")),
        ActInfo("contract_act_1872", "Contract Act", "Indian Contract Act, 1872", "Civil & property",
                description="Formation, validity, performance and breach of contracts.",
                aliases=("ica", "contract act", "indian contract act")),
        ActInfo("tpa_1882", "TPA", "Transfer of Property Act, 1882", "Civil & property",
                description="Sale, mortgage, lease, gift and exchange of immovable property.",
                aliases=("tpa", "transfer of property act")),
        ActInfo("cpc_1908", "CPC", "Code of Civil Procedure, 1908", "Civil & property",
                description="Procedure for civil suits, decrees, appeals and execution.",
                aliases=("cpc", "code of civil procedure", "civil procedure code")),
        ActInfo("limitation_1963", "Limitation Act", "Limitation Act, 1963", "Civil & property",
                description="Time limits for suits, appeals and applications.", aliases=("limitation act",)),
        ActInfo("cpa_2019", "CPA", "Consumer Protection Act, 2019", "Consumer & commercial",
                description="Consumer rights, Consumer Commissions, product liability, unfair trade practices.",
                aliases=("cpa", "consumer protection act")),
        ActInfo("ni_act_1881", "NI Act", "Negotiable Instruments Act, 1881", "Consumer & commercial",
                description="Cheques, promissory notes, bills of exchange; cheque bounce (s.138).",
                aliases=("ni act", "negotiable instruments act", "n.i. act", "ni")),
        ActInfo("mv_act_1988", "MV Act", "Motor Vehicles Act, 1988", "Consumer & commercial",
                description="Licensing, registration, traffic offences, insurance and accident claims.",
                aliases=("mv act", "motor vehicles act", "mva")),
        ActInfo("it_act_2000", "IT Act", "Information Technology Act, 2000", "Cyber & technology",
                description="Electronic records, cyber offences, intermediaries, data protection duties.",
                aliases=("it act", "information technology act")),
        ActInfo("wages_code_2019", "Code on Wages", "Code on Wages, 2019", "Labour & social security",
                description="Minimum wages, payment of wages, bonus and equal remuneration.",
                aliases=("code on wages", "wages code")),
        ActInfo("css_2020", "Social Security Code", "Code on Social Security, 2020", "Labour & social security",
                description="PF, ESI, gratuity, maternity benefit, gig and platform workers.",
                aliases=("code on social security", "social security code")),
        ActInfo("posh_2013", "POSH Act", "Sexual Harassment of Women at Workplace (Prevention, Prohibition and Redressal) Act, 2013", "Labour & social security",
                description="Internal and Local Committees for workplace sexual harassment complaints.",
                aliases=("posh", "posh act", "sexual harassment of women at workplace act")),
        ActInfo("rti_2005", "RTI Act", "Right to Information Act, 2005", "Rights & welfare",
                description="Citizens' right to information from public authorities.",
                aliases=("rti", "rti act", "right to information act")),
        ActInfo("lsa_1987", "LSA Act", "Legal Services Authorities Act, 1987", "Rights & welfare",
                description="Free legal aid (NALSA/SLSA/DLSA) and Lok Adalats.",
                aliases=("lsa act", "legal services authorities act")),
        ActInfo("ipc_1860", "IPC", "Indian Penal Code, 1860", "Repealed (pre-2024)", status="repealed", replaced_by="bns_2023",
                description="Repealed and replaced by the BNS from 1 July 2024. Still applies to offences committed before that date.",
                aliases=("ipc", "indian penal code", "penal code")),
        ActInfo("crpc_1973", "CrPC", "Code of Criminal Procedure, 1973", "Repealed (pre-2024)", status="repealed", replaced_by="bnss_2023",
                description="Repealed and replaced by the BNSS from 1 July 2024 (with savings for pending proceedings).",
                aliases=("crpc", "cr.p.c", "cr.p.c.", "code of criminal procedure", "criminal procedure code")),
        ActInfo("iea_1872", "IEA", "Indian Evidence Act, 1872", "Repealed (pre-2024)", status="repealed", replaced_by="bsa_2023",
                description="Repealed and replaced by the BSA from 1 July 2024.",
                aliases=("iea", "evidence act", "indian evidence act")),
    ]
}

# Short code used by the mapping table -> act_id
MAPPING_ACTS = {"IPC": "ipc_1860", "CrPC": "crpc_1973", "IEA": "iea_1872",
                "BNS": "bns_2023", "BNSS": "bnss_2023", "BSA": "bsa_2023"}
ACT_TO_MAPPING = {v: k for k, v in MAPPING_ACTS.items()}

PROCEDURE_ACT_ID = "procedures_kb"


def act_info(act_id: str) -> ActInfo | None:
    return ACTS.get(act_id)


def alias_index() -> dict[str, str]:
    """Lower-case alias -> act_id, longest aliases first when matched."""
    index: dict[str, str] = {}
    for act in ACTS.values():
        index[act.short.lower()] = act.act_id
        index[act.name.lower()] = act.act_id
        index[act.name.lower().rsplit(",", 1)[0]] = act.act_id
        for alias in act.aliases:
            index[alias] = act.act_id
    return index
