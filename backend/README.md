# OutreachX - Backend 🐍

The engine of OutreachX, written in Python using Flask.

## 🚀 Setup
1. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # or venv\Scripts\activate on Windows
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Create a `.env` file:
   ```env
   SUPABASE_URL=your_url
   SUPABASE_KEY=your_key
   ```
4. Run the server:
   ```bash
   python app.py
   ```

## 🛠️ Components
- **`app.py`**: The REST API handling authentication, stats, and scheduling.
- **`scraper.py`**: High-performance multi-threaded crawler with deep-crawl capability for Infopark/SmartCity.
- **`ai_generator.py`**: Integrates with Gemini 2.5 Flash to write personalized cover emails.
- **`email_sender.py`**: Handles SMTP connection with Gmail and attachment (Resume) management.
- **`resume_parser.py`**: Extracts text and skills from uploaded PDFs using `pdfplumber`.

## 🛰️ API Endpoints
- `GET /api/companies`: Fetch scraped leads.
- `GET /api/stats`: User application statistics.
- `POST /api/scrape`: Trigger a manual scrape task.
- `POST /api/queue_emails`: Process and schedule AI-generated emails.
- `POST /api/preview_email`: Live AI preview for a specific company.

## 📦 Deployment
The backend is prepared with a `Procfile` for deployment on **Render** or **Heroku**.
Make sure to set `SUPABASE_URL` and `SUPABASE_KEY` in your production environment variables.
