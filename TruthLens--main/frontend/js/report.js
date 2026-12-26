// report.js - Loads and displays the completed audit report
document.addEventListener('DOMContentLoaded', async () => {
  const params = new URLSearchParams(window.location.search);
  const auditId = params.get('id');
  const token = localStorage.getItem('truthlens_token');
  if (!token) {
    window.location.href = `login.html?redirect=${encodeURIComponent(window.location.pathname + window.location.search)}`;
    return;
  }

  const reportIdEl = document.getElementById('report-id');
  const reportDateEl = document.getElementById('report-date');
  const reportContentEl = document.getElementById('report-submitted-content');
  const verdictLabelEl = document.getElementById('verdict-label');
  const explanationEl = document.getElementById('report-explanation');
  const evidenceListEl = document.getElementById('evidence-list');
  const mediaContentEl = document.getElementById('media-analysis-content');
  const downloadPdfBtn = document.getElementById('download-pdf-btn');

  if (!auditId) {
    if (explanationEl) explanationEl.textContent = 'Invalid or missing audit reference.';
    return;
  }

  if (downloadPdfBtn) {
    downloadPdfBtn.addEventListener('click', () => {
      window.print();
    });
  }

  try {
    const res = await fetch(`/api/audits/${auditId}`, {
      headers: { 'Authorization': `Bearer ${token}` }
    });
    if (res.ok) {
      const data = await res.json();
      const audit = data.audit || {};

      if (reportIdEl) reportIdEl.textContent = `Audit Reference: #${audit._id || auditId}`;
      if (reportDateEl) reportDateEl.textContent = `Date: ${new Date(audit.created_at || Date.now()).toLocaleString()}`;
      if (reportContentEl) {
        if (audit.input_type === 'image') {
          reportContentEl.textContent = `Uploaded Image File: ${audit.title || 'image file'}`;
        } else if (audit.input_type === 'document') {
          reportContentEl.textContent = `Uploaded Document File: ${audit.title || 'document'}`;
        } else {
          reportContentEl.textContent = audit.original_text || audit.original_url || audit.title || 'Investigation';
        }
      }

      const verdict = audit.fact_verification?.verdict || 'UNVERIFIED';
      if (verdictLabelEl) {
        verdictLabelEl.textContent = verdict;
        verdictLabelEl.style.color = getVerdictColor(verdict);
      }

      const confEl = document.getElementById('confidence-indicator');
      if (confEl && audit.fact_verification?.confidence) {
        confEl.innerHTML = `Confidence: <strong>${Math.round(audit.fact_verification.confidence * 100)}%</strong>`;
      }

      if (explanationEl) {
        explanationEl.textContent = audit.fact_verification?.explanation || 'Comprehensive evidence verification completed.';
      }

      // Limitations
      const limitationsEl = document.getElementById('report-limitations');
      const factLimits = audit.fact_verification?.limitations || [];
      if (limitationsEl && factLimits.length > 0) {
        limitationsEl.innerHTML = `
          <div style="background: rgba(245,158,11,0.08); border: 1px solid rgba(245,158,11,0.28); border-radius: 8px; padding: 10px 14px; font-size: 0.85rem; color: var(--text-secondary);">
            <strong style="color:#F59E0B;">Verification Limitations:</strong>
            <ul style="margin: 6px 0 0 18px; padding: 0;">
              ${factLimits.map(l => `<li>${escapeHtml(l)}</li>`).join('')}
            </ul>
          </div>
        `;
      }

      // Extracted Claims
      const claimsListEl = document.getElementById('claims-list');
      const claims = audit.extracted_claims || [];
      if (claimsListEl) {
        if (claims.length > 0) {
          claimsListEl.innerHTML = claims.map((c, idx) => `
            <div style="margin-bottom: 10px; background: rgba(255,255,255,0.03); border: 1px solid var(--border-color); padding: 12px 14px; border-radius: var(--radius-md);">
              <div style="font-size: 0.92rem; color: var(--text-main); font-weight: 500;">
                ${idx + 1}. ${escapeHtml(c.claim || '')}
              </div>
              ${(c.keywords && c.keywords.length) ? `<div style="margin-top: 6px; font-size: 0.78rem; color: var(--text-muted);">Keywords: ${c.keywords.map(k => escapeHtml(k)).join(', ')}</div>` : ''}
            </div>
          `).join('');
        } else {
          claimsListEl.innerHTML = `<p style="color: var(--text-muted);">No individual claims extracted.</p>`;
        }
      }

      // Evidence list
      const evidence = audit.source_evidence || [];
      if (evidenceListEl) {
        if (evidence.length > 0) {
          evidenceListEl.innerHTML = evidence.map(e => {
            const hasExternalUrl = e.source_url && e.source_url.startsWith('http');
            const sourceHeader = hasExternalUrl
              ? `<a href="${escapeHtml(e.source_url)}" target="_blank" rel="noopener noreferrer" style="font-weight:600; color:var(--accent-primary);">${escapeHtml(e.source_name || 'Verified Source')} ↗</a>`
              : `<span style="font-weight:600; color:var(--accent-primary);">${escapeHtml(e.source_name || 'Verified Source')}</span>`;

            const badgeBg = e.relationship_to_claim === 'contradicts'
              ? 'rgba(239,68,68,0.2)'
              : (e.relationship_to_claim === 'supports' ? 'rgba(34,197,94,0.2)' : 'rgba(56,189,248,0.18)');
            const badgeColor = e.relationship_to_claim === 'contradicts'
              ? '#ef4444'
              : (e.relationship_to_claim === 'supports' ? '#22c55e' : '#38bdf8');

            return `
              <div class="evidence-card" style="margin-bottom: 12px; background: rgba(255,255,255,0.03); border: 1px solid var(--border-color); padding: 14px; border-radius: var(--radius-md);">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom: 8px; gap: 10px;">
                  ${sourceHeader}
                  <span style="font-size:0.75rem; text-transform:uppercase; padding: 2px 8px; border-radius: 4px; background: ${badgeBg}; color: ${badgeColor}; white-space: nowrap;">
                    ${escapeHtml(e.relationship_to_claim || 'Reference')}
                  </span>
                </div>
                <p style="font-size:0.9rem; color:var(--text-secondary); line-height: 1.5;">
                  "${escapeHtml(e.excerpt || 'Refer to inspection log.')}"
                </p>
              </div>
            `;
          }).join('');
        } else {
          evidenceListEl.innerHTML = `<p style="color: var(--text-muted);">No external citations linked yet.</p>`;
        }
      }

      // Media & Document Forensics Card
      if (mediaContentEl) {
        if (audit.media_analysis) {
          const ma = audit.media_analysis;
          const prov = audit.provenance || {};
          const isDoc = (audit.input_type === 'document' || ma.media_type === 'document');
          const isVideo = (audit.input_type === 'video' || ma.media_type === 'video');
          const harm = ma.harmful_content || {};
          const isVerified = ma.verdict === 'VERIFIED' || ma.classification === 'No strong manipulation indicators detected';
          const classColor = isVerified ? '#22C55E' : ((harm.detected || ma.classification?.includes('AI-generated') || ma.verdict === 'UNVERIFIED') ? '#EF4444' : '#F59E0B');

          let mediaHtml = '';

          // Harmful content alert banner for documents
          if (isDoc && harm.detected) {
            mediaHtml += `
              <div style="background: rgba(239,68,68,0.14); border: 1px solid rgba(239,68,68,0.5); border-radius: 10px; padding: 14px 16px; margin-bottom: 18px;">
                <div style="font-weight: 800; color: #EF4444; font-size: 1rem; margin-bottom: 6px;">
                  🚨 HARMFUL / UNSAFE CONTENT DETECTED — VERDICT: UNVERIFIED
                </div>
                <div style="font-size: 0.85rem; color: #FCA5A5; margin-bottom: 6px;">
                  <strong>Detected Categories:</strong> ${escapeHtml((harm.categories || []).join(', ') || 'Unsafe Content')}
                </div>
                <ul style="margin: 0; padding-left: 18px; color: #FECACA; font-size: 0.85rem; line-height: 1.5;">
                  ${(harm.details || []).map(d => `<li>${escapeHtml(d)}</li>`).join('')}
                </ul>
              </div>
            `;
          } else if (isDoc) {
            mediaHtml += `
              <div style="background: rgba(34,197,94,0.1); border: 1px solid rgba(34,197,94,0.3); border-radius: 10px; padding: 10px 14px; margin-bottom: 18px; font-size: 0.88rem; color: #86EFAC;">
                🛡️ <strong>Content Safety Scan Passed:</strong> No harmful content, malicious payloads, scripts, macros, or unsafe patterns detected inside this document.
              </div>
            `;
          }

          mediaHtml += `<div style="display: flex; gap: 20px; flex-wrap: wrap; margin-bottom: 20px; align-items: flex-start;">`;

          if (audit.media_url && !isDoc && !isVideo && (audit.input_type === 'image' || ma.media_type === 'image')) {
            mediaHtml += `
              <div style="flex: 0 0 220px; max-width: 260px;">
                <img src="${escapeHtml(audit.media_url)}" alt="Audit target"
                     style="width: 100%; border-radius: 8px; border: 1px solid var(--border-color); object-fit: cover; max-height: 200px;">
                <div style="font-size: 0.75rem; color: var(--text-muted); text-align: center; margin-top: 6px;">
                  ${escapeHtml(ma.filename || 'Target Image')}
                </div>
              </div>
            `;
          } else if (isVideo) {
            mediaHtml += `
              <div style="flex: 0 0 180px; background: rgba(56,189,248,0.06); border: 1px solid rgba(56,189,248,0.25); border-radius: 10px; padding: 18px; text-align: center;">
                <div style="font-size: 2.5rem; margin-bottom: 6px;">🎬</div>
                <div style="font-weight: 700; font-size: 0.9rem; color: var(--text-main); word-break: break-word;">
                  ${escapeHtml(ma.filename || 'Video')}
                </div>
                <div style="font-size: 0.75rem; color: var(--accent-primary); margin-top: 4px;">
                  ${ma.frames_analyzed ? `${ma.frames_analyzed} Keyframes Analyzed` : 'Container &amp; Provenance Scan'}
                </div>
              </div>
            `;
          } else if (isDoc) {
            mediaHtml += `
              <div style="flex: 0 0 180px; background: rgba(56,189,248,0.06); border: 1px solid rgba(56,189,248,0.25); border-radius: 10px; padding: 18px; text-align: center;">
                <div style="font-size: 2.5rem; margin-bottom: 6px;">📄</div>
                <div style="font-weight: 700; font-size: 0.9rem; color: var(--text-main); word-break: break-word;">
                  ${escapeHtml(ma.filename || 'Document')}
                </div>
                <div style="font-size: 0.75rem; color: var(--accent-primary); margin-top: 4px;">
                  ${escapeHtml(ma.document_category || ma.format || 'Document')}
                </div>
                ${audit.media_url ? `<a href="${escapeHtml(audit.media_url)}" target="_blank" class="btn btn-outline btn-sm" style="margin-top: 10px; font-size: 0.75rem;">Open File ↗</a>` : ''}
              </div>
            `;
          }

          mediaHtml += `
              <div style="flex: 1; min-width: 250px;">
                <div style="margin-bottom: 12px;">
                  <span style="font-size: 0.85rem; color: var(--text-muted); text-transform: uppercase;">Classification:</span>
                  <div style="font-size: 1.2rem; font-weight: 700; color: ${classColor}; margin-top: 2px;">
                    ${escapeHtml(ma.classification || 'Completed')}
                  </div>
                </div>

                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 10px; margin-bottom: 16px;">
                  <div style="background: rgba(255,255,255,0.03); padding: 8px 12px; border-radius: 6px;">
                    <div style="font-size: 0.75rem; color: var(--text-muted);">Format</div>
                    <div style="font-weight: 600; font-size: 0.9rem;">${escapeHtml(ma.format || 'File')}</div>
                  </div>
                  ${isDoc ? `
                  <div style="background: rgba(255,255,255,0.03); padding: 8px 12px; border-radius: 6px;">
                    <div style="font-size: 0.75rem; color: var(--text-muted);">Pages</div>
                    <div style="font-weight: 600; font-size: 0.9rem;">${ma.page_count || 1}</div>
                  </div>
                  <div style="background: rgba(255,255,255,0.03); padding: 8px 12px; border-radius: 6px;">
                    <div style="font-size: 0.75rem; color: var(--text-muted);">Word Count</div>
                    <div style="font-weight: 600; font-size: 0.9rem;">${ma.word_count ?? 0}</div>
                  </div>
                  ` : `
                  <div style="background: rgba(255,255,255,0.03); padding: 8px 12px; border-radius: 6px;">
                    <div style="font-size: 0.75rem; color: var(--text-muted);">Resolution</div>
                    <div style="font-weight: 600; font-size: 0.9rem;">${escapeHtml(ma.resolution || 'N/A')}</div>
                  </div>
                  `}
                  <div style="background: rgba(255,255,255,0.03); padding: 8px 12px; border-radius: 6px;">
                    <div style="font-size: 0.75rem; color: var(--text-muted);">File Size</div>
                    <div style="font-weight: 600; font-size: 0.9rem;">${ma.file_size_kb ? ma.file_size_kb + ' KB' : 'N/A'}</div>
                  </div>
                </div>
          `;

          if (isDoc && ma.content_summary) {
            mediaHtml += `
              <div style="background: rgba(255,255,255,0.03); border: 1px solid var(--border-color); padding: 12px 14px; border-radius: 8px; margin-bottom: 14px;">
                <div style="font-size: 0.8rem; font-weight: 600; color: var(--accent-primary); margin-bottom: 4px;">
                  Document Content Analysis (What's Inside)
                </div>
                <div style="font-size: 0.88rem; color: var(--text-main); line-height: 1.5;">
                  ${escapeHtml(ma.content_summary)}
                </div>
              </div>
            `;
          }

          const cam = ma.camera_provenance || {};
          if (cam.make || cam.model) {
            mediaHtml += `
              <div style="background: rgba(56,189,248,0.05); border: 1px solid rgba(56,189,248,0.2); padding: 10px 14px; border-radius: 8px; margin-bottom: 16px;">
                <div style="font-size: 0.8rem; font-weight: 600; color: var(--accent-primary); margin-bottom: 4px;">
                  Hardware Capture Provenance (EXIF)
                </div>
                <div style="font-size: 0.9rem; color: var(--text-main);">
                  Camera: <strong>${escapeHtml(cam.make || '')} ${escapeHtml(cam.model || '')}</strong>
                </div>
                ${cam.date_taken ? `<div style="font-size: 0.8rem; color: var(--text-secondary); margin-top: 2px;">Timestamp: ${escapeHtml(cam.date_taken)}</div>` : ''}
              </div>
            `;
          }

          const srcOrigin = ma.source_origin || {};
          if (srcOrigin.source_place) {
            mediaHtml += `
              <div style="background: rgba(56,189,248,0.05); border: 1px solid rgba(56,189,248,0.2); padding: 10px 14px; border-radius: 8px; margin-bottom: 16px;">
                <div style="font-size: 0.8rem; font-weight: 600; color: var(--accent-primary); margin-bottom: 4px;">
                  Source &amp; Origin Place
                </div>
                <div style="font-size: 0.9rem; color: var(--text-main);">
                  Source: <strong>${escapeHtml(srcOrigin.source_place)}</strong>
                </div>
                <div style="font-size: 0.8rem; color: var(--text-secondary); margin-top: 2px;">
                  Embedded Location: ${escapeHtml(srcOrigin.location || 'Not embedded in video container')}
                </div>
                ${srcOrigin.creation_time ? `<div style="font-size: 0.8rem; color: var(--text-secondary); margin-top: 2px;">Recorded / Created: ${escapeHtml(srcOrigin.creation_time)}</div>` : ''}
              </div>
            `;
          }

          mediaHtml += `</div></div>`;

          if (isDoc && ma.extracted_snippet) {
            mediaHtml += `
              <div style="margin-bottom: 18px;">
                <h4 style="font-size: 0.9rem; margin-bottom: 8px; color: var(--text-main);">Extracted Document Text Preview</h4>
                <pre style="white-space: pre-wrap; word-break: break-word; background: rgba(0,0,0,0.25); border: 1px solid var(--border-color); border-radius: 8px; padding: 12px; font-size: 0.82rem; color: var(--text-secondary); max-height: 220px; overflow-y: auto; font-family: inherit;">${escapeHtml(ma.extracted_snippet)}</pre>
              </div>
            `;
          }

          if (ma.indicators && ma.indicators.length > 0) {
            mediaHtml += `
              <h4 style="font-size: 0.95rem; margin-bottom: 10px; color: var(--text-main);">Forensic Indicators Evaluated</h4>
              <div style="display: flex; flex-direction: column; gap: 8px;">
                ${ma.indicators.map(ind => `
                  <div style="display: flex; align-items: flex-start; gap: 10px; font-size: 0.85rem; background: rgba(255,255,255,0.02); padding: 8px 12px; border-radius: 6px;">
                    <span style="color: ${ind.status === 'danger' ? '#EF4444' : '#38BDF8'}; font-weight: bold;">•</span>
                    <span style="color: ${ind.status === 'danger' ? '#FCA5A5' : 'var(--text-secondary)'};">${escapeHtml(ind.description)}</span>
                  </div>
                `).join('')}
              </div>
            `;
          }

          if (ma.limitations && ma.limitations.length > 0) {
            mediaHtml += `
              <div style="margin-top: 12px; font-size: 0.8rem; color: var(--text-muted);">
                <strong>Limitations:</strong> ${ma.limitations.map(l => escapeHtml(l)).join(' ')}
              </div>
            `;
          }

          mediaHtml += `
            <div style="margin-top: 14px; padding-top: 12px; border-top: 1px solid rgba(255,255,255,0.06); font-size: 0.8rem; color: var(--text-muted); display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px;">
              <span>${isDoc ? 'Document Safety &amp; Metadata Inspected' : `C2PA Content Credentials: <strong>${prov.c2pa_detected ? 'Verified Attached' : 'None Detected (Standard Web Media)'}</strong>`}</span>
              <span>Model: ${escapeHtml(ma.model?.name || 'TruthLens Forensic Engine')}</span>
            </div>
          `;

          mediaContentEl.innerHTML = mediaHtml;
        } else if (audit.provenance && audit.provenance.author) {
          const p = audit.provenance;
          mediaContentEl.innerHTML = `
            <div style="display:flex; gap:16px; align-items:center; flex-wrap:wrap;">
              ${p.thumbnail_url ? `<img src="${escapeHtml(p.thumbnail_url)}" alt="Thumbnail" style="width:160px; border-radius:8px; border:1px solid var(--border-color);">` : ''}
              <div>
                <div style="font-weight:600; color:var(--text-main); margin-bottom:4px;">${escapeHtml(p.title || '')}</div>
                <div style="font-size:0.9rem; color:var(--text-secondary);">Publisher: <a href="${escapeHtml(p.author_url || '#')}" target="_blank">${escapeHtml(p.author)} ↗</a></div>
              </div>
            </div>
          `;
        } else {
          mediaContentEl.innerHTML = `<p style="color: var(--text-muted);">No uploaded media attached to this claim.</p>`;
        }
      }
    }
  } catch (err) {
    if (explanationEl) explanationEl.textContent = 'Failed to load report from server.';
  }

  function getVerdictColor(v) {
    if (v === 'VERIFIED' || v === 'MOSTLY TRUE') return '#22C55E';
    if (v === 'FALSE') return '#EF4444';
    if (v === 'MISLEADING' || v === 'PARTIALLY TRUE') return '#F59E0B';
    if (v === 'UNVERIFIED') return '#EF4444';
    return '#9CA3AF';
  }

  function escapeHtml(str) {
    return String(str).replace(/[&<>"']/g, m => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[m]);
  }
});
