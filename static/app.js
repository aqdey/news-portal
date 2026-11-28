const TAB_META = {
  latest: {
    label: "⚡ Latest News",
    desc: "Breaking stories from Malaysia Local, Global, Cybersecurity & Technology",
  },
  local: {
    label: "🇲🇾 Malaysia Local News",
    desc: "Lowyat.net, SoyaCincau, SAYS, World of Buzz, Paul Tan, Amanz, TechNave, CARI & local dailies (Last 7 days)",
  },
  global: {
    label: "🌏 Global & Asia News",
    desc: "Channel NewsAsia, Asia regional wires, BBC World & Al Jazeera (Last 7 days)",
  },
  cyber: {
    label: "🛡️ Cybersecurity",
    desc: "BleepingComputer, The Hacker News, SecurityWeek, The Record, Help Net Security, CyberScoop, Dark Reading, CISA, SANS ISC & MY Cyber (Last 7 days)",
  },
  tech: {
    label: "💻 Technology",
    desc: "SoyaCincau, Amanz, Lowyat.net, TechNave, TechCrunch, The Verge & Ars Technica (Last 7 days)",
  },
};

function getInitialTab() {
  const fromHash = window.location.hash.replace("#", "").trim();
  if (TAB_META[fromHash]) return fromHash;
  const fromStorage = localStorage.getItem("news_active_tab");
  if (TAB_META[fromStorage]) return fromStorage;
  return "latest";
}

function setActiveTabButton(cat) {
  els.catNav.querySelectorAll(".cat-pill").forEach((b) => {
    b.classList.toggle("active", b.dataset.cat === cat);
  });
}

const state = {
  data: null,
  activeCat: getInitialTab(),
  query: "",
  readUrls: new Set(JSON.parse(localStorage.getItem("news_read") || "[]")),
};

const els = {
  root: document.getElementById("sectionsRoot"),
  loading: document.getElementById("loadingState"),
  statusMeta: document.getElementById("statusMeta"),
  searchInput: document.getElementById("searchInput"),
  refreshBtn: document.getElementById("refreshBtn"),
  catNav: document.getElementById("catNav"),
  clearReadBtn: document.getElementById("clearReadBtn"),
};

function markRead(url, cardEl) {
  state.readUrls.add(url);
  const arr = Array.from(state.readUrls).slice(-500);
  localStorage.setItem("news_read", JSON.stringify(arr));
  cardEl.classList.add("is-read");
}

function badgeClass(item) {
  if (item.source_type === "trend") return "type-trend";
  return "";
}

function escapeHtml(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function filterItems(items, q) {
  if (!q) return items;
  return items.filter((it) =>
    (it.title + " " + it.summary + " " + it.source + " " + (it.parent_tab || "")).toLowerCase().includes(q)
  );
}

function renderStandardCards(items) {
  if (!items.length) return `<p class="empty-msg">No matching stories found.</p>`;
  return items.map((it) => {
    const isRead = state.readUrls.has(it.url) ? "is-read" : "";
    const thumb = it.image
      ? `<img class="card-thumb" src="${escapeHtml(it.image)}" alt="" loading="lazy" onerror="this.remove()" />`
      : "";
    const summaryHtml = it.summary ? `<p class="card-summary">${escapeHtml(it.summary)}</p>` : "";
    const gmtTime = it.published_gmt8 ? ` · ${escapeHtml(it.published_gmt8)}` : "";
    const parentBadge = it.parent_tab ? `<span class="parent-tag">${escapeHtml(it.parent_tab)}</span>` : "";
    return `
      <a class="news-card ${isRead}" href="${escapeHtml(it.url)}" target="_blank" rel="noopener noreferrer" data-url="${escapeHtml(it.url)}">
        <div>
          <div class="card-top">
            <span class="source-badge ${badgeClass(it)}">${escapeHtml(it.source)}</span>
            <span class="time-ago">${escapeHtml(it.time_ago)}${gmtTime}</span>
          </div>
          <div class="card-body">
            ${thumb}
            <div>
              <h3 class="card-title">${escapeHtml(it.title)}</h3>
              ${summaryHtml}
            </div>
          </div>
        </div>
        ${parentBadge ? `<div class="card-metrics">${parentBadge}</div>` : ""}
      </a>`;
  }).join("");
}

function renderViralMiniBlock(viralItems) {
  if (!viralItems.length) return "";
  const cards = viralItems.slice(0, 12).map((it) => {
    const isRead = state.readUrls.has(it.url) ? "is-read" : "";
    const m = it.metrics || {};
    const sub = m.traffic ? `🔥 ${m.traffic}` : it.summary || "";
    return `
      <a class="viral-mini-card ${isRead}" href="${escapeHtml(it.url)}" target="_blank" rel="noopener noreferrer" data-url="${escapeHtml(it.url)}">
        <div class="viral-mini-top">
          <span class="source-badge ${badgeClass(it)}">${escapeHtml(it.source)}</span>
          <span class="time-ago">${escapeHtml(it.time_ago)}</span>
        </div>
        <h3 class="viral-mini-title">${escapeHtml(it.title)}</h3>
        ${sub ? `<div class="viral-mini-meta">${escapeHtml(sub)}</div>` : ""}
      </a>`;
  }).join("");

  return `
    <section class="section-block viral-spotlight">
      <div class="section-header">
        <div>
          <h2 class="section-title">🔥 MY Viral &amp; Social Media</h2>
          <div class="subtitle">Compact Malaysian viral stories &amp; Google Trends MY</div>
        </div>
        <span class="section-count">${viralItems.length} viral</span>
      </div>
      <div class="viral-compact-grid">${cards}</div>
    </section>`;
}

function renderActiveTab() {
  if (!state.data) return;
  const sections = state.data.sections || {};
  const q = state.query.trim().toLowerCase();
  const cat = state.activeCat;
  const meta = TAB_META[cat];
  const items = filterItems(sections[cat] || [], q);

  let html = "";
  if (cat === "local") {
    const viralItems = filterItems(sections.viral || [], q);
    html += renderViralMiniBlock(viralItems);
  }

  html += `
    <section class="section-block" id="sec-${cat}">
      <div class="section-header">
        <div>
          <h2 class="section-title">${meta.label}</h2>
          <div class="subtitle">${meta.desc}</div>
        </div>
        <span class="section-count">${items.length} stories</span>
      </div>
      <div class="cards-grid">${renderStandardCards(items)}</div>
    </section>`;

  els.root.innerHTML = html;
  els.loading.hidden = true;
  els.root.hidden = false;

  els.root.querySelectorAll(".news-card, .viral-mini-card").forEach((card) => {
    card.addEventListener("click", () => markRead(card.dataset.url, card));
  });
}

async function loadNews(forceRefresh = false) {
  els.refreshBtn.disabled = true;
  els.refreshBtn.textContent = "↻ Updating…";
  try {
    const res = await fetch(`/api/news?refresh=${forceRefresh ? "1" : "0"}`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    state.data = await res.json();
    els.statusMeta.textContent = `Updated ${state.data.updated_at}`;
    renderActiveTab();
  } catch (err) {
    els.statusMeta.textContent = "Update failed — retrying soon";
    console.error(err);
  } finally {
    els.refreshBtn.disabled = false;
    els.refreshBtn.textContent = "↻ Refresh";
  }
}

els.refreshBtn.addEventListener("click", () => loadNews(true));
els.searchInput.addEventListener("input", (e) => {
  state.query = e.target.value;
  renderActiveTab();
});
els.catNav.addEventListener("click", (e) => {
  const btn = e.target.closest(".cat-pill");
  if (!btn) return;
  const cat = btn.dataset.cat;
  if (!TAB_META[cat]) return;
  state.activeCat = cat;
  localStorage.setItem("news_active_tab", cat);
  if (window.location.hash !== `#${cat}`) {
    history.replaceState(null, "", `#${cat}`);
  }
  setActiveTabButton(cat);
  renderActiveTab();
});
window.addEventListener("hashchange", () => {
  const cat = window.location.hash.replace("#", "").trim();
  if (TAB_META[cat] && cat !== state.activeCat) {
    state.activeCat = cat;
    localStorage.setItem("news_active_tab", cat);
    setActiveTabButton(cat);
    renderActiveTab();
  }
});
els.clearReadBtn.addEventListener("click", () => {
  state.readUrls.clear();
  localStorage.removeItem("news_read");
  renderActiveTab();
});

setActiveTabButton(state.activeCat);
loadNews(false);
setInterval(() => loadNews(false), 60 * 1000);
