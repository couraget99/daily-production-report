import io
from datetime import date

import pandas as pd
import streamlit as st
from reportlab.lib import colors
from reportlab.lib.pagesizes import A5, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer

st.set_page_config(page_title="Daily Production Report", page_icon="📄", layout="centered")

TRUCK_TYPES = {
    "785": "785 Truck",
    "605": "605 Truck",
}

DEFAULT_ROWS = [
    {"Excavator ID": "EXC_C352_01", "Truck ID": "", "Material": "Top Soil", "Loads": 0, "BCM per Load": 0.0, "Comment": ""},
    {"Excavator ID": "EXC_L9350_01", "Truck ID": "", "Material": "Soft Overburden", "Loads": 0, "BCM per Load": 0.0, "Comment": ""},
    {"Excavator ID": "EXC_C352_02", "Truck ID": "", "Material": "Top Soil", "Loads": 0, "BCM per Load": 0.0, "Comment": ""},
]


def truck_type_from_id(truck_id: str) -> str:
    truck_id = str(truck_id).upper().strip()
    if "785" in truck_id:
        return "785 Truck"
    if "605" in truck_id:
        return "605 Truck"
    return "Unknown"


def make_pdf(report_date, df, total_bcm):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A5),
        rightMargin=18,
        leftMargin=18,
        topMargin=18,
        bottomMargin=18,
    )
    styles = getSampleStyleSheet()
    story = []
    story.append(Paragraph("DAILY PRODUCTION SUMMARY", styles["Title"]))
    story.append(Paragraph(f"Reporting Date: {report_date.strftime('%d-%b-%Y')}", styles["Normal"]))
    story.append(Spacer(1, 10))

    pdf_df = df[["Excavator ID", "Truck Type", "Material", "Loads", "Production BCM", "Comment"]].copy()
    pdf_df["Production BCM"] = pdf_df["Production BCM"].map(lambda x: f"{x:,.2f}")
    data = [pdf_df.columns.tolist()] + pdf_df.astype(str).values.tolist()
    data.append(["TOTAL", "", "", "", f"{total_bcm:,.2f}", ""])

    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.black),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("ALIGN", (3, 1), (4, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(table)
    doc.build(story)
    buffer.seek(0)
    return buffer


st.title("📄 Daily Production Report")
st.caption("Enter production records, review the summary, then download a small PDF report.")

report_date = st.date_input("Reporting Date", value=date.today())

if "production_rows" not in st.session_state:
    st.session_state.production_rows = pd.DataFrame(DEFAULT_ROWS)

edited = st.data_editor(
    st.session_state.production_rows,
    num_rows="dynamic",
    use_container_width=True,
    column_config={
        "Material": st.column_config.SelectboxColumn("Material", options=["Top Soil", "Soft Overburden", "Overburden"]),
        "Loads": st.column_config.NumberColumn("Loads", min_value=0, step=1),
        "BCM per Load": st.column_config.NumberColumn("BCM per Load", min_value=0.0, step=0.01, format="%.2f"),
    },
)

edited["Truck Type"] = edited["Truck ID"].apply(truck_type_from_id)
edited["Production BCM"] = pd.to_numeric(edited["Loads"], errors="coerce").fillna(0) * pd.to_numeric(edited["BCM per Load"], errors="coerce").fillna(0)

total_bcm = edited["Production BCM"].sum()

st.subheader("Daily Summary")
st.metric("Total Production BCM", f"{total_bcm:,.2f}")
st.dataframe(edited, use_container_width=True)

summary = edited.pivot_table(
    index=["Truck Type", "Material"],
    values=["Loads", "Production BCM"],
    aggfunc="sum",
    fill_value=0,
).reset_index()

st.subheader("Loads and Production by Truck Type")
st.dataframe(summary, use_container_width=True)

csv = edited.to_csv(index=False).encode("utf-8")
st.download_button("Download CSV Record", data=csv, file_name=f"daily_report_{report_date}.csv", mime="text/csv")

pdf = make_pdf(report_date, edited, total_bcm)
st.download_button(
    "Download PDF Report",
    data=pdf,
    file_name=f"daily_production_report_{report_date}.pdf",
    mime="application/pdf",
)
