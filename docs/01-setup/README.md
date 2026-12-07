# Phase 1: Setup

**Goal:** a clean, safe project folder with everything installed and secrets protected before any code is written.

## What gets built

- Project folder with `data/` and `output/` subfolders
- Git repo with a `.gitignore` committed first
- Python virtual environment with the required packages
- `.env` file holding the API key (never committed)
- `.env.example` template (committed, holds no real key)

## Steps

### 1. Create the folder, protect it, and install packages

```bash
mkdir -p ~/ir-agent-project/{data,output} && cd ~/ir-agent-project
git init
cat > .gitignore << 'EOF'
# Secrets
.env
*.key

# Course material and graded work
data/
output/

# Python clutter
.venv/
__pycache__/
*.pyc
EOF
git add .gitignore && git commit -m "Add .gitignore before any code or secrets"
python3 -m venv .venv && source .venv/bin/activate
pip install anthropic pandas openpyxl python-dotenv
pip freeze > requirements.txt
```

### 2. Add the API key

1. Create a key in the Claude Console (console.anthropic.com → API Keys).
2. Set a monthly spending limit in the Console.
3. Store the key locally:

```bash
read -s -p "Paste API key: " KEY && echo "ANTHROPIC_API_KEY=$KEY" > .env && unset KEY && chmod 600 .env
echo "ANTHROPIC_API_KEY=your-key-here" > .env.example
```

`read -s` hides the key as you paste it, so it never shows on screen or lands in your shell history.

### 3. Add the evidence files

Copy the evidence workbook and project brief into `data/`. From WSL, your Windows Downloads folder is under `/mnt/c/Users/<your-windows-username>/Downloads/`.

```bash
cp /mnt/c/Users/<your-windows-username>/Downloads/<workbook>.xlsx data/
cp /mnt/c/Users/<your-windows-username>/Downloads/<brief>.docx data/
```

## Verify

```bash
git status                                   # .env, data/, output/ must NOT appear
pip list | grep -E "anthropic|pandas|openpyxl|dotenv"
python -c "from dotenv import load_dotenv; import os; load_dotenv(); print('Key loaded:', bool(os.getenv('ANTHROPIC_API_KEY')))"
```

Expected: a clean `git status`, all four packages listed, and `Key loaded: True`.

## Security checklist

- [ ] `.gitignore` committed before anything else
- [ ] `.env` has `600` permissions (only you can read it)
- [ ] Spending limit set in the Claude Console
- [ ] GitHub repo is private, with push protection on
