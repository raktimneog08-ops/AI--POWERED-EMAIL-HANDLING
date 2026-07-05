# AuraMail AI Platform

A unified, AI-powered email management platform featuring a fast modern UI and seamless Gmail integration.

## Features
- **Live Gmail Integration**: Dynamically fetches your threads using your native Gmail account.
- **Smart Categorization**: Accurately maps Gmail labels (Starred, Important, Unread) to a beautiful UI hierarchy.
- **AI Ghostwriter**: Employs Google Gemini to draft context-aware, personalized email replies instantly.
- **AI Refinements**: Includes quick actions to make drafts shorter, more professional, or completely rewritten.
- **Built for Speed**: A decoupled architecture with a FastAPI Python backend and a React/Vite frontend.

## Architecture Summary
For a detailed look at the system design, see [architecture.md](./architecture.md).

## Getting Started

Follow these steps to get the project running locally.

### 1. Backend Setup (FastAPI)
1. Navigate to the backend directory:
   ```bash
   cd backend
   ```
2. Create and activate a Python virtual environment:
   ```bash
   python -m venv venv
   # On Windows:
   .\venv\Scripts\activate
   # On Mac/Linux:
   source venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. **Environment Variables**:
   - Copy `.env.example` to `.env`
   - Add your Google Gemini API Key: `GEMINI_API_KEY=your_key_here`
5. **Google Authentication**:
   - Obtain a `credentials.json` from the Google Cloud Console (with Gmail Read/Write scopes).
   - Place `credentials.json` in the `backend` directory.
6. Start the backend server:
   ```bash
   uvicorn main:app --reload --port 8000
   ```

### 2. Frontend Setup (React + Vite)
1. Open a new terminal and navigate to the frontend directory:
   ```bash
   cd frontend
   ```
2. Install node dependencies:
   ```bash
   npm install
   ```
3. Start the Vite development server:
   ```bash
   npm run dev
   ```
4. Access the web interface at `http://localhost:5173`.
