import base64
import io
import os
import streamlit as st
from groq import Groq
from PIL import Image

st.set_page_config(page_title="Building Estimation App", layout="wide")
st.title("Building Estimation App")

default_key = os.environ.get("GROQ_API_KEY", "")
with st.sidebar:
    st.header("Configuration")
    api_key = st.text_input(
        "Enter your Groq API Key",
        value=default_key,
        type="password",
        help="Loaded from environment/Colab Secrets if available, or paste your key here.",
    )
    currency = st.text_input("Currency / Unit Note", value="PKR")
    rate_notes = st.text_area(
        "Optional Rate / Spec Assumptions",
        placeholder="e.g., Brick masonry, RCC slab, local market rates...",
    )

if not api_key:
    st.warning("Please paste your Groq API key in the sidebar configuration to continue.")
    st.stop()

client = Groq(api_key=api_key)
MODEL_NAME = "qwen/qwen3.8-27b"


def encode_image(uploaded_file) -> tuple[str, str]:
    img = Image.open(uploaded_file).convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
    return b64, "image/jpeg"


col1, col2 = st.columns(2)
with col1:
    plan_file = st.file_uploader("1. Upload Plan View", type=["png", "jpg", "jpeg", "webp"])
with col2:
    section_file = st.file_uploader("2. Upload Cross Section", type=["png", "jpg", "jpeg", "webp"])

if "messages" not in st.session_state:
    st.session_state.messages = []
if "initial_done" not in st.session_state:
    st.session_state.initial_done = False

if st.button("Generate Estimate", type="primary"):
    if not plan_file or not section_file:
        st.error("Please upload both a Plan View and a Cross Section.")
    else:
        plan_b64, plan_mime = encode_image(plan_file)
        sec_b64, sec_mime = encode_image(section_file)

        prompt_text = (
            "You are a quantity surveyor and building estimator. Analyze the attached Plan View "
            "and Cross Section images carefully. Respond using these exact sections:\n"
            "## Overview\n"
            "## Key Points\n"
            "## Conclusion\n"
            "## Total Price\n"
            f"Use currency/basis: {currency}. "
            f"Additional assumptions: {rate_notes if rate_notes else 'State clear preliminary assumptions where dimensions or rates are not shown.'}\n"
            "Clearly note any dimensions that are estimated or require verification on-site."
        )

        user_content = [
            {"type": "text", "text": prompt_text},
            {"type": "image_url", "image_url": {"url": f"data:{plan_mime};base64,{plan_b64}"}},
            {"type": "image_url", "image_url": {"url": f"data:{sec_mime};base64,{sec_b64}"}},
        ]

        st.session_state.messages = [{"role": "user", "content": user_content}]
        with st.spinner("Analyzing plan view and cross section..."):
            resp = client.chat.completions.create(
                model=MODEL_NAME,
                messages=st.session_state.messages,
                temperature=0.2,
            )
            reply = resp.choices[0].message.content
            st.session_state.messages.append({"role": "assistant", "content": reply})
            st.session_state.initial_done = True

for msg in st.session_state.messages:
    if msg["role"] == "assistant":
        with st.chat_message("assistant"):
            st.markdown(msg["content"])
    elif msg["role"] == "user" and isinstance(msg["content"], str):
        with st.chat_message("user"):
            st.markdown(msg["content"])

if st.session_state.initial_done:
    followup = st.chat_input("Ask follow-up questions about the plan, quantities, or estimate...")
    if followup:
        st.session_state.messages.append({"role": "user", "content": followup})
        with st.chat_message("user"):
            st.markdown(followup)
        with st.spinner("Thinking..."):
            resp = client.chat.completions.create(
                model=MODEL_NAME,
                messages=st.session_state.messages,
                temperature=0.2,
            )
            answer = resp.choices[0].message.content
            st.session_state.messages.append({"role": "assistant", "content": answer})
            with st.chat_message("assistant"):
                st.markdown(answer)