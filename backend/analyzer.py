"""Resume parsing and explainable NLP matching for HireLens."""
from collections import Counter
import io
import math
import re
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import BadZipFile, ZipFile


SKILLS = {
    "JavaScript": ["javascript", "ecmascript"], "TypeScript": ["typescript"],
    "Python": ["python"], "Java": ["java"], "SQL": ["sql", "mysql", "postgresql", "postgres"],
    "React": ["react", "react.js", "reactjs"], "Angular": ["angular"],
    "Vue": ["vue", "vue.js", "vuejs"], "Node.js": ["node.js", "nodejs"],
    "HTML/CSS": ["html", "css", "html5", "css3"],
    "Machine Learning": ["machine learning", "scikit-learn", "sklearn"],
    "Deep Learning": ["deep learning", "pytorch", "tensorflow", "keras"],
    "NLP": ["nlp", "natural language processing", "spacy", "nltk"],
    "Data Analysis": ["data analysis", "data analytics", "pandas", "power bi", "tableau"],
    "Cloud": ["aws", "azure", "gcp", "cloud computing"],
    "Docker": ["docker", "containerization"], "Kubernetes": ["kubernetes", "k8s"],
    "Git": ["git", "github", "version control"], "REST APIs": ["rest api", "rest apis", "restful api", "restful apis", "api development"],
    "Communication": ["communication", "presentation skills", "stakeholder management"],
    "Leadership": ["leadership", "team leadership", "mentoring"],
    "Project Management": ["project management", "agile", "scrum"],
    "C/C++/C#": ["c++", "c#", "cpp"], "Testing": ["unit testing", "test automation", "jest", "pytest"],
    "Linux": ["linux", "unix"], "Figma / UI UX": ["figma", "ui/ux", "user experience design"],
    "Cybersecurity": ["cybersecurity", "information security", "penetration testing"],
}
EDUCATION = [
    ("PhD", r"\b(?:ph\.?d\.?|doctorate|doctoral)\b"),
    ("Master's", r"\b(?:master'?s?|m\.?s\.?|m\.?sc\.?|mba)\b"),
    ("Bachelor's", r"\b(?:bachelor'?s?|b\.?s\.?|b\.?sc\.?|b\.?e\.?|b\.?tech)\b"),
    ("Associate's", r"\b(?:associate'?s?|a\.?a\.?|a\.?s\.?)\b"),
    ("Diploma / Certificate", r"\b(?:diploma|certificate)\b"),
]
STOP = set("a an and are as at be by for from has have in into is it of on or our that the this to with work experience required preferred ability strong excellent role team skills candidate responsibilities qualifications including years year job description must should will using use".split())
TOKEN = re.compile(r"[a-z][a-z+#.]{2,}")


def extract_text(filename, data):
    ext = Path(filename).suffix.lower()
    if ext in {".txt", ".md"}:
        return data.decode("utf-8-sig", errors="replace")
    if ext == ".pdf":
        try:
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(data))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception as exc:
            raise ValueError("Could not read this PDF. Try a text-based PDF or TXT file.") from exc
    if ext == ".docx":
        try:
            with ZipFile(io.BytesIO(data)) as archive:
                xml = archive.read("word/document.xml")
            root = ET.fromstring(xml)
            ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
            paragraphs = []
            for para in root.findall(".//w:p", ns):
                paragraphs.append("".join(node.text or "" for node in para.findall(".//w:t", ns)))
            return "\n".join(paragraphs)
        except (BadZipFile, KeyError, ET.ParseError) as exc:
            raise ValueError("Could not read this DOCX. Try saving it again or use TXT.") from exc
    raise ValueError("Use PDF, DOCX, TXT, or MD files.")


def _has_term(text, term):
    return re.search(r"(?<![a-z0-9])" + re.escape(term.lower()) + r"(?![a-z0-9])", text) is not None


def skills_in(text):
    lowered = text.lower()
    return [label for label, synonyms in SKILLS.items() if any(_has_term(lowered, term) for term in synonyms)]


def education_in(text):
    return [label for label, pattern in EDUCATION if re.search(pattern, text, re.I)]


def experience_requirement(text):
    range_match = re.search(r"\b(\d{1,2})\s*(?:-|–|—|to)\s*(\d{1,2})\s*\+?\s*(?:years?|yrs?)\b", text, re.I)
    if range_match:
        low, high = int(range_match.group(1)), int(range_match.group(2))
        return {"minimum": low, "maximum": high, "label": f"{low}-{high} years"}
    minimum_match = re.search(r"(?:at least|minimum(?: of)?|\b)(\d{1,2})\s*\+\s*(?:years?|yrs?)(?:\s+of)?\s+(?:professional\s+)?(?:experience|exp)", text, re.I)
    if minimum_match:
        low = int(minimum_match.group(1))
        return {"minimum": low, "maximum": None, "label": f"{low}+ years"}
    single = re.search(r"\b(\d{1,2})\s*(?:years?|yrs?)(?:\s+of)?\s+(?:professional\s+)?(?:experience|exp)\b", text, re.I)
    if single:
        low = int(single.group(1))
        return {"minimum": low, "maximum": None, "label": f"{low}+ years"}
    return None


def experience_section(text):
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if re.search(r"\b(work experience|professional experience|employment history|experience)\b", line, re.I)), None)
    if start is None:
        return ""
    end = next((i for i in range(start + 1, len(lines)) if re.match(r"\s*(education|skills|projects|certifications|awards)\b", lines[i], re.I)), min(start + 10, len(lines)))
    return "\n".join(lines[start:end])


def candidate_experience_months(text):
    section = experience_section(text)
    source = section or text
    month_names = {name.lower(): i for i, name in enumerate(("January February March April May June July August September October November December").split(), 1)}
    month_names.update({name[:3].lower(): i for i, name in enumerate(("January February March April May June July August September October November December").split(), 1)})
    pattern = r"(January|Jan\.?|February|Feb\.?|March|Mar\.?|April|Apr\.?|May|June|Jun\.?|July|Jul\.?|August|Aug\.?|September|Sep\.?|Sept\.?|October|Oct\.?|November|Nov\.?|December|Dec\.?)\s+(20\d{2})\s*(?:-|–|—|to)\s*(January|Jan\.?|February|Feb\.?|March|Mar\.?|April|Apr\.?|May|June|Jun\.?|July|Jul\.?|August|Aug\.?|September|Sep\.?|Sept\.?|October|Oct\.?|November|Nov\.?|December|Dec\.?|present|current)\s*(20\d{2})?"
    covered = set()
    import datetime
    for match in re.finditer(pattern, source, re.I):
        start_name, start_year, end_name, end_year = match.groups()
        start_idx = int(start_year) * 12 + month_names[start_name[:3].lower()]
        if end_name.lower() in {"present", "current"}:
            now = datetime.date.today()
            end_idx = now.year * 12 + now.month
        else:
            end_idx = int(end_year or start_year) * 12 + month_names[end_name[:3].lower()]
        if end_idx >= start_idx and end_idx - start_idx <= 600:
            covered.update(range(start_idx, end_idx + 1))
    if covered:
        return len(covered)
    explicit = re.findall(r"\b(\d{1,2})\s*\+?\s*(?:years?|yrs?)(?:\s+and\s+(\d{1,2})\s*months?)?(?:\s+of)?\s+(?:professional\s+)?experience\b", source, re.I)
    if explicit:
        return max(int(years) * 12 + int(months or 0) for years, months in explicit)
    return None


def experience_excerpt(text):
    section = experience_section(text)
    snippet = re.sub(r"\s+", " ", section).strip()
    snippet = re.sub(r"(?<=[A-Za-z])(?=(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+20\d{2})", " ", snippet, flags=re.I)
    return snippet[:240]


def tfidf_similarity(left, right):
    """Cosine similarity of TF-IDF weighted word vectors for two documents."""
    def terms(text):
        return [token for token in TOKEN.findall(text.lower()) if token not in STOP]
    docs = [terms(left), terms(right)]
    if not docs[0] or not docs[1]:
        return 0.0
    counts = [Counter(doc) for doc in docs]
    vocab = set(counts[0]) | set(counts[1])
    vectors = []
    for counter in counts:
        vectors.append({word: tf * math.log(1 + 2 / (1 + sum(word in doc for doc in docs))) for word, tf in counter.items()})
    dot = sum(vectors[0].get(w, 0) * vectors[1].get(w, 0) for w in vocab)
    norm = math.sqrt(sum(v * v for v in vectors[0].values()) * sum(v * v for v in vectors[1].values()))
    return dot / norm if norm else 0.0


def analyze_candidates(job_description, candidates):
    jd_skills = skills_in(job_description)
    jd_education = education_in(job_description)
    jd_experience = experience_requirement(job_description)
    jd_years = jd_experience["minimum"] if jd_experience else None
    results = []
    for candidate in candidates:
        text = candidate["text"]
        c_skills = skills_in(text)
        matched = [skill for skill in jd_skills if skill in c_skills]
        missing = [skill for skill in jd_skills if skill not in c_skills]
        c_education = education_in(text)
        c_months = candidate_experience_months(text)
        c_years = round(c_months / 12, 2) if c_months is not None else None
        skill_score = len(matched) / len(jd_skills) if jd_skills else 0.7
        if jd_experience is None:
            exp_score = 0.7
        elif jd_years == 0:
            exp_score = 1.0 if c_months is not None else 0.7
        else:
            exp_score = min(c_years or 0, jd_years) / jd_years
        edu_score = float(any(level in c_education for level in jd_education)) if jd_education else 0.7
        text_score = tfidf_similarity(job_description, text)
        score = round(100 * (skill_score * .55 + exp_score * .20 + edu_score * .15 + text_score * .10))
        results.append({
            "name": Path(candidate["filename"]).stem.replace("_", " ").replace("-", " "),
            "filename": candidate["filename"], "score": score,
            "skills": c_skills, "matched_skills": matched, "missing_skills": missing,
            "education": c_education, "experience_years": c_years, "experience_months": c_months,
            "experience_excerpt": experience_excerpt(text),
            "breakdown": {"skills": round(skill_score * 100), "experience": round(exp_score * 100), "education": round(edu_score * 100), "text_similarity": round(text_score * 100)},
        })
    results.sort(key=lambda item: (-item["score"], item["name"].casefold()))
    for rank, result in enumerate(results, 1):
        result["rank"] = rank
    return {
        "requirements": {"skills": jd_skills, "education": jd_education, "experience_years": jd_years, "experience_range": jd_experience["label"] if jd_experience else None},
        "weights": {"skills": 55, "experience": 20, "education": 15, "text_similarity": 10},
        "candidates": results,
        "notice": "NLP scores support recruiter review. They are not a hiring decision.",
    }
