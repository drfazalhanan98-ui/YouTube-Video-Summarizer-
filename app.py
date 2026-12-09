
import os
import re
import streamlit as st
from groq import Groq
from youtube_transcript_api import YouTubeTranscriptApi

# -----------------------------
# PAGE CONFIGURATION
# -----------------------------
st.set_page_config(
    page_title="YouTube AI Summarizer",
    page_icon="🎬",
    layout="wide"
)

st.title("🎬 YouTube AI Summarizer")
st.markdown(
    "Convert YouTube videos into clear, structured AI summaries "
    "using Groq."
)

# -----------------------------
# API KEY CONFIGURATION
# -----------------------------
def get_api_key():
    try:
        return st.secrets["GROQ_API_KEY"]
    except Exception:
        return os.getenv("GROQ_API_KEY")


# -----------------------------
# EXTRACT YOUTUBE VIDEO ID
# -----------------------------
def extract_video_id(url):
    patterns = [
        r"(?:youtube\.com/watch\?v=)([A-Za-z0-9_-]{11})",
        r"(?:youtu\.be/)([A-Za-z0-9_-]{11})",
        r"(?:youtube\.com/embed/)([A-Za-z0-9_-]{11})",
        r"(?:youtube\.com/shorts/)([A-Za-z0-9_-]{11})"
    ]

    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)

    return None


# -----------------------------
# FETCH VIDEO TRANSCRIPT
# -----------------------------
def get_transcript(video_id):
    transcript_api = YouTubeTranscriptApi()

    fetched_transcript = transcript_api.fetch(
        video_id,
        languages=["en"]
    )

    transcript_text = " ".join(
        snippet.text for snippet in fetched_transcript.snippets
    )

    if not transcript_text.strip():
        raise ValueError("The video transcript is empty.")

    return transcript_text


# -----------------------------
# GENERATE AI SUMMARY
# -----------------------------
def generate_summary(transcript, api_key, summary_type):
    client = Groq(api_key=api_key)

    prompts = {
        "Short Summary": (
            "Write a concise summary of the video. "
            "Highlight its central message and most important ideas."
        ),
        "Detailed Summary": (
            "Write a comprehensive, well-organized summary. "
            "Explain the major arguments, concepts, examples and conclusions."
        ),
        "Academic Summary": (
            "Prepare an academic summary with the following sections: "
            "Research or discussion topic, central argument, key concepts, "
            "major findings or claims, theoretical implications, "
            "limitations where identifiable, and conclusion. "
            "Do not invent research findings or references."
        )
    }

    prompt = f"""
You are an expert research and educational assistant.

{prompts[summary_type]}

Use only the information available in the transcript.
Do not invent facts, quotations, statistics or references.
If information is unclear, say so.

VIDEO TRANSCRIPT:
{transcript}
"""

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "system",
                "content": "You are a precise and reliable AI summarization assistant."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.3,
        max_tokens=3000
    )

    return response.choices[0].message.content


# -----------------------------
# USER INTERFACE
# -----------------------------
video_url = st.text_input(
    "Enter YouTube video URL:",
    placeholder="https://www.youtube.com/watch?v=..."
)

summary_type = st.selectbox(
    "Choose summary type:",
    [
        "Short Summary",
        "Detailed Summary",
        "Academic Summary"
    ]
)

if st.button("Generate AI Summary", type="primary"):
    if not video_url.strip():
        st.warning("Please enter a YouTube video URL.")

    else:
        video_id = extract_video_id(video_url)

        if not video_id:
            st.error("Invalid YouTube URL. Please check the link.")

        else:
            api_key = get_api_key()

            if not api_key:
                st.error(
                    "Groq API key not found. Configure GROQ_API_KEY "
                    "in Streamlit Secrets or your environment."
                )

            else:
                try:
                    with st.spinner("Fetching YouTube transcript..."):
                        transcript = get_transcript(video_id)

                    with st.spinner("Generating AI summary..."):
                        summary = generate_summary(
                            transcript,
                            api_key,
                            summary_type
                        )

                    st.success("Summary generated successfully!")

                    st.subheader("📌 AI-Generated Summary")
                    st.markdown(summary)

                    st.download_button(
                        label="Download Summary",
                        data=summary,
                        file_name="youtube_summary.txt",
                        mime="text/plain"
                    )

                    with st.expander("View original transcript"):
                        st.write(transcript)

                except Exception as error:
                    st.error(
                        "Unable to process this video. "
                        "It may not have an accessible English transcript, "
                        "or the AI service may be unavailable."
                    )
                    st.caption(f"Technical details: {error}")

st.divider()
st.caption("Powered by Streamlit, Groq and YouTube Transcript API.")
