import os, re, requests, json, random
from bs4 import BeautifulSoup
from groq import Groq  # 🦙 New: Groq client for Llama 3

# ---------- API Setup ----------
client = Groq(api_key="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")
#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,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
class LlamaModel:
    def invoke(self, messages):
        prompt = "\n".join(m["content"] for m in messages)
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}]
        )
        return type("Resp", (), {"content": response.choices[0].message.content})

llm = LlamaModel()

# ---------- Markdown Cleaner ----------
def clean_text(text, outline=None):
    text = re.sub(r"[*_#`>]+", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    if outline:
        for heading in outline:
            pattern = re.compile(rf"^\s*{re.escape(heading)}\s*$", re.MULTILINE | re.IGNORECASE)
            text = pattern.sub(f"<b>{heading}</b>", text)
    text = re.sub(r"\b[A-Z]{4,}\b", "", text)
    text = re.sub(r"(\n\s*){2,}", "\n\n", text)
    return text.strip()

# ---------- Research Agent ----------
class ResearchAgent:
    def __init__(self):
        self.api_key = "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"
        self.search_api = "https://api.tavily.com/search"

    def web_search(self, query):
        """Searchs Tavily for general topic info"""
        try:
            r = requests.post(
                self.search_api,
                json={"api_key": self.api_key, "query": query, "num_results": 5},
                timeout=20
            )
            d = r.json()
            res = d.get("results", [])
            if not res:
                return {"text": "No data found", "sources": []}
            combined = "\n\n".join([f"{x['title']}: {x.get('content', '')[:400]}" for x in res])
            sources = [{"title": x["title"], "url": x.get("url", "")} for x in res if x.get("url")]
            return {"text": combined, "sources": sources}
        except Exception as e:
            print("[Web Search Error]", e)
            return {"text": f"Error: {e}", "sources": []}

    def extract_from_links(self, topic, links):
        """Extracts key info from manually provided external links"""
        if not links:
            return {"text": "", "sources": []}
        insights, sources = [], []
        for link in links:
            try:
                res = requests.get(link.strip(), timeout=10, headers={"User-Agent": "Mozilla/5.0"})
                soup = BeautifulSoup(res.text, "html.parser")
                text = " ".join(p.get_text() for p in soup.find_all("p"))
                if not text.strip():
                    continue
                prompt = f"Extract key insights related to '{topic}' from this article:\n\n{text[:3000]}"
                r = llm.invoke([{"role": "user", "content": prompt}])
                insight = r.content
                insights.append(insight.strip())
                sources.append({"title": link.strip(), "url": link.strip()})
                print(f"[DEBUG] Extracted insights from {link}")
            except Exception as e:
                print(f"[Link Error] {e}")
        return {"text": "\n\n".join(insights), "sources": sources}

    def summarize_articles(self, topic, links=None):
        """Combines Tavily and manual link content into a single summarized text"""
        print(f"[DEBUG] Summarizing research for topic: {topic}")
        tavily = self.web_search(topic)
        linkdata = self.extract_from_links(topic, links or [])
        
        # Merge all data
        combined_text = tavily["text"] + "\n\n" + linkdata["text"]
        sources = tavily["sources"] + linkdata["sources"]
        
        prompt = f"Summarize all of this research on '{topic}' in under 200 words:\n\n{combined_text[:7000]}"
        try:
            r = llm.invoke([{"role": "user", "content": prompt}])
            summary = r.content
        except Exception as e:
            summary = f"Error summarizing: {e}"
        return {"summary": summary.strip(), "sources": sources}


# ---------- Writer Agent ----------
class WriterAgent:
    def write_blog(self, topic, summary, keyword, length, tone, language, pov, outline=None):
        if not outline or not isinstance(outline, list):
            outline = ["Introduction", "Main Content", "Conclusion"]

        length_map = {
            "short": "about 100–120 words",
            "medium": "about 150–200 words",
            "long": "about 250–300 words",
            "very long": "about 350–400 words",
        }

        sections = []
        for heading in outline:
            prompt = (
                f"You are a skilled blog writer.\n"
                f"Write ONE section for the heading '{heading}' on '{topic}'.\n"
                f"Length: {length_map.get(length, 'about 150 words')}.\n"
                f"Tone: {tone}. Language: {language}. POV: {pov}.\n"
                f"Keyword: '{keyword}'.\n"
                f"Use these combined insights (from research, external links, and PDF):\n{summary[:4000]}"
            )
            try:
                r = llm.invoke([{"role": "user", "content": prompt}])
                content = clean_text(r.content)
            except Exception as e:
                content = f"[Error writing for {heading}: {e}]"
            sections.append({"heading": heading.strip(), "content": content})
        return sections

# ---------- Blog Generator ----------
def generate_blog(topic, keyword, length, tone, language, pov,
                  links=None, image_intensity="moderate", pdf_text="", outline=None,
                  include_videos=False):

    os.makedirs("blogs", exist_ok=True)
    r, w, i, y = ResearchAgent(), WriterAgent(), ImageAgent(), YouTubeAgent()

    # --- Manual external links handling ---
    link_list = [l.strip() for l in links.split(",") if l.strip()] if links else []

    # --- Research phase (Tavily + Manual Links) ---
    research = r.summarize_articles(topic, link_list)
    summary, sources = research["summary"], research["sources"]

    # --- If manual links exist, ensure they appear in sources ---
    if link_list:
        for l in link_list:
            if not any(s.get("url") == l for s in sources):
                sources.append({"title": l, "url": l})
        print(f"[DEBUG] External links included: {link_list}")

    # --- PDF data inclusion ---
    if pdf_text.strip():
        try:
            prompt = f"Extract concise insights for '{topic}' from this PDF:\n{pdf_text[:6000]}"
            resp = llm.invoke([{"role": "user", "content": prompt}])
            pdf_summary = resp.content
            summary += f"\n\nAdditional PDF Insights:\n{pdf_summary.strip()}"
            sources.append({"title": "Uploaded PDF", "url": "local"})
            print("[DEBUG] ✅ PDF insights successfully merged.")
        except Exception as e:
            print("[PDF Error]", e)

    # --- Blog Writing ---
    blog_sections = w.write_blog(topic, summary, keyword, length, tone, language, pov, outline)

    combined_text = " ".join([sec["content"] for sec in blog_sections])
    images = i.generate_images(topic, combined_text, len(blog_sections), image_intensity)
    # 🎥 Fetch YouTube videos only if explicitly included
    videos = []
    if include_videos:
        videos = y.fetch_videos(topic, 3)

    html = format_blog_html(topic, summary, sources, blog_sections, images, videos)

    # --- Save blog file with sources ---
    with open(f"blogs/{topic.replace(' ', '_')}_blog.txt", "w", encoding="utf-8") as f:
        for sec in blog_sections:
            f.write(f"{sec['heading']}\n{sec['content']}\n\n")
        f.write("\n=== Sources Referenced ===\n")
        for s in sources:
            title = s.get("title", "Unnamed Source")
            url = s.get("url", "")
            if url and url != "local":
                f.write(f"- {title}: {url}\n")
            else:
                f.write(f"- {title} (Uploaded PDF)\n")

    return {
        "topic": topic,
        "research_summary": clean_text(summary),
        "sources": sources,
        "blog": "\n\n".join([f"{sec['heading']}\n{sec['content']}" for sec in blog_sections]),
        "blog_html": html,
        "images": images,
        "videos": videos
    }


# ---------- Image Agent ----------
class ImageAgent:
    def __init__(self):
        self.PEXELS_KEY = os.getenv("PEXELS_API_KEY", "HCMtLWd0Zn97SQNTVyToD1WGui8X2xVxpY1ibCFSu06xgaDbrclc1DmW")
        try:
            from groq import Groq
            self.groq_client = Groq(api_key=os.getenv("GROQ_API_KEY", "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"))
        except Exception as e:
            print("[Groq Init Error]", e)
            self.groq_client = None

    def enhance_prompt(self, prompt: str) -> str:
        """Make the search prompt more descriptive and visual using Groq LLaMA."""
        if not self.groq_client:
            return prompt
        try:
            res = self.groq_client.chat.completions.create(
                model="llama-3.1-70b-versatile",
                messages=[{
                    "role": "user",
                    "content": f"Rewrite this for an image search. Make it detailed, photo-realistic, cinematic, and contextually accurate:\n{prompt}"
                }]
            )
            new_prompt = res.choices[0].message.content.strip()
            print(f"[Enhanced Prompt] {new_prompt}")
            return new_prompt
        except Exception as e:
            print("[Prompt Enhance Error]", e)
            return prompt

    def generate_images(self, topic, blog_text, sections, image_intensity="moderate"):
        os.makedirs("blogs", exist_ok=True)
        headers = {"Authorization": self.PEXELS_KEY}
        multiplier = {"high": 1.0, "moderate": 0.6, "low": 0.3}.get(image_intensity, 0.6)
        n = max(1, round(sections * multiplier))
        urls = []

        try:
            # Use the enhanced prompt to get better visual ideas
            base_prompt = f"Generate {n} image scene ideas for a blog on '{topic}'."
            res = llm.invoke([{"role": "user", "content": base_prompt}])
            ideas = re.findall(r"[A-Za-z ,]{3,60}", res.content)

            for i, idea in enumerate(ideas[:n]):
                # Enhance each idea before querying Pexels
                visual_prompt = self.enhance_prompt(idea.strip() or topic)
                q = visual_prompt.replace(" ", "+")
                api = f"https://api.pexels.com/v1/search?query={q}&per_page=5"

                print(f"[DEBUG] Searching Pexels for: {visual_prompt}")
                r = requests.get(api, headers=headers, timeout=10)
                photos = r.json().get("photos", [])
                if not photos:
                    continue

                img = random.choice(photos)["src"]["large"]
                data = requests.get(img).content
                name = f"{topic.replace(' ', '_')}_img_{i+1}.jpg"
                with open(os.path.join("blogs", name), "wb") as f:
                    f.write(data)
                urls.append(f"/blogs/{name}")

        except Exception as e:
            print("[Image Error]", e)

        return urls


# ---------- YouTube Agent ----------
class YouTubeAgent:
    def __init__(self):
        self.search_url = "https://www.youtube.com/results"

    def fetch_videos(self, topic, max_videos=3):
        try:
            res = requests.get(
                f"{self.search_url}?search_query={topic.replace(' ', '+')}",
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=10
            )
            ids = list(set(re.findall(r"watch\?v=(.{11})", res.text)))
            random.shuffle(ids)
            return [
                f'<iframe width="560" height="315" src="https://www.youtube.com/embed/{v}" '
                f'frameborder="0" allowfullscreen></iframe>' for v in ids[:max_videos]
            ]
        except Exception as e:
            print("[YouTube Error]", e)
            return []

# ---------- HTML Formatter ----------
def format_blog_html(topic, summary, sources, blog_sections, images, videos):
    html = '<article style="font-family:Poppins, sans-serif; line-height:1.7;">'
    html += f"<h1>{topic}</h1>"
    html += '<div style="background:#f9fbff;padding:15px;border-left:5px solid #00b4db;border-radius:10px;margin-bottom:25px;">'
    html += '<h3>📘 Key Takeaways</h3><ul>'
    for line in summary.split(".")[:4]:
        if len(line.strip()) > 20:
            html += f"<li>{line.strip()}.</li>"
    html += "</ul></div>"
    for i, sec in enumerate(blog_sections):
        html += f"<h2 style='color:#4a00e0;margin-top:28px;'>{sec['heading']}</h2>"
        html += f"<p>{sec['content']}</p>"
        if i < len(images):
            html += f'<img src="{images[i]}" style="max-width:100%;border-radius:10px;margin:10px 0;">'
        if i < len(sources):
            link = sources[i]
            html += (f'<div style="margin:10px 0;padding:8px 12px;background:#eef6ff;border-left:4px solid #1a73e8;border-radius:8px;">'
                     f'<strong>RELATED:</strong> '
                     f'<a href="{link["url"]}" target="_blank" style="color:#1a73e8;text-decoration:none;font-weight:600;">{link["title"]}</a></div>')
        

    for v in videos:
        html += f'<div style="text-align:center;margin:30px 0;">{v}</div>'
    html += "</article>"
    
    
    return html

import base64, os, time

class AIAgent:
    def __init__(self):
        self.chat_history = []
        self.max_memory = 7
        # 🔐 Your Pexels API key (replace with yours if needed)
        self.PEXELS_KEY = "HCMtLWd0Zn97SQNTVyToD1WGui8X2xVxpY1ibCFSu06xgaDbrclc1DmW"
        self.PEXELS_URL = "https://api.pexels.com/v1/search"

    def fetch_image_from_pexels(self, query):
        """Fetch one image URL from Pexels based on user query."""
        import requests, random
        headers = {"Authorization": self.PEXELS_KEY}
        params = {"query": query, "per_page": 10}
        try:
            res = requests.get(self.PEXELS_URL, headers=headers, params=params, timeout=10)
            if res.status_code == 200:
                photos = res.json().get("photos", [])
                if photos:
                    img = random.choice(photos)["src"]["large"]
                    print(f"[DEBUG] ✅ Pexels Image Found: {img}")
                    return img
            print(f"[DEBUG] ⚠️ No Pexels results for: {query}")
        except Exception as e:
            print(f"[Image Error] {e}")
        return None

    def chat_with_user(self, message, topic="", context="", language="English"):
        """Enhanced chat: text + image support."""
        from blog import llm, clean_text

        # Detect language
        is_hindi = any(ch in "अआइईउऊएऐओऔकखगघचछजझटठडढतथदधनपफबभमयरलवशषसह" for ch in message)
        reply_lang = "Hindi" if is_hindi else language

        # ✅ Detect image generation intent
        if any(x in message.lower() for x in ["image", "photo", "picture", "generate", "create", "draw", "show me", "pic"]):
            img_url = self.fetch_image_from_pexels(message)
            if img_url:
                # Return HTML snippet that frontend can render
                return f"""
                <div style='text-align:center; margin:10px 0;'>
                    <p>🖼️ Here’s an image for: <b>{message}</b></p>
                    <img src='{img_url}' alt='{message}' style='max-width:90%;border-radius:12px;box-shadow:0 4px 15px rgba(0,0,0,0.2);margin-top:10px;'>
                </div>
                """
            else:
                return "⚠️ Sorry, couldn't find any relevant image for that."

        # ✅ Normal LLM text conversation
        memory = "\n".join([f"User: {m['user']}\nAI: {m['ai']}" for m in self.chat_history[-self.max_memory:]])
        prompt = (
            f"You are a friendly AI assistant replying in {reply_lang}. "
            f"Keep answers under 2 sentences.\n\nContext:\n{context[:1000]}\n\nConversation:\n{memory}\n\nUser: {message}"
        )
        try:
            result = llm.invoke([{"role": "user", "content": prompt}])
            reply = clean_text(result.content)
            self.chat_history.append({"user": message, "ai": reply})
            if len(self.chat_history) > self.max_memory:
                self.chat_history.pop(0)
            return reply
        except Exception as e:
            return f"⚠️ Chat Error: {e}"






