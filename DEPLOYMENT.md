# 🚀 PDF-Tools Deployment Guide

> **This application is a full-stack Flask backend** (Python + PostgreSQL + Celery + Redis).  
> It **cannot** be hosted on GitHub Pages (static files only).  
> Use **Render.com** (free tier) or similar PaaS for live hosting.

---

## 📋 Table of Contents

- [Why Not GitHub Pages?](#why-not-github-pages)
- [Hosting Architecture](#hosting-architecture)
- [Step 1: Push Code to GitHub](#step-1-push-code-to-github)
- [Step 2: Deploy on Render.com (Free)](#step-2-deploy-on-rendercom-free)
- [Step 3: Configure Environment Variables](#step-3-configure-environment-variables)
- [Step 4: Set Up the Database](#step-4-set-up-the-database)
- [Alternative Hosting Options](#alternative-hosting-options)
- [Troubleshooting](#troubleshooting)

---

## Why Not GitHub Pages?

| Feature | GitHub Pages | This App Needs |
|---------|-------------|----------------|
| Static HTML/CSS/JS | ✅ Yes | ✅ Yes |
| Python Backend (Flask) | ❌ No | ✅ Yes |
| PostgreSQL Database | ❌ No | ✅ Yes |
| File Upload & Processing | ❌ No | ✅ Yes |
| Background Tasks (Celery) | ❌ No | ✅ Yes |
| Redis | ❌ No | ✅ Yes |

**GitHub Pages only serves static files.** This app requires a Python runtime, a database, and server-side processing.

---

## Hosting Architecture

```
┌─────────────┐     ┌──────────────────┐     ┌──────────────┐
│   GitHub     │────▶│  Render.com      │────▶│  PostgreSQL  │
│  Repository  │     │  (Web Service)   │     │  (Free DB)   │
└─────────────┘     └──────────────────┘     └──────────────┘
    Code             Flask + Gunicorn          Data Storage
```

---

## Step 1: Push Code to GitHub

### If you already have a GitHub repo connected:

```bash
# Check your current remote
git remote -v

# Stage all changes
git add .

# Commit
git commit -m "Add deployment configuration (Procfile, render.yaml, gunicorn)"

# Push to GitHub
git push origin main
```

### If you need to create a new repo:

1. Go to [github.com/new](https://github.com/new) and create a new repository
2. Run these commands:

```bash
git init
git add .
git commit -m "Initial commit - PDF Tools application"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/Pdf-Tools.git
git push -u origin main
```

---

## Step 2: Deploy on Render.com (Free)

### Option A: One-Click Deploy (Recommended)

1. Go to [render.com](https://render.com) and sign up (free)
2. Click **"New +"** → **"Blueprint"**
3. Connect your GitHub account and select the `Pdf-Tools` repository
4. Render will detect the `render.yaml` file and auto-configure:
   - ✅ Web service (Python + Gunicorn)
   - ✅ PostgreSQL database (free tier)
   - ✅ Auto-generated `SECRET_KEY`
5. Click **"Apply"** — your app will deploy in ~5 minutes

### Option B: Manual Setup

1. Go to [render.com](https://render.com) → **"New +"** → **"Web Service"**
2. Connect your GitHub repo
3. Configure:
   - **Name**: `pdf-tools`
   - **Runtime**: `Python`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn run:app --bind 0.0.0.0:$PORT --workers 4 --timeout 120`
4. Add a PostgreSQL database:  
   **"New +"** → **"PostgreSQL"** → Select **Free** plan

---

## Step 3: Configure Environment Variables

In Render Dashboard → Your Service → **Environment**:

| Variable | Value | Required |
|----------|-------|----------|
| `SECRET_KEY` | Auto-generated or your own | ✅ Yes |
| `DATABASE_URL` | Auto-linked from Render PostgreSQL | ✅ Yes |
| `FLASK_ENV` | `production` | ✅ Yes |
| `MAIL_SERVER` | `smtp.gmail.com` | Optional |
| `MAIL_PORT` | `587` | Optional |
| `MAIL_USERNAME` | Your email | Optional |
| `MAIL_PASSWORD` | Your app password | Optional |
| `GROK_API_KEY` | Your API key | Optional |

> **⚠️ Security**: Never commit `.env` files to GitHub. Use the platform's environment variable settings.

---

## Step 4: Set Up the Database

Render's free PostgreSQL will auto-run Flask-Migrate on first boot. If manual setup is needed:

```bash
# SSH into Render shell or run locally
flask db upgrade
```

---

## Alternative Hosting Options

| Platform | Free Tier | PostgreSQL | Best For |
|----------|-----------|------------|----------|
| **[Render](https://render.com)** | ✅ Yes | ✅ Free | ⭐ Recommended |
| **[Railway](https://railway.app)** | ✅ $5 credit | ✅ Yes | Quick deploys |
| **[PythonAnywhere](https://pythonanywhere.com)** | ✅ Yes | MySQL only | Simple apps |
| **[Heroku](https://heroku.com)** | ❌ Paid only | Add-on | Enterprise |
| **[Fly.io](https://fly.io)** | ✅ Limited | ✅ Yes | Global edge |

---

## Troubleshooting

### Build fails with `pip install` errors
- Ensure all system dependencies are available (e.g., `libpoppler` for pdf2image)
- Add a `runtime.txt` with `python-3.12.0` to pin Python version

### App crashes on startup
- Check Render logs: Dashboard → Service → **Logs**
- Common issue: Missing `DATABASE_URL` environment variable
- Ensure `SECRET_KEY` is set

### Database connection errors
- Verify `DATABASE_URL` is linked from Render PostgreSQL service
- Check that the database is in the same region as the web service

### Static files not loading
- Flask serves static files in development; in production configure `whitenoise` or serve via CDN

---

## Files Added for Deployment

| File | Purpose |
|------|---------|
| `Procfile` | Tells Render/Heroku how to start the app |
| `render.yaml` | Render Blueprint for one-click deployment |
| `DEPLOYMENT.md` | This deployment guide |

## Changes Made

| File | Change |
|------|--------|
| `.gitignore` | Allow `DEPLOYMENT.md`, `.github/`, added `.env` security |
| `requirements.txt` | Added `gunicorn` production server |

---

*Generated on 2026-02-12 • PDF-Tools Deployment Report*
