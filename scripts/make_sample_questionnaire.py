"""Generate samples/sample_vendor_questionnaire.xlsx: a realistic customer-style
TPRM questionnaire (title block above the header row, Yes/No + comments columns).

It deliberately includes questions the policies only partly cover, questions with
stricter requirements than ACME Bank's policies, and questions the policies do not
cover at all, to exercise the review flags.
"""
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

QUESTIONS = [
    ("Governance", "Do you maintain a documented information security program aligned to a recognised framework (e.g. NIST CSF, ISO 27001)?"),
    ("Governance", "Are information security policies approved by senior management or the board and reviewed at least annually?"),
    ("Governance", "Do you perform a formal information security risk assessment at least annually?"),
    ("Governance", "Is your organisation certified to ISO/IEC 27001?"),
    ("Governance", "Can you provide a current SOC 2 Type II report?"),
    ("Access Control", "Is multi-factor authentication enforced for all remote access and privileged accounts?"),
    ("Access Control", "Are user access rights reviewed at least quarterly for all systems?"),
    ("Access Control", "Is access revoked within 24 hours of an employee's termination?"),
    ("Access Control", "Do you use a privileged access management (PAM) solution with session recording?"),
    ("Access Control", "Do passwords require a minimum length of at least 12 characters?"),
    ("Encryption", "Is our data encrypted at rest using AES-256 or equivalent?"),
    ("Encryption", "Is data in transit encrypted using TLS 1.2 or higher?"),
    ("Encryption", "Are encryption keys stored in a hardware security module (HSM) and rotated at least annually?"),
    ("Incident Response", "Do you have a documented incident response plan that is tested at least annually?"),
    ("Incident Response", "Will you notify us within 12 hours of discovering a security incident affecting our data?"),
    ("Incident Response", "Do you have 24x7 security monitoring?"),
    ("Business Continuity", "Do you have a business continuity and disaster recovery plan that is tested at least annually?"),
    ("Business Continuity", "What are your RTO and RPO for the services provided to us? Are they 4 hours or less?"),
    ("Business Continuity", "Are backups encrypted, stored offsite and protected from ransomware?"),
    ("Third-Party Risk", "Do you perform security due diligence on your own vendors and subcontractors before onboarding?"),
    ("Third-Party Risk", "Do you require your subcontractors to meet security requirements equivalent to yours?"),
    ("Data Protection", "Do you have a data classification policy?"),
    ("Data Protection", "Do you use data loss prevention (DLP) controls?"),
    ("Data Protection", "Will our data be returned or securely destroyed at the end of the contract, with a certificate of destruction?"),
    ("Data Protection", "Are storage media sanitised in accordance with NIST SP 800-88 before disposal?"),
    ("Privacy", "Do you have a designated privacy officer or Data Protection Officer?"),
    ("Privacy", "Do you sell personal information to third parties?"),
    ("Privacy", "Do you conduct privacy impact assessments for new systems or processes involving personal data?"),
    ("Privacy", "Do you transfer personal data outside the EU/UK and, if so, what safeguards are used?"),
    ("Change Management", "Are all changes to production systems documented, tested and approved before implementation?"),
    ("Change Management", "Are development, test and production environments separated?"),
    ("Vulnerability Management", "Are critical vulnerabilities remediated within 30 days?"),
    ("Vulnerability Management", "Do you conduct independent penetration testing at least annually?"),
    ("Logging & Monitoring", "Are security logs centrally collected in a SIEM and retained for at least 12 months?"),
    ("Physical Security", "Is access to data centres restricted using badge and multi-factor (PIN or biometric) controls?"),
    ("HR Security", "Do all employees undergo background checks prior to employment?"),
    ("HR Security", "Is security awareness training mandatory for all staff at least annually?"),
    ("Acceptable Use", "Do you restrict staff from entering confidential data into public generative AI tools?"),
    ("Other", "Do you maintain cyber insurance with coverage of at least USD 10 million?"),
    ("Other", "Do you use offshore personnel or development centres to support the services?"),
]


def main() -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Security Assessment"
    navy = PatternFill("solid", start_color="1F3864")
    thin = Side(style="thin", color="BFBFBF")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    ws["A1"] = "Northwind Payments Ltd: Vendor Information Security Assessment"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = "Vendor: ACME Bank"
    ws["A3"] = "Please answer Yes / No / N/A and provide supporting comments for every question."
    ws["A3"].font = Font(italic=True)

    headers = ["Q#", "Domain", "Question", "Response (Yes/No/N/A)", "Comments"]
    widths = [7, 22, 70, 14, 60]
    hr = 5
    for i, (h, w) in enumerate(zip(headers, widths), start=1):
        c = ws.cell(hr, i, h)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = navy
        c.alignment = Alignment(wrap_text=True, vertical="center")
        c.border = border
        ws.column_dimensions[c.column_letter].width = w

    dv = DataValidation(type="list", formula1='"Yes,No,N/A,Partial"', allow_blank=True)
    ws.add_data_validation(dv)
    for n, (domain, q) in enumerate(QUESTIONS, start=1):
        r = hr + n
        for col, val in enumerate([f"Q{n:02d}", domain, q, None, None], start=1):
            c = ws.cell(r, col, val)
            c.alignment = Alignment(wrap_text=True, vertical="top")
            c.border = border
        dv.add(ws.cell(r, 4))
    ws.freeze_panes = ws.cell(hr + 1, 1)

    out = Path(__file__).resolve().parents[1] / "samples" / "sample_vendor_questionnaire.xlsx"
    wb.save(out)
    print(f"Wrote {len(QUESTIONS)} questions to {out}")


if __name__ == "__main__":
    main()
