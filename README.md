# MoonFade Studio — free online prototype

This app accepts an audio file, applies a slowed + echo effect, searches Openverse for a landscape image, and renders a 1080p MP4.

## Important
Only upload audio you created, own, or are authorised to edit and publish. The app does not download audio from YouTube, Spotify, or other streaming services.

Openverse returns openly licensed image results. The app requests commercially usable results and displays a source/credit file, but you must still open the original image page and confirm the exact licence and attribution requirements before publishing.

## Deploy online for free with Streamlit Community Cloud

1. Create a GitHub account if you do not already have one.
2. Create a **new public repository** called `moonfade-studio`.
3. Upload these files to the repository:
   - `app.py`
   - `requirements.txt`
4. Go to https://share.streamlit.io/ and sign in with GitHub.
5. Choose **Create app**.
6. Select the `moonfade-studio` repository, branch `main`, and main file path `app.py`.
7. Deploy.
8. Streamlit will give you a website address ending in `streamlit.app`.

The Streamlit app runs in the cloud. You do not need to install Python or FFmpeg on your own computer.

## Use
1. Open your new Streamlit website.
2. Upload an MP3, WAV, M4A, FLAC, OGG or AAC file.
3. Use a descriptive filename, for example `Arctic Monkeys - 505.mp3`.
4. The app starts processing automatically as soon as the upload finishes.
5. Download the MP4 and the visual-credit text file.

## Free-tier limitations
- Streamlit Community Cloud is free, but resources and upload limits can change.
- The app may sleep when unused and take a little time to wake up.
- Large tracks or long videos may time out or exceed free resource limits.
- Uploaded audio and generated files are temporary; the app does not keep a permanent library.
- The app currently creates a single-image video with a subtle zoom, not an AI-generated animated scene.

## How to improve the visual match
The app reads the audio tags and filename. It has a specific visual search rule for `505` / `Arctic Monkeys`, and basic keyword rules for other titles. For best results, name files `Artist - Song Title.mp3` and make sure the audio metadata is correct.

## Files
- `app.py`: complete Streamlit app
- `requirements.txt`: Python dependencies
