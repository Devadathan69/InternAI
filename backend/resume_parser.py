import pdfplumber
import re

def parse_resume_pdf(filepath):
    text = ""
    try:
        with pdfplumber.open(filepath) as pdf:
            for page in pdf.pages:
                extracted = page.extract_text()
                if extracted:
                    text += extracted + "\n"
    except Exception as e:
        print(f"Error parsing PDF: {e}")
        return {"raw_text": "", "name": "Unknown", "skills": "", "projects": ""}

    # Basic heuristic extraction
    # Try to find a name as the first few words on the first non-empty line
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    name = "Unknown User"
    if lines:
        name_match = re.match(r'^([A-Z][a-z]+(?:\s[A-Z][a-z]+)+)', lines[0])
        if name_match:
            name = name_match.group(1)
        else:
            name = lines[0][:50] # fallback to first line
            
    # Finding skills (Looking for a section labeled Skills)
    skills = ""
    skill_match = re.search(r'(?i)(?:Skills|Technologies)(.*?)(?:Experience|Projects|Education|$)', text, re.DOTALL)
    if skill_match:
        skills = skill_match.group(1).replace('\n', ', ').strip()
        
    projects = ""
    project_match = re.search(r'(?i)(?:Projects)(.*?)(?:Experience|Education|Skills|$)', text, re.DOTALL)
    if project_match:
        projects = project_match.group(1).strip()
        
    return {
        "raw_text": text,
        "name": name,
        "skills": skills[:1000],
        "projects": projects[:1000]
    }
