# ig-transcriber

Paste an Instagram reel URL, get a transcript. Works as a CLI, a tiny web app, or a deployed site behind a password.

## Setup (one time)

1. Install ffmpeg and put it on your PATH.
   - Windows: `winget install Gyan.FFmpeg`, then close + reopen PowerShell.
   - Verify: `ffmpeg -version`
2. `pip install -r requirements.txt`
3. Create a file named `.env` in this folder with:
   ```
   OPENAI_API_KEY=sk-your-key-here
   ```
   (Copy `.env.example` and paste your real key in.)

## Web app (local)

```
python app.py
```

Open http://localhost:5000, paste the reel URL, hit Transcribe.

## Command line

```
python transcribe.py https://www.instagram.com/reel/XXXXXXXXXXX/
```

Transcript goes to stdout, progress to stderr — so you can pipe:

```
python transcribe.py <url> > transcript.txt
```

## Deploy to Railway (with password gate)

Why Railway: it builds Python apps automatically and lets us install `ffmpeg` via `nixpacks.toml`. Free tier covers personal use.

1. **Generate a strong password.** In PowerShell:
   ```
   -join ((48..57) + (65..90) + (97..122) | Get-Random -Count 24 | % {[char]$_})
   ```
   Save it somewhere — you'll paste it into Railway and use it to log in.
2. **Push this folder to GitHub.** Create a new repo, then:
   ```
   git add .
   git commit -m "initial"
   git branch -M main
   git remote add origin https://github.com/<you>/<repo>.git
   git push -u origin main
   ```
   (`.env` is gitignored — your API key won't get committed.)
3. **Go to https://railway.app**, sign in with GitHub, click **New Project → Deploy from GitHub repo**, pick this repo.
4. In the project, open **Variables** and set:
   - `OPENAI_API_KEY` = your OpenAI key
   - `APP_PASSWORD` = the password you generated in step 1
5. Railway builds and gives you a URL like `https://your-app.up.railway.app`. Open it — browser pops a login dialog. Username = anything; password = `APP_PASSWORD`.
6. **Set a spending cap on OpenAI** at https://platform.openai.com/account/limits — last line of defense if anything ever leaks.

### Notes
- Auth is HTTP Basic over HTTPS (Railway provides HTTPS automatically). Browser remembers credentials per session.
- If `APP_PASSWORD` is unset, the app runs without auth — fine for local, **never** deploy that way.
- Long reels can take 60+ seconds. The Procfile sets a 180s gunicorn timeout to be safe.
