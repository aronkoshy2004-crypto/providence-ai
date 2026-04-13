// ===================================
// PROVIDENCE AI - COMPLETE SCRIPT
// ✨ ENHANCED: Better deadline display with colorful badges
// ✨ Shows: Due date, time remaining, urgency levels
// ===================================

console.log("Providence AI script loaded ✅ (S5/S6 only)");

const chatMessages = document.getElementById("chatMessages");
const interactiveArea = document.getElementById("interactiveArea");

const semesterBadge = document.getElementById("semesterBadge") || { style: {}, innerText: "" };

let semester = null;

/* =========================
   CONFIG
   ========================= */

const DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday"];

const PERIODS = [
  { start: "09:00", end: "09:50", idx: 0 },
  { start: "09:50", end: "10:40", idx: 1 },
  { start: "11:00", end: "11:50", idx: 2 },
  { start: "11:50", end: "12:40", idx: 3 },
  { start: "13:30", end: "14:20", idx: 4 },
  { start: "14:40", end: "15:30", idx: 5 },
  { start: "15:30", end: "16:20", idx: 6 }
];

const TIMES = [
  "9:00 - 9:50",
  "9:50 - 10:40",
  "11:00 - 11:50",
  "11:50 - 12:40",
  "1:30 - 2:20",
  "2:40 - 3:30",
  "3:30 - 4:20"
];

const S6_SUBJECTS = [
  { key: "cg",   name: "Computer Graphics & Image Processing (CST304)" },
  { key: "cd",   name: "Compiler Design (CST302)" },
  { key: "aad",  name: "Algorithm Analysis & Design (CST306)" },
  { key: "sic",  name: "Foundations of Security in Computing (CST332)" },
  { key: "pp",   name: "Python Programming (CST362)" },
  { key: "ieft", name: "Industrial Economics & Foreign Trade (HUT300)" },
  { key: "ccw",  name: "Comprehensive Course Work (CST308)" }
];

const NOTE_ALIASES = {
  cg:   ["cg", "computer graphics", "graphics", "cgip", "image processing"],
  cd:   ["cd", "compiler", "compiler design"],
  aad:  ["aad", "analysis and design", "algorithm analysis", "algo analysis", "algorithm"],
  sic:  ["sic", "security", "security in computing", "foundations of security"],
  pp:   ["pp", "python", "python programming"],
  ieft: ["ieft", "industrial economics", "foreign trade", "economics"],
  ccw:  ["ccw", "course work", "comprehensive course work"],
  netlab: ["networking lab", "network lab", "net lab", "lab"],
  miniproj: ["mini project", "miniproject", "project"]
};

const FACULTY_S6 = {
  cd:   { code: "CST302", name: "Compiler Design", faculty: "Dr. Saju P John" },
  cg:   { code: "CST304", name: "Computer Graphics and Image Processing", faculty: "Prof. Joby Elsa Abraham" },
  aad:  { code: "CST306", name: "Algorithm Analysis and Design", faculty: "Prof. Anuja Radhakrishnan" },
  pp:   { code: "CST362", name: "Python Programming", faculty: "Prof. Deepa Thomas" },
  sic:  { code: "CST332", name: "Foundations of Security in Computing", faculty: "Prof. Smita Unnikrishnan" },
  ieft: { code: "HUT300", name: "Industrial Economics & Foreign Trade", faculty: "Dr. George Mathew" },
  ccw:  { code: "CST308", name: "Comprehensive Course Work", faculty: "Prof. Nidhin R" },
  netlab: { code: "CSL332", name: "Networking Lab", faculty: "Prof. Anuja Radhikrishnan & Prof. Nidhin R" },
  miniproj: { code: "CSD334", name: "Mini Project", faculty: "Dr. Dennis Mathew" }
};

/* =========================
   AI Chat Responses
   ========================= */

const AI_RESPONSES = {
  greetings: [
    "Hey there! 👋 How can I help you today?",
    "Hello! Great to see you. What do you need?",
    "Hi! I'm here and ready to help. What's up?",
    "Hey! What can I do for you today?"
  ],
  howAreYou: [
    "I'm doing great, thanks for asking! 😊 How can I help you?",
    "All good on my end! What do you need help with?",
    "Running perfectly! What can I assist you with today?"
  ],
  thanks: [
    "You're welcome! Let me know if you need anything else. 😊",
    "Happy to help! Anything else I can do for you?",
    "Anytime! Don't hesitate to ask if you need more help.",
    "Glad I could help! Is there anything else you need?"
  ],
  confused: [
    "Hmm, I'm not sure I understand that. Could you try asking about notes, timetable, or assignments?",
    "I didn't quite catch that. I can help you with notes, timetable, and assignments — just ask!",
    "I'm not sure about that one. Try asking me about your notes, timetable, or assignments!",
    "That's a bit outside my knowledge right now. I'm best at helping with notes, timetable, and assignments."
  ],
  morning: [
    "Good morning! ☀️ Hope you have a productive day ahead. How can I help?",
    "Good morning! Ready to crush it today? What do you need?"
  ],
  afternoon: [
    "Good afternoon! 🌤️ Hope your day is going well. What can I help you with?",
    "Afternoon! How's the day treating you? What do you need?"
  ],
  evening: [
    "Good evening! 🌙 Studying late? I'm here to help. What do you need?",
    "Evening! Hope you had a good day. What can I help you with?"
  ],
  exam: [
    "Exam stress? Don't worry! 💪 Check out the notes and previous year questions — they'll really help. Want me to pull them up?",
    "Preparing for exams? Smart move coming here! Use the notes section for module-wise study material. Want to check it out?",
    "You've got this! 🎯 Head to the notes section for study material and PYQs. Want me to open it?"
  ],
  bored: [
    "Haha, bored? Maybe it's a good time to catch up on some notes? 😄 I can pull them up for you!",
    "Well then, let's make good use of that time! Want to review some notes or check your timetable?"
  ],
  help: [
    "Of course! Here's what I can do for you:\n📄 <b>Notes</b> — module-wise study material\n📅 <b>Timetable</b> — your weekly class schedule\n📝 <b>Assignments</b> — faculty uploaded tasks\n\nJust type what you need or use the sidebar!",
    "Sure, I've got you! I can help with:\n• Notes for all subjects\n• Your class timetable\n• Assignments uploaded by faculty\n\nWhat would you like?"
  ],
  ok: [
    "Great! Let me know if you need anything. 😊",
    "Alright! I'm here if you need help.",
    "Got it! Feel free to ask anytime."
  ]
};

function getRandom(arr) {
  return arr[Math.floor(Math.random() * arr.length)];
}

function getHourGreeting() {
  const hour = new Date().getHours();
  if (hour < 12) return getRandom(AI_RESPONSES.morning);
  if (hour < 17) return getRandom(AI_RESPONSES.afternoon);
  return getRandom(AI_RESPONSES.evening);
}

// Typing indicator
function showTypingIndicator() {
  const div = document.createElement("div");
  div.className = "message bot-message";
  div.id = "typingIndicator";
  div.innerHTML = `
    <div class="message-content" style="display:flex; gap:5px; align-items:center; padding:14px 18px;">
      <span style="width:8px;height:8px;background:#667eea;border-radius:50%;display:inline-block;animation:typingDot 1.2s infinite;animation-delay:0s;"></span>
      <span style="width:8px;height:8px;background:#667eea;border-radius:50%;display:inline-block;animation:typingDot 1.2s infinite;animation-delay:0.2s;"></span>
      <span style="width:8px;height:8px;background:#667eea;border-radius:50%;display:inline-block;animation:typingDot 1.2s infinite;animation-delay:0.4s;"></span>
    </div>
  `;

  if (!document.getElementById("typingStyle")) {
    const style = document.createElement("style");
    style.id = "typingStyle";
    style.textContent = `
      @keyframes typingDot {
        0%, 60%, 100% { transform: translateY(0); opacity: 0.4; }
        30% { transform: translateY(-6px); opacity: 1; }
      }
    `;
    document.head.appendChild(style);
  }

  chatMessages.appendChild(div);
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

function removeTypingIndicator() {
  const indicator = document.getElementById("typingIndicator");
  if (indicator) indicator.remove();
}

function addBotMessageDelayed(text, delay = 800) {
  showTypingIndicator();
  setTimeout(() => {
    removeTypingIndicator();
    addBotMessage(text);
  }, delay);
}

/* =========================
   UI helpers
   ========================= */
function addBotMessage(text) {
  const div = document.createElement("div");
  div.className = "message bot-message";
  div.innerHTML = `<div class="message-content">${text}</div>`;
  chatMessages.appendChild(div);
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

function addUserMessage(text) {
  const div = document.createElement("div");
  div.className = "message user-message";
  div.innerHTML = `<div class="message-content">${text}</div>`;
  chatMessages.appendChild(div);
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

function setBadge(sem) {
  if (!semesterBadge || !semesterBadge.style) return;
  semesterBadge.style.display = "inline-block";
  semesterBadge.innerText = "S" + sem;
}

/* =========================
   Sidebar action mapping
   ========================= */
function handleAction(action) {
  const a = String(action).toLowerCase().trim();

  if (a === "s6" || a === "6") return chooseSemester("6");
  if (a === "s5" || a === "5") return chooseSemester("5");

  if (!semester) return chooseSemester("6");

  if (a.includes("notes"))     return showNotes();
  if (a.includes("timetable")) return showTimetable();
  if (a.includes("assign"))    return showAssignments();

  return showMainOptions();
}

/* =========================
   Main Options UI
   ========================= */
function showMainOptions() {
  interactiveArea.innerHTML = `
    <button class="nav-btn" onclick="showNotes()">📄 Notes</button>
    <button class="nav-btn" onclick="showTimetable()">📅 Timetable</button>
    <button class="nav-btn" onclick="showAssignments()">📝 Assignments</button>
    <button class="nav-btn" onclick="askSemester()">🔁 Change Semester</button>
  `;
  interactiveArea.classList.remove("panel-pop");
  requestAnimationFrame(() => interactiveArea.classList.add("panel-pop"));
}

/* =========================
   Semester flow
   ========================= */
function askSemester() {
  semester = null;
  if (semesterBadge?.style) semesterBadge.style.display = "none";

  addBotMessage("Which semester are you in? (S5 or S6)");

  interactiveArea.innerHTML = `
    <button class="nav-btn" onclick="chooseSemester('5')">S5</button>
    <button class="nav-btn" onclick="chooseSemester('6')">S6</button>
  `;
  interactiveArea.classList.remove("panel-pop");
  requestAnimationFrame(() => interactiveArea.classList.add("panel-pop"));
}

function chooseSemester(sem) {
  semester = String(sem);

  if (semester !== "5" && semester !== "6") {
    addBotMessage("❌ Only S5 and S6 are available right now.");
    return askSemester();
  }

  try { localStorage.setItem("providence_semester_v1", semester); } catch {}

  setBadge(semester);
  addBotMessage(`✅ Semester S${semester} selected.`);
  showMainOptions();
}

/* =========================
   Notes
   ========================= */
function escapeQuotes(str) {
  return String(str).replace(/'/g, "\\'");
}

function showNotes() {
  if (!semester) return chooseSemester("6");

  if (semester === "6") {
    addBotMessage("📚 S6 Notes: Select a subject");

    let html = "";
    S6_SUBJECTS.forEach(s => {
      html += `<button class="nav-btn" onclick="openSubject('${s.key}', '${escapeQuotes(s.name)}')">${s.name}</button>`;
    });
    html += `<button class="nav-btn" onclick="showMainOptions()">⬅ Back</button>`;
    interactiveArea.innerHTML = html;
    interactiveArea.classList.remove("panel-pop");
    requestAnimationFrame(() => interactiveArea.classList.add("panel-pop"));
    return;
  }

  addBotMessage("📚 S5 notes not added yet. Working on S6 for now.");
  showMainOptions();
}

function openSubject(key, name) {
  addBotMessage(`📘 ${name}`);

  let html = `<div class="notes-container">`;
  html += `<button class="nav-btn" onclick="openPDF('/static/pyq/s6/${key}_pyq.pdf', '${key.toUpperCase()} PYQ', false)">📝 Previous Year Questions</button>`;
  for (let i = 1; i <= 5; i++) {
    const url = `/static/notes/s6/${key}_m${i}.pdf`;
    html += `<button class="nav-btn" onclick="openPDF('${url}', '${key.toUpperCase()} Module ${i}', false)">📄 Module ${i}</button>`;
  }
  html += `<button class="nav-btn" onclick="openDocPanel('/static/syllabus/s6/${key}_syllabus.pdf', '${key.toUpperCase()} Syllabus', '${key}', '${escapeQuotes(name)}')">📋 View Syllabus</button>`;
  html += `</div>`;
  html += `<button class="nav-btn" onclick="showNotes()">⬅ Back to Subjects</button>`;

  interactiveArea.innerHTML = html;
  interactiveArea.classList.remove("panel-pop");
  requestAnimationFrame(() => interactiveArea.classList.add("panel-pop"));
}

function openDocPanel(url, label, key, subjectName) {
  fetch(url, { method: "HEAD" })
    .then(res => {
      if (res.ok) {
        interactiveArea.innerHTML = `
          <button class="nav-btn" onclick="openPDF('${url}', '${label}', true)">Open in new tab</button>
          <button class="nav-btn" onclick="openSubject('${key}', '${escapeQuotes(subjectName)}')">⬅ Back</button>
          <div style="margin-top:12px; height:520px; border:1px solid rgba(255,255,255,.1); border-radius:10px; overflow:hidden;">
            <iframe src="${url}" style="width:100%; height:100%; border:0;" title="${label}"></iframe>
          </div>
        `;
        interactiveArea.classList.remove("panel-pop");
        requestAnimationFrame(() => interactiveArea.classList.add("panel-pop"));
      } else {
        addBotMessage(`⚠️ ${label} not uploaded yet.`);
      }
    })
    .catch(() => addBotMessage("⚠️ Could not check the file. Please try again."));
}

function openPDF(url, label, silent = false) {
  window.open(url, "_blank");
}

/* =========================
   Timetable — FIXED: fetches live from DB via /api/timetable
   ========================= */
function toMin(hhmm) {
  // Handles both "09:00" and "9:00 AM" formats
  if (!hhmm) return 0;
  const upper = hhmm.trim().toUpperCase();
  if (upper.includes("AM") || upper.includes("PM")) {
    const [timePart, meridiem] = upper.split(" ");
    let [h, m] = timePart.split(":").map(Number);
    if (meridiem === "PM" && h !== 12) h += 12;
    if (meridiem === "AM" && h === 12) h = 0;
    return h * 60 + m;
  }
  const [h, m] = hhmm.split(":").map(Number);
  return h * 60 + m;
}

function getISTNow() {
  const parts = new Intl.DateTimeFormat("en-IN", {
    timeZone: "Asia/Kolkata",
    weekday: "long",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false
  }).formatToParts(new Date());

  const weekday = parts.find(p => p.type === "weekday")?.value || "";
  const hour    = parts.find(p => p.type === "hour")?.value   || "00";
  const minute  = parts.find(p => p.type === "minute")?.value || "00";

  return {
    weekday: weekday.toLowerCase(),
    timeStr: `${hour}:${minute}`,
    nowMin: Number(hour) * 60 + Number(minute)
  };
}

async function showTimetable() {
  if (!semester) {
    addBotMessage("❌ Please choose S5 or S6 first.");
    return askSemester();
  }

  // Show loading state
  interactiveArea.innerHTML = `
    <div style="padding:20px; text-align:center; color:#94a3b8; font-size:14px;">
      ⏳ Loading timetable...
    </div>
  `;

  const { weekday, timeStr, nowMin } = getISTNow();
  const todayIsClassDay = DAYS.includes(weekday);

  let timetableData = null;

  try {
    const res = await fetch('/api/timetable');
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    timetableData = await res.json();
  } catch (err) {
    console.error("Timetable fetch error:", err);
    interactiveArea.innerHTML = `
      <div style="padding:14px; background:rgba(239,68,68,.1); border:1px solid rgba(239,68,68,.3); border-radius:10px; color:#fca5a5; font-size:13px;">
        ⚠️ Could not load timetable. Check your connection or try again.
      </div>
      <button class="nav-btn" style="margin-top:10px;" onclick="showTimetable()">🔄 Retry</button>
      <button class="nav-btn" onclick="showMainOptions()">⬅ Back</button>
    `;
    interactiveArea.classList.remove("panel-pop");
    requestAnimationFrame(() => interactiveArea.classList.add("panel-pop"));
    return;
  }

  addBotMessage(
    todayIsClassDay
      ? `📅 S${semester} Weekly Timetable — IST ${timeStr}`
      : `📅 S${semester} Weekly Timetable`
  );

  // Build a lookup: day -> array indexed by display row
  // The API returns: { Monday: [{period, start_time, end_time, subject, room}, ...], ... }
  // We map each DB entry to the correct TIMES row by matching start_time

  // TIMES rows (display order):
  const TIME_ROWS = [
    { label: "9:00 - 9:50",   startKey: "9:00 AM"  },
    { label: "9:50 - 10:40",  startKey: "9:50 AM"  },
    { label: "11:00 - 11:50", startKey: "11:00 AM" },
    { label: "11:50 - 12:40", startKey: "11:50 AM" },
    { label: "1:30 - 2:20",   startKey: "1:30 PM"  },
    { label: "2:40 - 3:30",   startKey: "2:40 PM"  },
    { label: "3:30 - 4:20",   startKey: "3:30 PM"  },
  ];

  // For each day, build a map of startTime(minutes) -> subject
  function buildDayMap(entries) {
    const m = {};
    (entries || []).forEach(e => {
      const mins = toMin(e.start_time);
      m[mins] = e.subject || "—";
    });
    return m;
  }

  const dayMaps = {};
  DAYS.forEach(d => {
    const key = d.charAt(0).toUpperCase() + d.slice(1); // "Monday" etc
    dayMaps[d] = buildDayMap(timetableData[key] || []);
  });

  // Determine current/next row index based on IST now
  let currentRowIdx = null;
  let nextRowIdx = null;
  if (todayIsClassDay) {
    for (let i = 0; i < TIME_ROWS.rowLength; i++) {
      // use PERIODS for current/next detection (24h format)
    }
    for (const p of PERIODS) {
      const s = toMin(p.start);
      const e = toMin(p.end);
      if (nowMin >= s && nowMin < e) {
        currentRowIdx = p.idx;
        const next = PERIODS.find(x => x.idx === p.idx + 1);
        if (next) nextRowIdx = next.idx;
        break;
      }
      if (nowMin < s) {
        nextRowIdx = p.idx;
        break;
      }
    }
  }

  // Build grid HTML
  let headerCells = `<div class="tt-cell tt-head tt-sticky tt-time">Time</div>`;
  DAYS.forEach(d => {
    const isToday = todayIsClassDay && d === weekday;
    headerCells += `
      <div class="tt-cell tt-head" style="${isToday ? 'color:#818cf8;' : ''}">
        ${d.charAt(0).toUpperCase() + d.slice(1)}${isToday ? ' ◀' : ''}
      </div>`;
  });

  let bodyRows = "";
  TIME_ROWS.forEach((row, i) => {
    const rowStartMin = toMin(row.startKey);
    bodyRows += `<div class="tt-cell tt-time tt-sticky">${row.label}</div>`;
    DAYS.forEach(day => {
      const isToday = todayIsClassDay && day === weekday;
      const val = dayMaps[day][rowStartMin] || "—";
      let extraClass = "";
      if (isToday && i === currentRowIdx) extraClass = "tt-now";
      else if (isToday && i === nextRowIdx) extraClass = "tt-next";
      bodyRows += `<div class="tt-cell ${extraClass}">${val}</div>`;
    });
  });

  const legend = todayIsClassDay ? `
    <div style="display:flex; gap:16px; margin-top:10px; font-size:12px; color:#94a3b8; flex-wrap:wrap;">
      <span><span style="display:inline-block;width:12px;height:12px;background:rgba(102,126,234,.35);border-radius:3px;margin-right:5px;"></span>Current period</span>
      <span><span style="display:inline-block;width:12px;height:12px;background:rgba(16,185,129,.18);border-radius:3px;margin-right:5px;"></span>Next period</span>
    </div>` : "";

  interactiveArea.innerHTML = `
    <div class="timetable-wrap">
      <div class="timetable-grid">
        ${headerCells}
        ${bodyRows}
      </div>
    </div>
    ${legend}
    <div style="margin-top:12px;">
      <button class="nav-btn" onclick="showMainOptions()">⬅ Back</button>
    </div>
  `;

  interactiveArea.classList.remove("panel-pop");
  requestAnimationFrame(() => interactiveArea.classList.add("panel-pop"));
}

/* =========================
   ✨ ENHANCED: Calculate time remaining
   ========================= */
function getTimeRemaining(dueDate) {
  if (!dueDate) return null;
  
  try {
    const due = new Date(dueDate);
    const now = new Date();
    const diff = due - now;
    
    if (diff < 0) return { overdue: true, text: "Overdue" };
    
    const days = Math.floor(diff / (1000 * 60 * 60 * 24));
    const hours = Math.floor((diff % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));
    
    if (days > 7) {
      return { urgent: false, text: `${days} days left` };
    } else if (days > 1) {
      return { urgent: true, text: `${days} days left` };
    } else if (days === 1) {
      return { urgent: true, text: `Tomorrow` };
    } else if (hours > 1) {
      return { urgent: true, text: `${hours} hours left` };
    } else {
      return { urgent: true, text: "Due today!" };
    }
  } catch {
    return null;
  }
}

/* =========================
   ✨ ENHANCED: Assignments with beautiful deadline badges
   ========================= */
async function showAssignments() {
  if (!semester) {
    addBotMessage("❌ Please choose S5 or S6 first.");
    return askSemester();
  }

  interactiveArea.innerHTML = `
    <div style="padding:20px; text-align:center; color:#94a3b8; font-size:14px;">
      ⏳ Loading assignments...
    </div>
  `;
  addBotMessage("📝 Fetching assignments for S" + semester + "...");

  let assignments = [];
  let fetchFailed = false;

  try {
    const res = await fetch(`/api/assignments?semester=${semester}`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    assignments = await res.json();
  } catch (err) {
    console.error("Assignments fetch error:", err);
    fetchFailed = true;
  }

  if (fetchFailed) {
    interactiveArea.innerHTML = `
      <div style="padding:14px; background:rgba(239,68,68,.1); border:1px solid rgba(239,68,68,.3); border-radius:10px; color:#fca5a5; font-size:13px;">
        ⚠️ Could not load assignments. Check your connection or try again.
      </div>
      <button class="nav-btn" style="margin-top:10px;" onclick="showAssignments()">🔄 Retry</button>
      <button class="nav-btn" onclick="showMainOptions()">⬅ Back</button>
    `;
    interactiveArea.classList.remove("panel-pop");
    requestAnimationFrame(() => interactiveArea.classList.add("panel-pop"));
    return;
  }

  if (!assignments || assignments.length === 0) {
    interactiveArea.innerHTML = `
      <div style="padding:14px; background:rgba(255,255,255,.04); border:1px solid rgba(255,255,255,.1); border-radius:10px; color:#94a3b8; font-size:13px; text-align:center;">
        📭 No assignments uploaded yet for S${semester}.
      </div>
      <button class="nav-btn" style="margin-top:10px;" onclick="showMainOptions()">⬅ Back</button>
    `;
    interactiveArea.classList.remove("panel-pop");
    requestAnimationFrame(() => interactiveArea.classList.add("panel-pop"));
    return;
  }

  const grouped = {};
  assignments.forEach(a => {
    const subj = a.subject || "General";
    if (!grouped[subj]) grouped[subj] = [];
    grouped[subj].push(a);
  });

  let cardsHtml = "";
  Object.entries(grouped).forEach(([subject, items]) => {
    cardsHtml += `
      <div style="margin-bottom:14px; background:rgba(255,255,255,.04); border:1px solid rgba(255,255,255,.1); border-radius:12px; overflow:hidden;">
        <div style="padding:10px 14px; background:rgba(102,126,234,.15); border-bottom:1px solid rgba(255,255,255,.08); font-weight:700; font-size:13px; color:#a5b4fc; letter-spacing:.5px;">
          ${subject}
        </div>
    `;

    items.forEach(a => {
      const title      = a.title       || "Untitled Assignment";
      const uploadedBy = a.uploaded_by || "Faculty";
      const fileUrl    = a.file_url    || null;
      const dueDate    = a.due_date    || null;
      const uploadedAt = a.uploaded_at ? `Uploaded: ${formatDate(a.uploaded_at)}` : "";

      const timeInfo = getTimeRemaining(dueDate);
      let deadlineHtml = "";
      
      if (dueDate) {
        const formattedDate = formatDeadlineDate(dueDate);
        
        if (timeInfo) {
          if (timeInfo.overdue) {
            deadlineHtml = `
              <div style="display:flex; align-items:center; gap:8px; margin-top:8px; padding:8px 12px; background:rgba(239,68,68,.15); border-left:3px solid #ef4444; border-radius:8px;">
                <span style="font-size:18px;">🚨</span>
                <div style="flex:1;">
                  <div style="font-size:10px; color:#fca5a5; font-weight:700; letter-spacing:0.5px;">OVERDUE</div>
                  <div style="font-size:13px; color:#ef4444; font-weight:600; margin-top:2px;">Was due: ${formattedDate}</div>
                </div>
              </div>`;
          } else if (timeInfo.urgent) {
            deadlineHtml = `
              <div style="display:flex; align-items:center; gap:8px; margin-top:8px; padding:8px 12px; background:rgba(251,191,36,.15); border-left:3px solid #fbbf24; border-radius:8px;">
                <span style="font-size:18px;">⚠️</span>
                <div style="flex:1;">
                  <div style="font-size:10px; color:#fcd34d; font-weight:700; letter-spacing:0.5px;">URGENT - ${timeInfo.text.toUpperCase()}</div>
                  <div style="font-size:13px; color:#fbbf24; font-weight:600; margin-top:2px;">Due: ${formattedDate}</div>
                </div>
              </div>`;
          } else {
            deadlineHtml = `
              <div style="display:flex; align-items:center; gap:8px; margin-top:8px; padding:8px 12px; background:rgba(16,185,129,.15); border-left:3px solid #10b981; border-radius:8px;">
                <span style="font-size:18px;">📅</span>
                <div style="flex:1;">
                  <div style="font-size:10px; color:#6ee7b7; font-weight:700; letter-spacing:0.5px;">${timeInfo.text.toUpperCase()}</div>
                  <div style="font-size:13px; color:#10b981; font-weight:600; margin-top:2px;">Due: ${formattedDate}</div>
                </div>
              </div>`;
          }
        } else {
          deadlineHtml = `
            <div style="font-size:12px; color:#94a3b8; margin-top:6px; display:flex; align-items:center; gap:4px;">
              <span>📅</span> Due: ${formattedDate}
            </div>`;
        }
      }

      cardsHtml += `
        <div style="padding:14px; border-bottom:1px solid rgba(255,255,255,.05);">
          <div style="font-size:15px; font-weight:700; color:#e2e8f0; margin-bottom:6px;">${title}</div>
          <div style="font-size:12px; color:#94a3b8; display:flex; align-items:center; gap:4px; margin-bottom:4px;">
            <span>👤</span> ${uploadedBy}
          </div>
          ${uploadedAt ? `<div style="font-size:11px; color:#64748b; display:flex; align-items:center; gap:4px; margin-bottom:6px;"><span>🕒</span> ${uploadedAt}</div>` : ""}
          ${deadlineHtml}
          ${fileUrl
  ? `<div style="display:flex; gap:8px; margin-top:12px; flex-wrap:wrap;">
      <button
        onclick="openPDF('${fileUrl}', '${escapeQuotes(title)}', false)"
        style="padding:8px 14px; background:linear-gradient(135deg,#667eea,#764ba2); border:none; border-radius:8px; color:white; font-size:13px; font-weight:600; cursor:pointer; transition:all .2s; box-shadow:0 2px 8px rgba(102,126,234,.3);"
        onmouseover="this.style.transform='translateY(-1px)'; this.style.boxShadow='0 4px 12px rgba(102,126,234,.4)'" 
        onmouseout="this.style.transform='translateY(0)'; this.style.boxShadow='0 2px 8px rgba(102,126,234,.3)'">
        📥 View Assignment
      </button>
      <button
        onclick="submitAssignment('${escapeQuotes(fileUrl)}', '${escapeQuotes(a.subject)}', '${escapeQuotes(title)}', '${dueDate || ''}')"
        style="padding:8px 14px; background:linear-gradient(135deg,#10b981,#059669); border:none; border-radius:8px; color:white; font-size:13px; font-weight:600; cursor:pointer; transition:all .2s; box-shadow:0 2px 8px rgba(16,185,129,.3);"
        onmouseover="this.style.transform='translateY(-1px)'; this.style.boxShadow='0 4px 12px rgba(16,185,129,.4)'" 
        onmouseout="this.style.transform='translateY(0)'; this.style.boxShadow='0 2px 8px rgba(16,185,129,.3)'"
        id="submit-btn-${escapeQuotes(fileUrl).replace(/[^a-zA-Z0-9]/g, '')}">
        📤 Submit Work
      </button>
    </div>`
  : `<span style="font-size:12px; color:#ef4444;">⚠️ File not available</span>`
}
        </div>
      `;
    });

    cardsHtml += `</div>`;
  });

  interactiveArea.innerHTML = `
    <div style="font-size:13px; color:#94a3b8; margin-bottom:8px;">
      ${assignments.length} assignment${assignments.length !== 1 ? "s" : ""} found for S${semester}
    </div>
    <div style="overflow-y:auto; max-height:calc(100vh - 260px);">
      ${cardsHtml}
    </div>
    <button class="nav-btn" style="margin-top:10px;" onclick="showMySubmissions()">📋 My Submissions</button>
    <button class="nav-btn" style="margin-top:10px;" onclick="showAssignments()">🔄 Refresh</button>
    <button class="nav-btn" onclick="showMainOptions()">⬅ Back</button>
  `;

  interactiveArea.classList.remove("panel-pop");
  requestAnimationFrame(() => interactiveArea.classList.add("panel-pop"));
}

function formatDate(dateStr) {
  try {
    return new Date(dateStr).toLocaleDateString("en-IN", {
      day: "numeric", month: "short", year: "numeric", timeZone: "Asia/Kolkata"
    });
  } catch { return dateStr; }
}

function formatDeadlineDate(dateStr) {
  try {
    const date = new Date(dateStr);
    return date.toLocaleDateString("en-IN", {
      day: "numeric",
      month: "short",
      year: "numeric",
      timeZone: "Asia/Kolkata"
    });
  } catch {
    return dateStr;
  }
}

/* =========================
   My Submissions
   ========================= */
async function showMySubmissions() {
  interactiveArea.innerHTML = `
    <div style="padding:20px; text-align:center; color:#94a3b8; font-size:14px;">
      ⏳ Loading your submissions...
    </div>
  `;
  addBotMessage("📋 Fetching your submission history...");

  try {
    const res = await fetch('/api/my-submissions');
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const submissions = await res.json();

    if (!submissions || submissions.length === 0) {
      interactiveArea.innerHTML = `
        <div style="padding:14px; background:rgba(255,255,255,.04); border:1px solid rgba(255,255,255,.1); border-radius:10px; color:#94a3b8; font-size:13px; text-align:center;">
          📭 You haven't submitted any assignments yet.
        </div>
        <button class="nav-btn" style="margin-top:10px;" onclick="showAssignments()">⬅ Back to Assignments</button>
      `;
      interactiveArea.classList.remove("panel-pop");
      requestAnimationFrame(() => interactiveArea.classList.add("panel-pop"));
      return;
    }

    let submissionsHtml = `
      <div style="font-size:13px; color:#94a3b8; margin-bottom:12px;">
        ${submissions.length} submission${submissions.length !== 1 ? "s" : ""} found
      </div>
    `;

    submissions.forEach((sub, idx) => {
      submissionsHtml += `
        <div style="margin-bottom:12px; padding:14px; background:rgba(255,255,255,.04); border:1px solid rgba(255,255,255,.1); border-radius:12px;">
          <div style="font-size:14px; font-weight:600; color:#e2e8f0; margin-bottom:6px;">${sub.title}</div>
          <div style="font-size:12px; color:#94a3b8; margin-bottom:4px;">📚 ${sub.subject}</div>
          <div style="font-size:12px; color:#64748b; margin-bottom:8px;">🕒 Submitted: ${sub.submitted_at}</div>
          ${sub.is_late ? `<div style="font-size:12px; color:#fbbf24; margin-bottom:8px;">⚠️ Late Submission</div>` : `<div style="font-size:12px; color:#6ee7b7; margin-bottom:8px;">✅ Submitted On Time</div>`}
          <div style="display:flex; gap:8px; margin-top:8px;">
            <button
              onclick="deleteSubmission('${escapeQuotes(sub.title)}', ${idx})"
              style="padding:6px 12px; background:linear-gradient(135deg,#ef4444,#dc2626); border:none; border-radius:8px; color:white; font-size:12px; font-weight:600; cursor:pointer; transition:opacity .2s;"
              onmouseover="this.style.opacity='.85'" onmouseout="this.style.opacity='1'"
              id="delete-btn-${idx}">
              🗑️ Delete & Reupload
            </button>
          </div>
        </div>
      `;
    });

    interactiveArea.innerHTML = `
      <div style="overflow-y:auto; max-height:calc(100vh - 220px);">
        ${submissionsHtml}
      </div>
      <button class="nav-btn" style="margin-top:10px;" onclick="showAssignments()">⬅ Back to Assignments</button>
    `;

    interactiveArea.classList.remove("panel-pop");
    requestAnimationFrame(() => interactiveArea.classList.add("panel-pop"));

  } catch (error) {
    console.error('Submissions fetch error:', error);
    interactiveArea.innerHTML = `
      <div style="padding:14px; background:rgba(239,68,68,.1); border:1px solid rgba(239,68,68,.3); border-radius:10px; color:#fca5a5; font-size:13px;">
        ⚠️ Could not load submissions. Try again.
      </div>
      <button class="nav-btn" style="margin-top:10px;" onclick="showMySubmissions()">🔄 Retry</button>
      <button class="nav-btn" onclick="showAssignments()">⬅ Back</button>
    `;
    interactiveArea.classList.remove("panel-pop");
    requestAnimationFrame(() => interactiveArea.classList.add("panel-pop"));
  }
}

/* =========================
   Delete Submission
   ========================= */
async function deleteSubmission(title, idx) {
  const btn = document.getElementById(`delete-btn-${idx}`);
  
  if (!confirm(`Are you sure you want to delete your submission for "${title}"?\n\nYou can reupload after deleting.`)) {
    return;
  }

  if (btn) {
    btn.disabled = true;
    btn.textContent = '⏳ Deleting...';
  }

  addBotMessage('🗑️ Deleting your submission...');

  try {
    const response = await fetch('/api/delete-submission', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ assignment_title: title })
    });

    const data = await response.json();

    if (data.success) {
      addBotMessage(`✅ ${data.message} You can now reupload.`);
      setTimeout(() => showMySubmissions(), 500);
    } else {
      addBotMessage(`❌ ${data.message}`);
      if (btn) {
        btn.disabled = false;
        btn.textContent = '🗑️ Delete & Reupload';
      }
    }
  } catch (error) {
    console.error('Delete error:', error);
    addBotMessage('❌ Error deleting submission. Please try again.');
    if (btn) {
      btn.disabled = false;
      btn.textContent = '🗑️ Delete & Reupload';
    }
  }
}

/* =========================
   Assignment Submission
   ========================= */
async function submitAssignment(assignmentFile, subject, title, deadline) {
  const btnId = `submit-btn-${assignmentFile.replace(/[^a-zA-Z0-9]/g, '')}`;
  const btn = document.getElementById(btnId);

  try {
    const checkRes = await fetch('/api/check-submission', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ assignment_file: assignmentFile })
    });
    const checkData = await checkRes.json();

    if (checkData.submitted) {
      addBotMessage(`✅ You already submitted this assignment on ${checkData.submitted_at}${checkData.is_late ? ' (Late)' : ''}. Check "My Submissions" to delete and reupload.`);
      return;
    }
  } catch (e) {
    console.error('Check submission error:', e);
  }

  const input = document.createElement('input');
  input.type = 'file';
  input.accept = '.pdf,.doc,.docx,.ppt,.pptx,.txt';

  input.onchange = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    if (btn) {
      btn.disabled = true;
      btn.textContent = '⏳ Uploading...';
    }

    addBotMessage('📤 Uploading your assignment...');

    const formData = new FormData();
    formData.append('file', file);
    formData.append('assignment_file', assignmentFile);
    formData.append('subject', subject);
    formData.append('title', title);
    formData.append('deadline', deadline);

    try {
      const response = await fetch('/api/submit-assignment', {
        method: 'POST',
        body: formData
      });

      const data = await response.json();

      if (data.success) {
        addBotMessage(`✅ ${data.message}`);
        if (btn) {
          btn.textContent = '✅ Submitted';
          btn.style.background = 'linear-gradient(135deg,#10b981,#059669)';
          btn.disabled = true;
        }
      } else {
        addBotMessage(`❌ ${data.message}`);
        if (btn) {
          btn.disabled = false;
          btn.textContent = '📤 Submit Work';
        }
      }
    } catch (error) {
      console.error('Submission error:', error);
      addBotMessage('❌ Error submitting assignment. Please try again.');
      if (btn) {
        btn.disabled = false;
        btn.textContent = '📤 Submit Work';
      }
    }
  };

  input.click();
}

/* =========================
   Chat input — AI responses
   ========================= */
async function sendMessage() {
  const input = document.getElementById("userInput");
  const text = input.value.trim();
  if (!text) return;

  addUserMessage(text);
  input.value = "";

  const lower = text.toLowerCase();

  if (lower === "s6" || lower === "6") return chooseSemester("6");
  if (lower === "s5" || lower === "5") return chooseSemester("5");

  if (lower.includes("notes"))      { addBotMessageDelayed("Sure! Let me pull up the notes for you. 📚", 600); setTimeout(() => showNotes(), 900); return; }
  if (lower.includes("timetable"))  { addBotMessageDelayed("Here's your timetable! 📅", 600); setTimeout(() => showTimetable(), 900); return; }
  if (lower.includes("assignment")) { addBotMessageDelayed("Let me check what assignments are up! 📝", 600); setTimeout(() => showAssignments(), 900); return; }

  showTypingIndicator();

  try {
    const response = await fetch('/api/ai-chat', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ message: text })
    });

    const data = await response.json();

    removeTypingIndicator();

    if (data.success) {
      addBotMessage(data.response);
    } else {
      addBotMessage(data.response || "Sorry, I couldn't process that. Try asking about notes, timetable, or assignments!");
    }
  } catch (error) {
    removeTypingIndicator();
    console.error('AI Error:', error);
    addBotMessage("Sorry, I'm having trouble connecting right now. Try using the sidebar buttons for notes, timetable, or assignments!");
  }
}

/* =========================
   DOMContentLoaded
   ========================= */
document.addEventListener("DOMContentLoaded", () => {
  let saved = null;
  try { saved = localStorage.getItem("providence_semester_v1"); } catch {}
  const autoSem = (saved === "5" || saved === "6") ? saved : "6";

  semester = autoSem;
  setBadge(autoSem);

  showMainOptions();

  addBotMessage("👋 Hello! I'm Providence AI. Use the sidebar or type: notes / timetable / assignments");

  const input = document.getElementById("userInput");
  if (input) {
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter") sendMessage();
    });
  }
});