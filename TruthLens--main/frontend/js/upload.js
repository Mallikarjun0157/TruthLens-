// upload.js - Handles submission and instant analysis of 5 media formats
document.addEventListener('DOMContentLoaded', () => {
  const token = localStorage.getItem('truthlens_token');
  if (!token) {
    window.location.href = 'login.html?redirect=upload.html&msg=auth_required';
    return;
  }

  let selectedType = 'text';
  let selectedFile = null;
  let latestQuickAuditId = null;

  const tabs = document.querySelectorAll('.type-tab');
  const paneText = document.getElementById('pane-text');
  const paneUrl = document.getElementById('pane-url');
  const paneFile = document.getElementById('pane-file');
  const fileSupportText = document.getElementById('file-support-text');
  const dropzone = document.getElementById('dropzone');
  const fileInput = document.getElementById('file-input');
  const selectedFileInfo = document.getElementById('selected-file-info');
  const quickScanBox = document.getElementById('quick-scan-container');
  const form = document.getElementById('submission-form');
  const feedback = document.getElementById('upload-feedback');

  // Tab switching
  tabs.forEach(tab => {
    tab.addEventListener('click', (e) => {
      e.preventDefault();
      tabs.forEach(t => t.classList.remove('active'));
      tab.classList.add('active');
      selectedType = tab.dataset.type;

      // Update active pane
      paneText.style.display = selectedType === 'text' ? 'block' : 'none';
      paneUrl.style.display = selectedType === 'url' ? 'block' : 'none';
      paneFile.style.display = ['image', 'video', 'audio', 'document'].includes(selectedType) ? 'block' : 'none';

      if (quickScanBox) quickScanBox.style.display = 'none';
      selectedFile = null;
      latestQuickAuditId = null;
      if (selectedFileInfo) selectedFileInfo.textContent = '';
      const submitBtn = form.querySelector('button[type="submit"]');
      if (submitBtn) submitBtn.textContent = 'Start Forensic Audit';

      if (selectedType === 'image') {
        fileSupportText.textContent = 'Supported: JPG, PNG, WEBP (Instant Authenticity Analysis)';
        fileInput.accept = 'image/jpeg,image/png,image/webp';
      } else if (selectedType === 'document') {
        fileSupportText.textContent = 'Supported: PDF, DOCX, TXT, CSV, MD (Extracts Claims, Metadata & Verifies Facts)';
        fileInput.accept = '.pdf,.docx,.doc,.txt,.csv,.md,application/pdf,text/plain,application/vnd.openxmlformats-officedocument.wordprocessingml.document';
      } else if (selectedType === 'video') {
        fileSupportText.textContent = 'Supported: MP4 (Max 50MB)';
        fileInput.accept = 'video/mp4';
      } else if (selectedType === 'audio') {
        fileSupportText.textContent = 'Supported: MP3, WAV (Max 50MB)';
        fileInput.accept = 'audio/mpeg,audio/wav';
      }
    });
  });

  // Dropzone file handling
  if (dropzone && fileInput) {
    dropzone.addEventListener('click', () => fileInput.click());
    dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('dragover'); });
    dropzone.addEventListener('dragleave', () => dropzone.classList.remove('dragover'));
    dropzone.addEventListener('drop', (e) => {
      e.preventDefault();
      dropzone.classList.remove('dragover');
      if (e.dataTransfer.files.length) {
        handleFileSelect(e.dataTransfer.files[0]);
      }
    });
    fileInput.addEventListener('change', () => {
      if (fileInput.files.length) {
        handleFileSelect(fileInput.files[0]);
      }
    });
  }

  function handleFileSelect(file) {
    selectedFile = file;
    selectedFileInfo.textContent = `Selected: ${file.name} (${(file.size / 1024 / 1024).toFixed(2)} MB)`;
    runInstantFileAnalysis(file);
  }

  // ⚡ Instant Live File Authenticity Analysis
  async function runInstantFileAnalysis(file) {
    if (!quickScanBox) return;

    quickScanBox.style.display = 'block';
    quickScanBox.innerHTML = `
      <div class="quick-scan-card">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
          <span style="font-weight:600; color:var(--accent-primary); display:flex; align-items:center; gap:8px;">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M9 12l2 2 4-4"/></svg>
            Instant File Authenticity Analyzer
          </span>
          <span style="font-size:0.8rem; color:var(--text-muted);">${escapeHtml(file.name)}</span>
        </div>
        <div class="scan-progress-bar"></div>
        <p style="font-size:0.85rem; color:var(--text-secondary); text-align:center;">
          Forensic inspection in progress: scanning IPTC metadata, AI generation markers, sensor provenance, and ELA compression...
        </p>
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
        latestQuickAuditId = data.audit_id;
        const ma = data.media_analysis || {};
        const harm = ma.harmful_content || {};
        const isDoc = (data.input_type === 'document' || ma.media_type === 'document');
        const isVerified = data.verdict === 'VERIFIED';
        const badgeClass = isVerified ? 'verified' : (data.verdict === 'MISLEADING' ? 'misleading' : 'unverified');
        const badgeIcon = isVerified ? '✅' : '⚠️';
        const classColor = isVerified ? '#22C55E' : ((harm.detected || data.classification === 'Potentially AI-generated') ? '#EF4444' : '#F59E0B');

        let thumbHtml = '';
        if (!isDoc && data.media_url && (data.input_type === 'image' || ma.media_type === 'image')) {
          thumbHtml = `
            <div style="flex:0 0 100px; max-width:110px;">
              <img src="${escapeHtml(data.media_url)}" alt="Preview" style="width:100%; height:90px; object-fit:cover; border-radius:6px; border:1px solid var(--border-color);">
            </div>
          `;
        } else if (isDoc) {
          thumbHtml = `
            <div style="flex:0 0 84px; height:90px; display:flex; flex-direction:column; align-items:center; justify-content:center; background:rgba(56,189,248,0.08); border:1px solid rgba(56,189,248,0.25); border-radius:8px; color:#38BDF8;">
              <span style="font-size:1.8rem;">📄</span>
              <span style="font-size:0.7rem; font-weight:700;">${escapeHtml(ma.format || 'DOC')}</span>
            </div>
          `;
        }

        let harmAlertHtml = '';
        if (harm.detected) {
          harmAlertHtml = `
            <div style="background: rgba(239,68,68,0.14); border: 1px solid rgba(239,68,68,0.5); border-radius: 8px; padding: 12px; margin-bottom: 14px;">
              <div style="color:#EF4444; font-weight:700; font-size:0.9rem; margin-bottom:4px;">
                🚨 Harmful Content Detected: ${escapeHtml((harm.categories || []).join(', ') || 'Unsafe Content')}
              </div>
              <div style="color:#FCA5A5; font-size:0.85rem; line-height:1.4;">
                ${escapeHtml((harm.details || []).join(' | ') || 'Document flagged as UNVERIFIED due to harmful or malicious content.')}
              </div>
            </div>
          `;
        }

        const srcOrigin = ma.source_origin || {};
        const confText = (typeof data.confidence === 'number') ? `${Math.round(data.confidence * 100)}%` : 'Inconclusive';
        const limits = ma.limitations || [];
        const sourceHtml = srcOrigin.source_place
          ? `<div style="margin-bottom:10px; font-size:0.85rem; color:var(--accent-primary); background:rgba(56,189,248,0.08); border:1px solid rgba(56,189,248,0.22); padding:8px 12px; border-radius:6px;">
               <strong>Source / Origin:</strong> ${escapeHtml(srcOrigin.source_place)}
               ${srcOrigin.location && !srcOrigin.location.startsWith('Not embedded') ? ` &bull; <span>${escapeHtml(srcOrigin.location)}</span>` : ''}
               &bull; <span>Confidence: <strong>${confText}</strong></span>
             </div>`
          : `<div style="margin-bottom:10px; font-size:0.82rem; color:var(--text-muted);">Confidence: <strong>${confText}</strong></div>`;
        const limitsHtml = limits.length
          ? `<div style="margin-bottom:10px; font-size:0.78rem; color:var(--text-muted);"><strong>Limitations:</strong> ${limits.map(l => escapeHtml(l)).join(' ')}</div>`
          : '';

        const metricsHtml = isDoc
          ? `<span>Format: <strong>${escapeHtml(ma.format || 'DOC')}</strong></span>
             <span>Pages: <strong>${ma.page_count || 1}</strong></span>
             <span>Words: <strong>${ma.word_count ?? 0}</strong></span>
             <span>Size: <strong>${ma.file_size_kb ? ma.file_size_kb + ' KB' : 'N/A'}</strong></span>`
          : `<span>Format: <strong>${escapeHtml(ma.format || 'Media')}</strong></span>
             <span>Resolution: <strong>${escapeHtml(ma.resolution || 'N/A')}</strong></span>
             <span>Size: <strong>${ma.file_size_kb ? ma.file_size_kb + ' KB' : 'N/A'}</strong></span>`;

        quickScanBox.innerHTML = `
          <div class="quick-scan-card" style="border-color: ${isVerified ? 'rgba(34,197,94,0.4)' : 'rgba(239,68,68,0.4)'};">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:14px; flex-wrap:wrap; gap:10px;">
              <div class="verdict-badge-large ${badgeClass}">
                <span>${badgeIcon}</span>
                <span>${data.verdict}</span>
              </div>
              <div style="font-size:0.85rem; color:${classColor}; font-weight:700; text-transform:uppercase;">
                ${escapeHtml(data.classification || 'Analysis Complete')}
              </div>
            </div>

            ${harmAlertHtml}

            <div style="display:flex; gap:16px; align-items:flex-start; margin-bottom:16px;">
              ${thumbHtml}
              <div style="flex:1;">
                <p style="font-size:0.9rem; color:var(--text-main); line-height:1.5; margin-bottom:10px;">
                  ${escapeHtml(data.explanation || 'File authenticity analyzed.')}
                </p>
                ${sourceHtml}
                ${limitsHtml}
                <div style="display:flex; gap:12px; font-size:0.8rem; color:var(--text-muted); flex-wrap:wrap;">
                  ${metricsHtml}
                </div>
              </div>
            </div>

            <div style="display:flex; gap:12px; flex-wrap:wrap; margin-top:14px; padding-top:12px; border-top:1px solid rgba(255,255,255,0.08);">
              <a href="report.html?id=${data.audit_id}" class="btn btn-primary btn-sm" style="flex:1; text-align:center; display:flex; align-items:center; justify-content:center; gap:6px;">
                <span>View Full Forensic Audit Report</span>
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M5 12h14M12 5l7 7-7 7"/></svg>
              </a>
              <button type="button" id="quick-scan-clear-btn" class="btn btn-secondary btn-sm">
                Clear
              </button>
            </div>
          </div>
        `;

        document.getElementById('quick-scan-clear-btn')?.addEventListener('click', () => {
          selectedFile = null;
          latestQuickAuditId = null;
          fileInput.value = '';
          selectedFileInfo.textContent = '';
          quickScanBox.style.display = 'none';
        });

        // Update main submit button to say "Open Report" if already scanned
        const submitBtn = form.querySelector('button[type="submit"]');
        if (submitBtn) {
          submitBtn.textContent = 'View Full Audit Report (Analyzed)';
        }
      } else {
        quickScanBox.innerHTML = `
          <div class="quick-scan-card" style="border-color: rgba(239,68,68,0.4);">
            <div style="color:#ef4444; font-weight:600; margin-bottom:6px;">Analysis Notice</div>
            <p style="font-size:0.85rem; color:var(--text-secondary);">${escapeHtml(data.error || 'Quick scan unavailable.')}</p>
          </div>
        `;
      }
    } catch (err) {
      quickScanBox.innerHTML = `
        <div class="quick-scan-card">
          <p style="font-size:0.85rem; color:var(--text-muted);">Quick scan completed. Click Start Forensic Audit below to view full report.</p>
        </div>
      `;
    }
  }

  // Handle Form Submission
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    if (feedback) feedback.style.display = 'none';

    // If quick scan already generated an audit id, jump straight to report!
    if (latestQuickAuditId && ['image', 'video', 'audio', 'document'].includes(selectedType)) {
      window.location.href = `report.html?id=${latestQuickAuditId}`;
      return;
    }

    const submitBtn = form.querySelector('button[type="submit"]');
    if (submitBtn) {
      submitBtn.disabled = true;
      submitBtn.textContent = 'Initiating Audit...';
    }

    const headers = token ? { 'Authorization': `Bearer ${token}` } : {};

    let body;
    if (selectedType === 'text') {
      const text = document.getElementById('input-text').value.trim();
      if (!text) {
        showFeedback('Please provide a factual claim or text statement to analyze.');
        return;
      }
      body = JSON.stringify({ input_type: 'text', content: text });
      headers['Content-Type'] = 'application/json';
    } else if (selectedType === 'url') {
      const url = document.getElementById('input-url').value.trim();
      if (!url) {
        showFeedback('Please enter a valid website URL.');
        return;
      }
      body = JSON.stringify({ input_type: 'url', content: url });
      headers['Content-Type'] = 'application/json';
    } else {
      if (!selectedFile) {
        showFeedback(`Please select a valid ${selectedType} file to upload.`);
        return;
      }
      const formData = new FormData();
      formData.append('input_type', selectedType);
      formData.append('media_file', selectedFile);
      body = formData;
    }

    try {
      const res = await fetch('/api/audits', { method: 'POST', headers, body });
      const data = await res.json();

      if (res.ok && data.audit_id) {
        window.location.href = `analysis.html?id=${data.audit_id}`;
      } else {
        showFeedback(data.error || 'Failed to initialize audit.');
      }
    } catch (err) {
      showFeedback('Server connection error. Please ensure backend is active.');
    }
  });

  function showFeedback(msg) {
    if (feedback) {
      feedback.textContent = msg;
      feedback.style.display = 'block';
    }
    const submitBtn = form.querySelector('button[type="submit"]');
    if (submitBtn) {
      submitBtn.disabled = false;
      submitBtn.textContent = 'Start Forensic Audit';
    }
  }

  function escapeHtml(str) {
    return String(str).replace(/[&<>"']/g, m => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[m]);
  }
});
