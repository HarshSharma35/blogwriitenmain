from flask import Flask, request, jsonify, send_from_directory, render_template
from blog import generate_blog, AIAgent
from newsletter import generate_newsletter

import os, fitz, json, re, traceback, base64, requests

app = Flask(__name__)

# ---------- Base Pages ----------
@app.route("/")
def home():
    return send_from_directory(".", "index.html")

@app.route("/result")
def result_page():
    return send_from_directory(".", "result.html")

@app.route("/imagegen")
def imagegen_page():
    return render_template("imagegen.html")

# ---------- Outline Generator ----------
@app.route("/generate_outline", methods=["POST"])
def generate_outline():
    topic = request.form.get("topic", "").strip()
    tone = request.form.get("tone", "professional")
    language = request.form.get("language", "English")
    length = request.form.get("length", "medium")

    if not topic:
        return jsonify({"error": "Please provide a topic"}), 400

    length_map = {
        "shorter": {"desc": "very short blog", "range": (3, 3)},
        "short": {"desc": "short blog", "range": (4, 5)},
        "medium": {"desc": "medium blog", "range": (5, 6)},
        "long": {"desc": "long blog", "range": (7, 8)},
        "longer": {"desc": "very long blog", "range": (9, 10)},
    }
    config = length_map.get(length, length_map["medium"])
    low, high = config["range"]

    try:
        from blog import llm
        prompt = f"""
You are a professional content strategist.
Create {low}–{high} short, catchy, and scroll-stopping section titles 
for a blog about "{topic}".
Each heading must be between 3–5 words and sound like a title.
Avoid generic words like 'Introduction' or 'Conclusion' unless needed.
Tone: {tone}
Language: {language}
"""
        res = llm.invoke([{"role": "user", "content": prompt}])
        lines = [h.strip() for h in res.content.split("\n") if h.strip()]
        subheadings = []
        for h in lines:
            if any(kw in h.lower() for kw in ["here are", "outline", "headings"]):
                continue
            h = re.sub(r"^[\d\.\)\- ]+", "", h)
            h = re.sub(r"[*_\"“”]+", "", h)
            h = h.strip()
            if len(h.split()) >= 2:
                subheadings.append(h)

        return jsonify({"outline": subheadings})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": f"Outline generation failed: {e}"}), 


# ---------- Serve Blog Images ----------
@app.route("/blogs/<path:filename>")
def serve_images(filename):
    return send_from_directory(os.path.join(os.getcwd(), "blogs"), filename)

# ---------- Persistent Chat Agent ----------
chat_agent = AIAgent()

@app.route("/chat", methods=["POST"])
def chat():
    try:
        data = request.get_json()
        reply = chat_agent.chat_with_user(
            data.get("message", ""),
            data.get("topic", ""),
            data.get("context", ""),
            data.get("language", "English")
        )
        return jsonify({"reply": reply})
    except Exception as e:
        return jsonify({"reply": f"⚠️ Server error: {e}"}), 500

# ---------- Blog / Newsletter Generator ----------
@app.route("/generate", methods=["POST"])
def generate():
    seo_mode = request.form.get("seo_mode", "ai")   # "ai" or "manual"
    manual_meta_title = request.form.get("manual_meta_title", "").strip()
    manual_meta_description = request.form.get("manual_meta_description", "").strip()

    topic = request.form.get("topic", "").strip()
    keyword = request.form.get("keyword", "").strip()
    length = request.form.get("length", "medium")
    tone = request.form.get("tone", "professional")
    language = request.form.get("language", "English")
    pov = request.form.get("pov", "first_person_singular")
    links = request.form.get("links", "")
    image_intensity = request.form.get("image_intensity", "moderate")
    include_videos = request.form.get("include_videos", "false").lower() == "true"
    content_type = request.form.get("content_type", "blog")

    outline_raw = request.form.get("outline", "")
    outline = []
    if outline_raw:
        try:
            outline = json.loads(outline_raw)
            if isinstance(outline, str):
                outline = [outline]
        except Exception:
            outline = []


    pdf_text = ""
    if "pdf" in request.files:
        pdf_file = request.files["pdf"]
        os.makedirs("blogs", exist_ok=True)
        pdf_path = os.path.join("blogs", pdf_file.filename)
        pdf_file.save(pdf_path)
        try:
            doc = fitz.open(pdf_path)
            pdf_text = " ".join(page.get_text("text") for page in doc)
        except Exception as e:
            print(f"[PDF Error] {e}")

    if not topic:
        return jsonify({"error": "Please provide a topic"}), 400

    try:
        if content_type == "newsletter":
            result = generate_newsletter(topic, keyword, tone, language, links, pdf_text)
        else:
            result = generate_blog(
                topic, keyword, length, tone, language, pov,
                links, image_intensity, pdf_text, outline,
                include_videos=include_videos
            )

        if not include_videos and "videos" in result:
            result["videos"] = []
        return jsonify(result)
    except Exception as e:
        traceback.print_exc()
    
        return jsonify({"error": f"Generation failed: {e}"}), 500

# ---------- Newsletter Export ----------
@app.route("/export_newsletter", methods=["POST"])
def export_newsletter():
    data = request.get_json()
    title = data.get("title", "Newsletter")
    body = data.get("body", "")
    hero = data.get("hero", "")

    html = f"""
    <html><head><meta charset='UTF-8'><style>
    body {{font-family:'Poppins',sans-serif;background:#fafafa;margin:0;padding:0;color:#333;}}
    .container {{max-width:700px;margin:30px auto;background:#fff;border-radius:12px;
    box-shadow:0 5px 20px rgba(0,0,0,0.1);overflow:hidden;}}
    img.hero {{width:100%;border-bottom:4px solid #00b4db;}}
    .content {{padding:30px;}}
    h1 {{color:#4a00e0;font-size:26px;text-align:center;}}
    h2 {{color:#00b4db;margin-top:25px;}}
    p {{line-height:1.7;font-size:16px;}}
    .cta {{text-align:center;margin:30px 0;}}
    .cta a {{background:linear-gradient(90deg,#4a00e0,#00b4db);color:#fff;padding:12px 25px;
    border-radius:8px;text-decoration:none;font-weight:600;}}
    .footer {{background:#f1f3f8;padding:15px;text-align:center;font-size:13px;color:#666;}}
    </style></head><body>
    <div class='container'>
    <img class='hero' src='{hero}' alt='Newsletter Banner'>
    <div class='content'><h1>{title}</h1>{body.replace("\\n","<br>")}
    <div class='cta'><a href='#'>Read More</a></div></div>
    <div class='footer'>Sent via <b>AI Newsletter Generator</b> ✉️ | © 2025 All Rights Reserved</div></div>
    </body></html>
    """

    path = f"blogs/{title.replace(' ', '_')}_newsletter.html"
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return jsonify({"file": path})

os.environ["HF_API_TOKEN"] = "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"

@app.route("/generate_image_hf", methods=["POST"])
def generate_image_hf():
    import requests, os, traceback

    try:
        data = request.get_json()
        prompt = data.get("prompt", "").strip()
        width = int(data.get("width", 768))
        height = int(data.get("height", 768))
        if not prompt:
            return jsonify({"error": "No prompt provided"}), 400

        print(f"[HF-FLUX] Generating image for: {prompt} ({width}x{height})")

        model = "black-forest-labs/FLUX.1-schnell"
        url = f"https://router.huggingface.co/hf-inference/models/{model}"

        payload = {
            "inputs": prompt,
            "parameters": {"width": width, "height": height}
        }
        headers = {
            "Authorization": f"Bearer {os.getenv('HF_API_TOKEN')}",
            "Content-Type": "application/json"
        }

        response = requests.post(url, json=payload, headers=headers, timeout=90)

        if response.status_code != 200:
            print("[HF ERROR]", response.text)
            return jsonify({"error": f"HF API {response.status_code}"}), 500

        os.makedirs("blogs", exist_ok=True)
        img_path = f"blogs/hf_{prompt.replace(' ','_')[:40]}.png"
        with open(img_path, "wb") as f:
            f.write(response.content)

        print(f"[HF ✅] Saved: {img_path}")
        return jsonify({"url": f"/{img_path}"})

    except Exception as e:
        traceback.print_exc()
        return jsonify({"url": f"/{img_path}"})

# ---------- Blog QA Ask ----------
@app.route("/qa-ask", methods=["POST"])
def qa_ask():
    try:
        data = request.get_json()
        question = data.get("question", "").strip()

        if not question:
            return jsonify({"error": "Please provide a question"}), 400

        from blog import llm     # ✅ use your existing Groq LLM instance

        response = llm.invoke([
            {"role": "user", "content": question}
        ])

        return jsonify({"answer": response.content}), 200

    except Exception as e:
        print("QA ERROR:", e)
        return jsonify({"error": "Something went wrong"}), 500






# ---------- Run Server ----------
if __name__ == "__main__":
    app.run(debug=True, port=5000)
