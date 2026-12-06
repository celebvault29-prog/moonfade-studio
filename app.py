
import os
import re
import hashlib
import subprocess
import tempfile
from pathlib import Path

import requests
import streamlit as st
from PIL import Image
from mutagen import File as MutagenFile
import imageio_ffmpeg

st.set_page_config(
    page_title="MoonFade Studio",
    page_icon="🌙",
    layout="centered"
)

st.markdown("""
<style>
    .stApp {
        background: #0d1420;
        color: #f4f2ed;
    }
    section[data-testid="stSidebar"] {
        background: #111d2b;
    }
    div[data-testid="stFileUploader"] {
        border: 1px solid #34465b;
        border-radius: 12px;
    }
    .moon-title {
        font-size: 2.25rem;
        font-weight: 700;
        letter-spacing: -1px;
    }
    .moon-sub {
        color: #aab7c7;
        margin-top: -12px;
    }
</style>
""", unsafe_allow_html=True)

st.markdown(
    '<div class="moon-title">MOONFADE STUDIO</div>',
    unsafe_allow_html=True
)
st.markdown(
    '<div class="moon-sub">Upload a track. Get a finished slowed + reverb video.</div>',
    unsafe_allow_html=True
)

st.write("")

st.info(
    "Only upload audio that you created, own, or have permission to edit "
    "and publish. The app does not download music from streaming services."
)

uploaded = st.file_uploader(
    "Upload your audio file",
    type=["mp3", "wav", "m4a", "flac", "ogg", "aac"],
    help="Upload an audio file such as Artist - Song Title.mp3."
)


def clean_text(value):
    if isinstance(value, (list, tuple)):
        value = value[0] if value else ""
    return str(value or "").strip()


def read_tags(path):
    title = ""
    artist = ""

    try:
        tags = MutagenFile(str(path), easy=True)

        if tags:
            title = clean_text(tags.get("title", [""]))
            artist = clean_text(tags.get("artist", [""]))

    except Exception:
        pass

    stem = path.stem.replace("_", " ").replace("-", " ").strip()

    if not title:
        title = stem

    return title, artist


def visual_search_query(title, artist):
    combined = f"{title} {artist}".lower()

    if "505" in combined or "arctic monkeys" in combined:
        return (
            "cinematic empty road night drive headlights "
            "atmospheric film photography"
        )

    mood_terms = {
        "sad": "lonely rainy city night cinematic",
        "heartbreak": "lonely rainy window night cinematic",
        "love": "dreamy sunset city lights cinematic",
        "summer": "warm summer evening golden hour cinematic",
        "night": "night drive empty road headlights cinematic",
        "dark": "moody dark city street cinematic",
        "dream": "dreamy clouds dusk atmospheric cinematic",
        "rain": "rainy city street reflections night cinematic",
        "ocean": "dark ocean horizon dusk cinematic",
        "star": "starry night sky landscape cinematic",
        "space": "stars galaxy night sky cinematic",
        "home": "quiet suburban street dusk nostalgic cinematic",
    }

    for word, query in mood_terms.items():
        if word in combined:
            return query

    short_title = re.sub(r"[^a-zA-Z0-9 ]", " ", title)
    short_title = " ".join(short_title.split()[:5])

    if short_title:
        return f"{short_title} atmospheric cinematic landscape photography"

    return "nostalgic atmospheric cinematic night landscape"


def find_open_image(query):
    endpoint = "https://api.openverse.org/v1/images/"

    headers = {
        "User-Agent": "MoonFadeStudio/1.1"
    }

    queries = [query]

    if "night drive" in query.lower():
        queries.extend([
            "night road headlights",
            "empty road at night",
            "cinematic road at dusk",
        ])
    else:
        queries.extend([
            "cinematic landscape photography",
            "atmospheric landscape at dusk",
        ])

    seen = set()
    last_status = None

    for search_term in queries:
        params = {
            "q": search_term,
            "page_size": 20,
            "license_type": "commercial",
            "aspect_ratio": "wide",
            "filter_dead": "true",
        }

        try:
            response = requests.get(
                endpoint,
                params=params,
                headers=headers,
                timeout=25
            )

            last_status = response.status_code
            response.raise_for_status()

            results = response.json().get("results", [])

        except requests.RequestException:
            continue

        except ValueError:
            continue

        for item in results:
            image_url = item.get("url") or item.get("thumbnail")

            if not image_url or image_url in seen:
                continue

            seen.add(image_url)

            width = item.get("width") or 0
            height = item.get("height") or 0

            # Dimensions are sometimes missing from Openverse results.
            # Do not reject an image just because they are unavailable.
            if width and height and width / height < 1.15:
                continue

            return item

    if last_status == 429:
        raise RuntimeError(
            "Openverse is temporarily limiting image searches. "
            "Wait a few minutes and try again."
        )

    raise RuntimeError(
        "No suitable image was found. Try again later or try another track."
    )


def download_and_prepare_image(item, destination):
    headers = {
        "User-Agent": "MoonFadeStudio/1.1"
    }

    possible_urls = []

    for candidate in (item.get("url"), item.get("thumbnail")):
        if candidate and candidate not in possible_urls:
            possible_urls.append(candidate)

    last_error = None

    for image_url in possible_urls:
        temp_image = destination.with_suffix(".download")

        try:
            response = requests.get(
                image_url,
                headers=headers,
                timeout=30
            )

            response.raise_for_status()
            temp_image.write_bytes(response.content)

            with Image.open(temp_image) as im:
                im = im.convert("RGB")
                im.save(
                    destination,
                    format="JPEG",
                    quality=94
                )

            temp_image.unlink(missing_ok=True)
            return

        except Exception as exc:
            last_error = exc

            try:
                temp_image.unlink(missing_ok=True)
            except Exception:
                pass

    raise RuntimeError(
        f"The image was found but could not be downloaded: {last_error}"
    )


def render_video(audio_path, image_path, output_path):
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

    audio_filter = (
        "[1:a]aresample=44100,"
        "asetrate=38808,"
        "aresample=44100,"
        "aecho=0.88:0.90:75|150:0.16|0.09,"
        "alimiter=limit=0.95[a]"
    )

    video_filter = (
        "scale=1920:1080:force_original_aspect_ratio=increase,"
        "crop=1920:1080,"
        "zoompan=z='min(zoom+0.00012,1.06)':"
        "x='iw/2-(iw/zoom/2)':"
        "y='ih/2-(ih/zoom/2)':"
        "d=1:s=1920x1080:fps=30,"
        "format=yuv420p"
    )

    command = [
        ffmpeg,
        "-y",
        "-loop", "1",
        "-framerate", "30",
        "-i", str(image_path),
        "-i", str(audio_path),
        "-filter_complex", audio_filter,
        "-map", "0:v:0",
        "-map", "[a]",
        "-vf", video_filter,
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        "-movflags", "+faststart",
        str(output_path),
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=1800
    )

    if result.returncode != 0:
        error = (result.stderr or "Unknown FFmpeg error")[-2500:]
        raise RuntimeError(f"Video rendering failed:\n{error}")


def make_credit_text(item):
    creator = item.get("creator") or "Creator not listed"
    title = item.get("title") or "Untitled image"
    license_name = item.get("license") or "See source page"
    license_version = item.get("license_version") or ""

    source_page = (
        item.get("foreign_landing_url")
        or item.get("detail_url")
        or ""
    )

    attribution = item.get("attribution") or ""

    return (
        "VISUAL CREDIT — MOONFADE STUDIO\n\n"
        f"Image: {title}\n"
        f"Creator: {creator}\n"
        f"Licence: {license_name} {license_version}\n"
        f"Source: {source_page}\n"
        f"Attribution: {attribution}\n\n"
        "Check the source page and licence terms before publishing."
    )


if uploaded is not None:
    uploaded_bytes = uploaded.getvalue()

    current_hash = hashlib.sha256(
        uploaded_bytes
    ).hexdigest()

    st.caption(
        f"Selected file: {uploaded.name} · "
        f"{uploaded.size / (1024 * 1024):.1f} MB"
    )

    if uploaded.size > 80 * 1024 * 1024:
        st.error(
            "This free demo is limited to 80 MB per upload. "
            "Try a smaller audio file."
        )

    elif st.session_state.get("processed_hash") != current_hash:

        with st.spinner(
            "Processing your track and finding a visual. "
            "This can take a few minutes..."
        ):

            try:
                with tempfile.TemporaryDirectory() as temp_dir:

                    work = Path(temp_dir)

                    safe_name = re.sub(
                        r"[^a-zA-Z0-9._-]",
                        "_",
                        uploaded.name
                    )

                    audio_path = work / safe_name
                    audio_path.write_bytes(uploaded_bytes)

                    title, artist = read_tags(audio_path)

                    query = visual_search_query(
                        title,
                        artist
                    )

                    image_item = find_open_image(query)

                    image_path = work / "background.jpg"

                    download_and_prepare_image(
                        image_item,
                        image_path
                    )

                    output_path = work / "MoonFade_Slowed_Reverb.mp4"

                    render_video(
                        audio_path,
                        image_path,
                        output_path
                    )

                    st.session_state["processed_hash"] = current_hash
                    st.session_state["video_bytes"] = output_path.read_bytes()
                    st.session_state["credits"] = make_credit_text(image_item)
                    st.session_state["track_title"] = title
                    st.session_state["track_artist"] = artist
                    st.session_state["visual_query"] = query
                    st.session_state["image_item"] = image_item

            except requests.RequestException as exc:
                st.error(f"Image service error: {exc}")

            except subprocess.TimeoutExpired:
                st.error(
                    "Rendering took too long on the free server. "
                    "Try a shorter audio file."
                )

            except Exception as exc:
                st.error(str(exc))

    if st.session_state.get("processed_hash") == current_hash:

        image_item = st.session_state["image_item"]

        st.success("Your video is ready.")

        st.write(
            f"**Track detected:** {st.session_state['track_title']}"
            + (
                f" — {st.session_state['track_artist']}"
                if st.session_state["track_artist"]
                else ""
            )
        )

        st.write(
            f"**Visual search:** {st.session_state['visual_query']}"
        )

        st.video(st.session_state["video_bytes"])

        st.download_button(
            "Download finished MP4",
            data=st.session_state["video_bytes"],
            file_name="MoonFade_Slowed_Reverb.mp4",
            mime="video/mp4",
            type="primary",
            use_container_width=True,
        )

        st.download_button(
            "Download visual credit information",
            data=st.session_state["credits"],
            file_name="MoonFade_visual_credits.txt",
            mime="text/plain",
            use_container_width=True,
        )

        source = (
            image_item.get("foreign_landing_url")
            or image_item.get("detail_url")
        )

        st.caption(
            f"Visual: {image_item.get('title') or 'Openly licensed image'} · "
            f"Creator: {image_item.get('creator') or 'Not listed'} · "
            f"Licence: {image_item.get('license') or 'Check source'}"
        )

        if source:
            st.markdown(
                f"[View original image and licence]({source})"
            )

        st.markdown(
            "[Photos and visual search powered by Openverse](https://openverse.org/)"
        )


st.divider()

st.caption(
    "MoonFade Studio is an automated editing helper, not a music-licensing "
    "service. You are responsible for having permission to use and publish "
    "the uploaded recording."
)
