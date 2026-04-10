# OutreachX (InternAI) 🚀

OutreachX is a professional, AI-powered automation engine designed to help college students (specifically from Mar Athanasius College of Engineering, Kothamangalam) secure internships at Kochi's top IT firms.

It automates the entire process: from scraping valid recruitment leads to generating hyper-personalized emails using Gemini AI and scheduling them via Gmail.

## 🏗️ Architecture
The project is built with a modern decoupled architecture:
- **Frontend**: [React (Vite)](./frontend) with a stunning Glassmorphism UI.
- **Backend**: [Flask (Python)](./backend) handling AI generation, web scraping, and email scheduling.
- **Database**: Supabase (PostgreSQL) for lead management and tracking.
- **AI**: Gemini 2.5 Flash for professional content generation.

## 🌟 Key Features
- **Smart Scraper**: Deep-crawls directories like Infopark and SmartCity to find real HR and Career contacts.
- **AI Personalization**: Automatically injects your resume details, academic background (Branch, Year, College), and internship dates into professional outreach emails.
- **Responsive Dashboard**: Fully usable on mobile and desktop.
- **Email History**: Tracks sent, pending, and failed applications.

## 🚀 Getting Started

### Prerequisites
- Python 3.10+
- Node.js 18+
- Supabase Account
- Google Gemini API Key
- Gmail App Password (for automated sending)

### Quick Start
1. Clone the repo:
   ```bash
   git clone https://github.com/YOUR_USERNAME/OutreachX.git
   ```
2. Follow instructions in the [Backend README](./backend/README.md).
3. Follow instructions in the [Frontend README](./frontend/README.md).

---

## 📄 License
This project is developed for educational and personal outreach purposes.
