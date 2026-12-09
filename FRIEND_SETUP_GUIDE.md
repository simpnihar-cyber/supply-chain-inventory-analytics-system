# Beginner-Friendly Setup Guide (For Any Windows Laptop)

Follow these simple steps to download and run the **Supply Chain & Inventory Analytics System** on a fresh Windows laptop—no prior configuration required.

---

## Prerequisites (One-Time Check)
1. **Python 3.10 or newer**: Download from [python.org/downloads](https://www.python.org/downloads/).
   - **Important:** During installation, check **"Add Python to PATH"**.
2. **Git** (optional, if cloning from GitHub) or simply download the ZIP from GitHub (**Code -> Download ZIP**) and extract it.

---

## Step 1: Get the Project
- **Option A (GitHub Download ZIP):**
  1. Go to `https://github.com/simpnihar-cyber/supply-chain-inventory-analytics-system`
  2. Click the green **Code** button -> **Download ZIP**.
  3. Extract the ZIP folder to your Desktop or Documents.
- **Option B (Git Clone):**
  ```powershell
  git clone https://github.com/simpnihar-cyber/supply-chain-inventory-analytics-system.git
  cd supply-chain-inventory-analytics-system
  ```

---

## Step 2: Run One-Click Setup (`SETUP.bat`)
1. Open the extracted project folder.
2. Double-click **`SETUP.bat`**.
3. Wait 1–2 minutes while it automatically:
   - Creates an isolated `.venv` Python environment
   - Installs all required libraries (`requirements.txt`)
   - Creates the SQLite database (`database/supply_chain.db`)
   - Generates the 3,500+ record simulated dataset
   - Runs the ETL cleaning pipeline
   - Trains and saves the Machine Learning model (`ml/delivery_delay_model.joblib`)
4. When you see **"Setup Complete!"**, press any key to close the window.

---

## Step 3: Launch the Application (`START_PROJECT.bat`)
1. Double-click **`START_PROJECT.bat`**.
2. Your browser will automatically open **`http://127.0.0.1:5000`**.
3. Sign in using:
   - **Username:** `admin`
   - **Password:** `admin123` *(or whatever you configured in `.env`)*
4. Keep the black terminal window open while using the app. Press `CTRL + C` or close the terminal when done.

---

## Optional Commands
- **Retrain ML models anytime:** Double-click **`RETRAIN_MODEL.bat`**.
- **Run automated tests:** Open PowerShell in the project folder and run:
  ```powershell
  .venv\Scripts\pytest -v
  ```
- **Regenerate DOCX & PDF reports:**
  ```powershell
  .venv\Scripts\python.exe docs\generate_diagrams.py
  .venv\Scripts\python.exe docs\generate_report.py
  ```
