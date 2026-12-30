// The page calls the FastAPI backend with fetch() and draws the JSON it gets back.
const $ = (id) => document.getElementById(id);
const esc = (v) => String(v).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const tags = (list, cls = "") => list.map((s) => `<span class="tag ${cls}">${esc(s)}</span>`).join("") || "None";
const card = (title, body) => `<section class="card"><h3>${title}</h3>${body}</section>`;
const ring = (p) => `<div class="ring" style="--p:${p}"><b>${p}</b></div>`;
const bar = (p) => `<div class="bar"><i style="width:${p}%"></i></div>`;
const list = (items) => `<ul>${items.map((i) => `<li>${esc(i)}</li>`).join("")}</ul>`;
const say = (text) => ($("message").textContent = text);

async function api(path, body) {
  const options = { headers: { Authorization: "Bearer " + (sessionStorage.token || "") } };
  if (body) {
    options.method = "POST";
    if (body instanceof FormData) options.body = body;
    else { options.body = JSON.stringify(body); options.headers["Content-Type"] = "application/json"; }
  }
  const response = await fetch("/api/" + path, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 401 && path !== "login") { sessionStorage.clear(); location.hash = "login"; }
    throw new Error(typeof data.detail === "string" ? data.detail : "Please check your input (password needs 6+ characters, job description 30+).");
  }
  return data;
}

// Runs a button action with a loading state and error message.
async function run(button, action) {
  button.disabled = true; say("Working…");
  try { say(""); await action(); } catch (e) { say(e.message); }
  button.disabled = false;
}

const picker = (resumes) => `<select id="resume">${resumes.map((r) => `<option value="${r.id}">${esc(r.filename)} (${r.date})</option>`).join("")}</select>`;

function report(r) {
  const d = r.details;
  return `<div class="grid">${card("Resume score", ring(r.score))}
    ${card("Candidate", `${esc(d.name)}<br>${esc(d.email)}<br>${esc(d.phone)}`)}
    ${card("Skills", tags(r.skills))}${card("Missing sections", tags(r.missing_sections, "no"))}
    ${card("Missing keywords", tags(r.missing_keywords, "no"))}${card("Strengths", list(r.strengths))}
    ${card("Weaknesses", list(r.weaknesses))}${card("Suggestions", list(r.suggestions))}</div>
    ${["education", "experience", "projects", "certifications"].map((k) => card(k, `<pre>${esc(d[k] || "Not found")}</pre>`)).join("")}`;
}

const pages = {
  login() {
    $("view").innerHTML = `<div class="auth card"><h1>SmartHire</h1><input id="name" placeholder="Name (new accounts)">
      <input id="email" type="email" placeholder="Email"><input id="password" type="password" placeholder="Password">
      <button class="btn" id="login">Log in</button><button class="btn" id="register">Create account</button></div>`;
    const values = () => ({ name: $("name").value.trim(), email: $("email").value.trim(), password: $("password").value });
    $("register").onclick = (e) => run(e.target, async () => say((await api("register", values())).message));
    $("login").onclick = (e) => run(e.target, async () => {
      const user = await api("login", values());
      sessionStorage.token = user.token; sessionStorage.name = user.name; location.hash = "dashboard";
    });
  },
  async dashboard(resumes) {
    const last = resumes[0];
    if (!last) { $("view").innerHTML = card("Welcome", `<a href="#analyzer">Upload your first resume</a>`); return; }
    const jobs = await api("jobs/" + last.id);
    $("view").innerHTML = `<h1>Welcome, ${esc(sessionStorage.name)}</h1><div class="grid">
      ${card("Resumes analyzed", `<p class="big">${resumes.length}</p>`)}${card("Latest score", ring(last.score))}
      ${card("Best matching role", `<p class="big">${jobs[0].percent ? jobs[0].title : "No match yet"}</p>`)}</div>
      ${card("Score history", `<canvas id="chart" height="90"></canvas>`)}
      ${card("Skills overview", tags(last.skills))}
      ${card("Recommended roles", jobs.slice(0, 3).map((j) => `<p>${j.title}: ${j.percent}%</p>${bar(j.percent)}`).join(""))}
      ${card("Recent analyses", list(resumes.slice(0, 5).map((r) => `${r.filename}, ${r.date}: ${r.score}/100`)))}`;
    const old = [...resumes].reverse();
    if (window.Chart) new Chart($("chart"), { type: "line", data: { labels: old.map((r) => r.date), datasets: [{ label: "Score", data: old.map((r) => r.score), borderColor: "#B87550" }] }, options: { scales: { y: { min: 0, max: 100 } } } });
  },
  analyzer() {
    $("view").innerHTML = `<h1>Resume analyzer</h1>${card("Upload a PDF", `<input type="file" id="file" accept=".pdf"><button class="btn" id="go">Analyze resume</button>`)}<div id="out"></div>`;
    $("go").onclick = (e) => run(e.target, async () => {
      if (!$("file").files[0]) throw new Error("Choose a PDF first.");
      const form = new FormData(); form.append("file", $("file").files[0]);
      $("out").innerHTML = report(await api("resumes", form)); say("Analysis saved.");
    });
  },
  matcher(resumes) {
    $("view").innerHTML = `<h1>Job matcher</h1>${card("Compare", `${picker(resumes)}<input id="title" placeholder="Job title"><textarea id="desc" rows="8" placeholder="Paste the job description"></textarea><button class="btn" id="go">Match resume</button>`)}<div id="out"></div>`;
    $("go").onclick = (e) => run(e.target, async () => {
      const r = await api("match", { resume_id: +$("resume").value, job_title: $("title").value.trim(), description: $("desc").value.trim() });
      $("out").innerHTML = `<div class="grid">${card("Text similarity %", ring(r.percent))}${card("Compatibility", `<p class="big">${r.compatibility}</p>`)}
        ${card("Matching skills", tags(r.matching))}${card("Missing skills", tags(r.missing, "no"))}${card("Keywords", tags(r.keywords))}${card("Suggestions", list(r.suggestions))}</div>`;
    });
  },
  async jobs(resumes) {
    const jobs = await api("jobs/" + resumes[0].id);
    $("view").innerHTML = `<h1>Recommendations</h1><input id="q" placeholder="Filter by title"><select id="level"><option value="">All levels</option><option>Intern</option><option>Fresher</option><option>Junior</option></select><div class="grid" id="out"></div>`;
    const show = () => ($("out").innerHTML = jobs.filter((j) => j.title.toLowerCase().includes($("q").value.toLowerCase()) && (!$("level").value || j.level === $("level").value))
      .map((j) => card(j.title, `${j.company}, ${j.level}<p>${tags(j.skills)}</p><b>${j.percent}% match</b>${bar(j.percent)}<p>Missing: ${tags(j.missing, "no")}</p>`)).join("") || "No jobs match these filters.");
    $("q").oninput = $("level").onchange = show; show();
  },
  async skills(resumes) {
    const jobs = await api("jobs/" + resumes[0].id);
    const text = Object.values(resumes[0].details).join(" ").toLowerCase();
    $("view").innerHTML = `<h1>Skill gap</h1><select id="role">${jobs.map((j, i) => `<option value="${i}">${j.title}</option>`).join("")}</select><div id="out"></div>`;
    const show = () => {
      const j = jobs[$("role").value];
      // "Needs improvement": listed only once, so not yet backed by a project or experience.
      const weak = j.have.filter((s) => text.split(s).length <= 2);
      $("out").innerHTML = card("Readiness " + j.percent + "%", bar(j.percent)) + `<div class="grid">${card("You have", tags(j.have))}${card("Missing", tags(j.missing, "no"))}
        ${card("Show more evidence for", tags(weak))}${card("Learn next", list(j.missing.map((s) => `${s}: build one small project with it`)))}</div>`;
    };
    $("role").onchange = show; show();
  },
};

async function route() {
  let page = location.hash.slice(1) || "dashboard";
  if (page === "logout") {
    await api("logout", {}).catch(() => {});
    sessionStorage.clear(); location.hash = "login"; return;
  }
  if (!sessionStorage.token) page = "login";
  if (!pages[page]) page = "dashboard";
  document.body.className = page === "login" ? "guest" : "";
  document.querySelectorAll("aside a").forEach((a) => a.classList.toggle("active", a.hash === "#" + page));
  say("");
  try {
    const resumes = page === "login" ? [] : await api("resumes");
    if (["matcher", "jobs", "skills"].includes(page) && !resumes.length) {
      $("view").innerHTML = card("No resume yet", `<a href="#analyzer">Upload a resume first</a>`);
    } else await pages[page](resumes);
  } catch (e) { say(e.message); }
}
$("toggle").onclick = () => $("sidebar").classList.toggle("small");
window.onhashchange = route;
if (window.lucide) lucide.createIcons();
route();
