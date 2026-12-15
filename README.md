# 📄 Smart Resume Analyzer (Python & Flask)

A modern, clean, and beginner-friendly web application built with **Python, Flask, SQLite, and pypdf** that analyzes PDF resumes against job descriptions, calculates an ATS-friendly **Resume Match Score (0–100%)**, detects matched and missing skills, and delivers actionable improvement suggestions.

---

## 🌟 Key Features

* **PDF Text Extraction**: Parses text directly from uploaded PDF resumes in real-time using `pypdf`.
* **Intelligent Skill Matching**: Recognizes skills across languages, frameworks, cloud tools, databases, and methodologies using word boundary matching.
* **Resume Match Score (0–100%)**: Dynamically computes ATS compatibility between candidate skills and job requirements.
* **Skills Found & Missing**: Clear, color-coded badges highlighting matched qualifications and gaps to address.
* **Actionable Resume Suggestions**: Smart recommendations for missing keywords, project sections, and quantifiable metrics.
* **Scan History Dashboard**: Saves all past analyses locally in SQLite with timestamp, role, score, and delete options.
* **Demo Ready**: Includes pre-loaded sample resumes and one-click job description presets for instant live demonstrations.
* **Clean & Modern UI**: Built with Bootstrap 5, responsive layouts, print-friendly styles, and drag-and-drop file upload.

---

## 🛠️ Tech Stack

* **Backend**: Python 3, Flask
* **Database**: SQLite3
* **PDF Engine**: pypdf
* **Frontend**: HTML5, CSS3, JavaScript, Bootstrap 5.3, Bootstrap Icons
* **Data Format**: JSON (for storing matched/missing skills in SQLite)

---

## 📁 Project Structure

```text
smart-resume-analyzer/
├── app.py                  # Flask web application routes & controller
├── analyzer.py             # PDF text parser, skill dictionary & matching engine
├── database.py             # SQLite database layer & CRUD queries
├── requirements.txt        # Minimal dependencies (Flask, pypdf)
├── sample_data/            # Sample resumes & generator
│   ├── generate_sample.py  # Script to generate test PDF resumes
│   ├── sample_resume_python_dev.pdf
│   └── sample_resume_data_analyst.pdf
├── static/
│   ├── css/
│   │   └── style.css       # Custom modern styles, score gauge, print styles
│   └── js/
│       └── main.js         # Drag-and-drop upload, JD presets, validation
├── templates/
│   ├── base.html           # Base layout with navbar, alerts & footer
│   ├── index.html          # Landing page with hero & recent scans
│   ├── upload.html         # Resume upload & job description input form
│   ├── result.html         # Analysis dashboard (score, skills, suggestions)
│   └── history.html        # Scan history table with view & delete
└── README.md               # Project documentation & interview guide
```

---

## 🚀 Quick Start Guide

### 1. Clone or Open the Project Directory
```bash
cd smart-resume-analyzer
```

### 2. (Recommended) Create & Activate a Virtual Environment
**On Windows:**
```powershell
python -m venv venv
.\venv\Scripts\activate
```

**On macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. (Optional) Generate Fresh Sample Resumes
```bash
python sample_data/generate_sample.py
```

### 5. Run the Flask Web Application
```bash
python app.py
```

Open your browser and navigate to:
```
http://127.0.0.1:5000
```

---

## 📊 How the Resume Matching Logic Works

1. **PDF Text Extraction**:
   `pypdf.PdfReader` iterates over each page of the uploaded PDF and extracts raw text streams.
2. **Skill Extraction & Normalization**:
   The engine searches for over 100+ standardized technical and professional skills using regular expressions with word boundary guards (`(?<!\w)...(?!\w)`) to eliminate false positives (e.g., distinguishing the programming language `"C"` from the word `"cat"`).
3. **Set-Based Comparison**:
   - **Matched Skills**: $\text{Resume Skills} \cap \text{Job Description Skills}$
   - **Missing Skills**: $\text{Job Description Skills} \setminus \text{Resume Skills}$
4. **Scoring Formula**:
   $$\text{Match Score} = \min\left(100, \text{round}\left(\frac{|\text{Matched Skills}|}{|\text{Job Skills}|} \times 100\right)\right)$$
   *(If the job description does not contain catalog skills, a generalized keyword overlap fallback is calculated.)*
5. **Smart Suggestions**:
   - Evaluates missing skills and recommends adding specific keywords.
   - Detects the presence of key sections (`Experience`, `Projects`, `Education`, `Certifications`).
   - Checks for action verbs and quantified impact metrics.

---

## 🎯 How to Explain This Project in an Interview

When interviewing for Python / Full Stack / Backend roles, this project is a great showcase of practical engineering skills:

### 1. Elevator Pitch
> *"I built a Smart Resume Analyzer using Python, Flask, and SQLite. It addresses a real problem job seekers face: applicant tracking systems (ATS) filtering out qualified resumes due to missing keywords. The app parses multi-page PDF resumes, performs token-based skill extraction against job descriptions, calculates an ATS match percentage, and provides targeted recommendations to improve candidate callbacks."*

### 2. Key Architecture Decisions
* **Why `pypdf` over external OCR / heavy AI APIs?**
  *Keeps the app fast, offline-capable, cost-free, and lightweight without introducing bulky C-dependencies or external rate limits.*
* **Why SQLite with JSON serialization?**
  *Zero configuration, embedded with Python standard library, perfectly suited for storing structured metadata (lists of skills) alongside relational scan logs.*
* **Handling Edge Cases in Text Matching:**
  *Avoided simple `skill in text` substring matching which causes false positives (e.g. matching 'Go' inside 'Good' or 'Java' in 'JavaScript'). Used regex word boundaries and length-descending evaluation to prioritize compound terms like 'Spring Boot' before 'Spring'.*

### 3. Potential Scalability & Future Enhancements
* Adding TF-IDF or Word2Vec / embeddings for semantic similarity beyond exact keywords.
* Adding Celery or Redis Queue for asynchronous processing of bulk resume batches.
* Exporting analysis reports directly to PDF or CSV.

---

## 📄 License
This project is open-source under the [MIT License](LICENSE).
