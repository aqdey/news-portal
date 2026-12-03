const TAB_META = {
  latest: {
    label: "⚡ Latest News",
    desc: "Breaking stories from Malaysia Local, Global, Cybersecurity & Technology",
  },
  local: {
    label: "🇲🇾 Malaysia Local News",
    desc: "WeirdKaya, Lobak Merah, Siakap Keli, Oh! Media, The Rakyat Post, Lowyat.net, SoyaCincau, SAYS, World of Buzz, Paul Tan, Amanz, TechNave, CARI & local dailies (Last 7 days)",
  },
  global: {
    label: "🌏 Global & Asia News",
    desc: "Channel NewsAsia, Asia regional wires, BBC World & Al Jazeera (Last 7 days)",
  },
  cyber: {
    label: "🛡️ Cybersecurity",
    desc: "The Hacker News, BleepingComputer, SecurityWeek, Dark Reading, Cybersecurity Dive, eSecurity Planet, The Record, Help Net Security, CyberScoop, CISA & MY Cyber (Last 7 days)",
  },
  tech: {
    label: "💻 Technology",
    desc: "Lowyat.net, The Star Tech, Tech in Asia, SoyaCincau, Amanz, TechNave, The Verge, TechCrunch, CNET, InfoWorld & Ars Technica (Last 7 days)",
  },
  health: {
    label: "🩺 Health",
    desc: "Healthline, Medical News Today, BBC Health, Health.com, ScienceDaily & Malaysia Health EN/BM (Last 7 days)",
  },
};

function getInitialTab() {
  const fromHash = window.location.hash.replace("#", "").trim();
  if (TAB_META[fromHash]) return fromHash;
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
  lang: localStorage.getItem("news_lang") || "all",
  query: "",
  showAll: false,
  readUrls: new Set(JSON.parse(localStorage.getItem("news_read") || "[]")),
};

const els = {
  root: document.getElementById("sectionsRoot"),
  loading: document.getElementById("loadingState"),
  statusMeta: document.getElementById("statusMeta"),
  searchInput: document.getElementById("searchInput"),
  markAllReadBtn: document.getElementById("markAllReadBtn"),
  refreshBtn: document.getElementById("refreshBtn"),
  themeBtn: document.getElementById("themeBtn"),
  langSwitch: document.getElementById("langSwitch"),
  catNav: document.getElementById("catNav"),
  clearReadBtn: document.getElementById("clearReadBtn"),
};

function setActiveLangButton(lang) {
  if (!els.langSwitch) return;
  els.langSwitch.querySelectorAll(".lang-pill").forEach((b) => {
    b.classList.toggle("active", b.dataset.lang === lang);
  });
}

function initTheme() {
  const saved = localStorage.getItem("news_theme") || "light";
  document.documentElement.setAttribute("data-theme", saved);
  els.themeBtn.textContent = saved === "dark" ? "☀️" : "🌙";
}

function toggleTheme() {
  const cur = document.documentElement.getAttribute("data-theme") || "light";
  const next = cur === "dark" ? "light" : "dark";
  document.documentElement.setAttribute("data-theme", next);
  localStorage.setItem("news_theme", next);
  els.themeBtn.textContent = next === "dark" ? "☀️" : "🌙";
}

function markRead(url, cardEl) {
  state.readUrls.add(url);
  const arr = Array.from(state.readUrls).slice(-2000);
  localStorage.setItem("news_read", JSON.stringify(arr));
  if (state.activeCat === "latest") {
    renderActiveTab();
  } else {
    cardEl.classList.add("is-read");
  }
}

function markAllRead() {
  if (!state.data) return;
  const sections = state.data.sections || {};
  const q = state.query.trim().toLowerCase();
  const items = filterItems(sections[state.activeCat] || [], q);
  if (!items.length) return;
  items.forEach((it) => state.readUrls.add(it.url));
  const arr = Array.from(state.readUrls).slice(-2000);
  localStorage.setItem("news_read", JSON.stringify(arr));
  renderActiveTab();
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
  let out = items;
  if (state.activeCat === "latest") {
    out = out.filter((it) => !state.readUrls.has(it.url));
  }
  if (state.lang !== "all") {
    out = out.filter((it) => (it.lang || "en") === state.lang);
  }
  if (!q) return out;
  return out.filter((it) =>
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

function renderActiveTab() {
  if (!state.data) return;
  const sections = state.data.sections || {};
  const q = state.query.trim().toLowerCase();
  const cat = state.activeCat;
  const meta = TAB_META[cat];
  const allItems = filterItems(sections[cat] || [], q);
  const limit = q || state.showAll ? allItems.length : 45;
  const items = allItems.slice(0, limit);
  const hasMore = allItems.length > items.length;

  const html = `
    <section class="section-block" id="sec-${cat}">
      <div class="section-header">
        <div>
          <h2 class="section-title">${meta.label}</h2>
          <div class="subtitle">${meta.desc}</div>
        </div>
        <span class="section-count">${allItems.length} stories</span>
      </div>
      <div class="cards-grid">${renderStandardCards(items)}</div>
      ${hasMore ? `<div style="text-align:center;margin-top:16px;"><button id="showMoreBtn" class="btn">Show all ${allItems.length} stories</button></div>` : ""}
    </section>`;

  els.root.innerHTML = html;
  els.loading.hidden = true;
  els.root.hidden = false;

  const moreBtn = document.getElementById("showMoreBtn");
  if (moreBtn) {
    moreBtn.addEventListener("click", () => {
      state.showAll = true;
      renderActiveTab();
    });
  }

  els.root.querySelectorAll(".news-card").forEach((card) => {
    const url = card.dataset.url;
    card.addEventListener("click", () => markRead(url, card));
    card.addEventListener("auxclick", (e) => {
      if (e.button === 1) markRead(url, card);
    });
    card.addEventListener("contextmenu", () => {
      setTimeout(() => markRead(url, card), 1200);
    });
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

initTheme();
setActiveLangButton(state.lang);
els.themeBtn.addEventListener("click", toggleTheme);
els.markAllReadBtn.addEventListener("click", markAllRead);
els.refreshBtn.addEventListener("click", () => loadNews(true));
els.langSwitch.addEventListener("click", (e) => {
  const btn = e.target.closest(".lang-pill");
  if (!btn) return;
  state.lang = btn.dataset.lang;
  state.showAll = false;
  localStorage.setItem("news_lang", state.lang);
  setActiveLangButton(state.lang);
  renderActiveTab();
});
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
  state.showAll = false;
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
  state.showAll = false;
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
