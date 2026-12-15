import logging
import re
from pypdf import PdfReader

logger = logging.getLogger(__name__)

# Common English stop words excluded during fallback keyword comparison
STOP_WORDS = {
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were",
    "have", "has", "had", "will", "would", "could", "should", "can", "into",
    "your", "you", "our", "their", "they", "them", "she", "his", "her", "not",
    "but", "all", "any", "each", "more", "most", "other", "such", "than",
    "then", "also", "well", "very", "just", "over", "under", "about", "after",
    "before", "between", "through", "during", "above", "below", "using", "used",
    "use", "work", "working", "experience", "experienced", "years", "year",
    "role", "position", "candidate", "team", "looking", "required", "skills",
    "skill", "strong", "good", "ability", "abilities", "knowledge", "plus",
    "job", "description", "requirements", "qualifications", "responsibilities",
}

# Comprehensive Skill Catalog organized by domain
SKILLS_CATALOG = {
    # Programming Languages
    "python": "Python",
    "javascript": "JavaScript",
    "typescript": "TypeScript",
    "java": "Java",
    "c++": "C++",
    "c#": "C#",
    "c": "C",
    "go": "Go",
    "golang": "Go",
    "rust": "Rust",
    "ruby": "Ruby",
    "php": "PHP",
    "swift": "Swift",
    "kotlin": "Kotlin",
    "dart": "Dart",
    "scala": "Scala",
    "r": "R",
    "matlab": "MATLAB",
    "bash": "Bash",
    "shell": "Shell",

    # Web & Frameworks
    "flask": "Flask",
    "django": "Django",
    "fastapi": "FastAPI",
    "react": "React",
    "reactjs": "React",
    "angular": "Angular",
    "vue": "Vue.js",
    "vue.js": "Vue.js",
    "next.js": "Next.js",
    "nextjs": "Next.js",
    "node": "Node.js",
    "node.js": "Node.js",
    "express": "Express.js",
    "express.js": "Express.js",
    "html": "HTML",
    "html5": "HTML5",
    "css": "CSS",
    "css3": "CSS3",
    "tailwind": "Tailwind CSS",
    "bootstrap": "Bootstrap",
    "spring": "Spring",
    "spring boot": "Spring Boot",
    "asp.net": "ASP.NET",
    "jquery": "jQuery",
    "sass": "SASS",

    # Databases & Caching
    "sql": "SQL",
    "mysql": "MySQL",
    "postgresql": "PostgreSQL",
    "postgres": "PostgreSQL",
    "sqlite": "SQLite",
    "mongodb": "MongoDB",
    "redis": "Redis",
    "oracle": "Oracle DB",
    "elasticsearch": "Elasticsearch",
    "firebase": "Firebase",
    "cassandra": "Cassandra",
    "mariadb": "MariaDB",

    # Cloud & DevOps
    "aws": "AWS",
    "amazon web services": "AWS",
    "azure": "Azure",
    "gcp": "GCP",
    "google cloud": "GCP",
    "docker": "Docker",
    "kubernetes": "Kubernetes",
    "k8s": "Kubernetes",
    "git": "Git",
    "github": "GitHub",
    "gitlab": "GitLab",
    "ci/cd": "CI/CD",
    "cicd": "CI/CD",
    "jenkins": "Jenkins",
    "linux": "Linux",
    "terraform": "Terraform",
    "ansible": "Ansible",
    "nginx": "Nginx",
    "apache": "Apache",

    # Data Science, Machine Learning & AI
    "pandas": "Pandas",
    "numpy": "NumPy",
    "scipy": "SciPy",
    "scikit-learn": "Scikit-Learn",
    "sklearn": "Scikit-Learn",
    "tensorflow": "TensorFlow",
    "pytorch": "PyTorch",
    "keras": "Keras",
    "machine learning": "Machine Learning",
    "deep learning": "Deep Learning",
    "nlp": "Natural Language Processing",
    "computer vision": "Computer Vision",
    "data analysis": "Data Analysis",
    "data visualization": "Data Visualization",
    "tableau": "Tableau",
    "power bi": "Power BI",
    "powerbi": "Power BI",
    "matplotlib": "Matplotlib",
    "seaborn": "Seaborn",

    # Methodologies & Tools
    "rest api": "REST API",
    "restful": "RESTful APIs",
    "graphql": "GraphQL",
    "microservices": "Microservices",
    "pytest": "PyTest",
    "unit testing": "Unit Testing",
    "selenium": "Selenium",
    "postman": "Postman",
    "agile": "Agile",
    "scrum": "Scrum",
    "jira": "Jira",

    # Soft Skills & Professional
    "communication": "Communication",
    "leadership": "Leadership",
    "problem solving": "Problem Solving",
    "critical thinking": "Critical Thinking",
    "teamwork": "Teamwork",
    "project management": "Project Management",
    "time management": "Time Management",
    "mentoring": "Mentoring"
}

def extract_text_from_pdf(pdf_stream):
    """
    Extracts plain text from an uploaded PDF file-like stream or filepath.
    Handles multi-page documents and empty/corrupt cases gracefully.
    """
    try:
        reader = PdfReader(pdf_stream)
        extracted_pages = []
        for index, page in enumerate(reader.pages):
            page_text = page.extract_text()
            if page_text:
                extracted_pages.append(page_text)
        
        full_text = "\n".join(extracted_pages).strip()
        if not full_text:
            return ""
        return full_text
    except Exception as e:
        logger.warning("Error extracting PDF text: %s", e)
        return ""

def extract_skills(text):
    """
    Extracts identified skills from text based on regex matching against SKILLS_CATALOG.
    Uses word boundaries and masks matched multi-word/symbol spans longest-first
    so sub-tokens (e.g. 'C' inside 'C++' or 'Spring' inside 'Spring Boot') do not false-match.
    """
    if not text:
        return set()
    
    text_lower = text.lower()
    found_skills = set()
    
    # Sort skills by length descending so multi-word/symbol skills match before substrings
    sorted_skills = sorted(SKILLS_CATALOG.keys(), key=lambda s: len(s), reverse=True)
    
    for raw_skill in sorted_skills:
        display_name = SKILLS_CATALOG[raw_skill]
        
        # Build regex with boundary handling for special chars like C++, C#, .NET
        escaped_skill = re.escape(raw_skill)
        pattern = r"(?<!\w)" + escaped_skill + r"(?!\w)"
        
        if re.search(pattern, text_lower):
            found_skills.add(display_name)
            # Mask matched spans with spaces so shorter sub-tokens won't re-match them
            text_lower = re.sub(pattern, lambda m: " " * len(m.group(0)), text_lower)
            
    return found_skills

def analyze_resume(resume_text, job_description):
    """
    Compares resume text against job description text.
    Returns:
      - score: integer (0 - 100)
      - matched_skills: sorted list of strings
      - missing_skills: sorted list of strings
      - all_resume_skills: sorted list of strings
      - suggestions: list of actionable advice strings
    """
    resume_skills = extract_skills(resume_text)
    jd_skills = extract_skills(job_description)
    
    # Matched and missing
    matched = resume_skills.intersection(jd_skills)
    missing = jd_skills.difference(resume_skills)
    
    # Calculate score
    if jd_skills:
        score = round((len(matched) / len(jd_skills)) * 100)
    else:
        # Fallback if JD does not match catalog skills: meaningful keyword overlap (stop words removed)
        jd_words = {
            w for w in re.findall(r"\b[a-zA-Z]{3,}\b", job_description.lower())
            if w not in STOP_WORDS
        }
        resume_words = {
            w for w in re.findall(r"\b[a-zA-Z]{3,}\b", resume_text.lower())
            if w not in STOP_WORDS
        }
        common_words = jd_words.intersection(resume_words)
        if jd_words:
            score = min(100, round((len(common_words) / len(jd_words)) * 100))
        else:
            score = 0
    
    # Clamp score to 0 - 100
    score = max(0, min(100, score))
    
    # Generate suggestions
    suggestions = generate_suggestions(resume_text, matched, missing, score)
    
    return {
        "score": score,
        "matched_skills": sorted(list(matched)),
        "missing_skills": sorted(list(missing)),
        "all_resume_skills": sorted(list(resume_skills)),
        "suggestions": suggestions
    }

def _contains_any_term(text_lower, terms):
    """Checks whether any term appears as a whole word/phrase in text_lower."""
    return any(re.search(r"\b" + re.escape(term) + r"\b", text_lower) for term in terms)

def generate_suggestions(resume_text, matched_skills, missing_skills, score):
    """Generates tailored resume improvement tips based on analysis results."""
    suggestions = []
    resume_lower = resume_text.lower()
    
    # 1. Missing skills advice
    if missing_skills:
        missing_list_str = ", ".join(sorted(list(missing_skills))[:5])
        suggestions.append(f"Add critical missing skills to your resume: {missing_list_str}.")
        suggestions.append("Mention specific projects or coursework where you applied or learned these required tools.")
    else:
        suggestions.append("Great job! Your resume covers all core skills identified in the job description.")
        
    # 2. Section presence check
    sections = {
        "projects": ["project", "projects", "portfolio", "personal projects"],
        "experience": ["experience", "work experience", "employment", "internship"],
        "education": ["education", "university", "degree", "bachelor", "master", "gpa"],
        "certifications": ["certification", "certifications", "certified", "license"]
    }
    
    missing_sections = []
    for section_name, keywords in sections.items():
        if not _contains_any_term(resume_lower, keywords):
            missing_sections.append(section_name.capitalize())
            
    if "Projects" in missing_sections:
        suggestions.append("Add a dedicated 'Projects' section to showcase real-world implementation of your technical skills.")
    if "Certifications" in missing_sections:
        suggestions.append("Consider earning and adding industry-recognized certifications relevant to the target role.")
        
    # 3. Action verbs and metrics check (whole-word matching so 'skilled' doesn't match 'led')
    action_verbs = ["developed", "built", "implemented", "optimized", "created", "designed", "engineered", "led", "managed"]
    has_action_verbs = _contains_any_term(resume_lower, action_verbs)
    if not has_action_verbs:
        suggestions.append("Use strong action verbs (e.g., Developed, Engineered, Optimized) at the start of each bullet point.")
        
    # 4. Metrics & quantifiable impact (no trailing \b after % since % is non-word)
    has_metrics = bool(re.search(r"\b\d+%|\b\$\d+|\bincreased\b|\breduced\b|\bimproved\b", resume_lower))
    if not has_metrics:
        suggestions.append("Quantify your achievements with concrete metrics (e.g., 'Improved query performance by 35%').")

    # 5. Score specific feedback
    if score >= 80:
        suggestions.append("Your resume has an exceptional ATS match! Keep formatting clean and readable for recruiters.")
    elif score >= 50:
        suggestions.append("You have a solid foundation. Incorporating the missing keywords in your summary and experience will boost your match.")
    else:
        suggestions.append("Align your resume vocabulary closer with the job posting requirements to pass automated screening.")
        
    return suggestions[:6]  # Return top 5-6 clean, actionable suggestions
