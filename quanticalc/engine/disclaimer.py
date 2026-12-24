"""The calculators' disclaimer (Dec 24, Jon: "I am worried someone uses
them and makes a mistake"). One wording for every place it shows: under
each answer (SHORT), in About & Legal and on first use (FULL), and on
printed plans. A draft for counsel to review; change it here only."""

VERSION = "2026-12-24"

SHORT = ("Estimates only: check every result before you build, order or bid. "
         "QuantiCalc can be wrong, and you use it at your own risk.")

FULL = (
    "QuantiCalc gives estimates to help with planning. It is not "
    "engineering, architectural, legal or code-compliance advice, and it "
    "does not replace a licensed professional, the building official, the "
    "manufacturer's instructions, or your project's plans and "
    "specifications.",
    "Results can be wrong or incomplete. They depend on what you type, on "
    "simplified methods and typical values, and on software that can have "
    "errors. Code checks use the model codes (such as the 2021 and 2024 IRC "
    "and IBC); your local code and its amendments may differ and always "
    "decide.",
    "Check every quantity, dimension and code requirement before you build, "
    "order materials, bid, or rely on a result. Structural, electrical, "
    "fire and life-safety questions must be confirmed by a qualified, "
    "licensed professional.",
    "QuantiCalc is provided \"as is\", without warranties of any kind. To "
    "the fullest extent the law allows, Allstate Services LLC is not liable "
    "for any loss or damage from using QuantiCalc or relying on its "
    "results. By using QuantiCalc you accept these terms.",
)


def full_text():
    return "\n\n".join(FULL)
