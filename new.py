from groq import Groq
client = Groq(api_key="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")

resp = client.chat.completions.create(
    model="llama-3.3-70b-versatile",
    messages=[{"role": "user", "content": "Write a 3-line blog intro about AI in agriculture"}]
)
print(resp.choices[0].message.content)
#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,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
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

 const data = JSON.parse(localStorage.getItem("blogResult") || "{}");
  const type = new URLSearchParams(window.location.search).get("type") || "blog";

  // Title
  document.getElementById("topicTitle").innerText =
    type === "newsletter" ? `💌 Newsletter: ${data.topic || ""}` : `📝 Blog: ${data.topic || ""}`;

  // Research Summary
  let researchHTML = `<p>${data.research_summary || ""}</p>`;
  if (data.sources && data.sources.length > 0) {
    researchHTML += `<h4>🔗 Sources:</h4>` + data.sources
      .map(s => `<a href="${s.url}" target="_blank">${s.title}</a><br>`)
      .join("");
  }
  document.getElementById("research").innerHTML = researchHTML;

  // Blog rendering (unchanged)
  const blogDiv = document.getElementById("blogContent");
  if (data.blog_html) {
    blogDiv.innerHTML = data.blog_html;
  } else {
    const paragraphs = (data.blog || "").split(/\n+/).filter(p => p.trim());
    let html = "";
    let images = (data.images || []).slice();
    let videos = (data.videos || []).slice();
    const totalMedia = images.length + videos.length;
    const insertEvery = totalMedia > 0 ? Math.ceil(paragraphs.length / (totalMedia + 1)) : paragraphs.length;
    paragraphs.forEach((para, idx) => {
      html += `<p>${para}</p>`;
      if ((idx + 1) % insertEvery === 0 && (images.length || videos.length)) {
        if (images.length) html += `<div class="resizable-img"><img src="${images.shift()}" alt="blog image"></div>`;
        else if (videos.length) html += `<div class="video-container">${videos.shift()}</div>`;
      }
    });
    blogDiv.innerHTML = html;
  }

  // Edit tools
  if (type === "blog") {
    const editControls = document.getElementById("editControls");
    const editBtn = document.getElementById("editBtn");
    const saveBtn = document.getElementById("saveBtn");
    editControls.style.display = "block";
    editBtn.addEventListener("click", () => {
      blogDiv.contentEditable = true;
      blogDiv.style.border = "2px dashed #4a00e0";
      blogDiv.style.padding = "15px";
      blogDiv.style.background = "#fff8e7";
      editBtn.style.display = "none";
      saveBtn.style.display = "inline-block";
      alert("✏️ Edit mode enabled!");
    });
    saveBtn.addEventListener("click", () => {
      blogDiv.contentEditable = false;
      blogDiv.style.border = "none";
      blogDiv.style.background = "transparent";
      editBtn.style.display = "inline-block";
      saveBtn.style.display = "none";
      const updatedHTML = blogDiv.innerHTML;
      const blogData = JSON.parse(localStorage.getItem("blogResult")) || {};
      blogData.blog_html = updatedHTML;
      localStorage.setItem("blogResult", JSON.stringify(blogData));
      alert("✅ Changes saved locally!");
    });
  }

  // Chat (unchanged)
  const chatPanel = document.getElementById("chatPanel");
  const chatOverlay = document.getElementById("chatOverlay");
  const chatToggle = document.getElementById("chatToggle");
  const chatClose = document.getElementById("closeChat");
  const chatBox = document.getElementById("chatBox");
  const chatInput = document.getElementById("chatInput");
  const chatSend = document.getElementById("chatSend");

  function openChat(){ chatPanel.classList.add("show"); chatOverlay.style.display="block"; }
  function closeChat(){ chatPanel.classList.remove("show"); chatOverlay.style.display="none"; }
  chatToggle.addEventListener("click", openChat);
  chatOverlay.addEventListener("click", closeChat);
  chatClose.addEventListener("click", closeChat);

  function addChatMessage(sender, content) {
    const msgDiv = document.createElement("div");
    msgDiv.className = `chat-msg ${sender}-msg`;
    if (sender === "ai" && content.includes("<img")) msgDiv.innerHTML = content;
    else msgDiv.textContent = content;
    chatBox.appendChild(msgDiv);
    chatBox.scrollTop = chatBox.scrollHeight;
  }

  chatSend.addEventListener("click", async ()=>{
    const msg = chatInput.value.trim();
    if(!msg) return;
    addChatMessage("user", msg);
    chatInput.value = "";
    addChatMessage("ai", "⏳ Thinking...");
    try {
      const res = await fetch("/chat", {
        method: "POST",
        headers: {"Content-Type":"application/json"},
        body: JSON.stringify({
          message: msg,
          topic: data.topic || "",
          context: data.blog || "",
          language: data.language || "English"
        })
      });
      const reply = await res.json();
      chatBox.lastChild.remove();
      addChatMessage("ai", reply.reply || "…");
    } catch(err){
      chatBox.lastChild.remove();
      addChatMessage("ai","⚠️ Error: Could not connect to AI.");
    }
  });

  // 🏠 Back to Home
  document.getElementById("regenBtn").addEventListener("click", ()=>window.location.href="/");

  // 📩 Download Newsletter HTML
  document.getElementById("downloadEmailBtn").addEventListener("click", async ()=>{
    if (type !== "newsletter") {
      alert("📢 Download as Email HTML is only available for newsletters. For blogs, use 'Download Blog HTML'.");
      return;
    }
    const res = await fetch("/export_newsletter", {
      method:"POST",
      headers:{"Content-Type":"application/json"},
      body:JSON.stringify({
        title:data.title || data.topic,
        body:data.blog || data.newsletter_html || "",
        hero:(data.images && data.images[0]) || "https://picsum.photos/800/300"
      })
    });
    const file = await res.json();
    alert("✅ Newsletter HTML exported: " + file.file);
    const preview = window.open(file.file, "_blank");
    if (!preview) alert("Popup blocked! Check 'blogs' folder for saved HTML.");
  });

  // 📄 Download Blog HTML
  document.getElementById("downloadHtmlBtn").addEventListener("click", ()=>{
    if (type !== "blog") {
      alert("⚠️ Blog HTML download only works for blogs.");
      return;
    }
    const blogContainer = document.getElementById("blogContent");
    if (!blogContainer || !blogContainer.innerHTML.trim()) {
      alert("⚠️ Blog content not found on this page.");
      return;
    }

    const content = blogContainer.innerHTML;
    const html = `
    <!DOCTYPE html>
    <html lang="en">
    <head>
      <meta charset="UTF-8">
      <title>${data.topic || "AI Blog"}</title>
      <style>
        body {
          font-family: 'Poppins', sans-serif;
          color: #1e293b;
          background: #ffffff;
          margin: 40px auto;
          max-width: 850px;
          line-height: 1.7;
        }
        h1, h2, h3 {
          background: linear-gradient(90deg, #4a00e0, #00b4db);
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
        }
        a { color: #4a00e0; text-decoration: none; }
        a:hover { text-decoration: underline; }
      </style>
    </head>
    <body>
      <h1>${data.topic || "AI Blog"}</h1>
      ${content}
    </body>
    </html>`;
    const blob = new Blob([html], { type: "text/html" });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = (data.topic || "AI_Blog") + ".html";
    link.click();
  });
</script>