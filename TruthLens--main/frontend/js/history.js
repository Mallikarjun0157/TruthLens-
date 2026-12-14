// history.js - Audit history list and search
document.addEventListener('DOMContentLoaded', async () => {
  const token = localStorage.getItem('truthlens_token');
  if (!token) {
    window.location.href = 'login.html?redirect=history.html';
    return;
  }
  const tbody = document.getElementById('history-table-body');
  const searchInput = document.getElementById('search-history');

  let allAudits = [];

  if (token) {
    try {
      const res = await fetch('/api/audits', {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (res.ok) {
        const data = await res.json();
        allAudits = data.audits || [];
        renderAudits(allAudits);
      }
    } catch (err) {
      console.warn('History fetch error:', err);
    }
  } else {
    if (tbody) {
      tbody.innerHTML = `<tr><td colspan="5" style="text-align:center; padding:30px;"><a href="login.html">Sign in</a> to view saved audit archives.</td></tr>`;
    }
  }

  if (searchInput) {
    searchInput.addEventListener('input', (e) => {
      const q = e.target.value.toLowerCase();
      const filtered = allAudits.filter(a =>
        (a.title || '').toLowerCase().includes(q) ||
        (a.original_text || '').toLowerCase().includes(q) ||
        (a.original_url || '').toLowerCase().includes(q)
      );
      renderAudits(filtered);
    });
  }

  function renderAudits(audits) {
    if (!tbody) return;
    if (audits.length === 0) {
      tbody.innerHTML = `<tr><td colspan="5" style="text-align:center; color:var(--text-muted); padding:30px;">No matching audits located.</td></tr>`;
      return;
    }

    tbody.innerHTML = audits.map(a => `
      <tr>
        <td style="font-weight:500;">${escapeHtml(a.title || a.original_text || 'Audit')}</td>
        <td><span class="badge" style="background:#1f2937; color:#38bdf8;">${a.input_type}</span></td>
        <td style="color:var(--text-muted);">${new Date(a.created_at).toLocaleDateString()}</td>
        <td><span class="badge ${a.fact_verification?.verdict === 'VERIFIED' ? 'badge-verified' : 'badge-false'}">${a.fact_verification?.verdict || 'PENDING'}</span></td>
        <td>
          <a href="report.html?id=${a._id}" class="btn btn-outline btn-sm">Report</a>
        </td>
      </tr>
    `).join('');
  }

  function escapeHtml(str) {
    return String(str).replace(/[&<>"']/g, m => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[m]);
  }
});
