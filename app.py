import tempfile
from pathlib import Path

import streamlit as st

import clipper

st.set_page_config(page_title="Clipper", page_icon="✂️")
st.title("✂️ Clipper")
st.write("Turn a long video into short 9:16 clips with subtitles.")

if "work" not in st.session_state:
    st.session_state.work = Path(tempfile.mkdtemp())
work = st.session_state.work

upload = st.file_uploader("Upload a video", type=["mp4", "mov", "mkv", "webm"])
url = st.text_input("Or paste a YouTube link")
model = st.selectbox("Transcription model", ["tiny", "base", "small"], index=1,
                     help="Bigger is more accurate and slower.")
count = st.slider("Number of clips", 1, 5, 3)
min_len, max_len = st.slider("Clip length (seconds)", 15, 90, (30, 60))


def get_video():
    if upload:
        path = work / f"source{Path(upload.name).suffix}"
        path.write_bytes(upload.getbuffer())
        return path
    import yt_dlp
    opts = {"format": "bv*[height<=1080]+ba/b", "outtmpl": str(work / "yt.%(ext)s"),
            "merge_output_format": "mp4", "overwrites": True, "noplaylist": True}
    with yt_dlp.YoutubeDL(opts) as ydl:
        ydl.download([url])
    return work / "yt.mp4"


if st.button("Find clips", type="primary", disabled=not (upload or url)):
    try:
        with st.spinner("Transcribing. Long videos take a while."):
            video = get_video()
            segs = clipper.transcribe(video, model)
        st.session_state.update(video=video, segs=segs, outputs=[],
                                picks=clipper.pick_clips(segs, count, min_len, max_len))
    except Exception as e:
        st.error(f"Couldn't process the video: {e}")

if "picks" in st.session_state:
    if not st.session_state.picks:
        st.warning("No clips found. Try a shorter minimum length.")
    else:
        st.subheader("Check the timestamps")
        st.caption("Edit start and end (seconds), or untick a clip, before rendering.")
        table = st.data_editor(
            [{"use": True, **p} for p in st.session_state.picks],
            disabled=["hook"], use_container_width=True)
        if st.button("Render selected clips"):
            outputs = []
            for n, row in enumerate(table, 1):
                if not row["use"] or row["end"] <= row["start"]:
                    continue
                try:
                    with st.spinner(f"Rendering clip {n}"):
                        outputs.append(clipper.render(
                            st.session_state.video, st.session_state.segs,
                            row["start"], row["end"], work / f"clip_{n}.mp4"))
                except Exception as e:
                    st.error(f"Clip {n} failed: {e}")
            st.session_state.outputs = outputs

    for path in st.session_state.get("outputs", []):
        st.video(str(path))
        st.download_button(f"Download {path.name}", path.read_bytes(), path.name, "video/mp4")
