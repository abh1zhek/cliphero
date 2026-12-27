# Clipper

Long video in, short 9:16 clips with burned-in Noto Sans subtitles out.

## Run locally
Install ffmpeg and the Noto Sans font, then:

    pip install -r requirements.txt
    streamlit run app.py

## Put it on GitHub
Create an empty repo on github.com, then:

    git init
    git add .
    git commit -m "First version"
    git branch -M main
    git remote add origin https://github.com/YOUR_USERNAME/clipper.git
    git push -u origin main

## Deploy
On share.streamlit.io choose "Create app", pick the repo, main file `app.py`.
`packages.txt` installs ffmpeg and fonts there.

## Notes
- YouTube often blocks downloads from cloud servers. Upload the file there instead.
- The free tier has limited memory: use short videos and the tiny or base model.
- Clip picking is a simple rule-based score, so check the timestamps.
- Only clip videos you own or have permission to use.
