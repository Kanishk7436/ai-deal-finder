CONTACT_NAME = "Kanishk"
CONTACT_EMAIL = "kanishk7436@gmail.com"
FIRM_NAME = "AI Deal Finder"


def generate_letter(lead: dict) -> str:
    owner = lead.get("owner_name", "Property Owner")
    address = lead.get("address", "your property")

    # Clean up LLC/entity suffixes for salutation
    salutation_name = owner
    for suffix in [" LLC", " LP", " Trust", " Inc", " Properties", " Holdings",
                   " Investments", " Partners", " Capital", " Realty", " Ventures", " Group"]:
        salutation_name = salutation_name.replace(suffix, "")
    salutation_name = salutation_name.strip()

    letter = f"""Dear {salutation_name},

My name is {CONTACT_NAME}, and I am a principal at {FIRM_NAME}, a private equity real estate firm headquartered in Scottsdale, Arizona. We specialize in the acquisition of value-add multifamily assets throughout the Greater Phoenix MSA.

I am reaching out regarding your property at {address}. Based on our market research, we believe it may align well with our current investment criteria, and we would welcome the opportunity to discuss a potential off-market transaction with you directly.

We have a strong track record of closing discreetly and efficiently, with certainty of execution. If you have any interest in exploring a sale — now or in the future — I would be glad to have a brief conversation.

Please feel free to reach me directly at {CONTACT_EMAIL}.

Thank you for your time, and I look forward to connecting.

Sincerely,

{CONTACT_NAME}
{FIRM_NAME}
Scottsdale, AZ
{CONTACT_EMAIL}"""

    return letter
