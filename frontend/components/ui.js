import { apiRequest } from "../assets/js/api.js";
import { logoutAndRedirect } from "../assets/js/auth.js";

const _chartRegistry = new Map();

export function formatMoney(amount, currency = "USD") {
  const num = Number(amount || 0);
  return `${currency} ${num.toLocaleString(undefined, {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
}

export function formatDate(val) {
  if (!val) return "—";
  return String(val).slice(0, 10);
}

export function escapeHtml(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

export function statusBadge(status) {
  const s = String(status || "").toLowerCase();
  const green = ["available", "confirmed", "paid", "completed", "verified", "passed", "served", "resolved", "approved", "processed", "active", "settled"];
  const amber = ["reserved", "pending", "dirty", "cleaning", "in_progress", "preparing", "accepted", "partially_paid", "in_review", "assigned", "medium"];
  const blue = ["checked_in", "occupied", "open", "issued", "ready", "out_for_delivery", "placed", "high"];
  const red = ["cancelled", "rejected", "failed", "out_of_service", "maintenance", "blocked", "inspection_failed", "no_show", "refunded", "urgent"];

  let cls = "hx-badge-slate";
  if (green.includes(s)) cls = "hx-badge-green";
  else if (amber.includes(s)) cls = "hx-badge-amber";
  else if (blue.includes(s)) cls = "hx-badge-blue";
  else if (red.includes(s)) cls = "hx-badge-red";

  return `<span class="hx-badge ${cls}">${escapeHtml(s.replaceAll("_", " "))}</span>`;
}

export function showToast(message, type = "info") {
  let root = document.getElementById("hx-toast-root");
  if (!root) {
    root = document.createElement("div");
    root.id = "hx-toast-root";
    root.className = "fixed bottom-5 right-5 z-50 flex flex-col gap-2 max-w-sm";
    document.body.appendChild(root);
  }
  const styles =
    type === "error"
      ? "bg-red-600 text-white border-red-700"
      : type === "success"
      ? "bg-emerald-600 text-white border-emerald-700"
      : "bg-slate-900 text-white border-slate-800";
  const el = document.createElement("div");
  el.className = `${styles} border px-4 py-3 rounded-xl shadow-xl text-sm font-medium flex items-center gap-2`;
  el.textContent = message;
  root.appendChild(el);
  setTimeout(() => el.remove(), 4200);
}

export function openModal({ title, subtitle = "", bodyHtml, submitLabel = "Save", submitClass = "bg-slate-900 hover:bg-slate-800 text-white", hideFooter = false, widthClass = "max-w-lg", onMount, onSubmit }) {
  const overlay = document.createElement("div");
  overlay.className = "fixed inset-0 z-50 bg-slate-950/60 backdrop-blur-sm flex items-center justify-center p-4";
  overlay.innerHTML = `
    <div class="bg-white rounded-2xl ${widthClass} w-full shadow-2xl border border-slate-200 overflow-hidden max-h-[90vh] flex flex-col">
      <div class="px-6 py-4 bg-slate-50 border-b border-slate-200 flex items-start justify-between gap-4">
        <div>
          <h3 class="text-lg font-bold text-slate-900">${escapeHtml(title)}</h3>
          ${subtitle ? `<p class="text-xs text-slate-500 mt-0.5">${escapeHtml(subtitle)}</p>` : ""}
        </div>
        <button type="button" id="hx-modal-x" class="text-slate-400 hover:text-slate-700 text-xl leading-none">&times;</button>
      </div>
      <form id="hx-modal-form" class="flex-1 overflow-y-auto p-6 space-y-4">
        ${bodyHtml}
        ${
          hideFooter
            ? ""
            : `<div class="pt-4 border-t border-slate-100 flex justify-end gap-3">
                 <button type="button" id="hx-modal-cancel" class="px-4 py-2 rounded-xl border border-slate-300 text-sm font-semibold hover:bg-slate-50">Cancel</button>
                 <button type="submit" class="px-5 py-2 rounded-xl text-sm font-semibold ${submitClass}">${escapeHtml(submitLabel)}</button>
               </div>`
        }
      </form>
    </div>
  `;
  document.body.appendChild(overlay);
  const close = () => overlay.remove();
  overlay.querySelector("#hx-modal-x").onclick = close;
  const cancelBtn = overlay.querySelector("#hx-modal-cancel");
  if (cancelBtn) cancelBtn.onclick = close;
  overlay.addEventListener("click", (e) => {
    if (e.target === overlay) close();
  });
  if (onMount) onMount(overlay, close);

  const form = overlay.querySelector("#hx-modal-form");
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!onSubmit) {
      close();
      return;
    }
    try {
      const result = await onSubmit(form, overlay, close);
      if (result !== false) close();
    } catch (err) {
      showToast(err.message || "Action failed", "error");
    }
  });
  return { overlay, close };
}

export function confirmDialog(title, message) {
  return new Promise((resolve) => {
    openModal({
      title,
      bodyHtml: `<p class="text-sm text-slate-600">${escapeHtml(message)}</p>`,
      submitLabel: "Confirm",
      submitClass: "bg-red-600 hover:bg-red-700 text-white",
      onMount: (overlay) => {
        const cancel = overlay.querySelector("#hx-modal-cancel");
        const x = overlay.querySelector("#hx-modal-x");
        cancel.onclick = () => { overlay.remove(); resolve(false); };
        x.onclick = () => { overlay.remove(); resolve(false); };
      },
      onSubmit: () => {
        resolve(true);
      },
    });
  });
}

export function mountChart(canvasId, config) {
  const existing = _chartRegistry.get(canvasId);
  if (existing) {
    existing.destroy();
    _chartRegistry.delete(canvasId);
  }
  const el = document.getElementById(canvasId);
  if (!el || typeof window.Chart === "undefined") return null;
  const instance = new window.Chart(el.getContext("2d"), config);
  _chartRegistry.set(canvasId, instance);
  return instance;
}

export function destroyAllCharts() {
  for (const ch of _chartRegistry.values()) {
    ch.destroy();
  }
  _chartRegistry.clear();
}

export function exportCsv(filename, headers, rows) {
  const csvRows = [
    headers.map((h) => `"${String(h).replaceAll('"', '""')}"`).join(","),
    ...rows.map((r) => r.map((v) => `"${String(v ?? "").replaceAll('"', '""')}"`).join(",")),
  ];
  const blob = new Blob([csvRows.join("\n")], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export function renderAppShell({ title, roleLabel, navItems, user, activeTab, onTabChange }) {
  destroyAllCharts();
  const sidebarLinks = navItems
    .map(
      (item) => `
      <button data-tab="${item.id}" class="hx-nav-btn w-full flex items-center justify-between gap-2 px-3.5 py-2.5 rounded-xl text-sm text-left transition ${
        activeTab === item.id
          ? "hx-nav-active"
          : "text-slate-300 hover:bg-slate-800/80 hover:text-white font-medium"
      }">
        <span class="text-left leading-snug">${escapeHtml(item.label)}</span>
        ${item.badge !== undefined ? `<span class="px-2 py-0.5 rounded-full text-[10px] font-bold ${activeTab === item.id ? "bg-slate-950/20 text-slate-950" : "bg-slate-800 text-amber-400"}">${escapeHtml(item.badge)}</span>` : ""}
      </button>`
    )
    .join("");

  document.body.innerHTML = `
    <div class="min-h-screen flex items-start bg-slate-100">
      <aside id="hx-sidebar" class="hidden md:flex md:w-64 md:flex-col md:sticky md:top-0 md:h-screen bg-gradient-to-b from-slate-950 via-slate-900 to-slate-950 text-white p-4 shrink-0 no-print border-r border-slate-800">
        <div class="flex items-center justify-between px-2 py-2.5 border-b border-slate-800 mb-3">
          <a href="../landing/index.html" class="flex items-center gap-3">
            <span class="h-9 w-9 rounded-xl bg-gradient-to-br from-amber-400 to-amber-600 text-slate-950 font-black flex items-center justify-center shadow">H</span>
            <div>
              <div class="font-extrabold tracking-tight leading-none text-base">HotelX Pro</div>
              <div class="text-[11px] text-amber-400 font-semibold mt-1 uppercase tracking-wider">${escapeHtml(roleLabel)}</div>
            </div>
          </a>
        </div>
        <nav class="flex-1 space-y-1 overflow-y-auto">${sidebarLinks}</nav>
        <div class="pt-3 mt-3 border-t border-slate-800 text-xs text-slate-400 space-y-2">
          <div class="flex items-center gap-2.5 px-2 py-2 rounded-xl bg-slate-900/80 border border-slate-800">
            <div class="h-8 w-8 rounded-full bg-amber-500/20 text-amber-300 font-bold flex items-center justify-center shrink-0">
              ${escapeHtml((user.full_name || "U")[0].toUpperCase())}
            </div>
            <div class="min-w-0">
              <div class="font-semibold text-slate-100 truncate">${escapeHtml(user.full_name)}</div>
              <div class="truncate text-[11px]">${escapeHtml(user.email)}</div>
            </div>
          </div>
          <button id="hx-logout-btn" class="w-full px-3 py-2 rounded-xl bg-red-600/90 hover:bg-red-600 text-white text-xs font-semibold transition">
            Sign Out
          </button>
        </div>
        <div class="pt-2.5 mt-2 border-t border-slate-800/70 px-2 flex items-center justify-between text-[11px] text-slate-500">
          <span class="inline-flex items-center gap-1.5"><span class="h-2 w-2 rounded-full bg-emerald-400"></span>Live Suite</span>
          <span>HotelX Pro</span>
        </div>
      </aside>

      <div class="flex-1 flex flex-col min-w-0 min-h-screen">
        <header class="bg-white/95 backdrop-blur sticky top-0 z-20 border-b border-slate-200 px-4 md:px-7 py-3.5 flex items-center justify-between gap-4 no-print">
          <div class="flex items-center gap-3">
            <button id="hx-mobile-menu" class="md:hidden px-3 py-1.5 rounded-lg border border-slate-300 text-sm font-semibold">Menu</button>
            <div>
              <h1 class="text-lg md:text-xl font-extrabold text-slate-900 tracking-tight">${escapeHtml(title)}</h1>
              <div class="text-[11px] text-slate-500 hidden sm:block">Real-time Hotel Operations Suite • ${new Date().toDateString()}</div>
            </div>
          </div>
          <div class="flex items-center gap-2.5">
            <button id="hx-notif-btn" class="relative px-3.5 py-2 rounded-xl border border-slate-200 bg-slate-50 hover:bg-slate-100 text-xs font-semibold flex items-center gap-2">
              <span>Alerts</span>
              <span id="hx-notif-count" class="px-1.5 py-0.5 rounded-full bg-amber-500 text-slate-950 font-bold text-[10px]">0</span>
            </button>
            <a href="../landing/index.html" class="px-3.5 py-2 rounded-xl bg-slate-900 text-white hover:bg-slate-800 text-xs font-semibold">Public Site</a>
            <button id="hx-header-logout-btn" class="px-3.5 py-2 rounded-xl bg-red-600 hover:bg-red-700 text-white text-xs font-semibold transition">Sign Out</button>
          </div>
        </header>
        <main id="hx-main" class="p-4 md:p-7 flex-1 space-y-6 max-w-[1600px] w-full mx-auto"></main>
      </div>
    </div>
  `;

  document.querySelectorAll(".hx-nav-btn").forEach((btn) => {
    btn.addEventListener("click", () => onTabChange(btn.dataset.tab));
  });
  document.getElementById("hx-logout-btn").addEventListener("click", logoutAndRedirect);
  document.getElementById("hx-header-logout-btn").addEventListener("click", logoutAndRedirect);
  document.getElementById("hx-mobile-menu").addEventListener("click", () => {
    const sb = document.getElementById("hx-sidebar");
    sb.classList.toggle("hidden");
    sb.classList.toggle("fixed");
    sb.classList.toggle("inset-y-0");
    sb.classList.toggle("left-0");
    sb.classList.toggle("z-40");
    sb.classList.toggle("w-64");
    sb.classList.toggle("flex");
    sb.classList.toggle("flex-col");
  });

  loadNotificationBadge();
  document.getElementById("hx-notif-btn").addEventListener("click", openNotificationsDrawer);
  return document.getElementById("hx-main");
}

async function loadNotificationBadge() {
  try {
    const list = await apiRequest("/notifications");
    const unread = list.filter((n) => !n.read_at).length;
    const badge = document.getElementById("hx-notif-count");
    if (badge) badge.textContent = String(unread);
  } catch {
    // non-fatal
  }
}

async function openNotificationsDrawer() {
  try {
    const notes = await apiRequest("/notifications");
    const modal = document.createElement("div");
    modal.className = "fixed inset-0 z-50 bg-slate-950/50 backdrop-blur-sm flex justify-end";
    modal.innerHTML = `
      <div class="bg-white w-full max-w-md h-full p-6 overflow-y-auto shadow-2xl">
        <div class="flex items-center justify-between border-b pb-4 mb-4">
          <h2 class="font-bold text-lg">Notifications</h2>
          <button id="hx-close-notif" class="px-2.5 py-1 rounded-lg border text-xs font-semibold hover:bg-slate-50">Close</button>
        </div>
        <div class="space-y-3">
          ${
            notes.length === 0
              ? '<p class="text-sm text-slate-500">No notifications yet.</p>'
              : notes
                  .map(
                    (n) => `
            <div class="p-3.5 rounded-xl border ${n.read_at ? "bg-slate-50 border-slate-200" : "bg-amber-50 border-amber-200"}">
              <div class="flex justify-between items-start gap-2">
                <div class="font-semibold text-sm">${escapeHtml(n.title)}</div>
                ${
                  !n.read_at
                    ? `<button data-read="${n.id}" class="text-xs text-amber-700 font-bold hover:underline">Mark read</button>`
                    : ""
                }
              </div>
              <p class="text-xs text-slate-600 mt-1">${escapeHtml(n.message)}</p>
            </div>`
                  )
                  .join("")
          }
        </div>
      </div>
    `;
    document.body.appendChild(modal);
    modal.querySelector("#hx-close-notif").onclick = () => modal.remove();
    modal.querySelectorAll("[data-read]").forEach((btn) => {
      btn.onclick = async () => {
        await apiRequest(`/notifications/${btn.dataset.read}/read`, { method: "PATCH" });
        modal.remove();
        loadNotificationBadge();
      };
    });
  } catch (err) {
    showToast(err.message, "error");
  }
}

export function renderMetricCards(cards) {
  const accents = [
    "from-amber-500 to-orange-500",
    "from-emerald-500 to-teal-600",
    "from-blue-500 to-indigo-600",
    "from-purple-500 to-fuchsia-600",
  ];
  return `
    <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
      ${cards
        .map((c, idx) => {
          const grad = c.accent || accents[idx % accents.length];
          return `
        <div class="hx-card hx-kpi-card p-5 relative overflow-hidden">
          <div class="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r ${grad}"></div>
          <div class="flex items-start justify-between gap-2">
            <div>
              <div class="text-xs font-bold uppercase tracking-wider text-slate-500">${escapeHtml(c.label)}</div>
              <div class="text-2xl md:text-3xl font-extrabold text-slate-900 mt-1.5">${escapeHtml(c.value)}</div>
            </div>
            ${c.badge ? `<span class="px-2 py-0.5 rounded-lg bg-slate-100 text-slate-700 text-[11px] font-bold">${escapeHtml(c.badge)}</span>` : ""}
          </div>
          ${c.hint ? `<div class="text-xs text-slate-500 mt-2 font-medium">${escapeHtml(c.hint)}</div>` : ""}
        </div>`;
        })
        .join("")}
    </div>
  `;
}

export async function openPrintableInvoice(invoiceId) {
  try {
    const html = await apiRequest(`/invoices/${invoiceId}/print`);
    const w = window.open("", "_blank");
    if (!w) {
      showToast("Allow pop-ups to view printable invoice", "error");
      return;
    }
    w.document.open();
    w.document.write(html);
    w.document.close();
  } catch (err) {
    showToast(err.message, "error");
  }
}

export function renderTable(columns, rows, emptyText = "No records found.") {
  if (!rows || rows.length === 0) {
    return `<div class="hx-card p-8 text-center text-sm text-slate-500">${escapeHtml(emptyText)}</div>`;
  }
  return `
    <div class="hx-card overflow-x-auto">
      <table class="w-full text-sm text-left">
        <thead class="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
          <tr>${columns.map((c) => `<th class="px-4 py-3 font-bold">${escapeHtml(c.label)}</th>`).join("")}</tr>
        </thead>
        <tbody class="divide-y divide-slate-100">
          ${rows
            .map(
              (row) => `<tr class="hover:bg-slate-50/90 transition">${columns
                .map((c) => `<td class="px-4 py-3">${c.render(row)}</td>`)
                .join("")}</tr>`
            )
            .join("")}
        </tbody>
      </table>
    </div>
  `;
}

export function mountInteractiveTable({ containerId, columns, rows, searchPlaceholder = "Search...", pageSize = 10, emptyText = "No matching records.", onRowAction }) {
  const root = document.getElementById(containerId);
  if (!root) return;
  let query = "";
  let page = 1;

  function draw() {
    const q = query.trim().toLowerCase();
    const filtered = !q
      ? rows
      : rows.filter((r) => JSON.stringify(r).toLowerCase().includes(q));
    const totalPages = Math.max(1, Math.ceil(filtered.length / pageSize));
    if (page > totalPages) page = totalPages;
    const slice = filtered.slice((page - 1) * pageSize, page * pageSize);

    root.innerHTML = `
      <div class="hx-card overflow-hidden">
        <div class="p-3.5 bg-slate-50/70 border-b border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <input id="${containerId}-q" type="search" value="${escapeHtml(query)}" placeholder="${escapeHtml(searchPlaceholder)}" class="px-3.5 py-2 border border-slate-300 rounded-xl text-sm bg-white w-full sm:w-72" />
          <div class="text-xs text-slate-500 font-semibold">Showing ${slice.length} of ${filtered.length} record(s)</div>
        </div>
        <div class="overflow-x-auto">
          ${
            slice.length === 0
              ? `<div class="p-8 text-center text-sm text-slate-500">${escapeHtml(emptyText)}</div>`
              : `<table class="w-full text-sm text-left">
                  <thead class="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
                    <tr>${columns.map((c) => `<th class="px-4 py-3 font-bold">${escapeHtml(c.label)}</th>`).join("")}</tr>
                  </thead>
                  <tbody class="divide-y divide-slate-100">
                    ${slice.map((row) => `<tr class="hover:bg-amber-50/40 transition">${columns.map((c) => `<td class="px-4 py-3">${c.render(row)}</td>`).join("")}</tr>`).join("")}
                  </tbody>
                </table>`
          }
        </div>
        ${
          totalPages > 1
            ? `<div class="p-3 bg-slate-50 border-t border-slate-200 flex items-center justify-between text-xs">
                <span class="text-slate-500">Page ${page} of ${totalPages}</span>
                <div class="flex gap-2">
                  <button id="${containerId}-prev" ${page <= 1 ? "disabled" : ""} class="px-3 py-1 rounded-lg border bg-white disabled:opacity-40 font-semibold">Prev</button>
                  <button id="${containerId}-next" ${page >= totalPages ? "disabled" : ""} class="px-3 py-1 rounded-lg border bg-white disabled:opacity-40 font-semibold">Next</button>
                </div>
              </div>`
            : ""
        }
      </div>
    `;
    const input = document.getElementById(`${containerId}-q`);
    input.oninput = (e) => {
      query = e.target.value;
      page = 1;
      draw();
      const ref = document.getElementById(`${containerId}-q`);
      if (ref) {
        ref.focus();
        ref.setSelectionRange(query.length, query.length);
      }
    };
    const prev = document.getElementById(`${containerId}-prev`);
    const next = document.getElementById(`${containerId}-next`);
    if (prev) prev.onclick = () => { page -= 1; draw(); };
    if (next) next.onclick = () => { page += 1; draw(); };
    if (onRowAction) onRowAction(root);
  }
  draw();
}

export function renderRoomFloorGrid(rooms) {
  if (!rooms || rooms.length === 0) {
    return '<div class="hx-card p-6 text-sm text-slate-500">No rooms configured.</div>';
  }
  const byFloor = {};
  rooms.forEach((r) => {
    const f = r.floor_number ?? 1;
    if (!byFloor[f]) byFloor[f] = [];
    byFloor[f].push(r);
  });
  return Object.keys(byFloor)
    .sort((a, b) => Number(a) - Number(b))
    .map(
      (floor) => `
      <div class="space-y-2.5">
        <div class="text-xs font-extrabold uppercase tracking-wider text-slate-500">Floor ${escapeHtml(floor)}</div>
        <div class="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6 gap-3">
          ${byFloor[floor]
            .map(
              (r) => `
            <button type="button" data-room-tile="${r.id}" class="hx-room-tile hx-tile-${escapeHtml(r.display_status || r.operational_status)} text-left">
              <div class="flex items-center justify-between">
                <span class="font-extrabold text-base text-slate-900">${escapeHtml(r.room_number)}</span>
                <span class="text-[10px] font-bold uppercase text-slate-600">${escapeHtml(r.room_type?.name || "")}</span>
              </div>
              <div class="mt-2">${statusBadge(r.display_status || r.operational_status)}${r.current_guest_name ? `<div class="text-[11px] font-semibold text-slate-600 mt-1">${escapeHtml(r.current_guest_name)}</div>` : ""}</div>
            </button>`
            )
            .join("")}
        </div>
      </div>`
    )
    .join("");
}

export async function renderMyAttendanceSection(container, onReload) {
  const rows = await apiRequest("/attendance/me");
  const activeShift = rows.find((r) => !r.check_out_at);
  container.innerHTML = `
    <div class="hx-card p-6 space-y-4">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 class="font-extrabold text-base text-slate-900">My Daily Attendance</h2>
          <p class="text-xs text-slate-500">Check in/out for your shift — visible immediately to Manager and Super Admin</p>
        </div>
        ${activeShift ? `<span class="hx-badge hx-badge-green">Currently Checked In</span>` : `<span class="hx-badge hx-badge-slate">Not Checked In</span>`}
      </div>
      <div class="flex flex-wrap items-center gap-3">
        ${
          !activeShift
            ? `<select id="att-status" class="px-3 py-2 border rounded-xl text-sm">
                 <option value="present">Present (On Time)</option>
                 <option value="late">Late Arrival</option>
                 <option value="half_day">Half Day</option>
               </select>
               <input id="att-note" placeholder="Shift note (optional)" class="px-3 py-2 border rounded-xl text-sm flex-1 min-w-[200px]" />
               <button id="att-in-btn" class="px-5 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-bold">Mark Check-In</button>`
            : `<input id="att-out-note" placeholder="Checkout note (optional)" class="px-3 py-2 border rounded-xl text-sm flex-1 min-w-[200px]" />
               <button id="att-out-btn" class="px-5 py-2.5 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 text-sm font-bold">Mark Check-Out</button>`
        }
      </div>
    </div>
    <div id="my-att-tbl"></div>
  `;

  const inBtn = document.getElementById("att-in-btn");
  if (inBtn) {
    inBtn.onclick = async () => {
      try {
        await apiRequest("/attendance/me/check-in", {
          method: "POST",
          body: JSON.stringify({
            attendance_status: document.getElementById("att-status").value,
            notes: document.getElementById("att-note").value || null,
          }),
        });
        showToast("Attendance check-in marked", "success");
        onReload();
      } catch (err) { showToast(err.message, "error"); }
    };
  }
  const outBtn = document.getElementById("att-out-btn");
  if (outBtn) {
    outBtn.onclick = async () => {
      try {
        await apiRequest("/attendance/me/check-out", {
          method: "POST",
          body: JSON.stringify({ notes: document.getElementById("att-out-note").value || null }),
        });
        showToast("Attendance check-out marked", "success");
        onReload();
      } catch (err) { showToast(err.message, "error"); }
    };
  }

  mountInteractiveTable({
    containerId: "my-att-tbl",
    searchPlaceholder: "Search my attendance logs...",
    rows,
    columns: [
      { label: "Check-In", render: (a) => a.check_in_at ? escapeHtml(a.check_in_at.replace("T", " ").slice(0, 19)) : "—" },
      { label: "Check-Out", render: (a) => a.check_out_at ? escapeHtml(a.check_out_at.replace("T", " ").slice(0, 19)) : '<span class="hx-badge hx-badge-blue">Active Shift</span>' },
      { label: "Status", render: (a) => statusBadge(a.attendance_status) },
      { label: "Notes", render: (a) => escapeHtml(a.notes || "—") },
    ],
  });
}

export async function renderStaffAttendanceSupervisorSection(container, onReload) {
  const [directory, records] = await Promise.all([
    apiRequest("/attendance/staff/directory"),
    apiRequest("/attendance/staff"),
  ]);
  const todayStr = new Date().toISOString().slice(0, 10);
  const todayCount = records.filter((r) => (r.check_in_at || "").startsWith(todayStr)).length;

  container.innerHTML = `
    <div id="self-att-box" class="space-y-4"></div>
    <div class="hx-card p-6 space-y-4">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 class="font-extrabold text-base text-slate-900">Staff & Manager Attendance Control</h2>
          <p class="text-xs text-slate-500">Mark or review attendance across all hotel roles (${todayCount} check-in(s) today)</p>
        </div>
        <button id="btn-mark-staff-att" class="px-4 py-2 rounded-xl bg-slate-900 text-white text-xs font-bold">+ Mark Staff Attendance</button>
      </div>
      <div id="all-att-tbl"></div>
    </div>
  `;

  const selfWrap = document.createElement("div");
  document.getElementById("self-att-box").appendChild(selfWrap);
  await renderMyAttendanceSection(selfWrap, onReload);

  document.getElementById("btn-mark-staff-att").onclick = () => openModal({
    title: "Mark Staff / Manager Attendance",
    bodyHtml: `
      <select id="sa-user" class="w-full px-3 py-2 border rounded-xl text-sm">
        ${directory.map((s) => `<option value="${s.user_id}">${escapeHtml(s.full_name)} (${escapeHtml(s.roles.join(", "))})</option>`).join("")}
      </select>
      <select id="sa-status" class="w-full px-3 py-2 border rounded-xl text-sm">
        <option value="present">Present</option>
        <option value="late">Late</option>
        <option value="half_day">Half Day</option>
        <option value="absent">Absent</option>
        <option value="on_leave">On Leave</option>
      </select>
      <input id="sa-note" placeholder="Supervisor note (optional)" class="w-full px-3 py-2 border rounded-xl text-sm" />`,
    submitLabel: "Save Attendance",
    onSubmit: async () => {
      await apiRequest("/attendance/staff", {
        method: "POST",
        body: JSON.stringify({
          user_id: Number(document.getElementById("sa-user").value),
          attendance_status: document.getElementById("sa-status").value,
          notes: document.getElementById("sa-note").value || null,
        }),
      });
      showToast("Staff attendance recorded", "success");
      onReload();
    },
  });

  mountInteractiveTable({
    containerId: "all-att-tbl",
    searchPlaceholder: "Search staff name, role, or status...",
    rows: records,
    columns: [
      { label: "Staff Member", render: (a) => `<strong>${escapeHtml(a.full_name)}</strong><div class="text-[11px] text-slate-500">${escapeHtml(a.job_title)}</div>` },
      { label: "Roles", render: (a) => a.roles.map((r) => `<span class="hx-badge hx-badge-purple mr-1">${escapeHtml(r)}</span>`).join("") },
      { label: "Check-In", render: (a) => a.check_in_at ? escapeHtml(a.check_in_at.replace("T", " ").slice(0, 19)) : "—" },
      { label: "Check-Out", render: (a) => a.check_out_at ? escapeHtml(a.check_out_at.replace("T", " ").slice(0, 19)) : "Active" },
      { label: "Status", render: (a) => statusBadge(a.attendance_status) },
      { label: "Notes", render: (a) => escapeHtml(a.notes || "—") },
    ],
  });
}

export async function renderDamageReportsSection(container, apiPrefix, onReload) {
  const reports = await apiRequest(`${apiPrefix}/damage-reports`);
  container.innerHTML = `
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h2 class="font-extrabold text-base text-slate-900">Room Damage Reports & Guest Billing</h2>
        <p class="text-xs text-slate-500">Damaged/broken items reported by Housekeeping (e.g. broken LED, mobile, furniture) — bill directly to customer folio</p>
      </div>
      <span class="hx-badge hx-badge-amber">${reports.filter((r) => !r.already_billed).length} Unbilled Report(s)</span>
    </div>
    <div id="dmg-tbl"></div>
  `;

  mountInteractiveTable({
    containerId: "dmg-tbl",
    searchPlaceholder: "Search room, item broken, reporter, or guest...",
    rows: reports,
    emptyText: "No room damage reports logged yet.",
    columns: [
      { label: "Room", render: (d) => d.room_number ? `<strong>Room ${escapeHtml(d.room_number)}</strong>` : "General" },
      { label: "Damaged Item / Issue", render: (d) => `<strong>${escapeHtml(d.title)}</strong><div class="text-xs text-slate-500">${escapeHtml(d.description)}</div>` },
      { label: "Reported By", render: (d) => `${escapeHtml(d.reporter_name)}<div class="text-[11px] text-slate-400">${formatDate(d.created_at)}</div>` },
      { label: "Est. Cost", render: (d) => d.estimated_cost ? formatMoney(d.estimated_cost) : "—" },
      { label: "Linked Guest / Booking", render: (d) => d.suggested_booking_reference ? `<strong>${escapeHtml(d.suggested_guest_name || "Guest")}</strong><div class="text-[11px] text-slate-500">${escapeHtml(d.suggested_booking_reference)} (#${d.suggested_booking_id})</div>` : '<span class="text-xs text-slate-400">No stay linked</span>' },
      {
        label: "Billing Status",
        render: (d) =>
          d.already_billed
            ? `<span class="hx-badge hx-badge-green">Billed ${formatMoney(d.billed_amount)}</span>`
            : `<button data-bill-dmg="${d.id}" class="px-3 py-1.5 rounded-lg bg-amber-500 hover:bg-amber-400 text-slate-950 text-xs font-bold">Bill to Guest</button>`,
      },
    ],
    onRowAction: (root) => {
      root.querySelectorAll("[data-bill-dmg]").forEach((btn) => {
        const d = reports.find((x) => x.id === Number(btn.dataset.billDmg));
        btn.onclick = () => openModal({
          title: `Bill Guest for Damage — ${d.title}`,
          subtitle: d.room_number ? `Room ${d.room_number}` : "Hotel Damage",
          bodyHtml: `
            <div class="p-3 rounded-xl bg-slate-50 border text-xs space-y-1">
              <div><strong>Reported by:</strong> ${escapeHtml(d.reporter_name)}</div>
              <div><strong>Details:</strong> ${escapeHtml(d.description)}</div>
              <div><strong>Detected Booking:</strong> ${d.suggested_booking_reference ? `${escapeHtml(d.suggested_booking_reference)} (${escapeHtml(d.suggested_guest_name || "")})` : "None detected — enter Booking ID"}</div>
            </div>
            <div><label class="block text-xs font-bold mb-1">Booking ID</label><input id="db-bid" type="number" value="${d.suggested_booking_id || ""}" required class="w-full px-3 py-2 border rounded-xl text-sm" /></div>
            <div><label class="block text-xs font-bold mb-1">Charge Amount ($)</label><input id="db-amt" type="number" step="0.01" value="${d.estimated_cost || "100.00"}" required class="w-full px-3 py-2 border rounded-xl text-sm" /></div>
            <div><label class="block text-xs font-bold mb-1">Invoice Line Description</label><input id="db-desc" value="Damage Charge: ${escapeHtml(d.title)}" required class="w-full px-3 py-2 border rounded-xl text-sm" /></div>`,
          submitLabel: "Post Charge to Guest Folio",
          submitClass: "bg-amber-500 hover:bg-amber-400 text-slate-950",
          onSubmit: async () => {
            await apiRequest(`${apiPrefix}/damage-reports/${d.id}/bill-guest`, {
              method: "POST",
              body: JSON.stringify({
                booking_id: Number(document.getElementById("db-bid").value),
                amount: document.getElementById("db-amt").value,
                description: document.getElementById("db-desc").value,
              }),
            });
            showToast("Damage charge posted to guest folio!", "success");
            onReload();
          },
        });
      });
    },
  });
}


export function getDishImageUrl(item) {
  if (item && item.image_url) return item.image_url;
  const n = String(item?.name || "").toLowerCase();
  if (n.includes("pizza")) return "https://images.unsplash.com/photo-1513104890138-7c749659a591?auto=format&fit=crop&w=800&q=80";
  if (n.includes("burger")) return "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?auto=format&fit=crop&w=800&q=80";
  if (n.includes("mutton") && n.includes("karahi")) return "https://images.unsplash.com/photo-1545247181-516773cae754?auto=format&fit=crop&w=800&q=80";
  if (n.includes("mutton") || n.includes("qorma")) return "https://images.unsplash.com/photo-1585937421612-70a008356fbe?auto=format&fit=crop&w=800&q=80";
  if (n.includes("karahi")) return "https://images.unsplash.com/photo-1603894584373-5ac82b2ae398?auto=format&fit=crop&w=800&q=80";
  if (n.includes("salmon")) return "https://images.unsplash.com/photo-1467003909585-2f8a72700288?auto=format&fit=crop&w=800&q=80";
  if (n.includes("sandwich")) return "https://images.unsplash.com/photo-1528735602780-2552fd46c7af?auto=format&fit=crop&w=800&q=80";
  if (n.includes("juice")) return "https://images.unsplash.com/photo-1613478223719-2ab802602423?auto=format&fit=crop&w=800&q=80";
  if (n.includes("cappuccino") || n.includes("coffee")) return "https://images.unsplash.com/photo-1509042239860-f550ce710b93?auto=format&fit=crop&w=800&q=80";
  return "https://images.unsplash.com/photo-1504674900247-0877df9cc836?auto=format&fit=crop&w=800&q=80";
}

export async function renderRestaurantControlSection(container, onReload, { showOrders = true } = {}) {
  const [menu, orders] = await Promise.all([
    apiRequest("/dining/menu"),
    showOrders ? apiRequest("/dining/orders").catch(() => []) : Promise.resolve([]),
  ]);
  const catMap = Object.fromEntries((menu.categories || []).map((c) => [c.id, c.name]));

  container.innerHTML = `
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h2 class="font-extrabold text-base text-slate-900">Restaurant Menu &amp; Pricing (${(menu.items || []).length} Dishes)</h2>
        <p class="text-xs text-slate-500">Full dish catalog with live prices, category grouping, and instant price editing</p>
      </div>
      <div class="flex flex-wrap gap-2">
        <button id="hx-rest-add-cat" class="px-3.5 py-2 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-xs font-bold">+ Add Category</button>
        <button id="hx-rest-add-item" class="px-4 py-2 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 text-xs font-bold">+ Add Menu Item</button>
      </div>
    </div>
    <div id="hx-rest-menu-tbl"></div>
    ${
      showOrders
        ? `<div class="pt-4 space-y-3">
             <h3 class="font-extrabold text-base text-slate-900">Restaurant &amp; Room-Service Orders (${orders.length})</h3>
             <div id="hx-rest-orders-tbl"></div>
           </div>`
        : ""
    }
  `;

  document.getElementById("hx-rest-add-cat").onclick = () => openModal({
    title: "Add Menu Category",
    bodyHtml: `
      <input id="mc-name" placeholder="Category Name (e.g. Desserts, BBQ)" required class="w-full px-3 py-2 border rounded-xl text-sm" />
      <input id="mc-sort" type="number" value="10" placeholder="Sort Order" class="w-full px-3 py-2 border rounded-xl text-sm" />`,
    onSubmit: async () => {
      await apiRequest("/dining/menu/categories", {
        method: "POST",
        body: JSON.stringify({
          name: document.getElementById("mc-name").value,
          sort_order: Number(document.getElementById("mc-sort").value || 0),
        }),
      });
      showToast("Menu category added", "success");
      onReload();
    },
  });

  document.getElementById("hx-rest-add-item").onclick = () => openModal({
    title: "Add Restaurant Menu Item",
    bodyHtml: `
      <select id="mi-cat" class="w-full px-3 py-2 border rounded-xl text-sm">
        ${(menu.categories || []).map((c) => `<option value="${c.id}">${escapeHtml(c.name)}</option>`).join("")}
      </select>
      <input id="mi-name" placeholder="Dish Name" required class="w-full px-3 py-2 border rounded-xl text-sm" />
      <textarea id="mi-desc" rows="2" placeholder="Description (optional)" class="w-full px-3 py-2 border rounded-xl text-sm"></textarea>
      <input id="mi-img" placeholder="Dish Photo URL (optional)" class="w-full px-3 py-2 border rounded-xl text-sm" />
      <input id="mi-price" type="number" step="0.01" min="0.01" placeholder="Price (USD)" required class="w-full px-3 py-2 border rounded-xl text-sm" />`,
    submitLabel: "Save Menu Item",
    submitClass: "bg-amber-500 hover:bg-amber-400 text-slate-950",
    onSubmit: async () => {
      await apiRequest("/dining/menu/items", {
        method: "POST",
        body: JSON.stringify({
          category_id: Number(document.getElementById("mi-cat").value),
          name: document.getElementById("mi-name").value,
          description: document.getElementById("mi-desc").value || null,
          image_url: document.getElementById("mi-img").value || null,
          price: document.getElementById("mi-price").value,
        }),
      });
      showToast("Menu item added", "success");
      onReload();
    },
  });

  mountInteractiveTable({
    containerId: "hx-rest-menu-tbl",
    searchPlaceholder: "Search dish, category, or price...",
    rows: (menu.items || []).map((i) => ({ ...i, category_name: catMap[i.category_id] || "Menu" })),
    columns: [
      { label: "Photo", render: (i) => `<img src="${escapeHtml(getDishImageUrl(i))}" alt="${escapeHtml(i.name)}" class="h-12 w-16 rounded-lg object-cover border border-slate-200" />` },
      { label: "Category", render: (i) => `<span class="hx-badge hx-badge-slate">${escapeHtml(i.category_name)}</span>` },
      { label: "Dish", render: (i) => `<strong>${escapeHtml(i.name)}</strong>${i.description ? `<div class="text-xs text-slate-500">${escapeHtml(i.description)}</div>` : ""}` },
      { label: "Price", render: (i) => `<strong class="text-slate-900">${formatMoney(i.price)}</strong>` },
      { label: "Status", render: (i) => statusBadge(i.is_available ? "available" : "blocked") },
      {
        label: "Actions",
        render: (i) => `
          <button data-edit-mi="${i.id}" class="px-2.5 py-1 rounded-lg bg-slate-900 text-white text-xs font-bold mr-1">Edit Price / Dish</button>
          <button data-tog-mi="${i.id}" data-av="${i.is_available}" class="text-xs font-bold text-amber-700 hover:underline">${i.is_available ? "Disable" : "Enable"}</button>`,
      },
    ],
    onRowAction: (root) => {
      root.querySelectorAll("[data-edit-mi]").forEach((btn) => {
        const item = (menu.items || []).find((x) => x.id === Number(btn.dataset.editMi));
        if (!item) return;
        btn.onclick = () => openModal({
          title: `Edit Menu Item — ${item.name}`,
          bodyHtml: `
            <select id="emi-cat" class="w-full px-3 py-2 border rounded-xl text-sm">
              ${(menu.categories || []).map((c) => `<option value="${c.id}" ${c.id === item.category_id ? "selected" : ""}>${escapeHtml(c.name)}</option>`).join("")}
            </select>
            <input id="emi-name" value="${escapeHtml(item.name)}" required class="w-full px-3 py-2 border rounded-xl text-sm" />
            <textarea id="emi-desc" rows="2" placeholder="Description" class="w-full px-3 py-2 border rounded-xl text-sm">${escapeHtml(item.description || "")}</textarea>
            <input id="emi-img" value="${escapeHtml(item.image_url || "")}" placeholder="Dish Photo URL (optional)" class="w-full px-3 py-2 border rounded-xl text-sm" />
            <div class="grid grid-cols-2 gap-3">
              <div>
                <label class="block text-xs font-bold text-slate-600 mb-1">Price (USD)</label>
                <input id="emi-price" type="number" step="0.01" min="0.01" value="${escapeHtml(item.price)}" required class="w-full px-3 py-2 border rounded-xl text-sm" />
              </div>
              <div class="flex items-end pb-2">
                <label class="flex items-center gap-2 text-sm font-semibold"><input id="emi-av" type="checkbox" ${item.is_available ? "checked" : ""} /> Available</label>
              </div>
            </div>`,
          submitLabel: "Update Menu Item",
          submitClass: "bg-amber-500 hover:bg-amber-400 text-slate-950",
          onSubmit: async () => {
            await apiRequest(`/dining/menu/items/${item.id}`, {
              method: "PATCH",
              body: JSON.stringify({
                category_id: Number(document.getElementById("emi-cat").value),
                name: document.getElementById("emi-name").value,
                description: document.getElementById("emi-desc").value || null,
                image_url: document.getElementById("emi-img").value || null,
                price: document.getElementById("emi-price").value,
                is_available: document.getElementById("emi-av").checked,
              }),
            });
            showToast("Menu item & price updated", "success");
            onReload();
          },
        });
      });
      root.querySelectorAll("[data-tog-mi]").forEach((btn) => {
        btn.onclick = async () => {
          await apiRequest(`/dining/menu/items/${btn.dataset.togMi}`, {
            method: "PATCH",
            body: JSON.stringify({ is_available: btn.dataset.av !== "true" }),
          });
          showToast("Availability updated", "success");
          onReload();
        };
      });
    },
  });

  if (showOrders) {
    mountInteractiveTable({
      containerId: "hx-rest-orders-tbl",
      searchPlaceholder: "Search order #, type, or status...",
      rows: orders,
      emptyText: "No restaurant orders placed yet.",
      columns: [
        { label: "Order #", render: (o) => `<strong>${escapeHtml(o.order_number)}</strong>` },
        { label: "Type", render: (o) => escapeHtml(o.order_type.replaceAll("_", " ")) },
        { label: "Booking / Room", render: (o) => o.booking_id ? `Booking #${o.booking_id}` : (o.room_id ? `Room #${o.room_id}` : "Walk-in") },
        { label: "Items", render: (o) => escapeHtml((o.items || []).map((it) => `${it.quantity}x ${it.item_name_snapshot}`).join(", ") || "—") },
        { label: "Total", render: (o) => formatMoney(Number(o.subtotal) + Number(o.tax_total)) },
        { label: "Status", render: (o) => statusBadge(o.order_status) },
        {
          label: "Folio / Status",
          render: (o) => `
            <select data-ro-st="${o.id}" class="px-2 py-1 border rounded-lg text-xs mr-1">
              ${["placed", "accepted", "preparing", "ready", "out_for_delivery", "served", "cancelled"].map((s) => `<option value="${s}" ${o.order_status === s ? "selected" : ""}>${s}</option>`).join("")}
            </select>
            ${!o.posted_to_folio && o.booking_id ? `<button data-ro-post="${o.id}" class="px-2.5 py-1 rounded-lg bg-slate-900 text-white text-xs font-bold">Post Folio</button>` : (o.posted_to_folio ? '<span class="hx-badge hx-badge-green">Posted</span>' : "")}`,
        },
      ],
      onRowAction: (root) => {
        root.querySelectorAll("[data-ro-st]").forEach((sel) => {
          sel.onchange = async () => {
            await apiRequest(`/dining/orders/${sel.dataset.roSt}/status`, {
              method: "PATCH",
              body: JSON.stringify({ order_status: sel.value }),
            });
            showToast("Order status updated", "success");
            onReload();
          };
        });
        root.querySelectorAll("[data-ro-post]").forEach((btn) => {
          btn.onclick = async () => {
            await apiRequest(`/restaurant/orders/${btn.dataset.roPost}/post-to-folio`, { method: "POST" });
            showToast("Order posted to guest folio", "success");
            onReload();
          };
        });
      },
    });
  }
}

export async function renderAccountingControlSection(container, onReload) {
  const [dash, payments, expenses, outstanding, refunds] = await Promise.all([
    apiRequest("/accountant/dashboard"),
    apiRequest("/accountant/payments"),
    apiRequest("/accountant/expenses"),
    apiRequest("/accountant/reports/outstanding"),
    apiRequest("/accountant/reports/refunds"),
  ]);
  const r = dash.revenue_30d;
  const today = new Date().toISOString().slice(0, 10);

  container.innerHTML = `
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h2 class="font-extrabold text-base text-slate-900">Accounting &amp; Financial Control (Admin Direct)</h2>
        <p class="text-xs text-slate-500">Full payment reconciliation, expense ledger, outstanding folio collection, and refund approvals</p>
      </div>
      <div class="flex flex-wrap gap-2">
        <button id="hx-acc-rec-pay" class="px-3.5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold">+ Collect Payment</button>
        <button id="hx-acc-add-exp" class="px-3.5 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-bold">+ Record Expense</button>
        <button id="hx-acc-exp-csv" class="px-3.5 py-2 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 text-xs font-bold">Export Payments CSV</button>
      </div>
    </div>

    ${renderMetricCards([
      { label: "30d Collected", value: formatMoney(r.total_payments_collected) },
      { label: "30d Net Revenue", value: formatMoney(r.net_revenue), hint: `Refunds: ${formatMoney(r.total_refunds_processed)}` },
      { label: "30d Expenses", value: formatMoney(r.total_expenses), hint: `Margin: ${formatMoney(r.net_operating_margin)}` },
      { label: "Outstanding Balance", value: formatMoney(dash.total_outstanding_amount), badge: `${dash.outstanding_folios_count} Folios` },
    ])}

    <div class="grid md:grid-cols-2 gap-5">
      <div class="hx-card p-5"><h3 class="font-bold text-sm mb-3">Revenue vs Expenses &amp; Margin</h3><div class="h-60"><canvas id="hx-acc-bar"></canvas></div></div>
      <div class="hx-card p-5"><h3 class="font-bold text-sm mb-3">Payments by Method</h3><div class="h-60"><canvas id="hx-acc-pie"></canvas></div></div>
    </div>

    <div class="space-y-3">
      <h3 class="font-extrabold text-base text-slate-900">Payment Transactions (${payments.length})</h3>
      <div id="hx-acc-pay-tbl"></div>
    </div>

    <div class="grid lg:grid-cols-2 gap-5">
      <div class="space-y-3">
        <h3 class="font-extrabold text-base text-slate-900">Expenses Ledger (${expenses.length})</h3>
        <div id="hx-acc-exp-tbl"></div>
      </div>
      <div class="space-y-3">
        <h3 class="font-extrabold text-base text-slate-900">Refund Requests (${refunds.length})</h3>
        <div id="hx-acc-ref-tbl"></div>
      </div>
    </div>

    <div class="space-y-3">
      <h3 class="font-extrabold text-base text-slate-900">Outstanding Guest Folios (${outstanding.length})</h3>
      <div id="hx-acc-out-tbl"></div>
    </div>
  `;

  mountChart("hx-acc-bar", {
    type: "bar",
    data: {
      labels: ["Collected", "Refunds", "Net Revenue", "Expenses", "Margin"],
      datasets: [{ data: [Number(r.total_payments_collected), Number(r.total_refunds_processed), Number(r.net_revenue), Number(r.total_expenses), Number(r.net_operating_margin)], backgroundColor: ["#10b981", "#ef4444", "#3b82f6", "#f59e0b", "#6366f1"], borderRadius: 8 }],
    },
    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } },
  });
  const pm = Object.entries(r.by_payment_method || {});
  mountChart("hx-acc-pie", {
    type: "doughnut",
    data: { labels: pm.length ? pm.map(([k]) => k.toUpperCase()) : ["None"], datasets: [{ data: pm.length ? pm.map(([, v]) => Number(v)) : [1], backgroundColor: ["#3b82f6", "#10b981", "#f59e0b", "#8b5cf6"] }] },
    options: { responsive: true, maintainAspectRatio: false },
  });

  document.getElementById("hx-acc-exp-csv").onclick = () => exportCsv(
    "payments.csv",
    ["Ref", "Folio", "Amount", "Currency", "Method", "Status", "Reconciled"],
    payments.map((p) => [p.payment_reference, p.folio_id, p.amount, p.currency_code, p.method, p.payment_status, p.is_reconciled])
  );

  const openPaymentModal = (defaultFolioId = "", defaultAmount = "") => openModal({
    title: "Record Guest Folio Payment",
    bodyHtml: `
      <div><label class="block text-xs font-bold mb-1">Folio ID</label><input id="ap-fid" type="number" value="${escapeHtml(defaultFolioId)}" required class="w-full px-3 py-2 border rounded-xl text-sm" /></div>
      <div class="grid grid-cols-2 gap-3">
        <div><label class="block text-xs font-bold mb-1">Amount</label><input id="ap-amt" type="number" step="0.01" min="0.01" value="${escapeHtml(defaultAmount)}" required class="w-full px-3 py-2 border rounded-xl text-sm" /></div>
        <div><label class="block text-xs font-bold mb-1">Method</label><select id="ap-meth" class="w-full px-3 py-2 border rounded-xl text-sm"><option value="cash">Cash</option><option value="card">Card</option><option value="bank_transfer">Bank Transfer</option><option value="online">Online</option></select></div>
      </div>
      <input id="ap-ref" placeholder="Provider / Receipt Reference (optional)" class="w-full px-3 py-2 border rounded-xl text-sm" />`,
    submitLabel: "Record Payment",
    submitClass: "bg-emerald-600 hover:bg-emerald-700 text-white",
    onSubmit: async () => {
      await apiRequest("/payments", {
        method: "POST",
        body: JSON.stringify({
          folio_id: Number(document.getElementById("ap-fid").value),
          amount: document.getElementById("ap-amt").value,
          method: document.getElementById("ap-meth").value,
          provider_reference: document.getElementById("ap-ref").value || null,
        }),
      });
      showToast("Payment recorded", "success");
      onReload();
    },
  });

  document.getElementById("hx-acc-rec-pay").onclick = () => openPaymentModal();
  document.getElementById("hx-acc-add-exp").onclick = () => openModal({
    title: "Record Hotel Expense",
    bodyHtml: `
      <input id="ae-cat" placeholder="Category (Utilities, Payroll, Supplies)" required class="w-full px-3 py-2 border rounded-xl text-sm" />
      <input id="ae-desc" placeholder="Description" required class="w-full px-3 py-2 border rounded-xl text-sm" />
      <div class="grid grid-cols-2 gap-3">
        <input id="ae-amt" type="number" step="0.01" min="0.01" placeholder="Amount" required class="px-3 py-2 border rounded-xl text-sm" />
        <input id="ae-date" type="date" value="${today}" required class="px-3 py-2 border rounded-xl text-sm" />
      </div>`,
    onSubmit: async () => {
      await apiRequest("/accountant/expenses", {
        method: "POST",
        body: JSON.stringify({
          category: document.getElementById("ae-cat").value,
          description: document.getElementById("ae-desc").value,
          amount: document.getElementById("ae-amt").value,
          expense_date: document.getElementById("ae-date").value,
        }),
      });
      showToast("Expense recorded", "success");
      onReload();
    },
  });

  mountInteractiveTable({
    containerId: "hx-acc-pay-tbl",
    searchPlaceholder: "Search payment ref, folio, or method...",
    rows: payments,
    pageSize: 8,
    columns: [
      { label: "Ref", render: (p) => `<code>${escapeHtml(p.payment_reference)}</code>` },
      { label: "Folio #", render: (p) => `#${p.folio_id}` },
      { label: "Amount", render: (p) => formatMoney(p.amount, p.currency_code) },
      { label: "Method", render: (p) => escapeHtml(p.method) },
      { label: "Status", render: (p) => statusBadge(p.payment_status) },
      { label: "Reconcile", render: (p) => p.is_reconciled ? '<span class="hx-badge hx-badge-green">Reconciled</span>' : `<button data-rec-pay="${p.id}" class="px-2.5 py-1 rounded-lg bg-slate-900 text-white text-xs font-bold">Reconcile</button>` },
    ],
    onRowAction: (root) => {
      root.querySelectorAll("[data-rec-pay]").forEach((b) => {
        b.onclick = async () => {
          await apiRequest(`/accountant/payments/${b.dataset.recPay}/reconcile`, { method: "POST" });
          showToast("Payment reconciled", "success");
          onReload();
        };
      });
    },
  });

  mountInteractiveTable({
    containerId: "hx-acc-exp-tbl",
    searchPlaceholder: "Search expenses...",
    rows: expenses,
    pageSize: 6,
    columns: [
      { label: "Date", render: (e) => formatDate(e.expense_date) },
      { label: "Category", render: (e) => `<strong>${escapeHtml(e.category)}</strong>` },
      { label: "Description", render: (e) => escapeHtml(e.description) },
      { label: "Amount", render: (e) => formatMoney(e.amount, e.currency_code) },
    ],
  });

  mountInteractiveTable({
    containerId: "hx-acc-ref-tbl",
    searchPlaceholder: "Search refunds...",
    rows: refunds,
    pageSize: 6,
    columns: [
      { label: "Refund #", render: (rf) => `#${rf.id} (Pay #${rf.payment_id})` },
      { label: "Amount", render: (rf) => formatMoney(rf.amount) },
      { label: "Status", render: (rf) => statusBadge(rf.refund_status) },
      {
        label: "Action",
        render: (rf) =>
          rf.refund_status === "pending"
            ? `<button data-ref-app="${rf.id}" class="px-2.5 py-1 rounded-lg bg-emerald-600 text-white text-xs font-bold mr-1">Approve</button>
               <button data-ref-rej="${rf.id}" class="px-2.5 py-1 rounded-lg bg-red-600 text-white text-xs font-bold">Reject</button>`
            : escapeHtml(rf.reason || "—"),
      },
    ],
    onRowAction: (root) => {
      root.querySelectorAll("[data-ref-app]").forEach((b) => {
        b.onclick = async () => {
          await apiRequest(`/refunds/${b.dataset.refApp}/approve`, { method: "POST", body: JSON.stringify({ approve: true }) });
          showToast("Refund approved", "success");
          onReload();
        };
      });
      root.querySelectorAll("[data-ref-rej]").forEach((b) => {
        b.onclick = async () => {
          await apiRequest(`/refunds/${b.dataset.refRej}/approve`, { method: "POST", body: JSON.stringify({ approve: false }) });
          showToast("Refund rejected", "info");
          onReload();
        };
      });
    },
  });

  mountInteractiveTable({
    containerId: "hx-acc-out-tbl",
    searchPlaceholder: "Search folio or booking...",
    rows: outstanding,
    pageSize: 8,
    columns: [
      { label: "Folio #", render: (f) => `#${f.id}` },
      { label: "Booking #", render: (f) => `#${f.booking_id}` },
      { label: "Status", render: (f) => statusBadge(f.folio_status) },
      { label: "Balance", render: (f) => `<strong>${formatMoney(f.balance)}</strong>` },
      { label: "Action", render: (f) => `<button data-col-f="${f.id}" data-col-b="${f.balance}" class="px-2.5 py-1 rounded-lg bg-emerald-600 text-white text-xs font-bold">Collect Payment</button>` },
    ],
    onRowAction: (root) => {
      root.querySelectorAll("[data-col-f]").forEach((b) => {
        b.onclick = () => openPaymentModal(b.dataset.colF, b.dataset.colB);
      });
    },
  });
}

export async function renderMaintenanceControlSection(container, onReload) {
  const [dash, rooms, staff] = await Promise.all([
    apiRequest("/maintenance/dashboard"),
    apiRequest("/rooms"),
    apiRequest("/employees/roster").catch(() => []),
  ]);
  const roomMap = Object.fromEntries(rooms.map((r) => [r.id, r.room_number]));
  const staffMap = Object.fromEntries(staff.map((s) => [s.user_id, s.full_name]));

  container.innerHTML = `
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h2 class="font-extrabold text-base text-slate-900">Engineering &amp; Maintenance Operations (Admin Direct)</h2>
        <p class="text-xs text-slate-500">Create maintenance tickets, assign staff, log repair costs, and release out-of-service rooms</p>
      </div>
      <button id="hx-mnt-new" class="px-4 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-bold">+ Create Maintenance Request</button>
    </div>

    ${renderMetricCards([
      { label: "Total Requests", value: dash.total_requests },
      { label: "Open", value: dash.open },
      { label: "In Progress", value: dash.in_progress },
      { label: "Completed", value: dash.completed },
    ])}

    <div class="grid lg:grid-cols-12 gap-5">
      <div class="hx-card p-5 lg:col-span-4"><h3 class="font-bold text-sm mb-3">Workload Mix</h3><div class="h-60"><canvas id="hx-mnt-ch"></canvas></div></div>
      <div class="lg:col-span-8" id="hx-mnt-tbl"></div>
    </div>
  `;

  mountChart("hx-mnt-ch", {
    type: "doughnut",
    data: {
      labels: ["Open", "In Progress", "Completed"],
      datasets: [{ data: [dash.open, dash.in_progress, dash.completed], backgroundColor: ["#ef4444", "#f59e0b", "#10b981"] }],
    },
    options: { responsive: true, maintainAspectRatio: false },
  });

  document.getElementById("hx-mnt-new").onclick = () => openModal({
    title: "Create Maintenance Request",
    bodyHtml: `
      <select id="hm-room" class="w-full px-3 py-2 border rounded-xl text-sm">
        <option value="">Common Facility (No Room)</option>
        ${rooms.map((r) => `<option value="${r.id}">Room ${escapeHtml(r.room_number)} (${escapeHtml(r.operational_status)})</option>`).join("")}
      </select>
      <input id="hm-title" placeholder="Title (e.g. AC Repair)" required class="w-full px-3 py-2 border rounded-xl text-sm" />
      <textarea id="hm-desc" rows="2" placeholder="Issue details..." required class="w-full px-3 py-2 border rounded-xl text-sm"></textarea>
      <div class="grid grid-cols-2 gap-3">
        <select id="hm-prio" class="px-3 py-2 border rounded-xl text-sm"><option value="low">Low</option><option value="medium" selected>Medium</option><option value="high">High</option><option value="urgent">Urgent</option></select>
        <input id="hm-est" type="number" step="0.01" min="0" placeholder="Est. Cost (optional)" class="px-3 py-2 border rounded-xl text-sm" />
      </div>
      <label class="flex items-center gap-2 text-sm"><input id="hm-oos" type="checkbox" /> Mark room Out of Service</label>`,
    onSubmit: async () => {
      const rmVal = document.getElementById("hm-room").value;
      const estVal = document.getElementById("hm-est").value;
      await apiRequest("/maintenance/requests", {
        method: "POST",
        body: JSON.stringify({
          room_id: rmVal ? Number(rmVal) : null,
          title: document.getElementById("hm-title").value,
          description: document.getElementById("hm-desc").value,
          priority: document.getElementById("hm-prio").value,
          estimated_cost: estVal ? estVal : null,
          marks_room_out_of_service: document.getElementById("hm-oos").checked,
        }),
      });
      showToast("Maintenance request created", "success");
      onReload();
    },
  });

  mountInteractiveTable({
    containerId: "hx-mnt-tbl",
    searchPlaceholder: "Search title, room, priority, or status...",
    rows: dash.requests,
    columns: [
      { label: "Room", render: (r) => r.room_id ? `<strong>Room ${escapeHtml(roomMap[r.room_id] || `#${r.room_id}`)}</strong>` : "Common Area" },
      { label: "Issue", render: (r) => `<strong>${escapeHtml(r.title)}</strong><div class="text-[11px] text-slate-500">${escapeHtml(r.category || "general")} ${r.assigned_to ? `• Assigned: ${escapeHtml(staffMap[r.assigned_to] || `#${r.assigned_to}`)}` : ""}</div>` },
      { label: "Priority", render: (r) => statusBadge(r.priority) },
      { label: "Cost", render: (r) => r.actual_cost ? formatMoney(r.actual_cost) : (r.estimated_cost ? `Est ${formatMoney(r.estimated_cost)}` : "—") },
      { label: "Status", render: (r) => statusBadge(r.request_status) },
      {
        label: "Actions",
        render: (r) => `
          <button data-am-upd="${r.id}" class="px-2 py-1 rounded-lg bg-slate-100 hover:bg-slate-200 text-xs font-semibold mr-1">Assign / Edit</button>
          <button data-am-log="${r.id}" class="px-2 py-1 rounded-lg bg-slate-800 text-white text-xs font-semibold mr-1">+ Log</button>
          ${r.request_status !== "completed" ? `<button data-am-done="${r.id}" class="px-2 py-1 rounded-lg bg-emerald-600 text-white text-xs font-bold">Complete</button>` : ""}`,
      },
    ],
    onRowAction: (root) => {
      root.querySelectorAll("[data-am-upd]").forEach((b) => {
        const req = dash.requests.find((x) => x.id === Number(b.dataset.amUpd));
        if (!req) return;
        b.onclick = () => openModal({
          title: `Update Request #${req.id} — ${req.title}`,
          bodyHtml: `
            <div>
              <label class="block text-xs font-bold text-slate-600 mb-1">Assign Staff / Technician</label>
              <select id="mu-ass" class="w-full px-3 py-2 border rounded-xl text-sm">
                <option value="">Unassigned</option>
                ${staff.map((s) => `<option value="${s.user_id}" ${req.assigned_to === s.user_id ? "selected" : ""}>${escapeHtml(s.full_name)} (${escapeHtml(s.roles.join(", "))})</option>`).join("")}
              </select>
            </div>
            <div class="grid grid-cols-2 gap-3">
              <div>
                <label class="block text-xs font-bold text-slate-600 mb-1">Status</label>
                <select id="mu-st" class="w-full px-3 py-2 border rounded-xl text-sm">
                  ${["open", "assigned", "in_progress", "completed", "closed", "rejected"].map((s) => `<option value="${s}" ${req.request_status === s ? "selected" : ""}>${s.replaceAll("_", " ")}</option>`).join("")}
                </select>
              </div>
              <div>
                <label class="block text-xs font-bold text-slate-600 mb-1">Actual Cost ($)</label>
                <input id="mu-cost" type="number" step="0.01" min="0" value="${escapeHtml(req.actual_cost ?? "")}" class="w-full px-3 py-2 border rounded-xl text-sm" />
              </div>
            </div>`,
          onSubmit: async () => {
            const assVal = document.getElementById("mu-ass").value;
            const costVal = document.getElementById("mu-cost").value;
            await apiRequest(`/maintenance/requests/${req.id}`, {
              method: "PATCH",
              body: JSON.stringify({
                assigned_to: assVal ? Number(assVal) : null,
                request_status: document.getElementById("mu-st").value,
                actual_cost: costVal ? costVal : null,
              }),
            });
            showToast("Maintenance request updated", "success");
            onReload();
          },
        });
      });
      root.querySelectorAll("[data-am-log]").forEach((b) => {
        b.onclick = () => openModal({
          title: `Add Work Log — Request #${b.dataset.amLog}`,
          bodyHtml: `
            <textarea id="ml-note" rows="3" placeholder="Work performed / diagnosis..." required class="w-full px-3 py-2 border rounded-xl text-sm"></textarea>
            <input id="ml-parts" placeholder="Parts replaced (optional)" class="w-full px-3 py-2 border rounded-xl text-sm" />`,
          onSubmit: async () => {
            const pv = document.getElementById("ml-parts").value;
            await apiRequest(`/maintenance/requests/${b.dataset.amLog}/logs`, {
              method: "POST",
              body: JSON.stringify({
                work_note: document.getElementById("ml-note").value,
                parts_used: pv ? { summary: pv } : null,
              }),
            });
            showToast("Work log added", "success");
            onReload();
          },
        });
      });
      root.querySelectorAll("[data-am-done]").forEach((b) => {
        b.onclick = () => openModal({
          title: `Complete Maintenance #${b.dataset.amDone}`,
          bodyHtml: `
            <input id="md-cost" type="number" step="0.01" value="0.00" placeholder="Actual Repair Cost" class="w-full px-3 py-2 border rounded-xl text-sm" />
            <textarea id="md-note" rows="2" placeholder="Completion summary..." class="w-full px-3 py-2 border rounded-xl text-sm"></textarea>
            <label class="flex items-center gap-2 text-sm"><input id="md-rel" type="checkbox" checked /> Release room to Dirty for housekeeping inspection</label>`,
          submitLabel: "Complete & Release",
          submitClass: "bg-emerald-600 hover:bg-emerald-700 text-white",
          onSubmit: async () => {
            await apiRequest(`/maintenance/requests/${b.dataset.amDone}/complete`, {
              method: "POST",
              body: JSON.stringify({
                actual_cost: document.getElementById("md-cost").value || null,
                work_note: document.getElementById("md-note").value || null,
                release_room_to_dirty: document.getElementById("md-rel").checked,
              }),
            });
            showToast("Maintenance completed", "success");
            onReload();
          },
        });
      });
    },
  });
}


const ROOM_TIER_GALLERIES = {
  single: [
    { url: "https://images.unsplash.com/photo-1631049307264-da0ec9d70304?auto=format&fit=crop&w=1000&q=80", caption: "Cozy Single Bedroom & Workspace" },
    { url: "https://images.unsplash.com/photo-1584622650111-993a426fbf0a?auto=format&fit=crop&w=1000&q=80", caption: "Modern Ensuite Bathroom" },
    { url: "https://images.unsplash.com/photo-1505693416388-ac5ce068fe85?auto=format&fit=crop&w=1000&q=80", caption: "Plush Bedding & Reading Lamp" },
    { url: "https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?auto=format&fit=crop&w=1000&q=80", caption: "Bright Window & Seating Corner" },
  ],
  double: [
    { url: "https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=1000&q=80", caption: "Spacious Double Queen Suite" },
    { url: "https://images.unsplash.com/photo-1552321554-5fefe8c9ef14?auto=format&fit=crop&w=1000&q=80", caption: "Marble Vanity & Rain Shower" },
    { url: "https://images.unsplash.com/photo-1566665797739-1674de7a421a?auto=format&fit=crop&w=1000&q=80", caption: "Warm Interior & Lounge Area" },
    { url: "https://images.unsplash.com/photo-1578683010236-d716f9a3f461?auto=format&fit=crop&w=1000&q=80", caption: "Coffee Bar & Evening Lighting" },
  ],
  deluxe: [
    { url: "https://images.unsplash.com/photo-1618773928121-c32242e63f39?auto=format&fit=crop&w=1000&q=80", caption: "Deluxe King Panorama Bedroom" },
    { url: "https://images.unsplash.com/photo-1600566752355-35792bedcfea?auto=format&fit=crop&w=1000&q=80", caption: "Soaking Tub & Spa Bathroom" },
    { url: "https://images.unsplash.com/photo-1582719478250-c89cae4dc85b?auto=format&fit=crop&w=1000&q=80", caption: "Lounge Sofa & Private Terrace" },
    { url: "https://images.unsplash.com/photo-1595576508898-0ad5c879a061?auto=format&fit=crop&w=1000&q=80", caption: "Executive Work Desk & Mini Bar" },
  ],
  suite: [
    { url: "https://images.unsplash.com/photo-1578683010236-d716f9a3f461?auto=format&fit=crop&w=1000&q=80", caption: "Executive Presidential Living & Bedroom" },
    { url: "https://images.unsplash.com/photo-1620626011761-996317b8d101?auto=format&fit=crop&w=1000&q=80", caption: "Luxury Marble Jacuzzi & Double Vanity" },
    { url: "https://images.unsplash.com/photo-1591088398332-8a7791972843?auto=format&fit=crop&w=1000&q=80", caption: "Separate Dining & Lounge Salon" },
    { url: "https://images.unsplash.com/photo-1540518614846-7eded433c457?auto=format&fit=crop&w=1000&q=80", caption: "VIP Master King Bed & Balcony View" },
  ],
};

export function getRoomGalleryImages(roomType) {
  const backendImgs = (roomType?.images || []).map((im) => ({
    url: im.image_url,
    caption: im.alt_text || roomType?.name || "Room Photo",
  }));
  const name = String(roomType?.name || "").toLowerCase();
  let tier = ROOM_TIER_GALLERIES.double;
  if (name.includes("single")) tier = ROOM_TIER_GALLERIES.single;
  else if (name.includes("suite") || name.includes("presidential") || name.includes("executive")) tier = ROOM_TIER_GALLERIES.suite;
  else if (name.includes("deluxe") || name.includes("king")) tier = ROOM_TIER_GALLERIES.deluxe;

  const merged = [...backendImgs];
  for (const item of tier) {
    if (!merged.some((x) => x.url === item.url)) merged.push(item);
  }
  return merged;
}

export function openRoomDetailsModal(item, { onReserve, reserveLabel = "Reserve This Room" } = {}) {
  const room = item.room || item;
  const rt = room.room_type || {};
  const gallery = getRoomGalleryImages(rt);
  const amenitiesFromApi = (rt.amenities || []).map((a) => a.name);
  const nameLower = String(rt.name || "").toLowerCase();
  const baseFacilities = [
    "High-Speed Wi-Fi",
    "Climate Control A/C",
    "Smart 4K Flat-Screen TV",
    "Private Ensuite Bathroom & Toiletries",
    "In-Room Tea & Coffee Maker",
    "Electronic Safe & Work Desk",
    "24/7 Room Service & Housekeeping",
  ];
  if (nameLower.includes("deluxe") || nameLower.includes("suite") || nameLower.includes("executive")) {
    baseFacilities.push("Mini Bar & Refreshments", "Plush Bathrobes & Slippers", "Lounge Seating / City View");
  }
  if (nameLower.includes("suite") || nameLower.includes("executive")) {
    baseFacilities.push("Separate Living Area", "Complimentary Breakfast Included", "Priority Concierge Check-In");
  }
  const allAmenities = [...new Set([...amenitiesFromApi, ...baseFacilities])];

  openModal({
    title: `Room ${room.room_number} — ${rt.name || "Luxury Room"}`,
    subtitle: `Floor ${room.floor_number} • Max ${rt.max_adults || 2} Adults, ${rt.max_children || 0} Children`,
    widthClass: "max-w-3xl",
    hideFooter: true,
    bodyHtml: `
      <div class="space-y-4">
        <div class="space-y-2">
          <div class="relative rounded-2xl overflow-hidden bg-slate-900 border border-slate-200">
            <img id="rm-hero-img" src="${escapeHtml(gallery[0].url)}" alt="Room Interior" class="w-full h-64 sm:h-80 object-cover" />
            <div id="rm-hero-cap" class="absolute bottom-3 left-3 px-3 py-1 rounded-full bg-slate-950/75 text-white text-xs font-semibold">
              ${escapeHtml(gallery[0].caption)}
            </div>
          </div>
          <div class="grid grid-cols-4 gap-2">
            ${gallery.slice(0, 4).map((g, idx) => `
              <button type="button" data-thumb-idx="${idx}" class="rm-thumb rounded-xl overflow-hidden border-2 ${idx === 0 ? "border-amber-500" : "border-transparent opacity-75 hover:opacity-100"} transition">
                <img src="${escapeHtml(g.url)}" alt="${escapeHtml(g.caption)}" class="w-full h-16 object-cover" />
              </button>`).join("")}
          </div>
        </div>

        <div class="grid sm:grid-cols-3 gap-3 text-xs">
          <div class="p-3 rounded-xl bg-slate-50 border">
            <div class="text-slate-500">Nightly Rate</div>
            <div class="text-base font-extrabold text-slate-900">${formatMoney(item.nightly_rate ?? rt.base_price)}</div>
          </div>
          <div class="p-3 rounded-xl bg-slate-50 border">
            <div class="text-slate-500">Stay Estimate (${item.nights || 1} night)</div>
            <div class="text-base font-extrabold text-amber-600">${formatMoney(item.estimated_total ?? rt.base_price)}</div>
          </div>
          <div class="p-3 rounded-xl bg-slate-50 border">
            <div class="text-slate-500">Room Capacity</div>
            <div class="text-base font-extrabold text-slate-900">${rt.max_adults || 2} Adults • ${rt.max_children || 0} Kids</div>
          </div>
        </div>

        <div>
          <h4 class="text-xs font-bold uppercase tracking-wider text-slate-500 mb-1">Room Overview</h4>
          <p class="text-sm text-slate-700">${escapeHtml(rt.description || "Thoughtfully appointed luxury accommodation featuring modern comforts, serene interiors, and dedicated 24/7 hospitality.")}</p>
        </div>

        <div>
          <h4 class="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">What's Included in This Room (Amenities &amp; Facilities)</h4>
          <div class="flex flex-wrap gap-2">
            ${allAmenities.map((am) => `<span class="px-3 py-1 rounded-full bg-amber-50 border border-amber-200 text-amber-900 text-xs font-semibold">✓ ${escapeHtml(am)}</span>`).join("")}
          </div>
        </div>

        ${
          onReserve
            ? `<div class="pt-3 border-t flex justify-end gap-2">
                 <button type="button" id="rm-det-close" class="px-4 py-2 rounded-xl border text-sm font-semibold hover:bg-slate-50">Close</button>
                 <button type="button" id="rm-det-book" class="px-5 py-2.5 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 text-sm font-bold">${escapeHtml(reserveLabel)}</button>
               </div>`
            : ""
        }
      </div>
    `,
    onMount: (overlay, close) => {
      const hero = overlay.querySelector("#rm-hero-img");
      const cap = overlay.querySelector("#rm-hero-cap");
      overlay.querySelectorAll(".rm-thumb").forEach((b) => {
        b.onclick = () => {
          const g = gallery[Number(b.dataset.thumbIdx)];
          if (!g) return;
          hero.src = g.url;
          cap.textContent = g.caption;
          overlay.querySelectorAll(".rm-thumb").forEach((x) => {
            x.classList.remove("border-amber-500");
            x.classList.add("border-transparent", "opacity-75");
          });
          b.classList.add("border-amber-500");
          b.classList.remove("border-transparent", "opacity-75");
        };
      });
      const cBtn = overlay.querySelector("#rm-det-close");
      if (cBtn) cBtn.onclick = close;
      const bBtn = overlay.querySelector("#rm-det-book");
      if (bBtn && onReserve) {
        bBtn.onclick = () => {
          close();
          onReserve();
        };
      }
    },
  });
}

export async function renderDiningOrdersFeed(container, { title = "Guest Restaurant & Room-Service Orders", subtitle = "Live customer and in-house dining orders visible across front desk and management" } = {}) {
  const orders = await apiRequest("/dining/orders");
  container.innerHTML = `
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h2 class="font-extrabold text-base text-slate-900">${escapeHtml(title)} (${orders.length})</h2>
        <p class="text-xs text-slate-500">${escapeHtml(subtitle)}</p>
      </div>
      <span class="hx-badge hx-badge-blue">${orders.filter((o) => !["served", "cancelled"].includes(o.order_status)).length} Active Orders</span>
    </div>
    <div id="hx-dining-feed-tbl"></div>
  `;

  mountInteractiveTable({
    containerId: "hx-dining-feed-tbl",
    searchPlaceholder: "Search order #, items, type, or booking...",
    rows: orders,
    emptyText: "No restaurant orders placed yet.",
    columns: [
      { label: "Order #", render: (o) => `<strong>${escapeHtml(o.order_number)}</strong><div class="text-[11px] text-slate-400">${formatDate(o.created_at)}</div>` },
      { label: "Type", render: (o) => `<span class="hx-badge hx-badge-slate">${escapeHtml(o.order_type.replaceAll("_", " "))}</span>` },
      { label: "Guest / Stay", render: (o) => `${o.booking_id ? `Booking #${o.booking_id}` : "Walk-In"}${o.room_id ? ` • Room #${o.room_id}` : ""}` },
      { label: "Ordered Items", render: (o) => escapeHtml((o.items || []).map((it) => `${it.quantity}x ${it.item_name_snapshot}`).join(", ") || "—") },
      { label: "Total", render: (o) => `<strong>${formatMoney(Number(o.subtotal) + Number(o.tax_total))}</strong>` },
      { label: "Kitchen Status", render: (o) => statusBadge(o.order_status) },
      { label: "Folio", render: (o) => o.posted_to_folio ? '<span class="hx-badge hx-badge-green">Posted</span>' : '<span class="text-xs text-slate-400">Pending Post</span>' },
    ],
  });
}
