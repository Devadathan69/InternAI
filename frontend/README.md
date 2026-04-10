# OutreachX - Frontend 🎨

A stunning, responsive Glassmorphism dashboard built with React and Vite.

## 🚀 Setup
1. Install dependencies:
   ```bash
   npm install
   ```
2. Create a `.env.local` file:
   ```env
   VITE_SUPABASE_URL=your_url
   VITE_SUPABASE_ANON_KEY=your_key
   VITE_API_URL=http://localhost:5000
   ```
3. Run development server:
   ```bash
   npm run dev
   ```

## ✨ Features
- **Responsive Dashboard**: Stacks perfectly on mobile and desktop.
- **Academic Profiles**: Remembers your Branch, College, and Name using `localStorage`.
- **Live Preview**: See what the AI wrote for you before hitting send.
- **Glassmorphism UI**: Uses modern CSS blur effects, harmonious gradients, and the 'Outfit' typography.
- **SPA Routing**: Configured with `vercel.json` for seamless navigation.

## 📦 Deployment
The frontend is optimized for **Vercel**.
1. Connect your repo.
2. Set `VITE_API_URL` to your hosted Backend URL.
3. Vercel will automatically build and serve the `dist/` folder.

## 🛠️ Tech Stack
- React (Hooks & Functional Components)
- Vanilla CSS (Custom Glassmorphism system)
- Vite (Build Tool)
- Lucide-React (Icons)
