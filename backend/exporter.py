import io
import pandas as pd
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter


EVEREST_NAVY = "0D1B2A"
EVEREST_GOLD = "C9A84C"
WHITE = "FFFFFF"
GREEN = "1A7A4A"
YELLOW = "B8860B"
RED = "8B1A1A"


def _score_fill(score: float) -> PatternFill:
    if score >= 70:
        return PatternFill("solid", fgColor=GREEN)
    elif score >= 40:
        return PatternFill("solid", fgColor=YELLOW)
    return PatternFill("solid", fgColor=RED)


def export_leads_excel(leads: list[dict]) -> bytes:
    rows = []
    for lead in leads:
        rows.append({
            "Fit Score": lead.get("fit_score", 0),
            "Address": lead.get("address", ""),
            "Submarket": lead.get("submarket", ""),
            "Units": lead.get("units", 0),
            "Year Built": lead.get("year_built", ""),
            "Est. Value": lead.get("est_value", 0),
            "Price/Unit": lead.get("price_per_unit", 0),
            "Tenure (Yrs)": lead.get("ownership_tenure", 0),
            "On Market": "Yes" if lead.get("on_market") else "No",
            "Master Meter Risk": "Yes" if lead.get("master_meter_risk") else "No",
            "Recommended Action": lead.get("recommended_action", ""),
            "Owner Name": lead.get("owner_name", ""),
            "Owner Address": lead.get("owner_address", ""),
            "APN": lead.get("apn", ""),
        })

    df = pd.DataFrame(rows)
    buf = io.BytesIO()

    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Leads")
        ws = writer.sheets["Leads"]

        # Header styling
        header_fill = PatternFill("solid", fgColor=EVEREST_NAVY)
        header_font = Font(bold=True, color=WHITE, size=11)
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")

        # Score column coloring
        for row_idx, lead in enumerate(leads, start=2):
            score = lead.get("fit_score", 0)
            cell = ws.cell(row=row_idx, column=1)
            cell.fill = _score_fill(score)
            cell.font = Font(bold=True, color=WHITE)
            cell.alignment = Alignment(horizontal="center")

        # Column widths
        col_widths = [10, 40, 14, 8, 12, 15, 12, 14, 12, 18, 20, 28, 36, 16]
        for i, width in enumerate(col_widths, start=1):
            ws.column_dimensions[get_column_letter(i)].width = width

        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions

    buf.seek(0)
    return buf.read()


def export_feedback_excel(feedbacks: list[dict]) -> bytes:
    rows = []
    for fb in feedbacks:
        rows.append({
            "Date": fb.get("created_at", ""),
            "Address": fb.get("address", ""),
            "Analyst": fb.get("analyst_name", ""),
            "Rating": "👍 Thumbs Up" if fb.get("rating") == "thumbs_up" else "👎 Thumbs Down",
            "Reason": (fb.get("reason") or "").replace("_", " ").title(),
            "Notes": fb.get("notes", ""),
            "Outcome": (fb.get("outcome") or "").replace("_", " ").title(),
            "Fit Score": fb.get("fit_score", ""),
            "Submarket": fb.get("submarket", ""),
        })

    df = pd.DataFrame(rows)
    buf = io.BytesIO()

    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Feedback Log")
        ws = writer.sheets["Feedback Log"]

        header_fill = PatternFill("solid", fgColor=EVEREST_NAVY)
        header_font = Font(bold=True, color=WHITE, size=11)
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")

        for row_idx, fb in enumerate(feedbacks, start=2):
            rating_cell = ws.cell(row=row_idx, column=4)
            if fb.get("rating") == "thumbs_up":
                rating_cell.fill = PatternFill("solid", fgColor="D4EDDA")
                rating_cell.font = Font(color="155724", bold=True)
            else:
                rating_cell.fill = PatternFill("solid", fgColor="F8D7DA")
                rating_cell.font = Font(color="721C24", bold=True)

        col_widths = [20, 40, 16, 16, 20, 36, 16, 10, 14]
        for i, width in enumerate(col_widths, start=1):
            ws.column_dimensions[get_column_letter(i)].width = width

        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions

    buf.seek(0)
    return buf.read()
