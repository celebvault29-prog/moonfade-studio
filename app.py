        "format=yuv420p"
    )

    command = [
        ffmpeg, "-y",
        "-loop", "1", "-framerate", "30", "-i", str(image_path),
        "-i", str(audio_path),
        "-filter_complex", audio_filter,
        "-map", "0:v:0", "-map", "[a]",
        "-vf", video_filter,
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart",
        str(output_path),
    ]

    result = subprocess.run(command, capture_output=True, text=True, timeout=1800)
    if result.returncode != 0:
        error = (result.stderr or "Unknown FFmpeg error")[-2500:]
        raise RuntimeError(f"Video rendering failed:\n{error}")

def make_credit_text(item):
    creator = item.get("creator") or "Creator not listed"
    title = item.get("title") or "Untitled image"
    license_name = item.get("license") or "See source page"
    license_version = item.get("license_version") or ""
    source_page = item.get("foreign_landing_url") or item.get("detail_url") or ""
    attribution = item.get("attribution") or ""

    return (
        "VISUAL CREDIT — MOONFADE STUDIO\n\n"
        f"Image: {title}\n"
        f"Creator: {creator}\n"
        f"Licence: {license_name} {license_version}\n"
        f"Source: {source_page}\n"
        f"Attribution: {attribution}\n\n"
        "Check the source page and licence terms before publishing. "
        "This credit file is supplied to help preserve attribution."
    )

if uploaded is not None:
    uploaded_bytes = uploaded.getvalue()
    current_hash = hashlib.sha256(uploaded_bytes).hexdigest()
    st.caption(f"Selected file: {uploaded.name} · {uploaded.size / (1024 * 1024):.1f} MB")

    if uploaded.size > 80 * 1024 * 1024:
        st.error("This free demo is limited to 80 MB per upload. Try a smaller audio file.")
    elif st.session_state.get("processed_hash") != current_hash:
        # Uploading the file starts the whole workflow automatically.
        with st.spinner("Processing your track and finding a visual. This can take a few minutes..."):
            try:
                with tempfile.TemporaryDirectory() as temp_dir:
                    work = Path(temp_dir)
                    safe_name = re.sub(r"[^a-zA-Z0-9._-]", "_", uploaded.name)
                    audio_path = work / safe_name
                    audio_path.write_bytes(uploaded_bytes)

                    title, artist = read_tags(audio_path)
                    query = visual_search_query(title, artist)

                    image_item = find_open_image(query)
                    image_path = work / "background.jpg"
                    download_and_prepare_image(image_item, image_path)

                    output_path = work / "MoonFade_Slowed_Reverb.mp4"
                    render_video(audio_path, image_path, output_path)

                    st.session_state["processed_hash"] = current_hash
                    st.session_state["video_bytes"] = output_path.read_bytes()
                    st.session_state["credits"] = make_credit_text(image_item)
                    st.session_state["track_title"] = title
                    st.session_state["track_artist"] = artist
                    st.session_state["visual_query"] = query
                    st.session_state["image_item"] = image_item

            except requests.RequestException as exc:
                st.error(f"Could not retrieve an image right now: {exc}")
            except subprocess.TimeoutExpired:
                st.error("Rendering took too long on the free server. Try a shorter or smaller audio file.")
            except Exception as exc:
                st.error(str(exc))

    if st.session_state.get("processed_hash") == current_hash:
        image_item = st.session_state["image_item"]
        st.success("Your video is ready.")
        st.write(
            f"**Track detected:** {st.session_state['track_title']}"
            + (f" — {st.session_state['track_artist']}" if st.session_state["track_artist"] else "")
        )
        st.write(f"**Visual search:** {st.session_state['visual_query']}")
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

        source = image_item.get("foreign_landing_url") or image_item.get("detail_url")
        st.caption(
            f"Visual: {image_item.get('title') or 'Openly licensed image'} · "
            f"Creator: {image_item.get('creator') or 'Not listed'} · "
            f"Licence: {image_item.get('license') or 'Check source'}"
        )
        if source:
            st.markdown(f"[View original image and licence]({source})")
        st.markdown("[Photos and visual search powered by Openverse](https://openverse.org/)")

st.divider()
st.caption(
    "MoonFade Studio is an automated editing helper, not a music-licensing service. "
    "You are responsible for having permission to use and publish the uploaded recording."
)
