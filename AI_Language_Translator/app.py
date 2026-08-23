import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

import streamlit as st
import torch
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

import speech_recognition as sr
import edge_tts
import asyncio
import tempfile


# ----------------------------
# Page Configuration
# ----------------------------
st.set_page_config(
    page_title="Speak & Translate",
    page_icon="🌍",
    layout="centered"
)


# ----------------------------
# Custom Dark Theme CSS
# ----------------------------
st.markdown("""
<style>

    #MainMenu, footer, header {visibility: hidden;}

    .stApp {
        background-color: #0b1a3a;
        color: #f5f5f7;
        font-family: 'Segoe UI', sans-serif;
    }

    .block-container {
        padding-top: 1.5rem;
        max-width: 640px;
    }

    /* Top bar */
    .topbar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding-bottom: 18px;
        border-bottom: 1px solid #1c3466;
        margin-bottom: 28px;
    }
    .topbar-left {
        display: flex;
        align-items: center;
        gap: 16px;
    }
    .hamburger {
        font-size: 20px;
        color: #d8d8dc;
    }
    .brand {
        font-size: 19px;
        font-weight: 700;
        color: #ffffff;
    }
    .brand span {
        font-weight: 400;
        color: #b9b9c2;
    }
    .topbar-right {
        display: flex;
        align-items: center;
        gap: 20px;
        font-size: 18px;
        color: #cfcfd6;
    }
    .avatar {
        width: 26px;
        height: 26px;
        border-radius: 50%;
        background: linear-gradient(135deg, #ffb84d, #ff9d2f);
    }

    /* Language header pills (real selectboxes styled to look like pills) */
    div[data-testid="stSelectbox"] > div > div {
        background-color: #12275a;
        border: 1px solid #24417f;
        border-radius: 10px;
        color: #d7e2ff;
    }
    div[data-testid="stSelectbox"] label {
        display: none;
    }

    .swap-icon {
        text-align: center;
        font-size: 22px;
        color: #b98cff;
        padding-top: 8px;
    }

    /* Swap button (icon-only, round) */
    .st-key-swap_btn button {
        width: 44px !important;
        height: 44px !important;
        border-radius: 50% !important;
        padding: 0 !important;
        font-size: 20px;
        color: #b98cff;
        margin: 0 auto;
        display: block;
        margin-top: 2px;
    }

    /* Text area */
    div[data-testid="stTextArea"] textarea {
        background-color: #0f2049;
        border: 1px solid #1c3466;
        border-radius: 12px;
        color: #f5f5f7;
        font-size: 15px;
    }
    div[data-testid="stTextArea"] textarea:disabled {
        color: #f5f5f7 !important;
        -webkit-text-fill-color: #f5f5f7 !important;
        opacity: 1 !important;
    }
    div[data-testid="stTextArea"] textarea::placeholder {
        color: #7c93c9;
    }
    div[data-testid="stTextArea"] label {
        color: #b9c6ea;
        font-size: 13px;
    }

    /* Buttons */
    .stButton > button {
        background-color: #12275a;
        color: #f5f5f7;
        border: 1px solid #24417f;
        border-radius: 10px;
        padding: 8px 16px;
        width: 100%;
    }
    .stButton > button:hover {
        border-color: #b98cff;
        color: #b98cff;
    }

</style>
""", unsafe_allow_html=True)


# ----------------------------
# Top Bar
# ----------------------------
st.markdown("""
<div class="topbar">
    <div class="topbar-left">
        <span class="hamburger">&#9776;</span>
        <span class="brand">Speak <span>&amp; Translate</span></span>
    </div>
    <div class="topbar-right">
        <span title="History">&#8635;</span>
        <span title="Voice">&#128264;</span>
        <span class="avatar"></span>
    </div>
</div>
""", unsafe_allow_html=True)


# ----------------------------
# Load Model
# ----------------------------
@st.cache_resource
def load_model():

    tokenizer = AutoTokenizer.from_pretrained(
        "facebook/nllb-200-distilled-600M"
    )

    model = AutoModelForSeq2SeqLM.from_pretrained(
        "facebook/nllb-200-distilled-600M"
    )

    return tokenizer, model


tokenizer, model = load_model()



# ----------------------------
# Session Storage
# ----------------------------
if "voice_text" not in st.session_state:
    st.session_state.voice_text = ""

if "translation" not in st.session_state:
    st.session_state.translation = ""



# ----------------------------
# Languages
# ----------------------------
languages = {

    "English 🇺🇸": "eng_Latn",
    "Somali 🇸🇴": "som_Latn",
    "Arabic 🇸🇦": "arb_Arab",
    "Chinese 🇨🇳": "zho_Hans",
    "French 🇫🇷": "fra_Latn",
    "Spanish 🇪🇸": "spa_Latn",
    "Turkish 🇹🇷": "tur_Latn",
    "Japanese 🇯🇵": "jpn_Jpan",
    "Korean 🇰🇷": "kor_Hang"

}

lang_keys = list(languages.keys())

speech_locales = {

    "English 🇺🇸": "en-US",
    "Somali 🇸🇴": "so-SO",
    "Arabic 🇸🇦": "ar-SA",
    "Chinese 🇨🇳": "zh-CN",
    "French 🇫🇷": "fr-FR",
    "Spanish 🇪🇸": "es-ES",
    "Turkish 🇹🇷": "tr-TR",
    "Japanese 🇯🇵": "ja-JP",
    "Korean 🇰🇷": "ko-KR"

}



# ----------------------------
# Voice Input
# ----------------------------
def speech_to_text(locale_code):

    recognizer = sr.Recognizer()

    with sr.Microphone() as source:

        st.info("🎤 Listening... Speak now")

        recognizer.adjust_for_ambient_noise(
            source,
            duration=1
        )

        audio = recognizer.listen(source)


    try:

        text = recognizer.recognize_google(audio, language=locale_code)

        return text


    except Exception:

        return None




# ----------------------------
# Voice Output
# ----------------------------
async def text_to_speech(text, language):

    voices = {

        "English 🇺🇸": "en-US-AriaNeural",
        "Somali 🇸🇴": "so-SO-UbaxNeural",
        "Arabic 🇸🇦": "ar-SA-ZariyahNeural",
        "Chinese 🇨🇳": "zh-CN-XiaoxiaoNeural",
        "French 🇫🇷": "fr-FR-DeniseNeural",
        "Spanish 🇪🇸": "es-ES-ElviraNeural",
        "Turkish 🇹🇷": "tr-TR-EmelNeural",
        "Japanese 🇯🇵": "ja-JP-NanamiNeural",
        "Korean 🇰🇷": "ko-KR-SunHiNeural"

    }


    voice = voices.get(
        language,
        "en-US-AriaNeural"
    )


    communicate = edge_tts.Communicate(
        text,
        voice
    )


    file = tempfile.NamedTemporaryFile(
        delete=False,
        suffix=".mp3"
    )


    await communicate.save(
        file.name
    )


    return file.name




# ----------------------------
# Language selection state
# ----------------------------
if "source_select" not in st.session_state:
    st.session_state.source_select = "English 🇺🇸"

if "target_select" not in st.session_state:
    st.session_state.target_select = "Somali 🇸🇴"

if "swap_pending" not in st.session_state:
    st.session_state.swap_pending = False

# Apply any pending swap BEFORE the selectbox widgets below are created —
# Streamlit forbids changing a widget's session_state value after that
# widget has already been instantiated in the current run.
if st.session_state.swap_pending:

    st.session_state.source_select, st.session_state.target_select = (
        st.session_state.target_select,
        st.session_state.source_select,
    )

    st.session_state.voice_text, st.session_state.translation = (
        st.session_state.translation,
        st.session_state.voice_text,
    )

    st.session_state.swap_pending = False



# ----------------------------
# Helper: run translation on given text
# ----------------------------
def translate_text(input_text, src, tgt):

    tokenizer.src_lang = languages[src]

    encoded = tokenizer(
        input_text,
        return_tensors="pt"
    )

    generated_tokens = model.generate(
        **encoded,
        forced_bos_token_id=tokenizer.convert_tokens_to_ids(
            languages[tgt]
        ),
        max_length=256
    )

    return tokenizer.batch_decode(
        generated_tokens,
        skip_special_tokens=True
    )[0]



# ----------------------------
# Header row: source select | swap | target select
# ----------------------------
head_col1, head_col2, head_col3 = st.columns([5, 1, 5])

with head_col1:
    source = st.selectbox(
        "Source",
        lang_keys,
        label_visibility="collapsed",
        key="source_select"
    )

with head_col2:
    if st.button("⇆", key="swap_btn", help="Swap languages"):
        st.session_state.swap_pending = True
        st.rerun()

with head_col3:
    target = st.selectbox(
        "Target",
        lang_keys,
        label_visibility="collapsed",
        key="target_select"
    )



# ----------------------------
# Boxes row: English text | Somali translation
# ----------------------------
box_col1, box_col2 = st.columns(2)

with box_col1:

    typed_text = st.text_area(
        "Original",
        value=st.session_state.voice_text,
        height=200,
        placeholder="Type or tap the mic to speak...",
        label_visibility="collapsed",
        key="original_text_area"
    )

    st.session_state.voice_text = typed_text

    # Auto-translate when the typed text changes
    if (
        typed_text.strip()
        and typed_text != st.session_state.get("last_translated_text", "")
    ):

        with st.spinner("Translating..."):
            st.session_state.translation = translate_text(
                typed_text, source, target
            )

        st.session_state.last_translated_text = typed_text

    mic_col, clear_col = st.columns([1, 1])

    with mic_col:
        if st.button("🎤 Speak"):

            locale_code = speech_locales.get(source, "en-US")

            result = speech_to_text(locale_code)

            if result:

                st.session_state.voice_text = result

                with st.spinner("Translating..."):

                    st.session_state.translation = translate_text(result, source, target)

                st.session_state.last_translated_text = result

                # Flag likely mis-hearing: a single very short word usually
                # means the recognizer garbled the audio rather than heard
                # a real short sentence.
                st.session_state.recognition_warning = (
                    len(result.split()) <= 1 and len(result) <= 6
                )

                st.rerun()

            else:

                st.error("Could not understand voice")

    with clear_col:
        if st.button("✕ Clear"):
            st.session_state.voice_text = ""
            st.session_state.translation = ""
            st.session_state.last_translated_text = ""
            st.session_state.recognition_warning = False
            st.rerun()

with box_col2:

    st.text_area(
        "Result",
        value=st.session_state.translation,
        height=200,
        placeholder="Translation appears here",
        disabled=True,
        label_visibility="collapsed"
    )

    if st.session_state.get("recognition_warning"):
        st.warning(
            "It sounds like the mic misheard you (recognized a very "
            "short word). Try speaking again, a bit slower, or spell "
            "out numbers as words instead of digits."
        )

    if st.session_state.translation:

        if st.button("🔊 Listen"):

            audio = asyncio.run(
                text_to_speech(
                    st.session_state.translation,
                    target
                )
            )

            st.audio(audio, format="audio/mp3")