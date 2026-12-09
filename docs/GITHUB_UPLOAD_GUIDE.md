# Git & GitHub Upload Guide

Target GitHub Repository:
- **Owner:** `simpnihar-cyber`
- **Repository Name:** `supply-chain-inventory-analytics-system`
- **URL:** `https://github.com/simpnihar-cyber/supply-chain-inventory-analytics-system`

> **Security Check Before Pushing:**
> `.gitignore` automatically excludes `.env`, `*.db`, `__pycache__/`, `.venv/`, and `*.zip`. Never commit private passwords, `.env`, or personal credentials.

---

## Step 1: Create the Empty Repository on GitHub
1. Log in to GitHub as **`simpnihar-cyber`**.
2. Click **New repository**.
3. Set Repository name to **`supply-chain-inventory-analytics-system`**.
4. Choose **Public** (or Private), and do **not** check "Add a README file" or ".gitignore" (they already exist locally).
5. Click **Create repository**.

## Step 2: Initialize Git & Push From PowerShell
```powershell
cd path\to\supply-chain-analytics-system
git init
git add .
git status
git commit -m "Complete Supply Chain & Inventory Analytics System for college submission"
git branch -M main
git remote add origin https://github.com/simpnihar-cyber/supply-chain-inventory-analytics-system.git
git push -u origin main
```

## Step 3: Verify on GitHub
Open `https://github.com/simpnihar-cyber/supply-chain-inventory-analytics-system` and confirm:
- `README.md`, `SETUP.bat`, `START_PROJECT.bat`, `RETRAIN_MODEL.bat`, `requirements.txt`, `.env.example`, and `.gitignore` are visible.
- `.env` and `supply_chain.db` are **not** uploaded.
