import google.generativeai as genai

def generate_email_content(resume, company, dates, duration, api_key):
    if not api_key:
        return "Error: Gemini API key not provided."
        
    try:
        genai.configure(api_key=api_key)
        # Using gemini-1.5-flash which is the stable available standard.
        # (Correcting the 2.5-flash typo to 1.5-flash for deployment stability)
        model = genai.GenerativeModel('gemini-2.5-flash')
        
        # Academic details from metadata
        college = resume.get('college', 'Mar Athanasius College of Engineering Kothamangalam')
        branch = resume.get('branch', 'CSE')
        year = resume.get('year', 'Second Year')
        name = resume.get('name', 'Applicant')

        prompt = f"""
        Write a short, professional, human-like internship application email.
        
        Introduction: Start with "My name is {name}, and I am a {year} student pursuing {branch} at {college}."
        Main Body: Express interest in an internship at {company.get('name', 'Company')} for {duration} during {dates}.
        Skills/Projects: Highlight 1 relevant point from: {resume.get('skills', '')} | {resume.get('projects', '')}
        
        Requirements:
        - Highly professional but brief (under 120 words).
        - Explicitly mention that the resume is attached below for review.
        - Ask if they are accepting interns for the specified period.
        - Do not include subject line, just the email body.
        - Sound human, not like an AI assistant.
        """
        
        response = model.generate_content(prompt)
        if not response.text:
            return "Error: Gemini returned an empty response. Check safety settings or prompt quality."
        return response.text.strip()
    except Exception as e:
        error_msg = str(e)
        if "API_KEY_INVALID" in error_msg:
            return "Error: Invalid Gemini API Key. Please check your settings."
        if "quota" in error_msg.lower():
            return "Error: Gemini API quota exceeded or rate limited."
        return f"Error generating email: {error_msg}"
