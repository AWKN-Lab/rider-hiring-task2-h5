/* 骑手报名 H5 —— 原生 JS 单页应用
 *
 * 断网续传（AC6）：会话与进度持续写入 localStorage；请求失败/503 时显示横幅，
 * 每 1.5s 重试，成功后继续原流程。刷新页面后从 localStorage 恢复。
 */
"use strict";

/* ── 常量与状态 ──────────────────────────────────────────────────── */
var LS_KEY = "riderh2.state";
var FIELDS = [
  { key: "name_token", label: "称呼", q: "你好，我是 AI 招聘助理。怎么称呼你？", type: "text" },
  { key: "birth_ym", label: "出生年月", q: "你的出生年月是？（格式 YYYY-MM，例如 1998-06）", type: "text" },
  { key: "area_text", label: "意向区域", q: "你希望在哪个区域跑单？（例如：朝阳区望京）", type: "text" },
  { key: "job_type", label: "岗位意向", q: "想做全职还是兼职？", type: "choice",
    options: [["fulltime", "全职"], ["parttime", "兼职"], ["undecided", "还没想好"]] },
  { key: "has_ebike", label: "车辆", q: "有电动车吗？", type: "choice",
    options: [["yes", "有电动车"], ["no", "没有"]] },
  { key: "start_text", label: "到岗时间", q: "什么时候可以到岗？（例如：随时 / 一周内）", type: "text" },
  { key: "experience_text", label: "配送经验", q: "有配送经验吗？简单说说。", type: "text" }
];

var state = loadState();
var retryTimer = null;

function defaultState() {
  return { sessionId: null, channel: null, step: "entry", consent: null,
           fieldIdx: 0, answers: {}, stationId: null, stationName: null,
           booking: null, consentVersion: null, consentAt: null };
}
function loadState() {
  try {
    var raw = localStorage.getItem(LS_KEY);
    return raw ? Object.assign(defaultState(), JSON.parse(raw)) : defaultState();
  } catch (e) { return defaultState(); }
}
function saveState() { try { localStorage.setItem(LS_KEY, JSON.stringify(state)); } catch (e) {} }
function clearLocal() {
  try { localStorage.removeItem(LS_KEY); sessionStorage.clear(); } catch (e) {}
  state = defaultState();
}

/* ── 工具 ────────────────────────────────────────────────────────── */
function $(id) { return document.getElementById(id); }
function showScreen(id) {
  document.querySelectorAll(".screen").forEach(function (s) { s.classList.add("hidden"); });
  $(id).classList.remove("hidden");
  window.scrollTo(0, 0);
}
function channelFromUrl() {
  var m = location.search.match(/[?&]channel=([^&]+)/);
  return m ? decodeURIComponent(m[1]) : "direct";
}
var CHANNEL_NAMES = { direct: "直接访问", qr_poster: "地推海报二维码",
  wechat_mp: "公众号推文", referral: "骑手推荐" };

/* ── 带重试的请求（断网恢复核心）────────────────────────────────── */
function api(method, path, body, onRetrying) {
  return new Promise(function (resolve, reject) {
    function attempt() {
      fetch(path, { method: method,
                    headers: { "Content-Type": "application/json" },
                    body: body ? JSON.stringify(body) : undefined })
        .then(function (res) {
          if (res.status === 503) throw new Error("service-unavailable");
          showOffline(false);
          return res.json().then(function (data) {
            if (!res.ok) { var e = new Error(data.message || "error"); e.code = data.code; throw e; }
            resolve(data);
          });
        })
        .catch(function (err) {
          if (err.message === "service-unavailable" || err.name === "TypeError") {
            showOffline(true);
            if (onRetrying) onRetrying();
            retryTimer = setTimeout(attempt, 1500);  // 自动重试直到恢复
          } else { showOffline(false); reject(err); }
        });
    }
    attempt();
  });
}
function showOffline(on) { $("offline-banner").classList.toggle("hidden", !on); }

/* ── 启动：恢复或进入 ───────────────────────────────────────────── */
function boot() {
  state.channel = state.channel || channelFromUrl();
  $("channel-tag").textContent = "渠道来源：" + (CHANNEL_NAMES[state.channel] || state.channel);
  saveState();
  if (state.step === "entry" || !state.sessionId) { showScreen("screen-entry"); return; }
  resume();
  // 断网期间未提交成功的项：恢复后自动续传（AC6）
  if (state.pendingEntry && state.step === "collect") {
    var f = FIELDS.filter(function (x) { return x.key === state.pendingEntry.key; })[0];
    if (f) submitField(f, state.pendingEntry.value);
  }
}

function resume() {
  // 刷新/断网后恢复：按已保存的 step 回到对应屏
  if (state.consent === "declined") { showScreen("screen-declined"); return; }
  switch (state.step) {
    case "consent": showScreen("screen-consent"); break;
    case "collect": showScreen("screen-collect"); renderCollect(); break;
    case "policy": showScreen("screen-policy"); break;
    case "station": showScreen("screen-station"); renderStations(); break;
    case "slot": showScreen("screen-slot"); renderSlots(); break;
    case "result": showScreen("screen-result"); renderResult(); break;
    case "privacy": showScreen("screen-privacy"); renderPrivacy(); break;
    default: showScreen("screen-entry");
  }
}

/* ── ① 入口 ─────────────────────────────────────────────────────── */
$("btn-start").addEventListener("click", function () {
  if (state.sessionId) { state.step = state.step || "consent"; saveState(); resume(); return; }
  api("POST", "/api/v1/h5/session", { source_channel: state.channel })
    .then(function (d) {
      state.sessionId = d.session_id;
      state.consentVersion = d.consent_version;
      state.step = "consent";
      saveState();
      showScreen("screen-consent");
    })
    .catch(function (e) { alert("创建会话失败：" + e.message); });
});
$("link-consent-preview").addEventListener("click", function (e) {
  e.preventDefault(); showScreen("screen-consent");
});

/* ── ② 同意（AC2：不勾选无法开始；拒绝出口可用）────────────────── */
$("chk-consent").addEventListener("change", function () {
  $("btn-agree").disabled = !this.checked;
});
$("btn-agree").addEventListener("click", function () {
  if (!$("chk-consent").checked) return;  // 双保险：未勾选不提交
  api("POST", "/api/v1/h5/consent", { session_id: state.sessionId, accepted: true })
    .then(function (d) {
      state.consent = "accepted";
      state.consentVersion = d.consent_version;
      state.consentAt = d.consent_at;
      state.step = "collect";
      saveState();
      showScreen("screen-collect");
      renderCollect();
    })
    .catch(function (e) { alert("提交同意失败：" + e.message); });
});
$("btn-decline").addEventListener("click", function () {
  api("POST", "/api/v1/h5/consent", { session_id: state.sessionId, accepted: false })
    .catch(function () {})
    .then(function () {
      state.consent = "declined";
      state.step = "declined";
      saveState();
      showScreen("screen-declined");
    });
});
$("btn-reenter").addEventListener("click", function () {
  clearLocal();
  state.channel = channelFromUrl();
  saveState();
  showScreen("screen-entry");
});

/* ── ③ 7 项报名 ─────────────────────────────────────────────────── */
function renderCollect() {
  var idx = state.fieldIdx;
  var chat = $("chat");
  chat.innerHTML = "";
  // 已答的历史
  for (var i = 0; i < idx; i++) {
    addBubble(chat, "ai", FIELDS[i].q);
    addBubble(chat, "me", displayAnswer(FIELDS[i], state.answers[FIELDS[i].key]));
  }
  if (idx < FIELDS.length) {
    addBubble(chat, "ai", FIELDS[idx].q);
    renderQuickReplies(FIELDS[idx]);
    $("text-input").value = "";
    $("text-input").disabled = FIELDS[idx].type === "choice";
    $("btn-send").disabled = FIELDS[idx].type === "choice";
  } else {
    $("quick-replies").innerHTML = "";
    $("text-input").disabled = true;
    $("btn-send").disabled = true;
    addBubble(chat, "ai", "7 项都齐了！可以去看看常见问题，或直接去选站点。");
    var btn = document.createElement("button");
    btn.className = "chip"; btn.textContent = "继续";
    btn.addEventListener("click", goPolicy);
    $("quick-replies").appendChild(btn);
  }
  updateProgress();
  chat.scrollTop = chat.scrollHeight;
}
function displayAnswer(f, v) {
  if (v === undefined) return "";
  if (f.type === "choice") {
    for (var i = 0; i < f.options.length; i++) if (f.options[i][0] === v) return f.options[i][1];
  }
  return v;
}
function addBubble(chat, who, text) {
  var d = document.createElement("div");
  d.className = "bubble " + who;
  d.textContent = text;
  chat.appendChild(d);
}
function renderQuickReplies(f) {
  var box = $("quick-replies");
  box.innerHTML = "";
  if (f.type !== "choice") return;
  f.options.forEach(function (opt) {
    var b = document.createElement("button");
    b.className = "chip"; b.textContent = opt[1];
    b.addEventListener("click", function () { submitField(f, opt[0], opt[1]); });
    box.appendChild(b);
  });
}
function updateProgress() {
  var n = Object.keys(state.answers).length;
  $("progress-fill").style.width = (n / FIELDS.length * 100) + "%";
  $("progress-text").textContent = n + " / " + FIELDS.length;
}
function submitField(f, value, display) {
  // 断网续传：先把待提交项落到本地，成功后清除（AC6）
  state.pendingEntry = { key: f.key, value: value };
  saveState();
  api("POST", "/api/v1/h5/fields/" + state.sessionId + "/" + f.key, { value: value },
      function () { /* 重试中：横幅已显示，状态在本地 */ })
    .then(function () {
      delete state.pendingEntry;
      state.answers[f.key] = value;
      state.fieldIdx = Math.max(state.fieldIdx, FIELDS.findIndex(function (x) { return x.key === f.key; }) + 1);
      saveState();
      renderCollect();
      if (Object.keys(state.answers).length === FIELDS.length) {
        setTimeout(goPolicy, 600);
      }
    })
    .catch(function (e) { alert(e.message); });
}
$("input-form").addEventListener("submit", function (e) {
  e.preventDefault();
  var idx = state.fieldIdx;
  if (idx >= FIELDS.length) return;
  var f = FIELDS[idx];
  var v = $("text-input").value.trim();
  if (!v) return;
  submitField(f, v, v);
});

/* ── ④ 政策问答 ─────────────────────────────────────────────────── */
var POLICY_CHIPS = ["报酬怎么结算？", "有配送保障吗？", "入职要什么材料？", "个人信息怎么保护？"];
function goPolicy() {
  state.step = "policy"; saveState();
  showScreen("screen-policy");
  var box = $("policy-chips");
  box.innerHTML = "";
  POLICY_CHIPS.forEach(function (q) {
    var b = document.createElement("button");
    b.className = "chip"; b.textContent = q;
    b.addEventListener("click", function () { askPolicy(q); });
    box.appendChild(b);
  });
}
$("btn-policy-done").addEventListener("click", function () {
  state.step = "station"; saveState();
  showScreen("screen-station");
  renderStations();
});
$("policy-form").addEventListener("submit", function (e) {
  e.preventDefault();
  var q = $("policy-input").value.trim();
  if (q) askPolicy(q);
});
function askPolicy(q) {
  api("GET", "/api/v1/agent/policy/answer?q=" + encodeURIComponent(q))
    .then(function (d) {
      var box = $("policy-answer");
      box.classList.remove("hidden");
      if (d.handoff) {
        box.textContent = d.message;
      } else {
        box.innerHTML = "";
        var p = document.createElement("p"); p.textContent = d.answer;
        var src = document.createElement("p");
        src.className = "policy-source";
        src.textContent = "出处：" + d.source.title + "（" + d.source.city + " " + d.source.version + "，doc_id=" + d.source.doc_id + "）";
        box.appendChild(p); box.appendChild(src);
      }
    })
    .catch(function (e) {
      var box = $("policy-answer");
      box.classList.remove("hidden");
      box.textContent = "提问失败：" + e.message;
    });
}

/* ── ⑤ 选站点 ───────────────────────────────────────────────────── */
function renderStations() {
  api("GET", "/api/v1/agent/stations").then(function (d) {
    var ul = $("station-list");
    ul.innerHTML = "";
    d.stations.forEach(function (st) {
      var li = document.createElement("li");
      var left = document.createElement("div");
      left.innerHTML = "<strong>" + st.name + "</strong><br><span class='station-meta'>剩余名额 " + st.open_quota + "</span>";
      var btn = document.createElement("button");
      btn.className = "pick"; btn.textContent = "选这里";
      btn.addEventListener("click", function () {
        state.stationId = st.id; state.stationName = st.name;
        state.step = "slot"; saveState();
        showScreen("screen-slot"); renderSlots();
      });
      li.appendChild(left); li.appendChild(btn);
      ul.appendChild(li);
    });
  });
}

/* ── ⑥ 预约时段 ─────────────────────────────────────────────────── */
function renderSlots() {
  $("slot-title").textContent = "选择面试时间 · " + (state.stationName || "");
  api("GET", "/api/v1/agent/slots?station_id=" + encodeURIComponent(state.stationId))
    .then(function (d) {
      var ul = $("slot-list");
      ul.innerHTML = "";
      d.slots.forEach(function (s) {
        var li = document.createElement("li");
        var span = document.createElement("span");
        span.textContent = s.replace("T09:00:00+08:00", " 上午 9:00");
        var btn = document.createElement("button");
        btn.className = "pick"; btn.textContent = "预约";
        btn.addEventListener("click", function () { book(s); });
        li.appendChild(span); li.appendChild(btn);
        ul.appendChild(li);
      });
    });
}
function book(slot) {
  api("POST", "/api/v1/h5/bookings",
      { session_id: state.sessionId, station_id: state.stationId, slot_start: slot },
      function () {})
    .then(function (b) {
      state.booking = b; state.step = "result"; saveState();
      showScreen("screen-result"); renderResult();
    })
    .catch(function (e) { alert("预约失败：" + e.message); });
}
function renderResult() {
  var box = $("result-box");
  var b = state.booking || {};
  box.innerHTML =
    "<p>站点：" + (state.stationName || "-") + "</p>" +
    "<p>时间：" + (b.slot_start ? b.slot_start.replace("T09:00:00+08:00", " 上午 9:00") : "-") + "</p>" +
    "<p>预约号：" + (b.id || "-") + "</p>" +
    "<p>同意版本：" + (state.consentVersion || "-") + " · 同意时间：" + (state.consentAt || "-") + "</p>";
}

/* ── 个人信息自助四项（AC4）────────────────────────────────────── */
$("btn-privacy-entry").addEventListener("click", function () {
  state.step = "privacy"; saveState();
  showScreen("screen-privacy"); renderPrivacy();
});
$("btn-pv-back").addEventListener("click", function () {
  state.step = state.booking ? "result" : "entry"; saveState(); resume();
});
function renderPrivacy() {
  api("GET", "/api/v1/privacy/me/" + state.sessionId).then(function (d) {
    var box = $("privacy-view");
    var keys = Object.keys(d.answers);
    if (!keys.length) {
      box.innerHTML = "<p>暂无已收集的个人信息。</p>";
    } else {
      box.innerHTML = keys.map(function (k) {
        var f = FIELDS.filter(function (x) { return x.key === k; })[0];
        return "<p>" + (f ? f.label : k) + "：" + d.answers[k] + "</p>";
      }).join("");
    }
    box.innerHTML += "<p class='station-meta'>授权状态：" + (d.consent || "无") +
      " · 版本 " + (d.consent_version || "-") + " · " + (d.consent_at || "-") + "</p>";
  });
}
$("btn-pv-refresh").addEventListener("click", renderPrivacy);
$("btn-pv-correct").addEventListener("click", function () {
  var key = prompt("要更正哪一项？可输入：" + FIELDS.map(function (f) { return f.key; }).join(", "));
  if (!key) return;
  var value = prompt("新的值：");
  if (value === null) return;
  api("POST", "/api/v1/privacy/correct", { session_id: state.sessionId, field: key, value: value })
    .then(function () { alert("已更正"); renderPrivacy(); })
    .catch(function (e) { alert("更正失败：" + e.message); });
});
$("btn-pv-delete").addEventListener("click", function () {
  if (!confirm("确认删除已收集的个人信息？")) return;
  api("POST", "/api/v1/privacy/delete", { session_id: state.sessionId })
    .then(function () {
      state.answers = {}; state.fieldIdx = FIELDS.length; saveState();
      alert("已删除"); renderPrivacy();
    });
});
$("btn-pv-withdraw").addEventListener("click", function () {
  if (!confirm("撤回授权将删除服务端会话与本机全部缓存，确定？")) return;
  api("POST", "/api/v1/privacy/withdraw", { session_id: state.sessionId })
    .then(function () {
      clearLocal();               // AC4：撤回后清空本地缓存与会话
      showScreen("screen-entry"); // 回到渠道入口
    });
});

/* ── 启动 ───────────────────────────────────────────────────────── */
boot();
