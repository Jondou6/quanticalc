"""The calculators' disclaimer (Dec 24, Jon: "I am worried someone uses
them and makes a mistake"). One wording for every place it shows: under
each answer and at the end of copied results (SHORT), in About & Legal
and the first-use agreement (FULL), and stamped on printed plans (STAMP).

Wording from the legal review chief passed along on Dec 24 (a draft; Jon
is having SC counsel review it before the final release). It says "this
calculator" so QuantiSheet and QuantiOps can share it; full(product)
names another product where one wants to. Change VERSION whenever the
wording changes: every app asks people to agree again."""

VERSION = "2026-12-28.1"   # .1: NEC, plumbing, soil/geotechnical (the website's Terms, Dec 28)
COMPANY = "Allstate Services LLC"
PRODUCT = "this calculator"

SHORT = ("Estimates only\u2014not engineering, code-compliance, or "
         "construction drawings. Verify every result against local codes, "
         "plans, and field conditions before you build, order, or bid. "
         "Calculations can be wrong; use at your own risk.")

STAMP = ("NOT FOR PERMIT OR CONSTRUCTION \u2014 VERIFY ALL DIMENSIONS & "
         "LOCAL CODES")

AGREE = "I Understand and Agree"
TITLE = "Calculators, Code Checks & Drawings Disclaimer"

_FULL = (
    "Planning estimates only. {Product} is not engineering, architectural, "
    "legal, accessibility, or code-compliance advice, and its outputs, "
    "diagrams, cut lists, and printed or PDF plans are not permit-ready or "
    "stamped construction drawings. It does not replace a licensed design "
    "professional, the local building official (AHJ), manufacturer "
    "instructions, or your project's plans and specifications.",
    "Results can be wrong or incomplete. Outputs depend on user inputs, "
    "field conditions, simplified assumptions, typical material values, "
    "and software that may contain errors. Code checks reference general "
    "model codes and standards (such as the 2021/2024 IRC and IBC, NEC, "
    "and ADA Standards); state and local codes, amendments, and interpretations "
    "vary and always govern.",
    "Verify every quantity, dimension, material spec, and code requirement "
    "before building, ordering, bidding, or relying on any result. "
    "Structural, electrical, mechanical, plumbing, soil/geotechnical, fire, "
    "egress, accessibility, and life-safety questions must be confirmed by a qualified, licensed "
    "professional and the local building official.",
    "PROVIDED \"AS IS\" AND \"AS AVAILABLE,\" WITHOUT WARRANTIES OF ANY "
    "KIND, EXPRESS OR IMPLIED, INCLUDING IMPLIED WARRANTIES OF "
    "MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE, ACCURACY, OR "
    "NON-INFRINGEMENT. TO THE FULLEST EXTENT PERMITTED BY LAW, {COMPANY} "
    "AND ITS AFFILIATES, MEMBERS, OFFICERS, EMPLOYEES, AND LICENSORS ARE "
    "NOT LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, "
    "CONSEQUENTIAL, OR PUNITIVE DAMAGES (INCLUDING REWORK, MATERIAL WASTE, "
    "BID ERRORS, PROJECT DELAYS, FAILED INSPECTIONS, LOST PROFITS, PROPERTY "
    "DAMAGE, OR PERSONAL INJURY) ARISING FROM USE OF OR RELIANCE ON "
    "{PRODUCT} OR ITS OUTPUTS. BY USING {PRODUCT}, YOU ACCEPT THESE TERMS.",
)


def full(product=PRODUCT, company=COMPANY):
    """The four paragraphs; the last is the conspicuous one (shown bold,
    in capitals)."""
    return tuple(p.format(Product=product[:1].upper() + product[1:],
                          PRODUCT=product.upper(), COMPANY=company.upper())
                 for p in _FULL)


FULL = full()


def full_text(product=PRODUCT):
    return "\n\n".join(full(product))


def with_short(text):
    """Copied results end with the short disclaimer."""
    text = (text or "").rstrip()
    return f"{text}\n\n{SHORT}" if text else text


def html(paragraphs=FULL):
    """FULL as HTML paragraphs, the last in bold."""
    import html as _h
    ps = [f"<p>{_h.escape(p)}</p>" for p in paragraphs[:-1]]
    return "".join(ps) + f"<p><strong>{_h.escape(paragraphs[-1])}</strong></p>"
