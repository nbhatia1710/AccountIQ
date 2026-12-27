function showToast(msg) {
  const el = document.getElementById("toast");
  if (!el) return;
  el.textContent = msg;
  el.style.display = "block";
  setTimeout(() => { el.style.display = "none"; }, 3500);
}

async function apiPost(url, body = {}) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || "Request failed");
  return data;
}

async function apiPatch(url, body = {}) {
  const res = await fetch(url, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || "Request failed");
  return data;
}

function switchTab(tabId) {
  document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
  document.querySelectorAll(".tab-panel").forEach(p => p.classList.remove("active"));
  const btn = document.querySelector(`[data-tab="${tabId}"]`);
  const panel = document.getElementById(tabId);
  if (btn) btn.classList.add("active");
  if (panel) panel.classList.add("active");
}

async function runDemoResearch(companyId) {
  try {
    showToast("Running research job...");
    await apiPost("/api/research/jobs", { company_ids: [companyId], depth: "standard" });
    showToast("Research completed and score updated.");
    setTimeout(() => location.reload(), 600);
  } catch (e) {
    showToast("Error: " + e.message);
  }
}

async function generateReport(companyId) {
  try {
    showToast("Generating PDF report...");
    const rep = await apiPost(`/api/accounts/${companyId}/reports?report_type=one_pager`);
    showToast("PDF report generated.");
    window.open(`/api/reports/${rep.id}/download`, "_blank");
  } catch (e) {
    showToast("Error: " + e.message);
  }
}
