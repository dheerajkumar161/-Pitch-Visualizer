// Character Counter for Textarea
const textarea = document.getElementById("narrative");
const charCounter = document.getElementById("char-counter");

if (textarea && charCounter) {
  textarea.addEventListener("input", (e) => {
    const len = e.target.value.length;
    charCounter.textContent = `${len} character${len === 1 ? "" : "s"}`;
  });
  // Initialize on load
  charCounter.textContent = `${textarea.value.length} characters`;
}

// Global state for exports
window.storyboardData = null;

// Helper to download files
function downloadFile(data, filename, type) {
  const blob = new Blob([data], { type });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

// Export functions
async function exportStoryboard(endpoint, filename, mimeType) {
  if (!window.storyboardData) {
    alert("No storyboard data available to export. Please generate one first!");
    return;
  }
  
  try {
    const response = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(window.storyboardData),
    });
    
    if (!response.ok) {
      throw new Error(`Export failed: ${response.statusText}`);
    }
    
    const blob = await response.blob();
    downloadFile(blob, filename, mimeType);
  } catch (error) {
    console.error("Export error:", error);
    alert(`Could not export storyboard: ${error.message}`);
  }
}

// Register export buttons
const exportJsonBtn = document.getElementById("export-json-btn");
const exportPdfBtn = document.getElementById("export-pdf-btn");

if (exportJsonBtn) {
  exportJsonBtn.addEventListener("click", () => exportStoryboard("/export/json", "storyboard.json", "application/json"));
}
if (exportPdfBtn) {
  exportPdfBtn.addEventListener("click", () => exportStoryboard("/export/pdf", "storyboard.pdf", "application/pdf"));
}

// Generator Form Streaming Handler
const form = document.getElementById("generator-form");
const generateBtn = document.getElementById("generate-btn");
const progressPanel = document.getElementById("progress-panel");
const progressMessage = document.getElementById("progress-message");
const progressPercentage = document.getElementById("progress-percentage");
const progressFill = document.getElementById("progress-fill");
const streamLog = document.getElementById("stream-log");
const storyboardPanel = document.getElementById("storyboard-panel");
const storyboardGrid = document.getElementById("storyboard-grid");
const panelMetaInfo = document.getElementById("panel-meta-info");
const insightsContainer = document.getElementById("insights-container");

function logStream(msg) {
  if (!streamLog) return;
  const entry = document.createElement("div");
  entry.className = "stream-log-entry";
  entry.innerText = `> ${msg}`;
  streamLog.appendChild(entry);
  streamLog.scrollTop = streamLog.scrollHeight;
}

if (form) {
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    
    const narrativeValue = textarea.value.trim();
    const styleValue = document.getElementById("style").value;
    
    if (!narrativeValue) {
      alert("Please enter a narrative first.");
      return;
    }
    
    // Disable generate button and show loading progress
    generateBtn.disabled = true;
    generateBtn.innerHTML = `
      <svg class="btn-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="animation: spin 1s linear infinite;">
        <circle cx="12" cy="12" r="10" stroke="rgba(0,0,0,0.1)"></circle>
        <path d="M12 2a10 10 0 0 1 10 10"></path>
      </svg>
      Generating...
    `;
    
    // Reset and show progress log
    progressPanel.classList.remove("hidden");
    progressMessage.innerText = "Connecting to AI storytelling engine...";
    progressPercentage.innerText = "0%";
    progressFill.style.width = "0%";
    streamLog.innerHTML = "";
    logStream("Initiating storytelling stream...");
    
    // Reset storyboard container
    storyboardPanel.classList.add("hidden");
    storyboardGrid.innerHTML = "";
    insightsContainer.classList.add("hidden");
    
    try {
      const response = await fetch("/api/generate-stream", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ narrative: narrativeValue, style: styleValue })
      });
      
      if (!response.ok) {
        throw new Error(`Server returned error: ${response.status} ${response.statusText}`);
      }
      
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n\n");
        buffer = lines.pop(); // keep trailing incomplete line
        
        for (const line of lines) {
          if (line.startsWith("data: ")) {
            const dataStr = line.slice(6);
            try {
              const eventData = JSON.parse(dataStr);
              handleStreamEvent(eventData, styleValue, narrativeValue);
            } catch (err) {
              console.error("Error parsing SSE line:", err);
            }
          }
        }
      }
      
    } catch (error) {
      console.error("Generation error:", error);
      logStream(`ERROR: ${error.message}`);
      progressMessage.innerText = "Generation failed.";
      progressFill.style.backgroundColor = "var(--error)";
      alert(`An error occurred: ${error.message}`);
      generateBtn.disabled = false;
      generateBtn.innerHTML = `
        <svg class="btn-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M4 8H20V18C20 19.1046 19.1046 20 18 20H6C4.89543 20 4 19.1046 4 18V8Z" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M4 8L7 4H10L7 8" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M10 8L13 4H16L13 8" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M16 8L19 4H20C21.1046 4 22 4.89543 22 6V8" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
        Generate storyboard
      `;
    }
  });
}

// Handle real-time stream messages
function handleStreamEvent(data, selectedStyle, originalNarrative) {
  if (data.event === "init") {
    logStream("Story Bible compiled. Segmenting narrative into key scenes...");
    
    // Update panel header metadata
    panelMetaInfo.innerText = `${data.scenes.length} PANELS • ${selectedStyle.toUpperCase()}`;
    storyboardPanel.classList.remove("hidden");
    
    // Render empty skeleton cards
    data.scenes.forEach(scene => {
      const card = createSkeletonCard(scene.id, scene.title, scene.text);
      storyboardGrid.appendChild(card);
    });
    
    progressMessage.innerText = "Constructing layout & engineering prompts...";
    progressPercentage.innerText = "15%";
    progressFill.style.width = "15%";
    
    // Initialize global storyboard data payload
    window.storyboardData = {
      narrative: originalNarrative,
      style: selectedStyle,
      analysis: data.analysis,
      bible: data.bible,
      scenes: [],
      scores: [],
      summary: {}
    };
  }
  
  else if (data.event === "prompt_refined") {
    logStream(`Scene ${data.scene_id}: Enhancing visual prompt parameters...`);
    const card = document.getElementById(`scene-card-${data.scene_id}`);
    if (card) {
      // Update prompt container text
      const promptBox = card.querySelector(".prompt-box");
      if (promptBox) {
        promptBox.innerText = data.prompt;
      }
      // Reveal disclosure button
      const disclosure = card.querySelector(".prompt-disclosure");
      if (disclosure) {
        disclosure.classList.remove("hidden");
      }
    }
    
    // Advance progress slightly
    const currentProgress = parseFloat(progressFill.style.width) || 15;
    const nextProgress = Math.min(85, currentProgress + 8);
    progressPercentage.innerText = `${Math.round(nextProgress)}%`;
    progressFill.style.width = `${nextProgress}%`;
  }
  
  else if (data.event === "scene_complete") {
    logStream(`Scene ${data.scene_id}: Image generated successfully.`);
    const card = document.getElementById(`scene-card-${data.scene_id}`);
    if (card) {
      const imgWrapper = card.querySelector(".scene-image-wrapper");
      
      // Update wrapper image
      imgWrapper.innerHTML = `
        <span class="panel-badge">Panel ${String(data.scene_id).padStart(2, '0')}</span>
        <img id="scene-img-${data.scene_id}" src="${data.scene.image_path}" alt="Scene ${data.scene_id}" />
      `;
      
      const img = document.getElementById(`scene-img-${data.scene_id}`);
      if (img) {
        img.onload = () => img.classList.add("loaded");
      }
      
      // Populate card body details
      const bodyContainer = card.querySelector(".scene-body");
      
      // Create caption text
      const caption = document.createElement("p");
      caption.className = "scene-caption";
      caption.innerText = data.scene.text;
      bodyContainer.prepend(caption);
      // Insert details directly
      
      // Clean up skeleton status
      card.classList.remove("skeleton-card");
      
      // Store scene in global payload
      if (window.storyboardData) {
        window.storyboardData.scenes.push(data.scene);
      }
    }
  }
  
  else if (data.event === "scene_error") {
    logStream(`Scene ${data.scene_id}: Image generation failed.`);
    const card = document.getElementById(`scene-card-${data.scene_id}`);
    if (card) {
      card.classList.remove("skeleton-card");
      
      const imgWrapper = card.querySelector(".scene-image-wrapper");
      imgWrapper.innerHTML = `
        <span class="panel-badge">Panel ${String(data.scene_id).padStart(2, '0')}</span>
        <div class="error-card-body">
          <svg class="error-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="12" cy="12" r="10"></circle>
            <line x1="12" y1="8" x2="12" y2="12"></line>
            <line x1="12" y1="16" x2="12.01" y2="16"></line>
          </svg>
          <span class="error-message">Stream ended without completion</span>
        </div>
      `;
      
      const bodyContainer = card.querySelector(".scene-body");
      const caption = document.createElement("p");
      caption.className = "scene-caption";
      caption.innerText = card.dataset.text;
      bodyContainer.prepend(caption);
    }
  }
  
  else if (data.event === "complete") {
    logStream("Storyboard composition complete. Scoring impact metrics...");
    
    // Save final scores & summary
    if (window.storyboardData) {
      window.storyboardData.scores = data.scores;
      window.storyboardData.summary = data.summary;
      
      // Sort scenes by ID to ensure they are in order for export
      window.storyboardData.scenes.sort((a, b) => a.id - b.id);
    }
    
    // Update dashboard panels
    document.getElementById("insight-summary-text").innerText = data.summary.summary_sentence;
    document.getElementById("insight-sales-text").innerText = data.summary.sales_message;
    
    const bible = window.storyboardData.bible;
    document.getElementById("bible-char").innerText = bible.characters.join(", ");
    document.getElementById("bible-loc").innerText = bible.locations.join(", ");
    document.getElementById("bible-style").innerText = bible.visual_style;
    document.getElementById("bible-attrs").innerText = bible.attributes.join(", ");
    
    // Render and animate scores
    const scoresContainer = document.getElementById("scores-container");
    scoresContainer.innerHTML = "";
    data.scores.forEach(score => {
      const item = document.createElement("div");
      item.className = "score-item";
      item.innerHTML = `
        <div class="score-info">
          <span class="score-name">${score.label}</span>
          <span class="score-val" id="score-val-${score.label.replace(/\s+/g, '')}">0</span>
        </div>
        <div class="score-bar-bg">
          <div class="score-bar-fill" id="score-bar-${score.label.replace(/\s+/g, '')}" style="width: 0%"></div>
        </div>
      `;
      scoresContainer.appendChild(item);
      
      // Animate progress bar in next tick
      setTimeout(() => {
        const fill = document.getElementById(`score-bar-${score.label.replace(/\s+/g, '')}`);
        const text = document.getElementById(`score-val-${score.label.replace(/\s+/g, '')}`);
        if (fill && text) {
          fill.style.width = `${score.score}%`;
          // Count up text
          let currentScore = 0;
          const interval = setInterval(() => {
            if (currentScore >= score.score) {
              text.innerText = score.score;
              clearInterval(interval);
            } else {
              currentScore++;
              text.innerText = currentScore;
            }
          }, 10);
        }
      }, 100);
    });
    
    // Display dashboard
    insightsContainer.classList.remove("hidden");
    
    // Mark progress complete
    progressMessage.innerText = "Storyboard generated successfully!";
    progressPercentage.innerText = "100%";
    progressFill.style.width = "100%";
    
    // Restore button state
    generateBtn.disabled = false;
    generateBtn.innerHTML = `
      <svg class="btn-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <path d="M4 8H20V18C20 19.1046 19.1046 20 18 20H6C4.89543 20 4 19.1046 4 18V8Z" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M4 8L7 4H10L7 8" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M10 8L13 4H16L13 8" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M16 8L19 4H20C21.1046 4 22 4.89543 22 6V8" stroke-linecap="round" stroke-linejoin="round"/>
      </svg>
      Generate storyboard
    `;
    
    // Automatically fade out progress panel after 3 seconds
    setTimeout(() => {
      progressPanel.classList.add("hidden");
    }, 3000);
  }
}

// Create skeleton loading card
function createSkeletonCard(id, title, text) {
  const card = document.createElement("article");
  card.className = "scene-card skeleton-card";
  card.id = `scene-card-${id}`;
  card.dataset.text = text;
  
  card.innerHTML = `
    <div class="scene-image-wrapper">
      <span class="panel-badge">Panel ${String(id).padStart(2, '0')}</span>
      <div class="skeleton-img"></div>
    </div>
    <div class="scene-body">
      <div class="skeleton-text medium"></div>
      <div class="skeleton-text"></div>
      <div class="skeleton-text short"></div>
      
      <!-- Hidden until prompt is refined -->
      <div class="prompt-disclosure hidden">
        <button type="button" class="disclosure-trigger" onclick="toggleDisclosure(this)">
          <svg class="trigger-arrow" viewBox="0 0 8 8">
            <polygon points="0,0 8,4 0,8" />
          </svg>
          Show engineered prompt
        </button>
        <div class="disclosure-content">
          <div class="prompt-box">Generating enhanced prompt...</div>
        </div>
      </div>
    </div>
  `;
  return card;
}

// Global toggle helper for disclosures
window.toggleDisclosure = function(btn) {
  const content = btn.nextElementSibling;
  btn.classList.toggle("open");
  content.classList.toggle("open");
};

// Add standard keyframe spin styles inline if not present
const style = document.createElement('style');
style.innerHTML = `
@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}
`;
document.head.appendChild(style);
