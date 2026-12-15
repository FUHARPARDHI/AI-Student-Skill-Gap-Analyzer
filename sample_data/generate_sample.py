import os

def create_sample_pdf(filepath, lines):
    """Generates a standard valid PDF file from text lines without external dependencies."""
    stream_content = "BT /F1 11 Tf 40 750 Td 14 TL\n"
    for line in lines:
        safe_line = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        stream_content += f"({safe_line}) ' \n"
    stream_content += "ET"
    stream_bytes = stream_content.encode("latin1", errors="replace")
    
    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n",
        f"4 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("latin1") + stream_bytes + b"\nendstream\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n"
    ]
    
    pdf_data = b"%PDF-1.4\n"
    xref = [len(pdf_data)]
    for obj in objects:
        xref.append(len(pdf_data))
        pdf_data += obj
    
    xref_pos = len(pdf_data)
    pdf_data += b"xref\n0 6\n0000000000 65535 f \n"
    for pos in xref[1:]:
        pdf_data += f"{pos:010d} 00000 n \n".encode("latin1")
    pdf_data += f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin1")
    
    with open(filepath, "wb") as f:
        f.write(pdf_data)
    print(f"Created: {filepath}")

if __name__ == "__main__":
    out_dir = os.path.dirname(os.path.abspath(__file__))
    
    # 1. Python Developer Resume
    python_dev_lines = [
        "ALEX MORGAN",
        "alex.morgan@example.com | (555) 019-2834 | github.com/alexmorgan | San Francisco, CA",
        "--------------------------------------------------------------------------------",
        "PROFESSIONAL SUMMARY",
        "Enthusiastic Python Developer with 2+ years of hands-on experience building clean,",
        "scalable web applications and REST APIs using Flask, PostgreSQL, and modern frontend tools.",
        "",
        "TECHNICAL SKILLS",
        "* Languages & Backend: Python, Flask, SQL, SQLite, PostgreSQL, REST API",
        "* Web Technologies: HTML, HTML5, CSS, CSS3, JavaScript, Bootstrap",
        "* Developer Tools: Git, GitHub, Linux, Postman, Agile, PyTest, Unit Testing",
        "",
        "WORK EXPERIENCE",
        "Junior Python Web Developer | Apex Software Labs | 2024 - Present",
        "- Developed modular REST API endpoints using Python and Flask.",
        "- Designed normalized relational schemas in PostgreSQL and optimized complex SQL queries.",
        "- Implemented responsive client-side UI with Bootstrap, HTML5, and CSS3.",
        "- Participated in Agile sprint planning and Git version control workflows.",
        "",
        "PROJECTS",
        "Smart Task Manager Web Application",
        "- Engineered a task management platform with Flask and SQLite database.",
        "- Decreased response latency by 30% through query caching and index tuning.",
        "- Created user-friendly responsive dashboard using HTML and Bootstrap.",
        "",
        "EDUCATION & CERTIFICATIONS",
        "Bachelor of Science in Computer Science - Tech University (2020 - 2024)"
    ]
    create_sample_pdf(os.path.join(out_dir, "sample_resume_python_dev.pdf"), python_dev_lines)

    # 2. Data Analyst Resume
    data_analyst_lines = [
        "PRIYA SHARMA",
        "priya.sharma@example.com | (555) 789-1029 | linkedin.com/in/priyasharma | Austin, TX",
        "--------------------------------------------------------------------------------",
        "PROFESSIONAL SUMMARY",
        "Detail-oriented Data Analyst experienced in Python data manipulation, statistical analysis,",
        "and building interactive business intelligence dashboards in Tableau and Power BI.",
        "",
        "TECHNICAL SKILLS",
        "* Analysis & Programming: Python, SQL, Pandas, NumPy, Data Analysis, Data Visualization",
        "* Business Intelligence: Tableau, Power BI, Excel, MySQL",
        "* Collaboration: Git, Agile, Communication, Problem Solving, Teamwork",
        "",
        "WORK EXPERIENCE",
        "Data Analyst | Global Metrics Inc. | 2023 - Present",
        "- Analyzed customer churn datasets using Python (Pandas, NumPy) and SQL queries.",
        "- Built executive dashboards in Tableau to track key monthly performance indicators.",
        "- Improved reporting accuracy by 40% through automated data cleaning workflows.",
        "",
        "PROJECTS",
        "E-Commerce Sales Insight Dashboard",
        "- Extracted and transformed over 100,000 transaction records using Python and SQL.",
        "- Visualized revenue trends and customer segments using Power BI.",
        "",
        "EDUCATION",
        "Bachelor of Science in Information Systems - University of Texas (2019 - 2023)"
    ]
    create_sample_pdf(os.path.join(out_dir, "sample_resume_data_analyst.pdf"), data_analyst_lines)
