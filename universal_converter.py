import os
import sys

# ==================== FFMPEG PATH SETUP ====================
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FFMPEG_BIN_DIR = os.path.join(SCRIPT_DIR, "ffmpeg", "bin")

if os.path.exists(FFMPEG_BIN_DIR):
    os.environ["PATH"] = FFMPEG_BIN_DIR + os.pathsep + os.environ.get("PATH", "")
    os.environ["FFMPEG_BINARY"] = os.path.join(FFMPEG_BIN_DIR, "ffmpeg.exe")
    os.environ["FFPROBE_BINARY"] = os.path.join(FFMPEG_BIN_DIR, "ffprobe.exe")
    os.environ["IMAGEIO_FFMPEG_EXE"] = os.path.join(FFMPEG_BIN_DIR, "ffmpeg.exe")

try:
    import pydub
    pydub.AudioSegment.converter = os.environ.get("FFMPEG_BINARY", "ffmpeg")
except ImportError:
    pass

import streamlit as st
import tempfile
from pathlib import Path
import io

# ==================== CONFIGURATION ====================
st.set_page_config(
    page_title="Universal Converter",
    page_icon="🔄",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .main-header {
        font-size: 3rem; font-weight: 800;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        text-align: center; margin-bottom: 0.5rem;
    }
    .sub-header { text-align: center; color: #888; font-size: 1.1rem; margin-bottom: 2rem; }
    .stTabs [data-baseweb="tab-list"] { gap: 8px; }
    .stTabs [data-baseweb="tab"] { background: rgba(255,255,255,0.05); border-radius: 8px 8px 0 0; padding: 10px 24px; font-weight: 600; }
    .stTabs [aria-selected="true"] { background: linear-gradient(90deg, #667eea 0%, #764ba2 100%) !important; color: white !important; }
    .file-info { background: rgba(102, 126, 234, 0.1); border-left: 4px solid #667eea; padding: 12px 16px; border-radius: 0 8px 8px 0; margin: 10px 0; }
    .success-box { background: rgba(34, 197, 94, 0.1); border-left: 4px solid #22c55e; padding: 16px; border-radius: 0 8px 8px 0; margin: 10px 0; }
    .error-box { background: rgba(239, 68, 68, 0.1); border-left: 4px solid #ef4444; padding: 16px; border-radius: 0 8px 8px 0; margin: 10px 0; }
    .format-badge { display: inline-block; background: rgba(102, 126, 234, 0.2); color: #667eea; padding: 2px 10px; border-radius: 12px; font-size: 0.85rem; font-weight: 600; margin: 2px; }
    .warning-box { background: rgba(234, 179, 8, 0.1); border-left: 4px solid #eab308; padding: 12px 16px; border-radius: 0 8px 8px 0; margin: 10px 0; }
</style>
""", unsafe_allow_html=True)

# ==================== SUPPORTED FORMATS ====================
IMAGE_FORMATS = {
    "PNG": "png", "JPEG": "jpeg", "JPG": "jpg", "WEBP": "webp",
    "BMP": "bmp", "TIFF": "tiff", "TIF": "tif", "GIF": "gif",
    "ICO": "ico", "PPM": "ppm", "PGM": "pgm", "PBM": "pbm"
}

AUDIO_FORMATS = {
    "MP3": "mp3", "WAV": "wav", "OGG": "ogg", "FLAC": "flac",
    "AAC": "aac", "M4A": "m4a", "WMA": "wma", "AIFF": "aiff",
    "OPUS": "opus"
}

TEXT_FORMATS = {
    "TXT": "txt", "JSON": "json", "CSV": "csv", "XML": "xml",
    "YAML": "yaml", "YML": "yml", "MD": "md", "HTML": "html",
    "CSS": "css", "JS": "js", "PY": "py", "SQL": "sql",
    "LOG": "log", "INI": "ini", "CONF": "conf", "TOML": "toml",
    "PDF": "pdf", "DOC": "doc", "DOCX": "docx"
}

VIDEO_FORMATS = {
    "MP4": "mp4", "AVI": "avi", "MKV": "mkv", "MOV": "mov",
    "WMV": "wmv", "FLV": "flv", "WEBM": "webm", "M4V": "m4v",
    "3GP": "3gp", "MPEG": "mpeg", "MPG": "mpg", "OGV": "ogv"
}

# ==================== UTILITY FUNCTIONS ====================
def check_library(lib_name):
    try:
        __import__(lib_name)
        return True
    except ImportError:
        return False

def check_ffmpeg():
    ffmpeg_path = os.environ.get("FFMPEG_BINARY", "ffmpeg")
    if os.path.exists(ffmpeg_path):
        return True
    try:
        import subprocess
        subprocess.run([ffmpeg_path, "-version"], capture_output=True, check=True)
        return True
    except:
        return False

def get_temp_dir():
    return tempfile.gettempdir()

def sanitize_filename(filename):
    safe = filename.replace(" ", "_").replace(":", "_")
    return safe

def get_file_size(file_obj):
    file_obj.seek(0, os.SEEK_END)
    size = file_obj.tell()
    file_obj.seek(0)
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size < 1024:
            return f"{size:.2f} {unit}"
        size /= 1024
    return f"{size:.2f} TB"

# ==================== DOCUMENT CONVERSION HELPERS ====================

def extract_pdf_text(input_path):
    text = ""
    if check_library("pdfplumber"):
        import pdfplumber
        with pdfplumber.open(input_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n\n"
        return text
    elif check_library("PyPDF2"):
        import PyPDF2
        with open(input_path, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                text += page.extract_text() + "\n\n"
        return text
    else:
        raise ImportError("No PDF library found. Install: pip install pdfplumber")

def extract_docx_text(input_path):
    if not check_library("docx"):
        raise ImportError("python-docx not found. Install: pip install python-docx")
    from docx import Document
    doc = Document(input_path)
    text = []
    for para in doc.paragraphs:
        text.append(para.text)
    return "\n".join(text)

def extract_doc_text(input_path):
    try:
        import subprocess
        result = subprocess.run(["antiword", input_path], capture_output=True, text=True)
        if result.returncode == 0:
            return result.stdout
    except:
        pass
    if check_library("textract"):
        import textract
        return textract.process(input_path).decode('utf-8', errors='ignore')
    if check_library("olefile"):
        import olefile
        ole = olefile.OleFileIO(input_path)
        streams = ole.listdir()
        text_parts = []
        for stream in streams:
            try:
                data = ole.openstream(stream).read()
                try:
                    decoded = data.decode('utf-16-le', errors='ignore')
                    clean = ''.join(c for c in decoded if c.isprintable() or c in '\n\t ')
                    if len(clean.strip()) > 10:
                        text_parts.append(clean)
                except:
                    pass
            except:
                pass
        ole.close()
        if text_parts:
            return "\n".join(text_parts)
    raise ImportError("Cannot read .doc files. Install: pip install textract olefile (or install antiword)")

def create_pdf_from_text(text, output_path):
    if check_library("fpdf"):
        from fpdf import FPDF
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", size=12)
        for line in text.split('\n'):
            try:
                pdf.cell(200, 10, txt=line.encode('latin-1', 'replace').decode('latin-1'), ln=True)
            except:
                pdf.cell(200, 10, txt=line.encode('ascii', 'replace').decode('ascii'), ln=True)
        pdf.output(output_path)
        return True
    elif check_library("reportlab"):
        from reportlab.lib.pagesizes import letter
        from reportlab.platypus import SimpleDocTemplate, Paragraph
        from reportlab.lib.styles import getSampleStyleSheet
        doc = SimpleDocTemplate(output_path, pagesize=letter)
        styles = getSampleStyleSheet()
        story = []
        for line in text.split('\n'):
            if line.strip():
                story.append(Paragraph(line, styles['Normal']))
        doc.build(story)
        return True
    else:
        raise ImportError("No PDF creation library. Install: pip install fpdf2")

def create_docx_from_text(text, output_path):
    if not check_library("docx"):
        raise ImportError("python-docx not found. Install: pip install python-docx")
    from docx import Document
    doc = Document()
    for line in text.split('\n'):
        if line.strip():
            doc.add_paragraph(line)
    doc.save(output_path)
    return True

# ==================== CONVERSION FUNCTIONS ====================

def convert_image(input_path, output_path, output_format):
    from PIL import Image
    img = Image.open(input_path)
    if output_format.upper() in ['JPEG', 'JPG'] and img.mode in ('RGBA', 'LA', 'P'):
        background = Image.new('RGB', img.size, (255, 255, 255))
        if img.mode == 'P':
            img = img.convert('RGBA')
        if img.mode in ('RGBA', 'LA'):
            background.paste(img, mask=img.split()[-1] if img.mode in ('RGBA', 'LA') else None)
            img = background
        else:
            img = img.convert('RGB')
    if output_format.upper() == 'GIF' and img.mode not in ('P', 'L', 'RGB'):
        img = img.convert('RGB').convert('P', palette=Image.ADAPTIVE)
    save_kwargs = {}
    if output_format.upper() in ['JPEG', 'JPG']:
        save_kwargs['quality'] = 95; save_kwargs['optimize'] = True
    elif output_format.upper() == 'PNG':
        save_kwargs['optimize'] = True
    elif output_format.upper() == 'WEBP':
        save_kwargs['quality'] = 95
    elif output_format.upper() == 'GIF':
        save_kwargs['optimize'] = True
    img.save(output_path, format=output_format.upper(), **save_kwargs)
    return True

def convert_audio(input_path, output_path, output_format):
    from pydub import AudioSegment
    audio = AudioSegment.from_file(input_path)
    format_map = {'mp3': 'mp3', 'wav': 'wav', 'ogg': 'ogg', 'flac': 'flac', 'aac': 'aac', 'm4a': 'mp4', 'wma': 'wma', 'aiff': 'aiff', 'opus': 'opus'}
    export_format = format_map.get(output_format.lower(), output_format.lower())
    kwargs = {'format': export_format}
    if output_format.lower() == 'mp3':
        kwargs['bitrate'] = '320k'
    audio.export(output_path, **kwargs)
    return True

def convert_text(input_path, output_path, input_format, output_format):
    content = None
    input_format_lower = input_format.lower()
    output_format_lower = output_format.lower()

    if input_format_lower == 'pdf':
        content = extract_pdf_text(input_path)
    elif input_format_lower == 'docx':
        content = extract_docx_text(input_path)
    elif input_format_lower == 'doc':
        content = extract_doc_text(input_path)
    else:
        encodings = ['utf-8', 'utf-16', 'ascii', 'iso-8859-1', 'cp1252']
        for enc in encodings:
            try:
                with open(input_path, 'r', encoding=enc) as f:
                    content = f.read()
                break
            except (UnicodeDecodeError, UnicodeError):
                continue
        if content is None:
            with open(input_path, 'rb') as f:
                content = f.read()
            with open(output_path, 'wb') as f:
                f.write(content)
            return True

    if input_format_lower in ['json'] and output_format_lower in ['yaml', 'yml']:
        import json, yaml
        data = json.loads(content)
        content = yaml.dump(data, default_flow_style=False, sort_keys=False)
    elif input_format_lower in ['yaml', 'yml'] and output_format_lower in ['json']:
        import json, yaml
        data = yaml.safe_load(content)
        content = json.dumps(data, indent=2, ensure_ascii=False)
    elif input_format_lower in ['csv'] and output_format_lower in ['json']:
        import csv, json
        reader = csv.DictReader(content.splitlines())
        data = list(reader)
        content = json.dumps(data, indent=2, ensure_ascii=False)
    elif input_format_lower in ['json'] and output_format_lower in ['csv']:
        import json, csv, io
        data = json.loads(content)
        if isinstance(data, list) and len(data) > 0:
            output = io.StringIO()
            writer = csv.DictWriter(output, fieldnames=data[0].keys())
            writer.writeheader()
            writer.writerows(data)
            content = output.getvalue()
    elif input_format_lower in ['xml'] and output_format_lower in ['json']:
        import json, xml.etree.ElementTree as ET
        def xml_to_dict(element):
            result = {}
            for child in element:
                child_data = xml_to_dict(child) if len(child) > 0 else child.text
                if child.tag in result:
                    if not isinstance(result[child.tag], list):
                        result[child.tag] = [result[child.tag]]
                    result[child.tag].append(child_data)
                else:
                    result[child.tag] = child_data
            return result
        root = ET.fromstring(content)
        content = json.dumps(xml_to_dict(root), indent=2, ensure_ascii=False)

    if output_format_lower == 'pdf':
        create_pdf_from_text(content, output_path)
    elif output_format_lower == 'docx':
        create_docx_from_text(content, output_path)
    elif output_format_lower == 'doc':
        raise NotImplementedError("Creating .doc files is not supported. Use .docx instead.")
    else:
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(content)
    return True

def convert_video(input_path, output_path, output_format):
    """Convert video using moviepy - handles both v1.x and v2.x"""
    try:
        from moviepy import VideoFileClip  # moviepy 2.x
    except ImportError:
        from moviepy.editor import VideoFileClip  # moviepy 1.x

    clip = VideoFileClip(input_path)

    # Format to codec mapping
    codec_map = {
        'mp4': 'libx264', 'avi': 'mpeg4', 'mkv': 'libx264', 'mov': 'libx264',
        'wmv': 'wmv2', 'flv': 'flv', 'webm': 'libvpx', 'm4v': 'libx264',
        '3gp': 'libx264', 'mpeg': 'mpeg2video', 'mpg': 'mpeg2video', 'ogv': 'libtheora'
    }

    codec = codec_map.get(output_format.lower(), 'libx264')

    # moviepy 2.x uses different audio handling - use ffmpeg_params for audio codec
    # and temp_audiofile for proper audio extension
    audio_ext_map = {
        'mp4': 'aac', 'avi': 'mp3', 'mkv': 'aac', 'mov': 'aac',
        'wmv': 'wmav2', 'flv': 'aac', 'webm': 'libvorbis',
        'm4v': 'aac', '3gp': 'aac', 'mpeg': 'mp2', 'mpg': 'mp2', 'ogv': 'libvorbis'
    }
    audio_codec = audio_ext_map.get(output_format.lower(), 'aac')

    # Build ffmpeg audio parameters for moviepy 2.x
    ffmpeg_params = ["-c:a", audio_codec]

    # Handle both moviepy 1.x and 2.x API differences
    try:
        # moviepy 2.x approach
        clip.write_videofile(
            output_path,
            codec=codec,
            ffmpeg_params=ffmpeg_params
        )
    except TypeError:
        # moviepy 1.x approach
        clip.write_videofile(
            output_path,
            codec=codec,
            audio_codec=audio_codec,
            verbose=False,
            logger=None
        )

    clip.close()
    return True

# ==================== MAIN APP ====================

def main():
    st.markdown('<div class="main-header">🔄 Universal Converter</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Convert Images, Audio, Text & Video files seamlessly</div>', unsafe_allow_html=True)

    with st.sidebar:
        st.markdown("### 📦 Required Libraries")

        libs = [
            ("Pillow (PIL)", "PIL", "pip install Pillow"),
            ("pydub", "pydub", "pip install pydub"),
            ("moviepy", "moviepy", "pip install moviepy"),
            ("pyyaml", "yaml", "pip install pyyaml"),
            ("pdfplumber", "pdfplumber", "pip install pdfplumber"),
            ("python-docx", "docx", "pip install python-docx"),
            ("fpdf2", "fpdf", "pip install fpdf2"),
        ]

        for name, module, cmd in libs:
            installed = check_library(module)
            icon = "✅" if installed else "❌"
            st.markdown(f"{icon} **{name}**")
            if not installed:
                st.code(cmd, language="bash")

        st.markdown("---")
        st.markdown("### 🔧 FFmpeg Status")
        ffmpeg_ok = check_ffmpeg()
        if ffmpeg_ok:
            st.markdown("✅ **FFmpeg found**")
            ffmpeg_path = os.environ.get("FFMPEG_BINARY", "ffmpeg")
            st.markdown(f"<span style='font-size:0.8rem; color:#666;'>Path: `{ffmpeg_path}`</span>", unsafe_allow_html=True)
        else:
            st.markdown("❌ **FFmpeg not found**")
            st.markdown("<span style='font-size:0.8rem; color:#666;'>Place `ffmpeg/bin/` in app folder or add to PATH</span>", unsafe_allow_html=True)

        st.markdown("---")
        st.markdown("### 📋 Supported Formats")

        with st.expander("🖼️ Images"):
            for fmt in IMAGE_FORMATS:
                st.markdown(f'<span class="format-badge">{fmt}</span>', unsafe_allow_html=True)
        with st.expander("🎵 Audio"):
            for fmt in AUDIO_FORMATS:
                st.markdown(f'<span class="format-badge">{fmt}</span>', unsafe_allow_html=True)
        with st.expander("📝 Text & Documents"):
            for fmt in TEXT_FORMATS:
                st.markdown(f'<span class="format-badge">{fmt}</span>', unsafe_allow_html=True)
        with st.expander("🎬 Video"):
            for fmt in VIDEO_FORMATS:
                st.markdown(f'<span class="format-badge">{fmt}</span>', unsafe_allow_html=True)

    tab1, tab2, tab3, tab4 = st.tabs(["🖼️ Image", "🎵 Audio", "📝 Text & Docs", "🎬 Video"])

    # ==================== IMAGE CONVERTER ====================
    with tab1:
        st.markdown("### Image Format Converter")
        uploaded_image = st.file_uploader("Drop your image here", type=list(IMAGE_FORMATS.values()), key="image_uploader")
        if uploaded_image:
            col1, col2 = st.columns([2, 1])
            with col1:
                st.image(uploaded_image, use_container_width=True)
            with col2:
                st.markdown('<div class="file-info">', unsafe_allow_html=True)
                st.markdown(f"**Filename:** {uploaded_image.name}")
                st.markdown(f"**Size:** {get_file_size(uploaded_image)}")
                st.markdown(f"**Type:** {uploaded_image.type}")
                st.markdown('</div>', unsafe_allow_html=True)
                input_ext = uploaded_image.name.split('.')[-1].lower()
                available_formats = {k: v for k, v in IMAGE_FORMATS.items() if v != input_ext}
                target_format = st.selectbox("Convert to:", options=list(available_formats.keys()), key="image_target")
                if st.button("🚀 Convert Image", key="convert_image", use_container_width=True):
                    if not check_library("PIL"):
                        st.markdown('<div class="error-box">❌ Pillow not installed. Run: <code>pip install Pillow</code></div>', unsafe_allow_html=True)
                    else:
                        with st.spinner("Converting..."):
                            try:
                                tmp_dir = get_temp_dir()
                                safe_name = sanitize_filename(uploaded_image.name)
                                input_path = os.path.join(tmp_dir, f"input_img_{safe_name}")
                                output_ext = available_formats[target_format]
                                output_path = os.path.join(tmp_dir, f"output_img.{output_ext}")
                                with open(input_path, "wb") as f:
                                    f.write(uploaded_image.getvalue())
                                convert_image(input_path, output_path, output_ext)
                                with open(output_path, "rb") as f:
                                    converted_data = f.read()
                                st.markdown('<div class="success-box">✅ Conversion successful!</div>', unsafe_allow_html=True)
                                st.download_button(label=f"⬇️ Download {target_format}", data=converted_data, file_name=f"converted.{output_ext}", mime=f"image/{output_ext}", use_container_width=True)
                                os.remove(input_path); os.remove(output_path)
                            except Exception as e:
                                st.markdown(f'<div class="error-box">❌ Error: {str(e)}</div>', unsafe_allow_html=True)

    # ==================== AUDIO CONVERTER ====================
    with tab2:
        st.markdown("### Audio Format Converter")
        uploaded_audio = st.file_uploader("Drop your audio file here", type=list(AUDIO_FORMATS.values()), key="audio_uploader")
        if uploaded_audio:
            col1, col2 = st.columns([2, 1])
            with col1:
                st.audio(uploaded_audio)
            with col2:
                st.markdown('<div class="file-info">', unsafe_allow_html=True)
                st.markdown(f"**Filename:** {uploaded_audio.name}")
                st.markdown(f"**Size:** {get_file_size(uploaded_audio)}")
                st.markdown(f"**Type:** {uploaded_audio.type}")
                st.markdown('</div>', unsafe_allow_html=True)
                input_ext = uploaded_audio.name.split('.')[-1].lower()
                available_formats = {k: v for k, v in AUDIO_FORMATS.items() if v != input_ext}
                target_format = st.selectbox("Convert to:", options=list(available_formats.keys()), key="audio_target")
                if st.button("🚀 Convert Audio", key="convert_audio", use_container_width=True):
                    if not check_library("pydub"):
                        st.markdown('<div class="error-box">❌ pydub not installed. Run: <code>pip install pydub</code></div>', unsafe_allow_html=True)
                    elif not check_ffmpeg():
                        st.markdown('<div class="error-box">❌ FFmpeg not found. Place `ffmpeg/bin/` in app folder or add to PATH.</div>', unsafe_allow_html=True)
                    else:
                        with st.spinner("Converting... (this may take a moment)"):
                            try:
                                tmp_dir = get_temp_dir()
                                safe_name = sanitize_filename(uploaded_audio.name)
                                input_path = os.path.join(tmp_dir, f"input_audio_{safe_name}")
                                output_ext = available_formats[target_format]
                                output_path = os.path.join(tmp_dir, f"output_audio.{output_ext}")
                                with open(input_path, "wb") as f:
                                    f.write(uploaded_audio.getvalue())
                                convert_audio(input_path, output_path, output_ext)
                                with open(output_path, "rb") as f:
                                    converted_data = f.read()
                                st.markdown('<div class="success-box">✅ Conversion successful!</div>', unsafe_allow_html=True)
                                st.audio(converted_data, format=f"audio/{output_ext}")
                                st.download_button(label=f"⬇️ Download {target_format}", data=converted_data, file_name=f"converted.{output_ext}", mime=f"audio/{output_ext}", use_container_width=True)
                                os.remove(input_path); os.remove(output_path)
                            except Exception as e:
                                st.markdown(f'<div class="error-box">❌ Error: {str(e)}</div>', unsafe_allow_html=True)

    # ==================== TEXT & DOCUMENT CONVERTER ====================
    with tab3:
        st.markdown("### Text & Document Converter")
        st.markdown("<span style='color:#888; font-size:0.9rem;'>Supports: TXT, JSON, CSV, XML, YAML, MD, HTML, CSS, JS, PY, SQL, LOG, INI, CONF, TOML, **PDF**, **DOC**, **DOCX**</span>", unsafe_allow_html=True)
        uploaded_text = st.file_uploader("Drop your file here", type=list(TEXT_FORMATS.values()), key="text_uploader")
        if uploaded_text:
            col1, col2 = st.columns([2, 1])
            with col1:
                input_ext = uploaded_text.name.split('.')[-1].lower()
                if input_ext in ['pdf', 'doc', 'docx']:
                    st.info("📄 Document preview not available. Extracted text will be shown after conversion.")
                else:
                    try:
                        text_content = uploaded_text.read().decode('utf-8')
                        st.text_area("Preview", text_content[:2000] + ("..." if len(text_content) > 2000 else ""), height=300)
                    except:
                        st.info("Preview not available for this encoding")
            with col2:
                st.markdown('<div class="file-info">', unsafe_allow_html=True)
                st.markdown(f"**Filename:** {uploaded_text.name}")
                st.markdown(f"**Size:** {get_file_size(uploaded_text)}")
                st.markdown('</div>', unsafe_allow_html=True)
                input_ext = uploaded_text.name.split('.')[-1].lower()
                available_formats = {k: v for k, v in TEXT_FORMATS.items() if v != input_ext}
                target_format = st.selectbox("Convert to:", options=list(available_formats.keys()), key="text_target")
                smart_conversions = [
                    ("JSON", "YAML"), ("YAML", "JSON"), ("CSV", "JSON"), ("JSON", "CSV"), ("XML", "JSON"),
                    ("PDF", "TXT"), ("PDF", "DOCX"), ("DOCX", "TXT"), ("DOCX", "PDF"),
                    ("DOC", "TXT"), ("DOC", "DOCX"), ("DOC", "PDF"),
                    ("TXT", "PDF"), ("TXT", "DOCX"),
                ]
                input_key = input_ext.upper()
                target_key = target_format.upper()
                if (input_key, target_key) in smart_conversions:
                    st.info(f"🧠 Smart conversion: {input_key} → {target_key}")
                if target_format.lower() == 'doc':
                    st.markdown('<div class="warning-box">⚠️ Creating .doc files is not supported. The app will create .docx instead.</div>', unsafe_allow_html=True)
                if st.button("🚀 Convert", key="convert_text", use_container_width=True):
                    with st.spinner("Converting..."):
                        try:
                            tmp_dir = get_temp_dir()
                            safe_name = sanitize_filename(uploaded_text.name)
                            input_path = os.path.join(tmp_dir, f"input_text_{safe_name}")
                            output_ext = available_formats[target_format]
                            actual_output_ext = output_ext
                            if output_ext == 'doc':
                                actual_output_ext = 'docx'
                                output_path = os.path.join(tmp_dir, f"output_text.{actual_output_ext}")
                            else:
                                output_path = os.path.join(tmp_dir, f"output_text.{output_ext}")
                            with open(input_path, "wb") as f:
                                f.write(uploaded_text.getvalue())
                            convert_text(input_path, output_path, input_ext, output_ext)
                            with open(output_path, "rb") as f:
                                converted_data = f.read()
                            st.markdown('<div class="success-box">✅ Conversion successful!</div>', unsafe_allow_html=True)
                            if output_ext in ['txt', 'json', 'csv', 'xml', 'yaml', 'yml', 'md', 'html', 'py', 'sql', 'log', 'ini', 'conf', 'toml']:
                                try:
                                    preview = converted_data.decode('utf-8')
                                    with st.expander("Preview converted file"):
                                        st.code(preview[:3000] + ("..." if len(preview) > 3000 else ""), language=output_ext)
                                except:
                                    pass
                            download_filename = f"converted.{actual_output_ext}"
                            st.download_button(label=f"⬇️ Download {target_format}", data=converted_data, file_name=download_filename, mime="application/octet-stream", use_container_width=True)
                            os.remove(input_path); os.remove(output_path)
                        except ImportError as e:
                            st.markdown(f'<div class="error-box">❌ Missing library: {str(e)}</div>', unsafe_allow_html=True)
                        except Exception as e:
                            st.markdown(f'<div class="error-box">❌ Error: {str(e)}</div>', unsafe_allow_html=True)

    # ==================== VIDEO CONVERTER ====================
    with tab4:
        st.markdown("### Video Format Converter")
        uploaded_video = st.file_uploader("Drop your video file here", type=list(VIDEO_FORMATS.values()), key="video_uploader")
        if uploaded_video:
            col1, col2 = st.columns([2, 1])
            with col1:
                st.video(uploaded_video)
            with col2:
                st.markdown('<div class="file-info">', unsafe_allow_html=True)
                st.markdown(f"**Filename:** {uploaded_video.name}")
                st.markdown(f"**Size:** {get_file_size(uploaded_video)}")
                st.markdown(f"**Type:** {uploaded_video.type}")
                st.markdown('</div>', unsafe_allow_html=True)
                input_ext = uploaded_video.name.split('.')[-1].lower()
                available_formats = {k: v for k, v in VIDEO_FORMATS.items() if v != input_ext}
                target_format = st.selectbox("Convert to:", options=list(available_formats.keys()), key="video_target")
                if st.button("🚀 Convert Video", key="convert_video", use_container_width=True):
                    if not check_library("moviepy"):
                        st.markdown('<div class="error-box">❌ moviepy not installed. Run: <code>pip install moviepy</code></div>', unsafe_allow_html=True)
                    elif not check_ffmpeg():
                        st.markdown('<div class="error-box">❌ FFmpeg not found. Place `ffmpeg/bin/` in app folder or add to PATH.</div>', unsafe_allow_html=True)
                    else:
                        progress_bar = st.progress(0)
                        status_text = st.empty()
                        try:
                            tmp_dir = get_temp_dir()
                            safe_name = sanitize_filename(uploaded_video.name)
                            input_path = os.path.join(tmp_dir, f"input_video_{safe_name}")
                            output_ext = available_formats[target_format]
                            output_path = os.path.join(tmp_dir, f"output_video.{output_ext}")
                            status_text.text("Saving uploaded file...")
                            progress_bar.progress(10)
                            with open(input_path, "wb") as f:
                                f.write(uploaded_video.getvalue())
                            status_text.text("Converting video... (this may take a while)")
                            progress_bar.progress(30)
                            convert_video(input_path, output_path, output_ext)
                            progress_bar.progress(90)
                            status_text.text("Finalizing...")
                            with open(output_path, "rb") as f:
                                converted_data = f.read()
                            progress_bar.progress(100)
                            status_text.empty()
                            st.markdown('<div class="success-box">✅ Conversion successful!</div>', unsafe_allow_html=True)
                            st.video(converted_data)
                            st.download_button(label=f"⬇️ Download {target_format}", data=converted_data, file_name=f"converted.{output_ext}", mime=f"video/{output_ext}", use_container_width=True)
                            os.remove(input_path); os.remove(output_path)
                        except Exception as e:
                            progress_bar.empty(); status_text.empty()
                            st.markdown(f'<div class="error-box">❌ Error: {str(e)}</div>', unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("<div style='text-align: center; color: #666;'>Made with ❤️ using Streamlit</div>", unsafe_allow_html=True)

if __name__ == "__main__":
    main()
