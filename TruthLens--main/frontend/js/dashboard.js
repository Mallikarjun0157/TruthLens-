// dashboard.js - Dashboard data, stats, and instant file analyzer
document.addEventListener('DOMContentLoaded', async () => {
  const token = localStorage.getItem('truthlens_token');
  if (!token) {
    window.location.href = 'login.html?redirect=dashboard.html';
    return;
  }
  const user = JSON.parse(localStorage.getItem('truthlens_user') || '{}');

  const greeting = document.getElementById('user-greeting');
  if (greeting && user.name) {
    greeting.textContent = `Welcome, ${user.name}`;
  }

  const logoutBtn = document.getElementById('logout-btn');
  if (logoutBtn) {
    logoutBtn.addEventListener('click', () => {
      localStorage.removeItem('truthlens_token');
      localStorage.removeItem('truthlens_user');
      window.location.href = 'login.html';
    });
  }

  // Instant Dashboard File Authenticity Analyzer
  initDashboardFileScanner(token);

  // Fetch audits if logged in
  if (token) {
    try {
      const res = await fetch('/api/audits', {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (res.ok) {
        const data = await res.json();
        renderDashboard(data.audits || []);
      }
    } catch (err) {
      console.warn('Could not load audits:', err);
    }
  }
});

function initDashboardFileScanner(token) {
  const dropzone = document.getElementById('dash-dropzone');
  const fileInput = document.getElementById('dash-file-input');
  const resultBox = document.getElementById('dash-scan-result');

  if (!dropzone || !fileInput || !resultBox) return;

  dropzone.addEventListener('click', () => fileInput.click());
  dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.style.borderColor = '#38bdf8'; });
  dropzone.addEventListener('dragleave', () => { dropzone.style.borderColor = 'rgba(56,189,248,0.3)'; });
  dropzone.addEventListener('drop', (e) => {
    e.preventDefault();
    dropzone.style.borderColor = 'rgba(56,189,248,0.3)';
    if (e.dataTransfer.files.length) {
      scanFile(e.dataTransfer.files[0]);
    }
  });

  fileInput.addEventListener('change', () => {
    if (fileInput.files.length) {
      scanFile(fileInput.files[0]);
    }
  });

  async function scanFile(file) {
    resultBox.style.display = 'block';
    resultBox.innerHTML = `
      <div style="background: rgba(255,255,255,0.03); border: 1px solid var(--border-color); border-radius: 8px; padding: 16px;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
          <span style="font-weight:600; color:var(--accent-primary);">⚡ Scanning File: ${escapeHtml(file.name)}</span>
          <span style="font-size:0.8rem; color:var(--text-muted);">${(file.size / 1024 / 1024).toFixed(2)} MB</span>
        </div>
        <div class="scan-progress-bar"></div>
        <div style="font-size:0.85rem; color:var(--text-secondary); text-align:center;">
          Forensic inspection running: checking IPTC metadata, AI generation markers, and ELA compression...
        </div>
      </div>
    `;

    const formData = new FormData();
    formData.append('media_file', file);
    const headers = token ? { 'Authorization': `Bearer ${token}` } : {};

    try {
      const res = await fetch('/api/audits/quick-analyze', {
        method: 'POST',
        headers,
        body: formData
      });
      const data = await res.json();

      if (res.ok && data.verdict) {
        const isVerified = data.verdict === 'VERIFIED';
        const badgeColor = isVerified ? '#22C55E' : (data.verdict === 'MISLEADING' ? '#F59E0B' : '#EF4444');
        const badgeBg = isVerified ? 'rgba(34,197,94,0.15)' : (data.verdict === 'MISLEADING' ? 'rgba(245,158,11,0.15)' : 'rgba(239,68,68,0.15)');
        const badgeBorder = isVerified ? 'rgba(34,197,94,0.4)' : (data.verdict === 'MISLEADING' ? 'rgba(245,158,11,0.4)' : 'rgba(239,68,68,0.4)');
        const ma = data.media_analysis || {};
        const harm = ma.harmful_content || {};

        let harmBannerHtml = '';
        if (harm.detected) {
          harmBannerHtml = `
            <div style="background: rgba(239,68,68,0.14); border: 1px solid rgba(239,68,68,0.5); border-radius: 8px; padding: 12px; margin-bottom: 12px;">
              <div style="color:#EF4444; font-weight:700; font-size:0.85rem; margin-bottom:4px;">
                🚨 Harmful Content Detected (${escapeHtml((harm.categories || []).join(', ') || 'Unsafe Content')})
              </div>
              <div style="color:#FCA5A5; font-size:0.82rem;">
                ${escapeHtml((harm.details || []).join(' | ') || 'Unsafe or malicious content found inside this document.')}
              </div>
            </div>
          `;
        }

        const srcOrigin = ma.source_origin || {};
        const confText = (typeof data.confidence === 'number') ? `${Math.round(data.confidence * 100)}%` : 'Inconclusive';
        const limits = ma.limitations || [];
        const sourceHtml = srcOrigin.source_place
          ? `<div style="margin-bottom:12px; font-size:0.85rem; color:var(--accent-primary); background:rgba(56,189,248,0.08); border:1px solid rgba(56,189,248,0.22); padding:8px 12px; border-radius:6px;">
               <strong>Source / Origin:</strong> ${escapeHtml(srcOrigin.source_place)}
               ${srcOrigin.location && !srcOrigin.location.startsWith('Not embedded') ? ` &bull; <span>${escapeHtml(srcOrigin.location)}</span>` : ''}
               &bull; <span>Confidence: <strong>${confText}</strong></span>
             </div>`
          : `<div style="margin-bottom:12px; font-size:0.82rem; color:var(--text-muted);">Confidence: <strong>${confText}</strong></div>`;
        const limitsHtml = limits.length
          ? `<div style="margin-bottom:12px; font-size:0.78rem; color:var(--text-muted);"><strong>Limitations:</strong> ${limits.map(l => escapeHtml(l)).join(' ')}</div>`
          : '';

        const metricsText = ma.media_type === 'document'
          ? `Format: <strong>${escapeHtml(ma.format || 'DOC')}</strong> | Pages: <strong>${ma.page_count || 1}</strong> | Words: <strong>${ma.word_count ?? 0}</strong> | Size: <strong>${ma.file_size_kb ? ma.file_size_kb + ' KB' : 'N/A'}</strong>`
          : `Format: <strong>${escapeHtml(ma.format || 'File')}</strong> | Size: <strong>${ma.file_size_kb ? ma.file_size_kb + ' KB' : ''}</strong>`;

        resultBox.innerHTML = `
          <div style="background: rgba(255,255,255,0.03); border: 1px solid ${badgeBorder}; border-radius: 10px; padding: 18px;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px; flex-wrap:wrap; gap:10px;">
              <div style="display:inline-flex; align-items:center; gap:8px; padding:6px 14px; border-radius:9999px; font-weight:800; font-size:1.1rem; background:${badgeBg}; color:${badgeColor}; border:1px solid ${badgeBorder};">
                <span>${isVerified ? '✅' : '⚠️'}</span>
                <span>${data.verdict}</span>
              </div>
              <span style="font-size:0.85rem; font-weight:700; color:${badgeColor}; text-transform:uppercase;">
                ${escapeHtml(data.classification || '')}
              </span>
            </div>

            ${harmBannerHtml}

            <p style="font-size:0.9rem; color:var(--text-main); margin-bottom:14px; line-height:1.5;">
              ${escapeHtml(data.explanation || 'Authenticity analyzed.')}
            </p>
            ${sourceHtml}
            ${limitsHtml}

            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; padding-top:12px; border-top:1px solid rgba(255,255,255,0.08);">
              <span style="font-size:0.8rem; color:var(--text-muted);">
                ${metricsText}
              </span>
              <div style="display:flex; gap:8px;">
                <a href="report.html?id=${data.audit_id}" class="btn btn-primary btn-sm">
                  Full Audit Report ↗
                </a>
                <button type="button" id="dash-scan-clear" class="btn btn-secondary btn-sm">Done</button>
              </div>
            </div>
          </div>
        `;

        document.getElementById('dash-scan-clear')?.addEventListener('click', () => {
          resultBox.style.display = 'none';
          fileInput.value = '';
        });

        // Refresh audit table
        const r = await fetch('/api/audits', { headers: { 'Authorization': `Bearer ${token}` } });
        if (r.ok) {
          const d = await r.json();
          renderDashboard(d.audits || []);
        }
      } else {
        resultBox.innerHTML = `
          <div style="background: rgba(239,68,68,0.1); border: 1px solid rgba(239,68,68,0.3); border-radius: 8px; padding: 14px; color:#ef4444; font-size:0.9rem;">
            ${escapeHtml(data.error || 'Failed to inspect file.')}
          </div>
        `;
      }
    } catch (e) {
      resultBox.innerHTML = `<div style="color:var(--text-muted); font-size:0.85rem;">Scan error. Please try again.</div>`;
    }
  }
}

function renderDashboard(audits) {
  const total = audits.length;
  const completed = audits.filter(a => a.status === 'completed').length;
  const pending = audits.filter(a => a.status === 'processing' || a.status === 'pending').length;

  const statTotal = document.getElementById('stat-total');
  const statCompleted = document.getElementById('stat-completed');
  const statPending = document.getElementById('stat-pending');

  if (statTotal) statTotal.textContent = total;
  if (statCompleted) statCompleted.textContent = completed;
  if (statPending) statPending.textContent = pending;

  const tbody = document.getElementById('audits-table-body');
  if (!tbody || audits.length === 0) return;

  tbody.innerHTML = audits.slice(0, 10).map(a => `
    <tr>
      <td style="font-weight: 500;">${escapeHtml(a.title || a.original_text || 'Audit')}</td>
      <td><span class="badge" style="background:#1f2937; color:#38bdf8;">${a.input_type}</span></td>
      <td style="color: var(--text-muted);">${new Date(a.created_at).toLocaleDateString()}</td>
      <td><span class="badge ${a.status === 'completed' ? 'badge-verified' : 'badge-unverified'}">${a.status}</span></td>
      <td><span class="badge ${getVerdictClass(a.fact_verification?.verdict)}">${a.fact_verification?.verdict || 'PENDING'}</span></td>
      <td><a href="report.html?id=${a._id}" class="btn btn-outline btn-sm">View Report</a></td>
    </tr>
  `).join('');
}

function getVerdictClass(v) {
  if (v === 'VERIFIED') return 'badge-verified';
  if (v === 'FALSE') return 'badge-false';
  if (v === 'MISLEADING') return 'badge-misleading';
  return 'badge-unverified';
}

function escapeHtml(str) {
  return String(str).replace(/[&<>"']/g, m => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[m]);
}
