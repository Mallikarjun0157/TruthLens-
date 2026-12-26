// analysis.js - Live processing status polling
document.addEventListener('DOMContentLoaded', async () => {
  const params = new URLSearchParams(window.location.search);
  const auditId = params.get('id');
  const token = localStorage.getItem('truthlens_token');
  if (!token) {
    window.location.href = `login.html?redirect=${encodeURIComponent(window.location.pathname + window.location.search)}`;
    return;
  }
  const authHeaders = { 'Authorization': `Bearer ${token}` };
  const statusMsg = document.getElementById('status-message');

  if (!auditId) {
    if (statusMsg) statusMsg.textContent = 'No audit ID specified in request.';
    return;
  }

  // Trigger fact-verification on backend in parallel with live status polling
  fetch(`/api/audits/${auditId}/verify`, { method: 'POST', headers: authHeaders })
    .catch(err => console.warn('Verify call initiated:', err));

  // Poll status every 1.5 seconds
  let attempts = 0;
  const interval = setInterval(async () => {
    attempts++;
    try {
      const res = await fetch(`/api/audits/${auditId}/status`, { headers: authHeaders });
      if (res.ok) {
        const data = await res.json();
        updateStages(data.stage || 'analyzing');

        if (data.status === 'completed') {
          clearInterval(interval);
          if (statusMsg) statusMsg.textContent = 'Forensic audit completed! Generating report...';
          setTimeout(() => {
            window.location.href = `report.html?id=${auditId}`;
          }, 800);
        } else if (data.status === 'failed') {
          clearInterval(interval);
          if (statusMsg) statusMsg.textContent = `Audit encountered an issue: ${data.error || 'Verification interrupted'}`;
        }
      }
    } catch (e) {
      console.warn('Poll error:', e);
    }

    if (attempts > 30) {
      clearInterval(interval);
      window.location.href = `report.html?id=${auditId}`;
    }
  }, 1500);

  function updateStages(stage) {
    const stages = ['extract', 'claims', 'search', 'media', 'compare', 'report'];
    let reached = false;
    stages.forEach(s => {
      const el = document.getElementById(`step-${s}`);
      if (el) {
        if (!reached) {
          el.style.color = '#38bdf8';
          el.style.fontWeight = '600';
        }
        if (s === stage) reached = true;
      }
    });
  }
});
