# DiffLens — Smart File Compare

A professional side-by-side file comparison tool built with Python and Flask. Inspired by Beyond Compare.

## Features

- **Side-by-side diff** with synchronized scrolling
- **Character-level highlighting** within changed lines
- **Change region navigation** — jump between diffs with keyboard or buttons
- **In-diff search** (Ctrl+F) with match navigation
- **Drag-and-drop** or file picker for uploading files
- **Paste text** directly for quick ad-hoc comparisons
- **Swap** left/right sides instantly
- **Statistics bar** showing added, deleted, modified, and unchanged lines
- **Minimap** showing change distribution across the file
- **Auto encoding detection** for non-UTF-8 files
- **Dark theme** with a modern, clean UI

## Run Locally

```bash
pip install -r requirements.txt
python app.py
```

Open **http://localhost:5000** in your browser.

## Deploy Free on Render

1. Push this repo to GitHub
2. Go to [render.com](https://render.com) and sign up (free)
3. Click **New > Web Service**
4. Connect your GitHub repo
5. Render auto-detects `render.yaml` — just click **Deploy**
6. Your app will be live at `https://difflens-xxxx.onrender.com`

## Deploy with Docker

```bash
docker build -t difflens .
docker run -p 5000:10000 difflens
```

Open **http://localhost:5000**.

## Keyboard Shortcuts

| Shortcut    | Action                 |
| ----------- | ---------------------- |
| Alt + Down  | Next change region     |
| Alt + Up    | Previous change region |
| Ctrl + F    | Open search            |
| Enter       | Next search match      |
| Shift+Enter | Previous search match  |
| Escape      | Close search           |

## Project Structure

```
Beyond_compare/
├── app.py              # Flask server + diff engine
├── templates/
│   └── index.html      # Full UI (HTML + CSS + JS)
├── requirements.txt    # Python dependencies
├── Dockerfile          # Container build
├── Procfile            # Process command for PaaS
├── render.yaml         # Render.com auto-deploy config
├── runtime.txt         # Python version pin
└── .gitignore
```
