/* ============================================================================
   THE GERMAN DIGITAL TWIN ECOSYSTEM — v2.0 (DEC 2026)
   Interactive Technical Architecture Explorer · Offline file:// & HTTP Ready
   Zero external runtime dependencies · Reads window.ECOSYSTEM_DATA
   ============================================================================ */
(function () {
  'use strict';

  const DATA = window.ECOSYSTEM_DATA;
  if (!DATA || !Array.isArray(DATA.entities)) {
    const err = document.getElementById('data-error-banner');
    if (err) err.hidden = false;
    return;
  }

  // Optional progressive Google Fonts enhancement strictly on live HTTPS origins
  // so offline file:// and local HTTP servers generate zero failed network requests.
  if (window.location.protocol === 'https:' && navigator.onLine !== false) {
    const fontLink = document.createElement('link');
    fontLink.rel = 'stylesheet';
    fontLink.href =
      'https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700&family=IBM+Plex+Mono:wght@400;500;600;700&family=IBM+Plex+Sans:wght@400;500;600;700&display=swap';
    fontLink.onerror = function () { fontLink.remove(); };
    document.head.appendChild(fontLink);
  }

  // ==========================================================================
  // INDEXED LOOKUPS (100% derived from ECOSYSTEM_DATA — zero hardcoded [N])
  // ==========================================================================
  const entitiesById = new Map(DATA.entities.map(e => [e.id, e]));
  const standardsById = new Map(DATA.standards.map(s => [s.id, s]));
  const submodelsById = new Map(DATA.submodels.map(s => [s.id, s]));
  const toolsById = new Map(DATA.tools.map(t => [t.id, t]));
  const feedbackById = new Map(DATA.feedback_items.map(f => [f.id, f]));
  const citationsByKey = new Map(DATA.citations.map(c => [c.key, c]));
  const citationsByIndex = new Map(DATA.citations.map(c => [c.index, c]));
  const layersById = new Map(DATA.layers.map(l => [l.id, l]));
  const districtsById = new Map(DATA.districts.map(d => [d.id, d]));

  const edgesOutByEntity = new Map();
  const edgesInByEntity = new Map();
  for (const edge of DATA.edges) {
    if (!edgesOutByEntity.has(edge.source)) edgesOutByEntity.set(edge.source, []);
    edgesOutByEntity.get(edge.source).push(edge);
    if (!edgesInByEntity.has(edge.target)) edgesInByEntity.set(edge.target, []);
    edgesInByEntity.get(edge.target).push(edge);
  }

  function entityEdgeCount(id) {
    return (edgesOutByEntity.get(id)?.length || 0) + (edgesInByEntity.get(id)?.length || 0);
  }

  function citeIdx(key) {
    return DATA.citation_index_map[key] || citationsByKey.get(key)?.index || null;
  }

  function citeChipsFromKeys(keys) {
    return (keys || [])
      .map(k => citeIdx(k))
      .filter(Boolean)
      .sort((a, b) => a - b)
      .map(n => `<button type="button" class="cite-chip" data-jump-cite="${n}" title="View citation [${n}]">[${n}]</button>`)
      .join('');
  }

  function citeChipsFromIndices(indices, maxCount) {
    const uniq = [...new Set((indices || []).filter(Boolean))].sort((a, b) => a - b);
    const shown = maxCount ? uniq.slice(0, maxCount) : uniq;
    const extra = maxCount && uniq.length > maxCount ? `<span class="cite-chip-demo">+${uniq.length - maxCount}</span>` : '';
    return shown
      .map(n => `<button type="button" class="cite-chip" data-jump-cite="${n}" title="View citation [${n}]">[${n}]</button>`)
      .join('') + extra;
  }

  // Semantic colors mapped to CSS custom properties
  const DISTRICT_COLORS = {
    'policy-strategy': 'var(--c-bedrock)',
    'eu-regulation': 'var(--c-eu-gold)',
    'international-standards': 'var(--c-bedrock)',
    'semantic-foundations': 'var(--c-semantic)',
    'core-hub': 'var(--c-core)',
    'industry-associations': 'var(--c-core)',
    'transport-bridge': 'var(--c-dataspace)',
    'dataspace-building-blocks': 'var(--c-dataspace)',
    'manufacturing-x-dataspaces': 'var(--c-dataspace)',
    'sibling-dataspaces': 'var(--c-core)',
    'academia-research': 'var(--c-research)',
    'testbeds-networks': 'var(--c-testbed)',
    'ot-adopters': 'var(--c-ot)',
    'it-enablers': 'var(--c-it)',
    'consultants-integrators': 'var(--c-consult)',
    'cross-cutting': 'var(--c-oss)'
  };

  const DELTA_LABELS = {
    renamed: { short: 'REN', full: 'Renamed' },
    split_or_divested: { short: 'DIV', full: 'Split / Divested' },
    updated: { short: 'UPD', full: 'Updated' },
    contextualized: { short: 'CTX', full: 'Contextualized' },
    added: { short: 'NEW', full: 'Added in v2' },
    retained: { short: 'RET', full: 'Retained' }
  };

  const MATURITY_LABELS = {
    production: 'Live Production',
    'pilot-lighthouse': 'Pilot / Lighthouse',
    'funded-consortium': 'Funded Consortium',
    completed: 'Completed Phase',
    'standard-published': 'Published Spec',
    active: 'Active OSS',
    archived: 'Archived'
  };

  const TIER_LABELS = {
    'primary-official': 'Primary Official',
    'standards-body': 'Standards Body',
    'industry-consortium': 'Industry Consortium',
    'open-source-repo': 'Open-Source Repo',
    'community-post': 'Community Post'
  };

  const DOMAIN_LABELS = {
    'identification-documentation': 'Identification & Docs',
    'engineering-technical': 'Engineering & Technical',
    'asset-structure-interfaces': 'Structure & Interfaces',
    'sustainability-esg': 'Sustainability & ESG',
    'operations-maintenance': 'Operations & Maintenance',
    'software-ai': 'Software & AI',
    'commercial-supply-chain': 'Commercial & Supply Chain',
    'safety-compliance': 'Safety & Compliance'
  };

  const PHASE_LABELS = {
    'cross-lifecycle': 'Cross-Lifecycle',
    'design-engineering': 'Design / Engineering',
    'procurement-sales': 'Procurement / Sales',
    'manufacturing-production': 'Manufacturing / Batch',
    'commissioning-integration': 'Commissioning',
    'operations-maintenance': 'Operations & Maint.',
    'service-repair': 'Service & Repair',
    'end-of-life-recycling': 'End-of-Life / Circular'
  };

  const STD_CAT_LABELS = {
    'eu-regulation': 'EU Regulation',
    'european-standard': 'European EN (JTC 24)',
    'international-standard': 'IEC / ISO Standard',
    'idta-specification': 'IDTA AAS v3.2 Spec',
    'dataspace-specification': 'Dataspace Spec',
    'semantic-standard': 'Semantic Standard',
    'transport-protocol': 'OPC UA / Transport',
    'national-standard': 'DIN / DKE Standard',
    'industry-specification': 'Industry specification',
    'technical-report': 'Technical Report'
  };

  // ==========================================================================
  // APPLICATION STATE
  // ==========================================================================
  const state = {
    view: 'atlas',
    theme: 'dark',
    // Atlas controls
    atlasMode: 'poster', // 'poster' | 'full'
    expandedDistricts: new Set(),
    filterV1: 'all',
    filterMaturity: 'all',
    filterDualRole: false,
    filterFeedback: false,
    redThreadStep: 0, // 0 = off, 1..4
    lockedEntityId: null,
    hoveredEntityId: null,
    // AAS View controls
    mmMode: 'v32', // 'v32' | 'v1'
    mmSelectedBlock: 'environment',
    smSearch: '',
    smDomain: 'all',
    smDpp: 'all',
    smPhase: 'all',
    stdSearch: '',
    stdCat: 'all',
    aasSubTab: 'submodels', // 'submodels' | 'standards'
    // OSS Toolkit controls
    toolLang: 'all',
    toolLicense: 'all',
    toolMaturity: 'all',
    // Lifecycle controls
    lcPhase: 'type', // 'type' | 'batch' | 'instance' | 'circular'
    lcPaused: false,
    // Dataspace Matrix controls
    dsDistrict: 'all',
    dsLayout: 'matrix', // 'matrix' | 'table'
    // Diff View controls
    diffStatus: 'changed',
    fbStatus: 'all',
    // Citations View controls
    citSearch: '',
    citTier: 'all',
    citType: 'all',
    citSort: 'index',
    highlightedCitation: null,
    // Drawer stack
    drawerHistory: [],
    drawerCurrent: null,
    // Search modal
    searchOpen: false,
    searchScope: 'all',
    searchQuery: '',
    searchActiveIdx: 0,
    searchResults: []
  };

  // ==========================================================================
  // UTILITIES (XSS-safe escaping, offline-safe storage, clipboard, downloads)
  // ==========================================================================
  function esc(val) {
    if (val === null || val === undefined) return '';
    return String(val)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function safeUrl(url) {
    if (!url || typeof url !== 'string') return '#';
    return /^https?:\/\//i.test(url.trim()) ? url.trim() : '#';
  }

  function storageGet(key) {
    try { return window.localStorage.getItem(key); } catch (_) { return null; }
  }
  function storageSet(key, value) {
    try { window.localStorage.setItem(key, value); } catch (_) {}
  }

  function showToast(msg) {
    const region = document.getElementById('toast-region');
    if (!region) return;
    const el = document.createElement('div');
    el.className = 'toast';
    el.textContent = msg;
    region.appendChild(el);
    window.setTimeout(() => {
      el.style.opacity = '0';
      el.style.transform = 'translateY(6px)';
      el.style.transition = 'opacity 0.2s ease, transform 0.2s ease';
      window.setTimeout(() => el.remove(), 220);
    }, 2200);
  }

  function copyText(text, label) {
    const fallbackCopy = () => {
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      try {
        const copied = document.execCommand('copy');
        showToast(copied ? label || 'Copied to clipboard' : 'Copy failed — select manually');
      } catch (_) {
        showToast('Copy failed — select manually');
      }
      ta.remove();
    };
    if (navigator.clipboard && navigator.clipboard.writeText && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(
        () => showToast(label || 'Copied to clipboard'),
        fallbackCopy
      );
    } else {
      fallbackCopy();
    }
  }

  function downloadFile(filename, content, mime) {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    showToast(`Downloaded ${filename}`);
  }

  // Citation Formatters (BibTeX, APA 7, IEEE)
  function texEscape(str) {
    return String(str || '')
      .replace(/\\/g, '\\textbackslash{}')
      .replace(/&/g, '\\&')
      .replace(/%/g, '\\%')
      .replace(/#/g, '\\#')
      .replace(/_/g, '\\_');
  }

  function formatBibTeX(c) {
    const author = c.is_organizational_author
      ? `{{${texEscape(c.authors_or_org)}}}`
      : `{${texEscape(c.authors_or_org)}}`;
    const lines = [
      `@misc{${c.key},`,
      `  author        = ${author},`,
      `  title         = {{${texEscape(c.title)}}},`,
      `  year          = {${c.year || 2026}},`
    ];
    if (c.container_title) {
      lines.push(`  publisher     = {{${texEscape(c.container_title)}}},`);
    }
    if (c.version) {
      lines.push(`  version       = {${texEscape(c.version)}},`);
    }
    lines.push(`  howpublished  = {\\url{${c.url}}},`);
    lines.push(`  url           = {${c.url}},`);
    lines.push(`  urldate       = {${c.date_accessed || DATA.meta.last_updated}},`);
    const noteParts = [`Ref [${c.index}]`];
    if (c.standard_id) noteParts.push(`ID: ${texEscape(c.standard_id)}`);
    noteParts.push(`Accessed: ${c.date_accessed || DATA.meta.last_updated}`);
    lines.push(`  note          = {${noteParts.join('; ')}}`);
    lines.push('}');
    return lines.join('\n');
  }

  function formatAPA(c) {
    const ver = c.version ? ` (Version ${c.version})` : '';
    const std = c.standard_id ? ` [${c.standard_id}]` : '';
    const date = c.publication_date || c.year || 'n.d.';
    return `${c.authors_or_org}. (${date}). ${c.title}${ver}${std}. Retrieved ${c.date_accessed || DATA.meta.last_updated}, from ${c.url}`;
  }

  function formatIEEE(c) {
    const ver = c.version ? `, v${c.version}` : '';
    const yr = c.publication_date || c.year || '2026';
    return `[${c.index}] ${c.authors_or_org}, "${c.title}${ver}," ${yr}. [Online]. Available: ${c.url} (accessed ${c.date_accessed || DATA.meta.last_updated}).`;
  }

  function buildFullBibTeX() {
    const header = [
      '% =============================================================================',
      '% German Digital Twin Ecosystem — Canonical Bibliography (BibTeX)',
      `% Dataset version : ${DATA.meta.dataset_version}`,
      `% Last updated    : ${DATA.meta.last_updated}`,
      `% Total entries   : ${DATA.citations.length}`,
      '% Exported client-side from viz/index.html (window.ECOSYSTEM_DATA).',
      '% =============================================================================',
      ''
    ].join('\n');
    return header + DATA.citations.map(formatBibTeX).join('\n\n') + '\n';
  }

  function buildCitationsCSV() {
    const cols = ['index', 'key', 'type', 'source_tier', 'authors_or_org', 'title', 'year', 'standard_id', 'version', 'date_accessed', 'url', 'verified'];
    const q = v => `"${String(v ?? '').replace(/"/g, '""')}"`;
    const rows = [cols.join(',')];
    for (const c of DATA.citations) {
      rows.push(cols.map(k => q(c[k])).join(','));
    }
    return rows.join('\n') + '\n';
  }

  function commentIds(finding) {
    return finding.source_comment_ids?.length ? finding.source_comment_ids : [finding.source_comment_id];
  }

  function extractFunding(entity) {
    const blob = [entity.tagline, entity.role_summary, ...(entity.key_contributions || [])].join(' ');
    const m = blob.match(/(~?€\s?\d+(?:[.,–-]\d+)*\s?(?:M|B|million|billion|k)?)/i);
    return m ? m[1].replace(/\s+/g, '') : null;
  }

  function extractEndDate(entity) {
    const blob = [entity.tagline, entity.v1_note, entity.role_summary].filter(Boolean).join(' ');
    const m = blob.match(/(?:ended|completed)\s+([A-Z][a-z]{2,8}\s+202\d|202\d(?:-\d{2})?)/i);
    return m ? m[1] : null;
  }

  // ==========================================================================
  // THEME & VIEW NAVIGATION
  // ==========================================================================
  function applyTheme(theme) {
    state.theme = theme === 'light' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', state.theme);
    const lbl = document.getElementById('theme-toggle-label');
    const btn = document.getElementById('theme-toggle');
    if (lbl) lbl.textContent = state.theme === 'dark' ? 'Paper' : 'Obsidian';
    if (btn) {
      btn.setAttribute(
        'aria-label',
        state.theme === 'dark'
          ? 'Switch to Light Paper Monograph theme'
          : 'Switch to Dark Obsidian Blueprint theme'
      );
    }
    storageSet('dt-atlas-theme', state.theme);
    if (state.view === 'atlas') scheduleEdgeRedraw();
  }

  const VIEW_ORDER = ['atlas', 'aas', 'toolkit', 'lifecycle', 'dataspaces', 'diff', 'citations'];
  const renderedViews = new Set();

  function switchView(viewName, opts) {
    if (!VIEW_ORDER.includes(viewName)) return;
    state.view = viewName;

    document.querySelectorAll('.nav-tab').forEach(tab => {
      const active = tab.dataset.view === viewName;
      tab.classList.toggle('is-active', active);
      tab.setAttribute('aria-selected', String(active));
    });
    document.querySelectorAll('.view-section').forEach(sec => {
      const active = sec.id === `view-${viewName}`;
      sec.hidden = !active;
      sec.classList.toggle('is-active', active);
    });

    renderCurrentView(opts?.forceRender);
    if (!opts?.keepScroll) {
      window.scrollTo({ top: 0, behavior: 'instant' });
    }
    if (viewName === 'atlas') {
      scheduleEdgeRedraw();
    }
  }

  function renderCurrentView(force) {
    const v = state.view;
    if (v === 'atlas') {
      if (force || !renderedViews.has(v)) {
        renderAtlas();
        renderedViews.add(v);
      }
    } else if (v === 'aas') {
      renderAASView();
      renderedViews.add(v);
    } else if (v === 'toolkit') {
      renderToolkitView();
      renderedViews.add(v);
    } else if (v === 'lifecycle') {
      renderLifecycleView();
      renderedViews.add(v);
    } else if (v === 'dataspaces') {
      renderDataspacesView();
      renderedViews.add(v);
    } else if (v === 'diff') {
      renderDiffView();
      renderedViews.add(v);
    } else if (v === 'citations') {
      renderCitationsView();
      renderedViews.add(v);
    }
  }

  // ==========================================================================
  // VIEW 1: ARCHITECTURE ATLAS (DEFAULT HERO VIEW)
  // ==========================================================================
  const RED_THREAD_STEPS = {
    1: {
      layer: '1-bedrock',
      title: 'Step 1 · Bedrock — Policy, EU Law & Standards',
      text: 'Political consensus (BMWE, BMFTR, BMDS, Plattform I4.0), binding EU regulations (ESPR/DPP, Battery Reg., Data Act, CRA), IEC 63278 / ISO 23247 standards, and IRDI semantic dictionaries (ECLASS 17.0, IEC CDD) establish the durable foundation.',
      note: 'v2 Update: BMWK→BMWE, BMBF→BMFTR, new BMDS ministry (May 2025), and dedicated Semantic Foundations bay per LinkedIn feedback C-02.'
    },
    2: {
      layer: '2-core-governance',
      title: 'Step 2 · Core Governance & Semantic Bridge',
      text: 'IDTA (142 members, 17 partners) stewards the open Asset Administration Shell (AAS v3.2) neutral governance hub alongside ZVEI, VDMA, and Bitkom — bridged into OT shop-floor models via OPC UA / I4AAS & OPC UA FX.',
      note: 'v2 Correction: OPC UA is framed as a full semantic modeling, security & comm stack (not merely transport), and ZVEI reflects its 2021 rebrand.'
    },
    3: {
      layer: '3-dataspace-infra',
      title: 'Step 3 · Sovereign Dataspace Highway',
      text: 'Peer-to-peer federated data exchange built on IDSA, Gaia-X, Eclipse DSP/DCP, and Eclipse EDC carries AAS twins across Manufacturing-X and sibling European dataspaces without centralized cloud lock-in.',
      note: 'v2 Correction (C-02): Explicit maturity dots separate live production (Catena-X: 182→1,069 orgs) from pilots, consortia, and completed funded phases.'
    },
    4: {
      layer: '4-ecosystem-apps',
      title: 'Step 4 · The City — Full Ecosystem & Applications Tier',
      text: 'Research institutes, testbeds, hardware/OT adopters, software/IT enablers, and system integrators build and operate industrial digital twins across the ENTIRE application layer — powered vertically by the Eclipse Digital Twin OSS spine.',
      note: `The tour covers all five application districts (${DATA.stats.by_layer['4-ecosystem-apps']} entities).`
    }
  };

  function renderHeroKPIs() {
    const s = DATA.stats;
    const verifiedTag = document.getElementById('hero-verified-tag');
    if (verifiedTag) {
      verifiedTag.textContent = `VERIFIED ${DATA.meta.last_updated} · ${s.citations_verified}/${s.citations_total} CITED`;
    }
    const navCount = document.getElementById('nav-citation-count');
    if (navCount) navCount.textContent = String(s.citations_total);

    const crossLayer = DATA.edges.filter(edge => entitiesById.get(edge.source).layer !== entitiesById.get(edge.target).layer).length;
    const kpis = [
      { val: s.entities_total, lbl: 'Entities', color: 'var(--c-core)', action: () => { setAtlasMode('full'); } },
      { val: s.relations_total, lbl: 'Relations', title: `${s.relations_total} directed relations: ${crossLayer} between layers and ${s.relations_total - crossLayer} within a layer`, color: 'var(--c-dataspace)', action: () => { lockEntityOnAtlas('idta', false); } },
      { val: s.standards_total, lbl: 'Standards', color: 'var(--c-bedrock)', action: () => { state.aasSubTab = 'standards'; switchView('aas'); } },
      { val: `${s.submodels_total}/58`, lbl: 'IDTA 02xxx', color: 'var(--c-eu-gold)', action: () => { state.aasSubTab = 'submodels'; switchView('aas'); } },
      { val: s.tools_total, lbl: 'OSS Repos', color: 'var(--c-oss)', action: () => switchView('toolkit') },
      { val: s.citations_total, lbl: 'Citations', color: 'var(--c-it)', action: () => switchView('citations') },
      { val: s.feedback_total, lbl: 'Feedback', color: 'var(--c-consult)', action: () => switchView('diff') }
    ];

    const wrap = document.getElementById('hero-kpis');
    if (!wrap) return;
    wrap.innerHTML = kpis
      .map(
        (k, i) => `
        <button type="button" class="kpi-pill" data-kpi-idx="${i}" ${k.title ? `title="${esc(k.title)}"` : ''} style="--kpi-color:${k.color}">
          <span class="kpi-val">${esc(k.val)}</span>
          <span class="kpi-lbl">${esc(k.lbl)}</span>
        </button>`
      )
      .join('');
    wrap.querySelectorAll('.kpi-pill').forEach(btn => {
      btn.addEventListener('click', () => {
        const idx = Number(btn.dataset.kpiIdx);
        kpis[idx]?.action();
      });
    });

    // Update filter control counters dynamically
    const deltas = s.by_v1_status;
    const changed = ['renamed', 'split_or_divested', 'updated', 'contextualized']
      .reduce((total, value) => total + (deltas[value] || 0), 0);
    for (const option of document.querySelectorAll('#filter-v1 option')) {
      if (option.value !== 'all') {
        const count = option.value === 'changed' ? changed : deltas[option.value] || 0;
        option.textContent += ` (${count})`;
      }
    }
    const cp = document.getElementById('count-poster');
    const cf = document.getElementById('count-full');
    const cd = document.getElementById('count-dual');
    const cfb = document.getElementById('count-fb-ent');
    if (cp) cp.textContent = String(s.entities_featured);
    if (cf) cf.textContent = String(s.entities_total);
    if (cd) cd.textContent = String(DATA.entities.filter(e => e.secondary_districts && e.secondary_districts.length).length);
    if (cfb) cfb.textContent = String(DATA.entities.filter(e => e.feedback_refs && e.feedback_refs.length).length);
  }

  function hasActiveAtlasFilters() {
    return (
      state.filterV1 !== 'all' ||
      state.filterMaturity !== 'all' ||
      state.filterDualRole ||
      state.filterFeedback
    );
  }

  function matchesAtlasFilters(entity) {
    if (state.filterV1 !== 'all') {
      if (state.filterV1 === 'changed') {
        if (!['renamed', 'split_or_divested', 'updated', 'contextualized'].includes(entity.v1_status)) return false;
      } else if (entity.v1_status !== state.filterV1) {
        return false;
      }
    }
    if (state.filterMaturity !== 'all' && entity.maturity !== state.filterMaturity) {
      return false;
    }
    if (state.filterDualRole && !(entity.secondary_districts && entity.secondary_districts.length)) {
      return false;
    }
    if (state.filterFeedback && !(entity.feedback_refs && entity.feedback_refs.length)) {
      return false;
    }
    return true;
  }

  function setAtlasMode(mode) {
    state.atlasMode = mode === 'full' ? 'full' : 'poster';
    state.expandedDistricts.clear();
    document.getElementById('mode-poster')?.classList.toggle('is-active', state.atlasMode === 'poster');
    document.getElementById('mode-full')?.classList.toggle('is-active', state.atlasMode === 'full');
    renderAtlas();
  }

  function entityNodeHTML(e, compact) {
    const color = DISTRICT_COLORS[e.district] || 'var(--c-core)';
    const delta = DELTA_LABELS[e.v1_status];
    const showDelta = e.v1_status && e.v1_status !== 'retained' && (state.filterV1 !== 'all' || e.v1_status !== 'added');
    const dual = e.secondary_districts && e.secondary_districts.length > 0;
    const hasFb = e.feedback_refs && e.feedback_refs.length > 0;
    const relCnt = entityEdgeCount(e.id);
    const firstCite = e.citation_indices && e.citation_indices.length ? e.citation_indices[0] : null;
    const isCatena = e.id === 'catena-x';
    const isDivested = e.v1_status === 'split_or_divested';
    const matTitle = MATURITY_LABELS[e.maturity] || 'Maturity unclassified';

    return `
      <button type="button"
        class="entity-node${isDivested ? ' is-divested' : ''}${state.lockedEntityId === e.id ? ' is-selected' : ''}"
        data-entity-id="${esc(e.id)}"
        style="--dist-color:${color}"
        title="${esc(e.name)} — ${esc(matTitle)} (${relCnt} relations)">
        <span class="node-top">
          <span class="node-name-wrap">
            ${e.maturity ? `<i class="mat-dot mat-${esc(e.maturity)}" aria-hidden="true"></i>` : ''}
            <span class="node-name">${esc(e.short_name || e.name)}</span>
          </span>
          <span class="node-markers">
            ${dual ? `<code class="micro-badge micro-dual" title="Dual-role: ${esc(e.secondary_districts.join(', '))}">⇄</code>` : ''}
            ${hasFb ? `<code class="micro-badge micro-fb" title="Linked community feedback: ${esc(e.feedback_refs.join(', '))}">FB</code>` : ''}
            ${showDelta && delta ? `<code class="delta-pill delta-${esc(e.v1_status)}" title="${esc(delta.full)}">${delta.short}</code>` : ''}
          </span>
        </span>
        ${isCatena && !compact ? `<span class="node-surge-tag">182 → 1,069 orgs</span>` : ''}
        ${!compact ? `<span class="node-tagline">${esc(e.tagline)}</span>` : ''}
        <span class="node-foot">
          <span class="node-cites">
            ${firstCite ? `<span class="cite-chip-demo">[${firstCite}]</span>` : ''}
            ${e.citation_indices && e.citation_indices.length > 1 && !compact ? `<span class="cite-chip-demo">+${e.citation_indices.length - 1}</span>` : ''}
          </span>
          ${relCnt > 0 ? `<span class="node-rel-cnt">↗${relCnt}</span>` : ''}
        </span>
      </button>`;
  }

  function districtBayHTML(districtId, extraClass) {
    const dist = districtsById.get(districtId);
    if (!dist) return '';
    const color = DISTRICT_COLORS[districtId] || 'var(--c-core)';
    const allInDistrict = DATA.entities.filter(e => e.district === districtId);
    const filtersOn = hasActiveAtlasFilters();
    const matched = allInDistrict.filter(matchesAtlasFilters);

    const isExpanded = state.atlasMode === 'full' || filtersOn || state.expandedDistricts.has(districtId);
    let visible = isExpanded ? matched : matched.filter(e => e.featured_in_poster);
    // Keep flagship items first, then alphabetical
    visible = [...visible].sort((a, b) => {
      if (!!a.featured_in_poster !== !!b.featured_in_poster) return a.featured_in_poster ? -1 : 1;
      return (a.short_name || a.name).localeCompare(b.short_name || b.name);
    });

    const hiddenCount = matched.length - visible.length;
    const isCompact = state.atlasMode === 'full';
    const isSingleCol = extraClass === 'single-col';

    return `
      <div class="district-bay" style="--dist-color:${color}" data-district-id="${esc(districtId)}">
        <div class="district-head">
          <span class="district-name" title="${esc(dist.name)}">${esc(dist.short_name || dist.name)}</span>
          <span class="district-meta">${visible.length}/${allInDistrict.length}</span>
        </div>
        ${
          visible.length
            ? `<div class="${isSingleCol ? 'district-nodes-single' : 'district-nodes'}">${visible.map(e => entityNodeHTML(e, isCompact)).join('')}</div>`
            : `<div class="district-empty">No matches for current filter</div>`
        }
        ${
          hiddenCount > 0
            ? `<button type="button" class="district-expand-btn" data-expand-district="${esc(districtId)}">+${hiddenCount} more in ${esc(dist.short_name || dist.name)}</button>`
            : state.atlasMode === 'poster' && !filtersOn && state.expandedDistricts.has(districtId) && allInDistrict.some(e => !e.featured_in_poster)
            ? `<button type="button" class="district-expand-btn" data-collapse-district="${esc(districtId)}">Show flagship only</button>`
            : ''
        }
      </div>`;
  }

  function renderOssSpine() {
    const panel = document.getElementById('oss-spine-panel');
    if (!panel) return;
    const eclipseDt = entitiesById.get('eclipse-digital-twin');
    const stageCounts = DATA.stats.by_toolkit_stage || {};
    const stageOrder = ['create', 'sdk', 'validate', 'host', 'view', 'exchange'];
    const stageShort = {
      create: '1. Create',
      sdk: '2. SDK',
      validate: '3. Validate',
      host: '4. Host',
      view: '5. View',
      exchange: '6. Exchange'
    };

    const matchesFilter = eclipseDt ? matchesAtlasFilters(eclipseDt) : false;

    panel.innerHTML = `
      <div>
        <div class="oss-spine-tag">
          <span>CROSS-CUTTING SPINE</span>
          <span class="oss-fb-pill" title="Elevated from sidebar per LinkedIn comment C-03 (FB-06)">C-03</span>
        </div>
        <div class="oss-spine-heading">Open-Source Stack</div>
        <p class="oss-spine-sub">Elevated dual spine powering all 4 strata — from AAS authoring to sovereign EDC exchange.</p>
      </div>

      ${
        eclipseDt && matchesFilter
          ? entityNodeHTML(eclipseDt, false)
          : eclipseDt
          ? `<div class="district-empty">Filtered out</div>`
          : ''
      }

      <div>
        <div class="oss-spine-tag" style="margin-bottom:6px;">
          <span>6-STAGE PIPELINE</span>
          <span>${DATA.tools.length} REPOS</span>
        </div>
        <div class="oss-rail-track">
          ${stageOrder
            .map(
              st => `
            <button type="button" class="oss-stage-mini" data-goto-view="toolkit" title="Inspect ${stageShort[st]} repositories">
              <span class="oss-stage-mini-name">${stageShort[st]}</span>
              <span class="oss-stage-mini-num">${stageCounts[st] || 0}</span>
            </button>`
            )
            .join('')}
        </div>
      </div>

      <button type="button" class="btn-ghost-sm oss-spine-cta" data-goto-view="toolkit">
        Open OSS Pipeline →
      </button>

      <div class="oss-rt-ruler" aria-label="Red Thread walkthrough elevation steps">
        <span class="oss-rt-title">RED THREAD ELEVATION</span>
        ${[4, 3, 2, 1]
          .map(step => {
            const labels = { 4: 'City (All Apps)', 3: 'Highway', 2: 'Core & AAS', 1: 'Bedrock' };
            return `
            <button type="button" class="oss-rt-btn${state.redThreadStep === step ? ' is-active' : ''}" data-rt-step="${step}">
              <span class="oss-rt-num">${step}</span>
              <span>${labels[step]}</span>
            </button>`;
          })
          .join('')}
      </div>
    `;
  }

  function coreHubHTML() {
    const idta = entitiesById.get('idta');
    if (!idta) return '';
    const ok = matchesAtlasFilters(idta);
    const relCnt = entityEdgeCount(idta.id);
    const firstCite = idta.citation_indices?.[0];
    return `
      <button type="button"
        class="core-hub-bay${!ok ? ' is-dimmed' : ''}${state.lockedEntityId === 'idta' ? ' is-selected' : ''}"
        data-entity-id="idta"
        ${ok ? '' : 'data-filtered'}
        title="Inspect IDTA — Central Open AAS Governance Hub (${relCnt} relations)">
        <svg class="core-crystal-svg" viewBox="0 0 80 80" aria-hidden="true">
          <defs>
            <linearGradient id="crystalGrad" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stop-color="#7DD3FC" stop-opacity="0.55"/>
              <stop offset="55%" stop-color="#38BDF8" stop-opacity="0.18"/>
              <stop offset="100%" stop-color="#14E0D4" stop-opacity="0.48"/>
            </linearGradient>
          </defs>
          <circle cx="40" cy="40" r="35" fill="none" stroke="currentColor" stroke-opacity="0.18" stroke-dasharray="3 4" style="color:var(--c-core)"/>
          <g class="crystal-pulse">
            <polygon points="40,6 70,40 40,74 10,40" fill="url(#crystalGrad)" stroke="#38BDF8" stroke-width="1.8"/>
            <polygon points="40,6 54,40 40,74 26,40" fill="rgba(56,189,248,0.14)" stroke="#7DD3FC" stroke-width="1.2"/>
            <line x1="10" y1="40" x2="70" y2="40" stroke="#14E0D4" stroke-width="1.25" stroke-opacity="0.8"/>
            <polygon points="40,21 54,40 40,59 26,40" fill="rgba(20,224,212,0.18)" stroke="#14E0D4" stroke-width="1.4"/>
            <circle cx="40" cy="40" r="3.6" fill="#E6B84C"/>
          </g>
        </svg>
        <span class="core-hub-kicker">CORE AAS GOVERNANCE HUB</span>
        <span class="core-hub-name">IDTA e.V.</span>
        <span class="core-hub-sub">Industrial Digital Twin Association · 142 Members · 17 Partners</span>
        <span class="core-hub-pills">
          <span class="core-mini-pill">AAS v3.2</span>
          <span class="core-mini-pill">58 Templates</span>
          ${firstCite ? `<span class="core-mini-pill">[${firstCite}]</span>` : ''}
          <span class="core-mini-pill">↗${relCnt}</span>
        </span>
      </button>`;
  }

  function renderAtlas() {
    const grid = document.getElementById('atlas-grid');
    const strata = document.getElementById('atlas-strata');
    if (!grid || !strata) return;

    const filtersOn = hasActiveAtlasFilters();
    grid.classList.toggle('is-full-mode', state.atlasMode === 'full');

    renderOssSpine();

    // Compute Layer 3 maturity counts directly from dataset
    const l3 = DATA.entities.filter(e => e.layer === '3-dataspace-infra');
    const mCnt = k => l3.filter(e => e.maturity === k).length;

    // Layer 1 quick-access featured standards (exact canonical IDs from standards.json)
    const quickStdIds = [
      'eu-espr-2024-1781',
      'eu-battery-reg-2023-1542',
      'iec-63278-1',
      'iec-63278-4',
      'iso-23247-5',
      'iec-62890',
      'iec-61406-1',
      'idta-01001',
      'eclass-17-0'
    ];
    const quickStds = quickStdIds.map(id => standardsById.get(id)).filter(Boolean);

    const rt = state.redThreadStep;
    const rtClass = step => (rt === 0 ? '' : rt === step ? ' is-rt-focus' : ' is-rt-dim');

    strata.innerHTML = `
      <div class="digital-thread-pillar" aria-hidden="true">
        <div class="dt-beam"></div>
      </div>

      <!-- LAYER 4: ECOSYSTEM & APPLICATIONS -->
      <section class="stratum stratum-l4${rtClass(4)}" data-layer="4-ecosystem-apps" aria-label="Layer 4: Ecosystem Applications and Adoption">
        <svg class="stratum-skyline" viewBox="0 0 240 36" aria-hidden="true">
          <path d="M0 36 V24 H14 V14 H28 V24 H36 V8 H54 V24 H64 V18 H82 V36 M94 36 V20 H110 V10 H126 V20 H136 V5 H156 V36 M170 36 V22 H186 V12 H204 V18 H220 V11 H238 V36" fill="none" stroke="currentColor" stroke-width="1.2" style="color:var(--c-ot)"/>
        </svg>
        <div class="stratum-head">
          <div class="stratum-head-left">
            <button type="button" class="stratum-step-badge" data-rt-step="4" title="Spotlight Red Thread Step 4 (Entire Application Layer)">4</button>
            <div class="stratum-title-wrap">
              <div class="stratum-kicker">LAYER 04 · THE CITY · ALL 5 APPLICATION DISTRICTS</div>
              <h2 class="stratum-title">Ecosystem &amp; Applications</h2>
            </div>
          </div>
          <div class="stratum-head-right">
            <span class="stratum-count-pill">${DATA.stats.by_layer['4-ecosystem-apps']} verified entities</span>
          </div>
        </div>
        <div class="districts-l4-top">
          ${districtBayHTML('academia-research')}
          ${districtBayHTML('ot-adopters')}
          ${districtBayHTML('it-enablers')}
        </div>
        <div class="districts-l4-bot">
          ${districtBayHTML('testbeds-networks')}
          ${districtBayHTML('consultants-integrators')}
        </div>
      </section>

      <div class="stratum-connector" aria-hidden="true">
        <span class="stratum-connector-pill">⇅ DIGITAL THREAD · IEC 62890 · TYPE ⇄ BATCH ⇄ INSTANCE</span>
      </div>

      <!-- LAYER 3: SOVEREIGN DATASPACE HIGHWAY -->
      <section class="stratum stratum-l3${rtClass(3)}" data-layer="3-dataspace-infra" aria-label="Layer 3: Sovereign Dataspace Infrastructure">
        <svg class="lattice-bg" viewBox="0 0 1200 280" preserveAspectRatio="none" aria-hidden="true">
          <g stroke="#14E0D4" stroke-width="0.65" fill="none" opacity="0.55">
            <path d="M0 140 L150 40 L340 165 L520 55 L700 170 L890 45 L1060 155 L1200 80"/>
            <path d="M0 220 L180 120 L340 165 L540 230 L700 170 L910 225 L1060 155 L1200 210"/>
            <path d="M150 40 L180 120 M520 55 L540 230 M890 45 L910 225 M340 165 L520 55 M700 170 L890 45"/>
            <path d="M80 20 L260 95 L440 25 L620 110 L810 20 L990 105 L1150 25" stroke-dasharray="4 6"/>
          </g>
          <g fill="#14E0D4">
            <circle cx="150" cy="40" r="2.6"/><circle cx="340" cy="165" r="2.8"/><circle cx="520" cy="55" r="2.6"/>
            <circle cx="700" cy="170" r="2.8"/><circle cx="890" cy="45" r="2.6"/><circle cx="1060" cy="155" r="2.6"/>
            <circle cx="180" cy="120" r="2"/><circle cx="540" cy="230" r="2"/><circle cx="910" cy="225" r="2"/>
          </g>
        </svg>
        <div class="stratum-head">
          <div class="stratum-head-left">
            <button type="button" class="stratum-step-badge" data-rt-step="3" title="Spotlight Red Thread Step 3">3</button>
            <div class="stratum-title-wrap">
              <div class="stratum-kicker">LAYER 03 · SOVEREIGN HIGHWAY · PEER-TO-PEER EXCHANGE</div>
              <h2 class="stratum-title">Sovereign Dataspace Infrastructure</h2>
            </div>
          </div>
          <div class="stratum-head-right">
            <div class="maturity-mini-strip" title="Explicit Layer 3 maturity breakdown (per C-02 feedback)">
              <span><i class="mat-dot mat-production"></i>${mCnt('production')} Prod</span>
              <span><i class="mat-dot mat-pilot-lighthouse"></i>${mCnt('pilot-lighthouse')} Pilot</span>
              <span><i class="mat-dot mat-funded-consortium"></i>${mCnt('funded-consortium')} Cons.</span>
              <span><i class="mat-dot mat-completed"></i>${mCnt('completed')} Done</span>
              <span><i class="mat-dot mat-standard-published"></i>${mCnt('standard-published')} Spec</span>
            </div>
            <button type="button" class="btn-ghost-xs" data-goto-view="dataspaces">Maturity Matrix →</button>
          </div>
        </div>
        <div class="districts-l3">
          ${districtBayHTML('manufacturing-x-dataspaces')}
          ${districtBayHTML('dataspace-building-blocks')}
          ${districtBayHTML('sibling-dataspaces')}
        </div>
      </section>

      <div class="stratum-connector" aria-hidden="true">
        <span class="stratum-connector-pill">⇅ AAS PART 2 REST API · DTR · ECLIPSE DSP / DCP</span>
      </div>

      <!-- LAYER 2: CORE GOVERNANCE & BRIDGE -->
      <section class="stratum stratum-l2${rtClass(2)}" data-layer="2-core-governance" aria-label="Layer 2: Core AAS Governance and Associations">
        <div class="stratum-head">
          <div class="stratum-head-left">
            <button type="button" class="stratum-step-badge" data-rt-step="2" title="Spotlight Red Thread Step 2">2</button>
            <div class="stratum-title-wrap">
              <div class="stratum-kicker">LAYER 02 · NEUTRAL GOVERNANCE &amp; SEMANTIC BRIDGE</div>
              <h2 class="stratum-title">Core Governance &amp; Bridge</h2>
            </div>
          </div>
          <div class="stratum-head-right">
            <span class="stratum-count-pill">${DATA.stats.by_layer['2-core-governance']} verified entities</span>
            <button type="button" class="btn-ghost-xs" data-goto-view="aas">Inspect AAS v3.2 →</button>
          </div>
        </div>
        <div class="districts-l2">
          ${districtBayHTML('industry-associations')}
          ${coreHubHTML()}
          <div class="district-bay" style="--dist-color:var(--c-dataspace)" data-district-id="transport-bridge">
            ${(() => {
              const all = DATA.entities.filter(e => e.district === 'transport-bridge');
              const matched = all.filter(matchesAtlasFilters);
              const exp = state.atlasMode === 'full' || filtersOn || state.expandedDistricts.has('transport-bridge');
              const vis = exp ? matched : matched.filter(e => e.featured_in_poster);
              const hid = matched.length - vis.length;
              return `
                <div class="district-head">
                  <span class="district-name">Transport &amp; Modeling Bridge</span>
                  <span class="district-meta">${vis.length}/${all.length}</span>
                </div>
                <div class="district-nodes-single">
                  ${vis.length ? vis.map(e => entityNodeHTML(e, state.atlasMode === 'full')).join('') : '<div class="district-empty">No matches for current filter</div>'}
                </div>
                ${hid > 0 ? `<button type="button" class="district-expand-btn" data-expand-district="transport-bridge">+${hid} more (umati / OPC)</button>` : ''}
                <div class="bridge-truss-note">
                  <svg viewBox="0 0 38 14" width="34" height="12" aria-hidden="true" style="flex-shrink:0;color:var(--c-dataspace)">
                    <path d="M1 12 H37 M4 12 L10 3 L19 12 L28 3 L34 12 M1 4 Q19 11 37 4" fill="none" stroke="currentColor" stroke-width="1.2"/>
                  </svg>
                  <span>OPC UA / I4AAS: full semantic modeling, security &amp; comm stack (not merely transport).</span>
                </div>`;
            })()}
          </div>
        </div>
      </section>

      <div class="stratum-connector" aria-hidden="true">
        <span class="stratum-connector-pill">⇅ IEC 63278 · IRDI SEMANTICS · EU DPP MANDATE</span>
      </div>

      <!-- LAYER 1: POLICY, EU REGULATION & STANDARDS BEDROCK -->
      <section class="stratum stratum-l1${rtClass(1)}" data-layer="1-bedrock" aria-label="Layer 1: Policy, Regulation and Standards Bedrock">
        <div class="stratum-head">
          <div class="stratum-head-left">
            <button type="button" class="stratum-step-badge" data-rt-step="1" title="Spotlight Red Thread Step 1">1</button>
            <div class="stratum-title-wrap">
              <div class="stratum-kicker">LAYER 01 · FOUNDATION · POLICY, LAW &amp; SEMANTICS</div>
              <h2 class="stratum-title">Policy, EU Regulation &amp; Standards Bedrock</h2>
            </div>
          </div>
          <div class="stratum-head-right">
            <span class="stratum-count-pill">${DATA.stats.by_layer['1-bedrock']} entities · ${DATA.standards.length} standards</span>
          </div>
        </div>
        <div class="districts-l1">
          ${districtBayHTML('policy-strategy')}
          ${districtBayHTML('eu-regulation')}
          ${districtBayHTML('international-standards')}
          ${districtBayHTML('semantic-foundations')}
        </div>
        <div class="bedrock-std-ribbon">
          <div class="bedrock-std-chips">
            <strong style="font-family:var(--font-mono);font-size:0.64rem;letter-spacing:0.06em;color:var(--c-eu-gold);margin-right:4px;">ANCHOR SPECS:</strong>
            ${quickStds
              .map(
                s =>
                  `<button type="button" class="std-quick-chip" data-open-kind="standard" data-open-id="${esc(s.id)}" title="${esc(s.title)}">${esc(s.code)}</button>`
              )
              .join('')}
          </div>
          <button type="button" class="btn-ghost-xs" id="open-all-standards-btn">All ${DATA.standards.length} Standards &amp; Laws →</button>
        </div>
      </section>
    `;

    // Update visible count readout
    const visibleIds = new Set([...strata.querySelectorAll('[data-entity-id]'), ...document.querySelectorAll('#oss-spine-panel [data-entity-id]')].filter(el => !el.classList.contains('is-dimmed') || el.id !== '').map(el => el.dataset.entityId));
    // Accurate check when IDTA filtered out
    const idtaOk = entitiesById.get('idta') ? matchesAtlasFilters(entitiesById.get('idta')) : false;
    if (!idtaOk) visibleIds.delete('idta');

    const readout = document.getElementById('atlas-match-readout');
    if (readout) {
      readout.innerHTML = `Showing <strong>${visibleIds.size}</strong> / ${DATA.entities.length}`;
    }
    const resetBtn = document.getElementById('reset-atlas-filters');
    if (resetBtn) {
      resetBtn.hidden = !filtersOn && state.expandedDistricts.size === 0 && !state.lockedEntityId && state.redThreadStep === 0;
    }

    updateRedThreadUI();
    scheduleEdgeRedraw();
  }

  function updateRedThreadUI() {
    const bar = document.getElementById('red-thread-bar');
    const toggleBtn = document.getElementById('toggle-red-thread');
    const step = state.redThreadStep;
    if (toggleBtn) {
      toggleBtn.classList.toggle('is-active', step > 0);
      toggleBtn.setAttribute('aria-pressed', String(step > 0));
    }
    document.getElementById('atlas-strata')?.classList.toggle('has-rt-active', step > 0);
    if (!bar) return;
    if (step === 0) {
      bar.hidden = true;
      return;
    }
    bar.hidden = false;
    const info = RED_THREAD_STEPS[step];
    const nar = document.getElementById('rt-narrative');
    if (nar && info) {
      nar.innerHTML = `<strong>${esc(info.title)}:</strong> ${esc(info.text)}<small>${esc(info.note)}</small>`;
    }
    document.querySelectorAll('.rt-pill').forEach(p => {
      p.classList.toggle('is-active', Number(p.dataset.step) === step);
    });
    document.querySelectorAll('.oss-rt-btn').forEach(p => {
      p.classList.toggle('is-active', Number(p.dataset.rtStep) === step);
    });
    document.querySelectorAll('.stratum').forEach(sec => {
      const targetLayer = info?.layer;
      sec.classList.toggle('is-rt-focus', sec.dataset.layer === targetLayer);
      sec.classList.toggle('is-rt-dim', sec.dataset.layer !== targetLayer);
    });
  }

  function setRedThreadStep(step) {
    if (step < 0 || step > 4) step = 0;
    state.redThreadStep = step;
    if (step === 0) {
      document.querySelectorAll('.stratum').forEach(sec => {
        sec.classList.remove('is-rt-focus', 'is-rt-dim');
      });
    } else if (state.view === 'atlas') {
      const layer = RED_THREAD_STEPS[step]?.layer;
      const el = document.querySelector(`.stratum[data-layer="${layer}"]`);
      if (el) el.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
    updateRedThreadUI();
    const resetBtn = document.getElementById('reset-atlas-filters');
    if (resetBtn) {
      resetBtn.hidden = !hasActiveAtlasFilters() && state.expandedDistricts.size === 0 && !state.lockedEntityId && state.redThreadStep === 0;
    }
    scheduleEdgeRedraw();
  }

  // ==========================================================================
  // DYNAMIC SVG RELATION ARCS OVERLAY
  // ==========================================================================
  let edgeRaf = null;
  function scheduleEdgeRedraw() {
    if (edgeRaf) window.cancelAnimationFrame(edgeRaf);
    edgeRaf = window.requestAnimationFrame(() => {
      edgeRaf = null;
      const focused = document.activeElement;
      const keyboardId = focused?.matches('#atlas-stage-wrap [data-entity-id]:focus-visible')
        ? focused.dataset.entityId : null;
      drawRelationArcs(keyboardId || state.hoveredEntityId || state.lockedEntityId);
    });
  }

  function drawRelationArcs(activeId) {
    const svg = document.getElementById('atlas-edges-svg');
    const stage = document.getElementById('atlas-stage-wrap');
    const hud = document.getElementById('relation-hud');
    if (!svg || !stage) return;

    const allNodeEls = stage.querySelectorAll('[data-entity-id]');
    const nodeMap = new Map();
    if (activeId) {
      allNodeEls.forEach(el => {
        if (!el.hasAttribute('data-filtered')) nodeMap.set(el.dataset.entityId, el);
      });
    }
    const anchorEl = nodeMap.get(activeId);
    if (!anchorEl) {
      svg.innerHTML = '';
      allNodeEls.forEach(el => {
        el.classList.toggle('is-dimmed', el.hasAttribute('data-filtered'));
        el.classList.remove('is-connected', 'is-selected');
      });
      if (hud) hud.hidden = true;
      return;
    }

    const outEdges = edgesOutByEntity.get(activeId) || [];
    const inEdges = edgesInByEntity.get(activeId) || [];
    const connectedIds = new Set([activeId]);
    const visibleEdges = [];
    let hiddenEdgeCount = 0;

    for (const e of outEdges) {
      if (nodeMap.has(e.target)) {
        connectedIds.add(e.target);
        visibleEdges.push({ edge: e, dir: 'out', peer: e.target });
      } else {
        hiddenEdgeCount++;
      }
    }
    for (const e of inEdges) {
      if (nodeMap.has(e.source)) {
        connectedIds.add(e.source);
        visibleEdges.push({ edge: e, dir: 'in', peer: e.source });
      } else {
        hiddenEdgeCount++;
      }
    }

    // Apply crisp dim/highlight classes
    allNodeEls.forEach(el => {
      const id = el.dataset.entityId;
      el.classList.toggle('is-selected', id === activeId);
      el.classList.toggle('is-connected', id !== activeId && connectedIds.has(id));
      el.classList.toggle('is-dimmed', !connectedIds.has(id));
    });

    // Draw SVG curved cubic Bezier arcs
    const stageRect = stage.getBoundingClientRect();
    const w = Math.max(stage.scrollWidth, stageRect.width);
    const h = Math.max(stage.scrollHeight, stageRect.height);
    svg.setAttribute('viewBox', `0 0 ${w} ${h}`);

    const rectOf = el => {
      const r = el.getBoundingClientRect();
      return {
        cx: r.left - stageRect.left + r.width / 2,
        cy: r.top - stageRect.top + r.height / 2,
        top: r.top - stageRect.top,
        bottom: r.bottom - stageRect.top,
        left: r.left - stageRect.left,
        right: r.right - stageRect.left,
        w: r.width,
        h: r.height
      };
    };

    const isLight = state.theme === 'light';
    const colOut = isLight ? '#0D7A74' : '#14E0D4';
    const colIn = isLight ? '#9A6B06' : '#E6B84C';

    const parts = [
      `<defs>
        <marker id="arrow-out" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="${colOut}"/>
        </marker>
        <marker id="arrow-in" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="${colIn}"/>
        </marker>
      </defs>`
    ];

    const labelParts = [];
    const signals = [];
    const signalCount = { in: 0, out: 0 };
    const placedBoxes = [];
    const overlaps = box =>
      placedBoxes.some(
        b =>
          !(box.x + box.w + 4 < b.x || box.x > b.x + b.w + 4 || box.y + box.h + 3 < b.y || box.y > b.y + b.h + 3)
      );

    const aRect = rectOf(anchorEl);
    const dashedTypes = new Set(['funds', 'regulates', 'sibling_of', 'spun_off_from']);

    visibleEdges.forEach((item, idx) => {
      const pEl = nodeMap.get(item.peer);
      if (!pEl) return;
      const pRect = rectOf(pEl);

      const src = item.dir === 'out' ? aRect : pRect;
      const dst = item.dir === 'out' ? pRect : aRect;
      const dx = dst.cx - src.cx;
      const dy = dst.cy - src.cy;
      const dist = Math.hypot(dx, dy) || 1;

      // Smart anchor edges so curves terminate neatly at card perimeters
      let sx = src.cx, sy = src.cy, ex = dst.cx, ey = dst.cy;
      if (Math.abs(dy) > Math.abs(dx) * 0.45) {
        sy = dy > 0 ? src.bottom : src.top;
        ey = dy > 0 ? dst.top : dst.bottom;
      } else {
        sx = dx > 0 ? src.right : src.left;
        ex = dx > 0 ? dst.left : dst.right;
      }

      // Smooth architectural curve offset fanned by index to separate parallel/nearby edges
      const fan = ((idx % 5) - 2) * 16;
      const bend = Math.min(92, Math.max(28, dist * 0.22));
      const nx = -dy / dist;
      const ny = dx / dist;
      const side = idx % 2 === 0 ? 1 : -1;
      const c1x = sx + (ex - sx) * 0.32 + nx * (bend * 0.38 * side + fan * 0.4);
      const c1y = sy + (ey - sy) * 0.32 + ny * (bend * 0.38 * side);
      const c2x = sx + (ex - sx) * 0.68 + nx * (bend * 0.38 * side + fan * 0.4);
      const c2y = sy + (ey - sy) * 0.68 + ny * (bend * 0.38 * side);

      const d = `M ${sx.toFixed(1)} ${sy.toFixed(1)} C ${c1x.toFixed(1)} ${c1y.toFixed(1)}, ${c2x.toFixed(1)} ${c2y.toFixed(1)}, ${ex.toFixed(1)} ${ey.toFixed(1)}`;
      const isOut = item.dir === 'out';
      const stroke = isOut ? colOut : colIn;
      const isDashed = dashedTypes.has(item.edge.type);

      parts.push(`<path d="${d}" class="edge-glow" stroke="${stroke}"/>`);
      parts.push(
        `<path d="${d}" class="edge-path ${isOut ? 'edge-path-out' : 'edge-path-in'}${isDashed ? ' edge-path-dashed' : ''}" marker-end="url(#${isOut ? 'arrow-out' : 'arrow-in'})" opacity="${visibleEdges.length > 16 ? '0.68' : '0.9'}"/>`
      );
      // Keep the graph legible at busy hubs. The curve already runs from the
      // recorded source to the target, including when the selected node is a target.
      if (signalCount[item.dir] < 3) {
        const duration = Math.min(7, Math.max(2.4, dist / 145));
        const phase = (signals.length + 0.5) / 6;
        signals.push(
          `<path d="${d}" pathLength="100" class="edge-signal edge-signal-${item.dir}"
            style="--signal-duration:${duration.toFixed(2)}s;--signal-delay:-${(phase * duration).toFixed(2)}s"/>`
        );
        signalCount[item.dir]++;
      }

      // Compute midpoint on cubic Bezier t = 0.5 for label pill (limit clutter, prevent overlap)
      if (labelParts.length < 10) {
        const mx = 0.125 * sx + 0.375 * c1x + 0.375 * c2x + 0.125 * ex;
        const my = 0.125 * sy + 0.375 * c1y + 0.375 * c2y + 0.125 * ey;
        const txt = item.edge.type.replace(/_/g, ' ');
        const bw = txt.length * 5.9 + 12;
        const bh = 16;
        const box = { x: mx - bw / 2, y: my - bh / 2, w: bw, h: bh };
        if (box.x > 6 && box.x + box.w < w - 6 && box.y > 6 && box.y + box.h < h - 6 && !overlaps(box)) {
          placedBoxes.push(box);
          labelParts.push(
            `<g>
              <rect x="${box.x.toFixed(1)}" y="${box.y.toFixed(1)}" width="${bw.toFixed(1)}" height="${bh}" class="edge-label-bg" stroke="${stroke}"/>
              <text x="${mx.toFixed(1)}" y="${my.toFixed(1)}" class="edge-label-text">${esc(txt)}</text>
            </g>`
          );
        }
      }
    });

    svg.innerHTML = parts.join('') + signals.join('') + labelParts.join('');

    // Relation HUD (shown when locked, so hover doesn't shift page layout!)
    if (hud) {
      if (state.lockedEntityId && activeId === state.lockedEntityId) {
        const ent = entitiesById.get(activeId);
        const infoEl = document.getElementById('rel-hud-info');
        const actEl = document.getElementById('rel-hud-actions');
        if (infoEl && ent) {
          infoEl.innerHTML = `
            <strong>${esc(ent.short_name || ent.name)}</strong>
            <span style="color:var(--c-dataspace);font-family:var(--font-mono);font-size:0.7rem;">● ${outEdges.length} outgoing</span>
            <span style="color:var(--c-eu-gold);font-family:var(--font-mono);font-size:0.7rem;">● ${inEdges.length} incoming</span>
            <span style="color:var(--text-muted);font-size:0.72rem;">(${visibleEdges.length} arcs rendered${hiddenEdgeCount > 0 ? ` · ${hiddenEdgeCount} hidden by Poster/filter` : ''})</span>`;
        }
        if (actEl) {
          actEl.innerHTML = `
            ${hiddenEdgeCount > 0 ? `<button type="button" class="btn-accent-sm" id="hud-reveal-all">Show all in Full Atlas (+${hiddenEdgeCount})</button>` : ''}
            <button type="button" class="btn-ghost-sm" id="hud-open-drawer">Inspect record</button>
            <button type="button" class="btn-ghost-sm" id="hud-clear-lock">Clear arcs ✕</button>`;
        }
        hud.hidden = false;
      } else {
        hud.hidden = true;
      }
    }
  }

  function lockEntityOnAtlas(entityId, openInspector) {
    state.lockedEntityId = entityId;
    if (state.view !== 'atlas') switchView('atlas');
    // If entity is hidden in poster mode, expand its district automatically
    const ent = entitiesById.get(entityId);
    if (ent && state.atlasMode === 'poster' && !ent.featured_in_poster && ent.district !== 'cross-cutting') {
      state.expandedDistricts.add(ent.district);
      renderAtlas();
    }
    scheduleEdgeRedraw();
    const el = document.querySelector(`#atlas-stage-wrap [data-entity-id="${CSS.escape(entityId)}"]`);
    if (el) el.scrollIntoView({ behavior: 'smooth', block: 'center' });
    if (openInspector) openDrawer('entity', entityId);
  }

  // ==========================================================================
  // VIEW 2: AAS v3.2 ANATOMY, SUBMODELS & STANDARDS
  // ==========================================================================
  const METAMODEL_BLOCKS = {
    environment: {
      title: 'Environment',
      stereo: '«root container» · IDTA-01001-3-2-0',
      color: 'var(--c-core)',
      specId: 'idta-01001',
      desc: 'Top-level serialization envelope of an AAS package (.aasx, JSON, XML, RDF). Carries three independent top-level registries: assetAdministrationShells[], submodels[], and conceptDescriptions[].',
      normative: 'Eliminates v1’s informal "Header/Body" simplification — Submodels and ConceptDescriptions are decoupled, globally identifiable objects referenced by key chains.',
      snippet: `{
  "assetAdministrationShells": [ /* AAS[] */ ],
  "submodels": [ /* Submodel[] */ ],
  "conceptDescriptions": [ /* ConceptDescription[] */ ]
}`
    },
    aas: {
      title: 'AssetAdministrationShell',
      stereo: '«Identifiable» · IDTA-01001-3-2-0',
      color: 'var(--c-dataspace)',
      specId: 'idta-01001',
      desc: 'Digital representation of one specific physical or logical asset. Holds a globally unique `id` (IRI/URN), optional `derivedFrom` reference (e.g. Instance → Type shell), `assetInformation`, and an array of ModelReferences pointing to its `submodels`.',
      normative: 'Supports multi-tenancy and sovereign distribution: submodels need not be embedded inside the shell file — they can live behind separate EDC-protected REST endpoints (IDTA-01002).',
      snippet: `{
  "modelType": "AssetAdministrationShell",
  "id": "https://example.de/ids/aas/servo-drive-0042",
  "idShort": "ServoDrive_0042",
  "derivedFrom": { "type": "ModelReference", "keys": [...] },
  "assetInformation": { ... },
  "submodels": [ { "type": "ModelReference", "keys": [...] } ]
}`
    },
    assetInfo: {
      title: 'AssetInformation',
      stereo: '«composition 1..1» · NEW assetKind in v3.2',
      color: 'var(--c-oss)',
      specId: 'idta-01001',
      desc: 'Anchors the shell to the real-world asset via `globalAssetId` (often an IEC 61406 Identification Link URI from a QR/DataMatrix code), `specificAssetIds` (serial/batch/order IDs), `assetKind`, `assetType`, and `defaultThumbnail`.',
      normative: 'AAS v3.2 expands `assetKind` enumeration to 5 normative values: Type | Instance | Role | Batch | NotApplicable — enabling first-class lot/series twins alongside blueprints and serialized units!',
      snippet: `{
  "assetKind": "Batch", // Type | Instance | Role | Batch | NotApplicable
  "globalAssetId": "https://id.company.de/01/04012345678901/10/LOT-2026-09",
  "assetType": "https://id.company.de/01/04012345678901",
  "specificAssetIds": [
    { "name": "batchNumber", "value": "LOT-2026-09" },
    { "name": "manufacturerPartId", "value": "SD-400V-26" }
  ]
}`
    },
    submodelRef: {
      title: 'Submodel References',
      stereo: '«ModelReference 0..*» · Decoupled link',
      color: 'var(--c-bedrock)',
      specId: 'idta-01002',
      desc: 'Ordered list of typed references connecting an AssetAdministrationShell to independent Submodel resources (hosted locally or resolved via an AAS Part 2 Registry / Catena-X DTR).',
      normative: 'Decoupling allows fine-grained ABAC access control (IDTA-01004) so e.g. a customer reads the Digital Nameplate (02006) while proprietary engineering submodels stay restricted.',
      snippet: `{
  "type": "ModelReference",
  "keys": [
    { "type": "Submodel", "value": "https://example.de/ids/sm/pcf/0042" }
  ]
}`
    },
    submodel: {
      title: 'Submodel',
      stereo: '«Identifiable · HasSemantics» · IDTA 02xxx',
      color: 'var(--c-eu-gold)',
      specId: 'idta-01001',
      desc: 'Modular, domain-specific aspect of an asset (e.g., Digital Nameplate 02006, Carbon Footprint 02023, Battery Passport 02035). Binds machine-readable meaning via `semanticId` pointing to an IDTA IRI, ECLASS 17.0 IRDI, or IEC CDD IRDI.',
      normative: 'Carries `kind`: `Template` (blueprint schema published by IDTA) or `Instance` (populated asset data conforming to a template).',
      snippet: `{
  "modelType": "Submodel",
  "id": "https://example.de/ids/sm/nameplate/0042",
  "idShort": "Nameplate",
  "kind": "Instance",
  "semanticId": {
    "type": "ExternalReference",
    "keys": [{ "type": "GlobalReference", "value": "0173-1#01-AGZ672#001" }]
  },
  "submodelElements": [ /* ... */ ]
}`
    },
    sme: {
      title: 'SubmodelElement Hierarchy',
      stereo: '«Referable · HasSemantics» · 14 concrete types',
      color: 'var(--c-ot)',
      specId: 'idta-01001',
      desc: 'Typed recursive tree of data, documents, topology, live telemetry, and operations inside a Submodel: Property, MultiLanguageProperty, Range, File, Blob, SubmodelElementCollection, SubmodelElementList, Entity, ReferenceElement, RelationshipElement, AnnotatedRelationshipElement, Capability, Operation, BasicEventElement.',
      normative: 'A Property declares its XSD value type. IDTA recommends a semanticId so the receiver can look up the meaning and any unit in the referenced concept definition.',
      snippet: `{
  "modelType": "Property",
  "idShort": "PCFCO2eq",
  "valueType": "xs:double",
  "value": "14.72",
  "semanticId": {
    "type": "ExternalReference",
    "keys": [{ "type": "GlobalReference", "value": "0173-1#02-ABG855#001" }]
  }
}`
    },
    cd: {
      title: 'ConceptDescription',
      stereo: '«Identifiable · HasDataSpecification» · IEC 61360',
      color: 'var(--c-it)',
      specId: 'idta-01003-a',
      desc: 'Self-contained semantic dictionary entry bundled inside an AAS Environment (embedding IEC 61360 / ISO 13584-42 data specifications: preferredName, shortName, unit, unitId, definition, dataType) so receivers can interpret IRDIs even completely offline.',
      normative: 'Bridges ECLASS 17.0 (`0173-1#...`), IEC CDD (`0112/2///...`), and IDTA-01003-a Data Specification IEC 61360 (plus new IDTA-01003-b Physical Units in Release 26-01).',
      snippet: `{
  "modelType": "ConceptDescription",
  "id": "0173-1#02-AAO677#002",
  "idShort": "ManufacturerName",
  "embeddedDataSpecifications": [
    { "dataSpecificationContent": { "modelType": "DataSpecificationIec61360", ... } }
  ]
}`
    }
  };

  function renderAASView() {
    const sec = document.getElementById('view-aas');
    if (!sec) return;

    const idtaSpecs = DATA.standards.filter(s => s.category === 'idta-specification');
    const block = METAMODEL_BLOCKS[state.mmSelectedBlock] || METAMODEL_BLOCKS.environment;
    const specRecord = standardsById.get(block.specId);

    // Filtered submodels
    const qSm = state.smSearch.trim().toLowerCase();
    const filteredSubmodels = DATA.submodels.filter(s => {
      if (state.smDomain !== 'all' && s.domain_group !== state.smDomain) return false;
      if (state.smDpp !== 'all' && s.dpp_relevance !== state.smDpp) return false;
      if (state.smPhase !== 'all' && !(s.lifecycle_phases || []).includes(state.smPhase)) return false;
      if (qSm) {
        const hay = `${s.idta_number} ${s.name} ${s.short_name} ${s.semantic_role} ${s.notes || ''} ${(s.semantic_dictionaries || []).join(' ')}`.toLowerCase();
        if (!hay.includes(qSm)) return false;
      }
      return true;
    });

    // Filtered standards
    const qStd = state.stdSearch.trim().toLowerCase();
    const filteredStandards = DATA.standards.filter(s => {
      if (state.stdCat !== 'all' && s.category !== state.stdCat) return false;
      if (qStd) {
        const hay = `${s.code} ${s.short_name} ${s.title} ${s.issuing_body} ${s.summary} ${(s.tags || []).join(' ')}`.toLowerCase();
        if (!hay.includes(qStd)) return false;
      }
      return true;
    });

    const aimc = DATA.submodels.find(s => s.idta_number.includes('02027'));

    sec.innerHTML = `
      <div class="plate-header" style="--plate-accent:var(--c-core)">
        <div>
          <div class="plate-kicker">PLATE II · NORMATIVE INFORMATION MODEL · RELEASE 26-01</div>
          <h1 class="plate-title">AAS v3.2 Anatomy, Submodels &amp; Standards</h1>
          <p class="plate-desc">Normative <code>IDTA-01001-3-2-0</code> metamodel replacing v1’s deprecated "Header/Body" metaphor, plus ${DATA.submodels.length} curated published <code>IDTA 02xxx</code> Submodel Templates and the ${DATA.standards.length}-entry standards &amp; EU regulation registry.</p>
        </div>
        <div class="plate-actions">
          <div class="segmented" role="group" aria-label="Compare metamodel version">
            <button type="button" class="seg-btn${state.mmMode === 'v32' ? ' is-active' : ''}" data-mm-mode="v32">v3.2 Normative (2026)</button>
            <button type="button" class="seg-btn${state.mmMode === 'v1' ? ' is-active' : ''}" data-mm-mode="v1">v1 Simplified (Deprecated)</button>
          </div>
        </div>
      </div>

      <!-- Metamodel Diagram + Live Block Inspector -->
      <div class="aas-metamodel-grid">
        <div class="blueprint-card">
          <div class="blueprint-card-head">
            <h2 class="blueprint-card-title">${state.mmMode === 'v32' ? 'IDTA-01001 v3.2 Normative Hierarchy' : 'v1 Simplified "Header / Body" Comparison (Deprecated)'}</h2>
            <span style="font-family:var(--font-mono);font-size:0.65rem;color:var(--text-muted);">
              ${state.mmMode === 'v32' ? 'Click any class block to inspect schema & spec' : 'Compare why v2 replaces this informal sketch'}
            </span>
          </div>
          ${
            state.mmMode === 'v32'
              ? `
            <div class="mm-tree">
              <button type="button" class="mm-block${state.mmSelectedBlock === 'environment' ? ' is-active' : ''}" data-mm-block="environment" style="--mm-c:var(--c-core)">
                <div class="mm-block-head">
                  <span class="mm-class">Environment</span>
                  <span class="mm-stereo">«root envelope» .aasx / JSON / XML / RDF</span>
                </div>
                <div class="mm-fields">
                  <span class="mm-field">assetAdministrationShells [0..*]</span>
                  <span class="mm-field">submodels [0..*]</span>
                  <span class="mm-field">conceptDescriptions [0..*]</span>
                </div>
              </button>

              <div class="mm-children mm-children-3">
                <button type="button" class="mm-block${state.mmSelectedBlock === 'aas' ? ' is-active' : ''}" data-mm-block="aas" style="--mm-c:var(--c-dataspace)">
                  <div class="mm-block-head">
                    <span class="mm-class">AssetAdministrationShell</span>
                    <span class="mm-stereo">Identifiable</span>
                  </div>
                  <div class="mm-fields">
                    <span class="mm-field">id (IRI/URN)</span>
                    <span class="mm-field">idShort</span>
                    <span class="mm-field">derivedFrom → AAS</span>
                  </div>
                </button>

                <button type="button" class="mm-block${state.mmSelectedBlock === 'submodel' ? ' is-active' : ''}" data-mm-block="submodel" style="--mm-c:var(--c-eu-gold)">
                  <div class="mm-block-head">
                    <span class="mm-class">Submodel</span>
                    <span class="mm-stereo">IDTA 02xxx</span>
                  </div>
                  <div class="mm-fields">
                    <span class="mm-field">id · kind: Template|Instance</span>
                    <span class="mm-field">semanticId (IRDI)</span>
                  </div>
                </button>

                <button type="button" class="mm-block${state.mmSelectedBlock === 'cd' ? ' is-active' : ''}" data-mm-block="cd" style="--mm-c:var(--c-it)">
                  <div class="mm-block-head">
                    <span class="mm-class">ConceptDescription</span>
                    <span class="mm-stereo">IEC 61360</span>
                  </div>
                  <div class="mm-fields">
                    <span class="mm-field">ECLASS 17.0 IRDI</span>
                    <span class="mm-field">IEC CDD IRDI</span>
                    <span class="mm-field mm-field-new">01003-b Units</span>
                  </div>
                </button>
              </div>

              <div class="mm-children">
                <button type="button" class="mm-block${state.mmSelectedBlock === 'assetInfo' ? ' is-active' : ''}" data-mm-block="assetInfo" style="--mm-c:var(--c-oss)">
                  <div class="mm-block-head">
                    <span class="mm-class">assetInformation</span>
                    <span class="mm-stereo">1..1 inside AAS</span>
                  </div>
                  <div class="mm-fields">
                    <span class="mm-field">globalAssetId (IEC 61406)</span>
                    <span class="mm-field">specificAssetIds[]</span>
                    <span class="mm-field mm-field-new">assetKind: Type | Instance | Role | Batch | NotApplicable</span>
                  </div>
                </button>

                <button type="button" class="mm-block${state.mmSelectedBlock === 'submodelRef' ? ' is-active' : ''}" data-mm-block="submodelRef" style="--mm-c:var(--c-bedrock)">
                  <div class="mm-block-head">
                    <span class="mm-class">submodels → ModelReference[]</span>
                    <span class="mm-stereo">decoupled link</span>
                  </div>
                  <div class="mm-fields">
                    <span class="mm-field">resolves via Part 2 Registry / DTR</span>
                    <span class="mm-field">ABAC Security (IDTA-01004)</span>
                  </div>
                </button>
              </div>

              <div class="mm-children" style="grid-template-columns:1fr;">
                <button type="button" class="mm-block${state.mmSelectedBlock === 'sme' ? ' is-active' : ''}" data-mm-block="sme" style="--mm-c:var(--c-ot)">
                  <div class="mm-block-head">
                    <span class="mm-class">SubmodelElement[]</span>
                    <span class="mm-stereo">recursive typed tree inside Submodel</span>
                  </div>
                  <div class="mm-fields">
                    <span class="mm-field">Property</span>
                    <span class="mm-field">MultiLanguageProperty</span>
                    <span class="mm-field">Range</span>
                    <span class="mm-field">SubmodelElementCollection</span>
                    <span class="mm-field">SubmodelElementList</span>
                    <span class="mm-field">File / Blob</span>
                    <span class="mm-field">Entity</span>
                    <span class="mm-field">ReferenceElement</span>
                    <span class="mm-field">RelationshipElement</span>
                    <span class="mm-field">AnnotatedRelationshipElement</span>
                    <span class="mm-field">Capability</span>
                    <span class="mm-field">Operation</span>
                    <span class="mm-field">BasicEventElement</span>
                  </div>
                </button>
              </div>
            </div>`
              : `
            <div class="mm-deprecated-box">
              <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:10px;flex-wrap:wrap;">
                <strong style="color:var(--c-consult);font-family:var(--font-mono);font-size:0.74rem;">⚠ DEPRECATED v1 SKETCH (DEC 2025 PANEL B)</strong>
                <button type="button" class="btn-accent-sm" data-mm-mode="v32">Switch to v3.2 Normative →</button>
              </div>
              <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px;">
                <div style="padding:10px;background:var(--bg-surface);border:1px dashed var(--c-consult);border-radius:3px;">
                  <div style="font-family:var(--font-mono);font-size:0.72rem;text-decoration:line-through;color:var(--text-muted);">"Header: Unique ID"</div>
                  <p style="font-size:0.74rem;color:var(--text-secondary);margin:6px 0 0;"><strong>Why flawed:</strong> AAS Part 1 has no <code>Header</code> class. Identity splits cleanly between the shell's own <code>id</code> and <code>assetInformation.globalAssetId</code> + <code>specificAssetIds</code> + <code>assetKind</code>.</p>
                </div>
                <div style="padding:10px;background:var(--bg-surface);border:1px dashed var(--c-consult);border-radius:3px;">
                  <div style="font-family:var(--font-mono);font-size:0.72rem;text-decoration:line-through;color:var(--text-muted);">"Body: Composed of Submodels"</div>
                  <p style="font-size:0.74rem;color:var(--text-secondary);margin:6px 0 0;"><strong>Why flawed:</strong> Submodels are independent <code>Identifiable</code> objects linked via <code>ModelReference[]</code> inside <code>Environment</code>, enabling federated hosting &amp; ABAC access control.</p>
                </div>
                <div style="padding:10px;background:var(--bg-surface);border:1px dashed var(--c-consult);border-radius:3px;">
                  <div style="font-family:var(--font-mono);font-size:0.72rem;text-decoration:line-through;color:var(--text-muted);">Pointer aimed at Layer 3 rim</div>
                  <p style="font-size:0.74rem;color:var(--text-secondary);margin:6px 0 0;"><strong>Visual fix:</strong> In v1, Panel B’s dashed line pointed to the Layer 3 dataspace highway instead of the Layer 2 IDTA AAS core hub. v2 also restores omitted <code>ConceptDescription</code> &amp; <code>ECLASS/IEC CDD</code> IRDIs.</p>
                </div>
              </div>
            </div>`
          }
        </div>

        <div class="blueprint-card" style="border-top:2px solid ${block.color}">
          <div class="blueprint-card-head">
            <h2 class="blueprint-card-title" style="color:${block.color}">${esc(block.title)}</h2>
            <span class="mm-stereo">${esc(block.stereo)}</span>
          </div>
          <p style="margin:0 0 8px;font-size:0.8rem;color:var(--text-primary);line-height:1.45;">${esc(block.desc)}</p>
          <div class="drw-note-box" style="margin-bottom:8px;">
            <strong style="color:var(--text-primary);">Normative note:</strong> ${esc(block.normative)}
          </div>
          <pre class="mm-inspector-code"><code>${esc(block.snippet)}</code></pre>
          ${
            specRecord
              ? `<div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;margin-top:11px;">
                  <span style="display:inline-flex;gap:4px;align-items:center;font-family:var(--font-mono);font-size:0.65rem;color:var(--text-muted);">
                    Spec: ${citeChipsFromIndices(specRecord.citation_indices)}
                  </span>
                  <button type="button" class="btn-ghost-sm" data-open-kind="standard" data-open-id="${esc(specRecord.id)}">
                    Inspect ${esc(specRecord.code)} →
                  </button>
                </div>`
              : ''
          }
        </div>
      </div>

      <!-- IDTA v3.2 Release 26-01 Core Specifications Strip -->
      <div class="section-subhead">
        <h2>IDTA AAS v3.2 Core Specifications Suite (Release 26-01)</h2>
        <span style="font-family:var(--font-mono);font-size:0.69rem;color:var(--text-muted);">Click any spec to open details &amp; citations</span>
      </div>
      <div class="specs-strip">
        ${idtaSpecs
          .map(
            s => `
          <button type="button" class="spec-mini-card" data-open-kind="standard" data-open-id="${esc(s.id)}">
            <span class="spec-code">${esc(s.code)}</span>
            <span class="spec-name">${esc(s.short_name || s.title)}</span>
            <span class="spec-meta">
              <span>${esc(s.version_or_edition || s.status)}</span>
              <span>${(s.citation_indices || []).slice(0, 2).map(n => `[${n}]`).join(' ')}</span>
            </span>
          </button>`
          )
          .join('')}
      </div>

      <!-- Sub-tab switcher: Submodels and standards -->
      <div class="section-subhead" id="aas-catalog-anchor">
        <div class="segmented" role="group" aria-label="Catalog section">
          <button type="button" class="seg-btn${state.aasSubTab === 'submodels' ? ' is-active' : ''}" data-aas-subtab="submodels">
            IDTA 02xxx Submodels <span class="seg-count">${DATA.submodels.length}</span>
          </button>
          <button type="button" class="seg-btn${state.aasSubTab === 'standards' ? ' is-active' : ''}" data-aas-subtab="standards">
            All Standards &amp; EU Laws <span class="seg-count">${DATA.standards.length}</span>
          </button>
        </div>
        <span class="match-readout">
          ${state.aasSubTab === 'submodels' ? `Showing <strong>${filteredSubmodels.length}</strong> / ${DATA.submodels.length} curated (of 58 published IDs)` : `Showing <strong>${filteredStandards.length}</strong> / ${DATA.standards.length} verified`}
        </span>
      </div>

      ${
        state.aasSubTab === 'submodels'
          ? `
        <div class="callout-row">
          <div class="callout-banner callout-info">
            <strong>Verified Official Catalog Scope:</strong> ${esc(DATA.submodels_meta.catalog_total_note)}
            <span style="margin-left:4px;">${citeChipsFromKeys(['spec-idta-submodels-repo', 'spec-idta-submodels-hub'])}</span>
          </div>
          <div class="callout-banner callout-warn">
            <strong>⚠ AIMC Template ID Fix:</strong> Asset Interfaces Mapping Configuration is <code>IDTA 02027</code> (<strong>NOT</strong> <code>IDTA 02024</code>, a draft Material Integration ref).
            ${aimc ? `<button type="button" class="btn-ghost-xs" style="margin-left:6px;" data-open-kind="submodel" data-open-id="${esc(aimc.id)}">Inspect 02027</button>` : ''}
          </div>
        </div>

        <div class="view-filter-bar">
          <input type="search" class="inline-search" id="sm-search-input" value="${esc(state.smSearch)}" placeholder="Filter IDTA 02006, Nameplate, PCF, Battery, AIMC…" aria-label="Search IDTA submodel templates">
          <div class="ctrl-group">
            <label class="filter-select-wrap" for="sm-domain-select">
              <span class="filter-label">Domain</span>
              <select id="sm-domain-select" class="filter-select">
                <option value="all">All domains (8)</option>
                ${Object.entries(DOMAIN_LABELS)
                  .map(([k, lbl]) => `<option value="${k}"${state.smDomain === k ? ' selected' : ''}>${lbl}</option>`)
                  .join('')}
              </select>
            </label>
            <label class="filter-select-wrap" for="sm-dpp-select">
              <span class="filter-label">EU DPP</span>
              <select id="sm-dpp-select" class="filter-select">
                <option value="all">All levels</option>
                <option value="core"${state.smDpp === 'core' ? ' selected' : ''}>Core (4)</option>
                <option value="high"${state.smDpp === 'high' ? ' selected' : ''}>High (11)</option>
                <option value="supporting"${state.smDpp === 'supporting' ? ' selected' : ''}>Supporting (8)</option>
                <option value="indirect"${state.smDpp === 'indirect' ? ' selected' : ''}>Indirect (2)</option>
              </select>
            </label>
            <label class="filter-select-wrap" for="sm-phase-select">
              <span class="filter-label">Phase</span>
              <select id="sm-phase-select" class="filter-select">
                <option value="all">All lifecycle phases</option>
                ${Object.entries(PHASE_LABELS)
                  .map(([k, lbl]) => `<option value="${k}"${state.smPhase === k ? ' selected' : ''}>${lbl}</option>`)
                  .join('')}
              </select>
            </label>
          </div>
        </div>

        <div class="submodel-grid">
          ${
            filteredSubmodels.length
              ? filteredSubmodels
                  .map(s => {
                    const isAimc = s.idta_number.includes('02027');
                    const dppCol =
                      s.dpp_relevance === 'core'
                        ? 'var(--c-eu-gold)'
                        : s.dpp_relevance === 'high'
                        ? 'var(--c-dataspace)'
                        : 'var(--c-bedrock)';
                    return `
                    <button type="button" class="submodel-card${isAimc ? ' is-aimc' : ''}" style="--sm-color:${dppCol}" data-open-kind="submodel" data-open-id="${esc(s.id)}">
                      <div class="sm-head">
                        <span>
                          <span class="sm-id">${esc(s.idta_number)}</span>
                          <span class="sm-ver">v${esc(s.version)}</span>
                        </span>
                        <span class="dpp-badge dpp-${esc(s.dpp_relevance)}">DPP: ${esc(s.dpp_relevance)}</span>
                      </div>
                      <div class="sm-title">${esc(s.name)}</div>
                      <div class="sm-role">${esc(s.semantic_role)}</div>
                      ${isAimc ? `<div class="tool-alert">Correction: Official ID is 02027 (not 02024)</div>` : ''}
                      <div class="sm-tags">
                        <span class="phase-tag">${esc(DOMAIN_LABELS[s.domain_group] || s.domain_group)}</span>
                        ${(s.lifecycle_phases || []).slice(0, 2).map(p => `<span class="phase-tag">${esc(PHASE_LABELS[p] || p)}</span>`).join('')}
                        ${(s.semantic_dictionaries || []).slice(0, 2).map(d => `<span class="lang-chip">${esc(d)}</span>`).join('')}
                      </div>
                      <div class="tool-foot">
                        <span style="font-family:var(--font-mono);color:var(--text-muted);">${esc(s.release_date || 'published')}</span>
                        <span class="node-cites">${(s.citation_indices || []).map(n => `<span class="cite-chip-demo">[${n}]</span>`).join('')}</span>
                      </div>
                    </button>`;
                  })
                  .join('')
              : `<div class="district-empty">No IDTA submodel templates match the current filters.</div>`
          }
        </div>`
          : `
        <div class="view-filter-bar">
          <input type="search" class="inline-search" id="std-search-input" value="${esc(state.stdSearch)}" placeholder="Search IEC 63278, ISO 23247, ESPR, JTC 24, ECLASS…" aria-label="Search standards and regulations">
          <label class="filter-select-wrap" for="std-cat-select">
            <span class="filter-label">Category</span>
            <select id="std-cat-select" class="filter-select">
              <option value="all">All categories (${DATA.standards.length})</option>
              ${Object.keys(DATA.stats.by_standard_category).map(k => [k, STD_CAT_LABELS[k] || k])
                .map(([k, lbl]) => `<option value="${k}"${state.stdCat === k ? ' selected' : ''}>${lbl} (${DATA.stats.by_standard_category[k] || 0})</option>`)
                .join('')}
            </select>
          </label>
        </div>
        <div class="data-table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Code</th>
                <th>Title &amp; Summary</th>
                <th>Category</th>
                <th>Body</th>
                <th>Status</th>
                <th>Citations</th>
              </tr>
            </thead>
            <tbody>
              ${filteredStandards
                .map(
                  s => `
                <tr data-open-kind="standard" data-open-id="${esc(s.id)}" style="cursor:pointer;">
                  <td><span class="cit-idx">${esc(s.code)}</span>${s.version_or_edition ? `<div style="font-family:var(--font-mono);font-size:0.6rem;color:var(--text-muted);">${esc(s.version_or_edition)}</div>` : ''}</td>
                  <td>
                    <div class="cit-title">${esc(s.title)}</div>
                    <div class="cit-org">${esc(s.summary)}</div>
                  </td>
                  <td><span class="phase-tag">${esc(STD_CAT_LABELS[s.category] || s.category)}</span></td>
                  <td style="font-size:0.72rem;color:var(--text-secondary);">${esc(s.issuing_body)}</td>
                  <td><span class="delta-pill ${s.status === 'withdrawn' ? 'delta-split_or_divested' : s.status === 'published' || s.status === 'in-force' ? 'delta-added' : 'delta-updated'}">${esc(s.status)}</span></td>
                  <td><div class="node-cites">${citeChipsFromIndices(s.citation_indices, 3)}</div></td>
                </tr>`
                )
                .join('')}
            </tbody>
          </table>
        </div>`
      }
    `;
  }

  // ==========================================================================
  // VIEW 3: OSS TOOLKIT PIPELINE (6-STAGE HORIZONTAL FLOW)
  // ==========================================================================
  function renderToolkitView() {
    const sec = document.getElementById('view-toolkit');
    if (!sec) return;

    const allLangs = [...new Set(DATA.tools.flatMap(t => t.languages || []))].sort();
    const allLics = [...new Set(DATA.tools.map(t => t.license).filter(Boolean))].sort();
    const stageColors = {
      create: 'var(--c-bedrock)',
      sdk: 'var(--c-core)',
      validate: 'var(--c-eu-gold)',
      host: 'var(--c-oss)',
      view: 'var(--c-it)',
      exchange: 'var(--c-dataspace)'
    };

    const filteredTools = DATA.tools.filter(t => {
      if (state.toolLang !== 'all' && !(t.languages || []).includes(state.toolLang)) return false;
      if (state.toolLicense !== 'all' && t.license !== state.toolLicense) return false;
      if (state.toolMaturity !== 'all' && t.maturity !== state.toolMaturity) return false;
      return true;
    });

    const stages = [...DATA.toolkit_stages].sort((a, b) => a.order - b.order);

    sec.innerHTML = `
      <div class="plate-header" style="--plate-accent:var(--c-oss)">
        <div>
          <div class="plate-kicker">PLATE III · OPEN-SOURCE ENGINEERING STACK · FEEDBACK C-03 (FB-06)</div>
          <h1 class="plate-title">OSS Developer Toolkit Pipeline</h1>
          <p class="plate-desc">End-to-end 6-stage open-source workflow spanning <strong>${DATA.tools.length} verified repositories</strong>. Stage 3 (<strong>Validate</strong>) is intentionally placed <em>before and alongside</em> Stage 4 (Host) to reflect real CI/CD conformance testing.</p>
        </div>
        <div class="plate-actions">
          <button type="button" class="btn-ghost-sm" data-open-kind="entity" data-open-id="eclipse-digital-twin">
            Inspect Eclipse Digital Twin Umbrella →
          </button>
        </div>
      </div>

      <!-- Horizontal Architectural SVG Flow Rail -->
      <div class="pipeline-rail-svg-wrap" aria-label="6-stage pipeline schematic">
        <svg viewBox="0 0 1120 94" width="100%" height="94" style="min-width:680px;display:block;">
          <defs>
            <marker id="pipe-arr" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6" markerHeight="6" orient="auto">
              <path d="M1 1 L7 4 L1 7 z" fill="#34D399"/>
            </marker>
            <marker id="pipe-loop" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="5" markerHeight="5" orient="auto">
              <path d="M1 1 L7 4 L1 7 z" fill="#E6B84C"/>
            </marker>
          </defs>
          ${[
            { x: 12, label: '01 CREATE', sub: 'Author .aasx', col: '#4F9CF9' },
            { x: 198, label: '02 SDK', sub: 'Metamodel libs', col: '#38BDF8' },
            { x: 384, label: '03 VALIDATE', sub: 'CI/CD gate ★', col: '#E6B84C' },
            { x: 570, label: '04 HOST', sub: 'Repos & APIs', col: '#34D399' },
            { x: 756, label: '05 VIEW', sub: 'Browsers / DPP', col: '#A78BFA' },
            { x: 942, label: '06 EXCHANGE', sub: 'DSP/DCP / DTR', col: '#14E0D4' }
          ]
            .map((s, i) => {
              const arrow =
                i < 5
                  ? `<line x1="${s.x + 162}" y1="30" x2="${s.x + 183}" y2="30" stroke="#34D399" stroke-width="1.8" marker-end="url(#pipe-arr)"/>`
                  : '';
              return `
              <g>
                <rect x="${s.x}" y="8" width="160" height="44" rx="3" fill="var(--bg-recess)" stroke="${s.col}" stroke-width="${i === 2 ? 2 : 1.3}"/>
                <text x="${s.x + 80}" y="27" text-anchor="middle" fill="${s.col}" font-family="var(--font-mono)" font-size="11.5" font-weight="700">${s.label}</text>
                <text x="${s.x + 80}" y="42" text-anchor="middle" fill="var(--text-muted)" font-family="var(--font-sans)" font-size="10">${s.sub}</text>
              </g>${arrow}`;
            })
            .join('')}
          <!-- CI/CD loop-back arc between Host and Validate -->
          <path d="M 650 52 C 650 72, 464 72, 464 56" fill="none" stroke="#E6B84C" stroke-width="1.4" stroke-dasharray="4 3" marker-end="url(#pipe-loop)"/>
          <text x="557" y="86" text-anchor="middle" fill="#E6B84C" font-family="var(--font-mono)" font-size="9.5" font-weight="600" letter-spacing="0.04em">REST API CONFORMANCE LOOP (PRE &amp; POST HOST)</text>
        </svg>
      </div>

      <!-- Operational Status Highlights -->
      <div class="callout-row">
        <div class="callout-banner callout-warn">
          <strong>Live Status Note — Validation Service:</strong> Hosted <code>validation-service.admin-shell-io.com</code> returned <strong>HTTP 502</strong> on <code>2026-12-05</code>; run <code>aas-test-engines</code> locally in CLI/CI pipelines. ${citeChipsFromKeys(['tool-aas-test-engines'])}
        </div>
        <div class="callout-banner callout-info">
          <strong>Repo Lifecycle Notes:</strong> <code>factoryx-edc</code> archived <code>2026-06-29</code> (phase completion); <code>eclipse-aas4j/aas4j</code> active (GitHub redirect); <code>FraunhoferIOSB/FAAAST-Service</code> active. ${citeChipsFromKeys(['tool-factoryx-gh', 'tool-aas4j', 'tool-faaast-gh'])}
        </div>
      </div>

      <!-- Filter Bar -->
      <div class="view-filter-bar">
        <div class="ctrl-group">
          <label class="filter-select-wrap" for="tool-lang-select">
            <span class="filter-label">Language</span>
            <select id="tool-lang-select" class="filter-select">
              <option value="all">All languages</option>
              ${allLangs.map(l => `<option value="${esc(l)}"${state.toolLang === l ? ' selected' : ''}>${esc(l)}</option>`).join('')}
            </select>
          </label>
          <label class="filter-select-wrap" for="tool-lic-select">
            <span class="filter-label">SPDX</span>
            <select id="tool-lic-select" class="filter-select">
              <option value="all">All licenses</option>
              ${allLics.map(l => `<option value="${esc(l)}"${state.toolLicense === l ? ' selected' : ''}>${esc(l)}</option>`).join('')}
            </select>
          </label>
          <label class="filter-select-wrap" for="tool-mat-select">
            <span class="filter-label">Status</span>
            <select id="tool-mat-select" class="filter-select">
              <option value="all">All statuses</option>
              <option value="production"${state.toolMaturity === 'production' ? ' selected' : ''}>Production</option>
              <option value="active"${state.toolMaturity === 'active' ? ' selected' : ''}>Active</option>
              <option value="archived"${state.toolMaturity === 'archived' ? ' selected' : ''}>Archived</option>
            </select>
          </label>
        </div>
        <span class="match-readout">Showing <strong>${filteredTools.length}</strong> / ${DATA.tools.length} repos</span>
      </div>

      <!-- 6-Stage Columns -->
      <div class="pipeline-columns">
        ${stages
          .map(st => {
            const list = filteredTools.filter(t => t.stage === st.id);
            const col = stageColors[st.id] || 'var(--c-oss)';
            return `
            <div class="pipe-col${st.id === 'validate' ? ' is-highlight' : ''}" style="--pipe-color:${col}">
              <div class="pipe-col-num">
                <span>STAGE 0${st.order}</span>
                <span>${list.length} repo${list.length === 1 ? '' : 's'}</span>
              </div>
              <div class="pipe-col-title">${esc(st.label.replace(/^\d+\.\s*/, ''))}</div>
              <div class="pipe-col-desc">${esc(st.description)}</div>
              ${
                list.length
                  ? list
                      .map(t => {
                        const isArch = t.maturity === 'archived';
                        const has502 = (t.notes || '').includes('502');
                        const hasRedirect = (t.notes || '').toLowerCase().includes('redirect');
                        return `
                      <div class="tool-card${isArch ? ' is-archived' : ''}" data-open-kind="tool" data-open-id="${esc(t.id)}" role="button" tabindex="0">
                        <div class="tool-name-row">
                          <span style="display:inline-flex;align-items:center;gap:5px;">
                            <i class="mat-dot mat-${esc(t.maturity || 'active')}" title="${esc(MATURITY_LABELS[t.maturity] || t.maturity)}"></i>
                            <span class="tool-name">${esc(t.short_name || t.name)}</span>
                          </span>
                          <span class="tool-lic">${esc(t.license)}</span>
                        </div>
                        <div class="tool-summary">${esc(t.summary)}</div>
                        ${t.aas_spec_support ? `<div class="tool-spec">${esc(t.aas_spec_support)}</div>` : ''}
                        <div class="tool-langs">
                          ${(t.languages || []).map(l => `<span class="lang-chip">${esc(l)}</span>`).join('')}
                        </div>
                        ${has502 ? `<div class="tool-alert">⚠ Online UI HTTP 502 · use local CLI</div>` : ''}
                        ${isArch ? `<div class="tool-alert tool-alert-archived">Archived 2026-06-29</div>` : ''}
                        ${hasRedirect && !isArch && !has502 ? `<div class="tool-alert" style="border-color:rgba(56,189,248,0.4);color:var(--c-core);background:var(--c-core-soft);">ℹ Active · GitHub redirect noted</div>` : ''}
                        <div class="tool-foot">
                          <a href="${esc(safeUrl(t.repo_url || t.url))}" target="_blank" rel="noopener noreferrer" data-stop-card="1">GitHub ↗</a>
                          <span class="node-cites">${citeChipsFromIndices(t.citation_indices, 2)}</span>
                        </div>
                      </div>`;
                      })
                      .join('')
                  : `<div class="district-empty">No matches</div>`
              }
            </div>`;
          })
          .join('')}
      </div>
    `;
  }

  // ==========================================================================
  // VIEW 4: LIFECYCLE SYNC (IEC 62890)
  // ==========================================================================
  const LIFECYCLE_PHASES = {
    type: {
      key: 'type',
      order: '01',
      title: 'TYPE · As-Designed Blueprint',
      assetKind: 'Type',
      color: 'var(--c-bedrock)',
      hex: '#4F9CF9',
      subPhases: ['design-engineering', 'procurement-sales', 'cross-lifecycle'],
      summary: 'Product family specification prior to serialization: CAD/ECAD engineering models, generic technical properties, catalog commercial data, tender documents, and baseline LCA / PCF calculations.',
      telemetry: 'Receives aggregated field failure patterns, maintenance frequencies, real energy profiles, and recycling disassembly yield from Instance & Circular phases to improve the next product generation.',
      standardIds: ['iec-62890', 'iec-63278-1', 'idta-01001', 'iso-23247-1', 'eclass-17-0', 'iec-cdd', 'iec-61360'],
      json: `{
  "assetInformation": {
    "assetKind": "Type",
    "globalAssetId": "https://example.org/01/04099887766554",
    "specificAssetIds": [
      {
        "name": "productFamily",
        "value": "AX-Drive-Gen4"
      }
    ]
  },
  "relatedTemplates": [
    "TechnicalData (02003)",
    "HandoverDoc (02004)",
    "3DModels (02026)",
    "BOM (02011)"
  ]
}`
    },
    batch: {
      key: 'batch',
      order: '02',
      title: 'BATCH · Lot / Series (New in AAS v3.2)',
      assetKind: 'Batch',
      color: 'var(--c-oss)',
      hex: '#34D399',
      subPhases: ['manufacturing-production', 'cross-lifecycle'],
      summary: 'First-class AAS v3.2 `assetKind: "Batch"` linking a product Type to a production lot, chemical batch, coil, or series run. Essential for ESPR/DPP batch-level passports, supplier material certificates, and lot-specific Carbon Footprint (PCF).',
      telemetry: 'Links mes/recipe parameters, material genealogy, and test-bench QA measurements from shop-floor production lines into sovereign supply-chain dataspaces.',
      standardIds: ['idta-01001', 'iec-62890', 'iec-63278-4', 'eu-espr-2024-1781', 'eu-battery-reg-2023-1542', 'iso-23247-5'],
      json: `{
  "assetInformation": {
    "assetKind": "Batch",
    "globalAssetId": "https://example.org/01/04099887766554/10/B2026-441",
    "assetType": "https://example.org/01/04099887766554",
    "specificAssetIds": [
      {
        "name": "batchId",
        "value": "B2026-441"
      },
      {
        "name": "productionPlant",
        "value": "DE-STG-02"
      }
    ]
  },
  "relatedTemplates": [
    "CarbonFootprint (02023)",
    "DPP (02099-1)",
    "BatteryPassport (02035)"
  ]
}`
    },
    instance: {
      key: 'instance',
      order: '03',
      title: 'INSTANCE · As-Built → Operated → Maintained',
      assetKind: 'Instance',
      color: 'var(--c-dataspace)',
      hex: '#14E0D4',
      subPhases: ['commissioning-integration', 'operations-maintenance', 'service-repair', 'cross-lifecycle'],
      summary: 'Uniquely serialized physical asset linked via an `IEC 61406` Identification Link (QR/DataMatrix/RFID). Tracks commissioning, OPC UA / AID / AIMC live telemetry bindings (`02017` + `02027`), time series, service logs, firmware SBOM, and spare parts.',
      telemetry: 'Streams real-time operational condition, anomalies, energy usage, and cyber-security vulnerability patches (CRA) both to plant operators and back to Type engineering.',
      standardIds: ['iec-61406-1', 'iec-61406-2', 'iec-62541-opc-ua', 'opc-30270-i4aas', 'eu-data-act-2023-2854', 'eu-cra-2024-2847'],
      json: `{
  "assetInformation": {
    "assetKind": "Instance",
    "globalAssetId": "https://example.org/01/04099887766554/21/SN-90042817",
    "assetType": "https://example.org/01/04099887766554",
    "specificAssetIds": [
      {
        "name": "serialNumber",
        "value": "SN-90042817"
      }
    ]
  },
  "relatedTemplates": [
    "Nameplate (02006)",
    "TimeSeries (02008)",
    "AID (02017)",
    "AIMC (02027)"
  ]
}`
    },
    circular: {
      key: 'circular',
      order: '04',
      title: 'CIRCULAR DPP · End-of-Life & Reuse',
      assetKind: 'Instance',
      color: 'var(--c-eu-gold)',
      hex: '#E6B84C',
      subPhases: ['end-of-life-recycling', 'service-repair', 'cross-lifecycle'],
      summary: 'Closes the industrial loop under the EU ESPR (Reg. 2024/1781) and EU Batteries Regulation (2023/1542): state-of-health (SoH), repairability, hazardous material declarations, dismantling instructions, remanufacturing history, and recycled-content recovery.',
      telemetry: 'Feeds material recovery metrics, component longevity, and teardown friction straight back into Type R&D (eco-design durability by design, FB-01).',
      standardIds: ['eu-espr-2024-1781', 'eu-battery-reg-2023-1542', 'eu-dpp-decision-2026-1736', 'din-dke-spec-99100', 'iec-62890'],
      json: `{
  "assetInformation": {
    "assetKind": "Instance",
    "globalAssetId": "https://example.org/01/04099887766554/21/SN-90042817"
  },
  "relatedTemplates": [
    "DigitalProductPassport (02099-1)",
    "BatteryPassport (02035 · 7 parts)",
    "CarbonFootprint (02023)"
  ],
  "exampleCondition": {
    "dppStatus": "second-life-eligible",
    "sohPercent": 86.4
  }
}`
    }
  };

  function renderLifecycleView() {
    const sec = document.getElementById('view-lifecycle');
    if (!sec) return;

    const ph = LIFECYCLE_PHASES[state.lcPhase] || LIFECYCLE_PHASES.type;
    const applicableSubmodels = DATA.submodels.filter(s =>
      (s.lifecycle_phases || []).some(p => ph.subPhases.includes(p))
    );
    // Fallback filter for standards matching our IDs or keywords
    const applicableStandards = ph.standardIds
      .map(id => standardsById.get(id))
      .filter(Boolean);
    // Add any JTC 24 standards for circular phase
    if (state.lcPhase === 'circular') {
      for (const s of DATA.standards) {
        if (s.category === 'european-standard' && !applicableStandards.includes(s) && applicableStandards.length < 8) {
          applicableStandards.push(s);
        }
      }
    }

    const activeStroke = key => (state.lcPhase === key ? '3.5' : '1.4');
    const activeOp = key => (state.lcPhase === key ? '1' : '0.68');

    sec.innerHTML = `
      <div class="plate-header" style="--plate-accent:var(--c-dataspace)">
        <div>
          <div class="plate-kicker">PLATE IV · IEC 62890:2020 LIFECYCLE SYNCHRONIZATION</div>
          <h1 class="plate-title">Type ⇄ Batch ⇄ Instance ⇄ Circular DPP</h1>
          <p class="plate-desc">Continuous bidirectional digital thread synchronizing engineering blueprints (<code>Type</code>), v3.2 series/lots (<code>Batch</code>), serialized live field assets (<code>Instance</code>), and circular EU Digital Product Passports. ${citeChipsFromKeys(['std-iec-62890', 'spec-idta-01001', 'eu-espr-2024'])}</p>
        </div>
        <div class="plate-actions">
          <button type="button" class="btn-ghost-sm" id="lc-toggle-anim">
            ${state.lcPaused ? '▶ Resume Flow' : '⏸ Pause Flow'}
          </button>
        </div>
      </div>

      <div class="lifecycle-layout">
        <!-- Animated Radial SVG Cycle Diagram -->
        <div class="cycle-stage-card${state.lcPaused ? ' is-paused' : ''}">
          <svg class="cycle-svg" viewBox="0 0 500 500" role="img" aria-label="Interactive IEC 62890 lifecycle cycle diagram">
            <defs>
              <marker id="lc-fwd" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
                <path d="M1 1.5 L9 5 L1 8.5 z" fill="#14E0D4"/>
              </marker>
              <marker id="lc-rev" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
                <path d="M1 1.5 L9 5 L1 8.5 z" fill="#F59E0B"/>
              </marker>
            </defs>

            <!-- Subtle Blueprint Coordinate Rings -->
            <circle cx="250" cy="250" r="222" fill="none" stroke="var(--border-subtle)" stroke-dasharray="2 6"/>
            <line x1="250" y1="28" x2="250" y2="472" stroke="var(--border-subtle)" stroke-dasharray="3 6"/>
            <line x1="28" y1="250" x2="472" y2="250" stroke="var(--border-subtle)" stroke-dasharray="3 6"/>

            <!-- Animated Forward Outer Orbital Ring (Clockwise: Type -> Batch -> Instance -> Circular) -->
            <circle cx="250" cy="250" r="206" fill="none" stroke="#14E0D4" stroke-width="2" class="orbit-dash-fwd" opacity="0.72"/>
            <!-- Animated Feedback Inner Telemetry Ring (Counter-Clockwise: Ops -> Engineering) -->
            <circle cx="250" cy="250" r="95" fill="none" stroke="#F59E0B" stroke-width="2" class="orbit-dash-rev" opacity="0.78"/>

            <!-- Directional Flow Arrows between Quadrants -->
            <path d="M 224 46 Q 250 38 276 46" fill="none" stroke="#14E0D4" stroke-width="2.4" marker-end="url(#lc-fwd)"/>
            <path d="M 454 224 Q 462 250 454 276" fill="none" stroke="#14E0D4" stroke-width="2.4" marker-end="url(#lc-fwd)"/>
            <path d="M 276 454 Q 250 462 224 454" fill="none" stroke="#14E0D4" stroke-width="2.4" marker-end="url(#lc-fwd)"/>
            <path d="M 46 276 Q 38 250 46 224" fill="none" stroke="#14E0D4" stroke-width="2.4" marker-end="url(#lc-fwd)"/>

            <!-- Live Feedback Arrowhead Label -->
            <path d="M 166 292 Q 142 250 166 208" fill="none" stroke="#F59E0B" stroke-width="2.1" marker-end="url(#lc-rev)"/>
            <path d="M 334 208 Q 358 250 334 292" fill="none" stroke="#F59E0B" stroke-width="1.5" opacity="0.5"/>

            <!-- 4 Clickable Quadrant Plates (Wide r=109..192 ring, mathematically centered text) -->
            <!-- Q1 (Top-Left): TYPE -->
            <g class="cycle-quad-btn" data-lc-phase="type" opacity="${activeOp('type')}">
              <path d="M 240 58 A 192 192 0 0 0 58 240 L 141 240 A 109 109 0 0 1 240 141 Z" fill="rgba(79,156,249,0.22)" stroke="#4F9CF9" stroke-width="${activeStroke('type')}"/>
              <text x="144" y="131" text-anchor="middle" fill="#4F9CF9" font-family="var(--font-mono)" font-size="8.8" font-weight="700">01 · TYPE</text>
              <text x="144" y="148" text-anchor="middle" fill="var(--text-primary)" font-family="var(--font-display)" font-size="15.5" font-weight="700">AS-DESIGNED</text>
              <text x="144" y="161" text-anchor="middle" fill="var(--text-secondary)" font-family="var(--font-sans)" font-size="8.8">Blueprint &amp; Specs</text>
            </g>

            <!-- Q2 (Top-Right): BATCH (v3.2) -->
            <g class="cycle-quad-btn" data-lc-phase="batch" opacity="${activeOp('batch')}">
              <path d="M 260 58 A 192 192 0 0 1 442 240 L 359 240 A 109 109 0 0 0 260 141 Z" fill="rgba(52,211,153,0.20)" stroke="#34D399" stroke-width="${activeStroke('batch')}"/>
              <text x="342" y="132" text-anchor="middle" fill="#34D399" font-family="var(--font-mono)" font-size="8.2" font-weight="700">02 · BATCH (v3.2)</text>
              <text x="346" y="149" text-anchor="middle" fill="var(--text-primary)" font-family="var(--font-display)" font-size="15" font-weight="700">LOT / SERIES</text>
              <text x="348" y="162" text-anchor="middle" fill="var(--text-secondary)" font-family="var(--font-sans)" font-size="8.6">Production Run</text>
            </g>

            <!-- Q3 (Bottom-Right): INSTANCE -->
            <g class="cycle-quad-btn" data-lc-phase="instance" opacity="${activeOp('instance')}">
              <path d="M 442 260 A 192 192 0 0 1 260 442 L 260 359 A 109 109 0 0 0 359 260 Z" fill="rgba(20,224,212,0.20)" stroke="#14E0D4" stroke-width="${activeStroke('instance')}"/>
              <text x="358" y="341" text-anchor="middle" fill="#14E0D4" font-family="var(--font-mono)" font-size="8.4" font-weight="700">03 · INSTANCE</text>
              <text x="356" y="357" text-anchor="middle" fill="var(--text-primary)" font-family="var(--font-display)" font-size="15" font-weight="700">BUILT &amp; OPS</text>
              <text x="354" y="370" text-anchor="middle" fill="var(--text-secondary)" font-family="var(--font-sans)" font-size="8.5">IEC 61406 ID Link</text>
            </g>

            <!-- Q4 (Bottom-Left): CIRCULAR DPP -->
            <g class="cycle-quad-btn" data-lc-phase="circular" opacity="${activeOp('circular')}">
              <path d="M 240 442 A 192 192 0 0 1 58 260 L 141 260 A 109 109 0 0 0 240 359 Z" fill="rgba(230,184,76,0.20)" stroke="#E6B84C" stroke-width="${activeStroke('circular')}"/>
              <text x="148" y="341" text-anchor="middle" fill="#E6B84C" font-family="var(--font-mono)" font-size="8.6" font-weight="700">04 · CIRCULAR</text>
              <text x="148" y="357" text-anchor="middle" fill="var(--text-primary)" font-family="var(--font-display)" font-size="15" font-weight="700">EU DPP / EOL</text>
              <text x="148" y="370" text-anchor="middle" fill="var(--text-secondary)" font-family="var(--font-sans)" font-size="8.6">Reuse &amp; Recycling</text>
            </g>

            <!-- Center Digital Thread Core -->
            <circle cx="250" cy="250" r="76" fill="var(--bg-recess)" stroke="${ph.hex}" stroke-width="2.2"/>
            <polygon points="250,204 282,250 250,296 218,250" fill="rgba(56,189,248,0.12)" stroke="#38BDF8" stroke-width="1.2"/>
            <text x="250" y="236" text-anchor="middle" fill="var(--c-dataspace)" font-family="var(--font-mono)" font-size="9.5" font-weight="700">IEC 62890</text>
            <text x="250" y="254" text-anchor="middle" fill="var(--text-primary)" font-family="var(--font-display)" font-size="16" font-weight="700">DIGITAL THREAD</text>
            <text x="250" y="269" text-anchor="middle" fill="#F59E0B" font-family="var(--font-mono)" font-size="8.5">↺ LIVE TELEMETRY</text>

            <!-- Edge Legend Labels -->
            <text x="250" y="19" text-anchor="middle" fill="#14E0D4" font-family="var(--font-mono)" font-size="9.5" font-weight="600">→ FORWARD DIGITAL SPEC FLOW →</text>
            <text x="250" y="489" text-anchor="middle" fill="#F59E0B" font-family="var(--font-mono)" font-size="9.5" font-weight="600">↺ OPERATIONAL TELEMETRY &amp; CIRCULAR FEEDBACK ↺</text>
          </svg>

          <div class="phase-selector-strip" role="tablist" aria-label="Lifecycle phase selector">
            ${Object.values(LIFECYCLE_PHASES)
              .map(
                p => `
              <button type="button" role="tab" aria-selected="${state.lcPhase === p.key}" class="phase-tab-btn${state.lcPhase === p.key ? ' is-active' : ''}" data-lc-phase="${p.key}" style="--ph-c:${p.color}">
                <div class="phase-tab-k">${p.order} · ${p.assetKind}</div>
                <div class="phase-tab-t">${p.key === 'type' ? 'Type' : p.key === 'batch' ? 'Batch (v3.2)' : p.key === 'instance' ? 'Instance' : 'Circular DPP'}</div>
              </button>`
              )
              .join('')}
          </div>
        </div>

        <!-- Right Phase Inspector -->
        <div class="lifecycle-detail-panel">
          <div class="blueprint-card" style="border-top:3px solid ${ph.color}">
            <div class="blueprint-card-head">
              <h2 class="blueprint-card-title" style="color:${ph.color}">${esc(ph.title)}</h2>
              <span class="drw-badge">assetKind: <code>${esc(ph.assetKind)}</code></span>
            </div>
            <p style="margin:0 0 10px;font-size:0.82rem;color:var(--text-primary);line-height:1.48;">${esc(ph.summary)}</p>
            <div class="drw-diff-box" style="margin-bottom:10px;">
              <strong>↺ Bidirectional Telemetry Feedback:</strong> ${esc(ph.telemetry)}
            </div>
            <div class="drw-section-title">Example lifecycle record · asset information and related templates</div>
            <pre class="mm-inspector-code"><code>${esc(ph.json)}</code></pre>
          </div>

          <div class="blueprint-card">
            <div class="blueprint-card-head">
              <h2 class="blueprint-card-title">Applicable IDTA 02xxx Submodels (${applicableSubmodels.length})</h2>
              <button type="button" class="btn-ghost-xs" data-goto-view="aas">Full Catalog →</button>
            </div>
            <div class="mini-link-list">
              ${applicableSubmodels
                .map(
                  s => `
                <button type="button" class="mini-link-card" style="--ml-c:${ph.color}" data-open-kind="submodel" data-open-id="${esc(s.id)}">
                  <span style="display:flex;justify-content:space-between;gap:6px;">
                    <code style="font-size:0.71rem;font-weight:700;color:${ph.color};">${esc(s.idta_number)}</code>
                    <span class="dpp-badge dpp-${esc(s.dpp_relevance)}">${esc(s.dpp_relevance)}</span>
                  </span>
                  <span style="font-size:0.75rem;font-weight:600;color:var(--text-primary);">${esc(s.short_name || s.name)}</span>
                </button>`
                )
                .join('')}
            </div>
          </div>

          <div class="blueprint-card">
            <div class="blueprint-card-head">
              <h2 class="blueprint-card-title">Governing Standards &amp; EU Regulations (${applicableStandards.length})</h2>
            </div>
            <div class="mini-link-list">
              ${applicableStandards
                .map(
                  s => `
                <button type="button" class="mini-link-card" style="--ml-c:var(--c-eu-gold)" data-open-kind="standard" data-open-id="${esc(s.id)}">
                  <code style="font-size:0.71rem;font-weight:700;color:var(--c-eu-gold);">${esc(s.code)}</code>
                  <span style="font-size:0.74rem;font-weight:600;color:var(--text-primary);">${esc(s.short_name || s.title)}</span>
                </button>`
                )
                .join('')}
            </div>
          </div>
        </div>
      </div>
    `;
  }

  // ==========================================================================
  // VIEW 5: DATASPACE MATURITY MATRIX (ADDRESSES C-02 / FB-05)
  // ==========================================================================
  function renderDataspacesView() {
    const sec = document.getElementById('view-dataspaces');
    if (!sec) return;

    const allL3 = DATA.entities.filter(e => e.layer === '3-dataspace-infra');
    const filtered = allL3.filter(e => state.dsDistrict === 'all' || e.district === state.dsDistrict);
    const catena = entitiesById.get('catena-x');

    const tiers = [
      {
        id: 'production',
        title: 'Live Production',
        sub: 'Active operational networks with paying/live company onboarding',
        color: 'var(--m-prod)'
      },
      {
        id: 'pilot-lighthouse',
        title: 'Pilot / Lighthouse',
        sub: 'Live technical pilots, transition associations & EU reference stacks',
        color: 'var(--m-pilot)'
      },
      {
        id: 'funded-consortium',
        title: 'Funded Consortium',
        sub: 'Active BMWE / EU funded R&D programmes & sector build-out',
        color: 'var(--m-consortium)'
      },
      {
        id: 'completed',
        title: 'Completed Phase',
        sub: 'Initial funded project phase ended (2024–2026); deliverables handed off',
        color: 'var(--m-completed)'
      }
    ];
    const specTier = filtered.filter(e => e.maturity === 'standard-published');

    const total = Math.max(1, filtered.length);
    const distShort = {
      'manufacturing-x-dataspaces': 'Manufacturing-X',
      'dataspace-building-blocks': 'Building Block',
      'sibling-dataspaces': 'Sibling / Sector'
    };

    sec.innerHTML = `
      <div class="plate-header" style="--plate-accent:var(--c-dataspace)">
        <div>
          <div class="plate-kicker">PLATE V · MATURITY TRANSPARENCY · FEEDBACK C-02 (FB-05)</div>
          <h1 class="plate-title">Dataspace Maturity Matrix</h1>
          <p class="plate-desc">Directly addressing LinkedIn feedback <code>C-02</code>: never blur completed R&amp;D consortia with live operational dataspaces. All <strong>${allL3.length} Layer 3 entities</strong> organized by verified maturity as of <code>2026-12-05</code>.</p>
        </div>
        <div class="plate-actions">
          <div class="segmented" role="group" aria-label="Matrix layout">
            <button type="button" class="seg-btn${state.dsLayout === 'matrix' ? ' is-active' : ''}" data-ds-layout="matrix">Swimlane Matrix</button>
            <button type="button" class="seg-btn${state.dsLayout === 'table' ? ' is-active' : ''}" data-ds-layout="table">Comparison Table</button>
          </div>
        </div>
      </div>

      <!-- Catena-X Verified Live Production Surge KPI Callout -->
      <div class="catena-kpi-banner">
        <div>
          <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:4px;">
            <span class="drw-badge" style="color:var(--m-prod);border-color:rgba(16,185,129,0.5);background:rgba(16,185,129,0.14);">
              <i class="mat-dot mat-production"></i> LIVE PRODUCTION BENCHMARK
            </span>
            ${catena ? citeChipsFromIndices(catena.citation_indices) : ''}
          </div>
          <div class="catena-big-num">182 → 1,069 <span style="font-size:0.46em;color:var(--text-primary);letter-spacing:0.04em;">ACTIVE COMPANIES</span></div>
          <p style="margin:6px 0 0;font-size:0.8rem;color:var(--text-secondary);">
            <strong>Catena-X Automotive Network</strong> recorded a <strong>5.9× (+487%)</strong> operational surge between Dec 2025 and Sep 2026, integrating <strong>&gt;60 of the top 100</strong> global automotive suppliers on Eclipse Tractus-X &amp; EDC.
            <button type="button" class="btn-ghost-xs" style="margin-left:6px;" data-open-kind="entity" data-open-id="catena-x">Inspect Catena-X →</button>
          </p>
        </div>
        <div class="catena-bars" aria-label="Catena-X growth comparison bar chart">
          <div class="cbar-row">
            <div class="cbar-lbl"><span>Dec 2025 · Catena-X</span><strong>182 orgs</strong></div>
            <div class="cbar-track"><div class="cbar-fill" style="width:17%;background:var(--c-core);"></div></div>
          </div>
          <div class="cbar-row">
            <div class="cbar-lbl"><span>Sep 2026 · Catena-X (Verified)</span><strong style="color:var(--m-prod);">1,069 orgs (+487%)</strong></div>
            <div class="cbar-track"><div class="cbar-fill" style="width:100%;background:linear-gradient(90deg, var(--c-dataspace), var(--m-prod));"></div></div>
          </div>
          <div style="font-family:var(--font-mono);font-size:0.62rem;color:var(--text-muted);display:flex;justify-content:space-between;flex-wrap:wrap;gap:6px;">
            <span>Core stack: Tractus-X · EDC (DSP/DCP) · AAS DTR · SAMM</span>
            <span>Source: Catena-X Official</span>
          </div>
        </div>
      </div>

      <!-- Filter Strip -->
      <div class="view-filter-bar">
        <div class="ctrl-group">
          ${[
            ['all', `All Layer 3 (${allL3.length})`],
            ['manufacturing-x-dataspaces', `Manufacturing-X (${allL3.filter(e => e.district === 'manufacturing-x-dataspaces').length})`],
            ['dataspace-building-blocks', `Building Blocks (${allL3.filter(e => e.district === 'dataspace-building-blocks').length})`],
            ['sibling-dataspaces', `Sibling / Sector (${allL3.filter(e => e.district === 'sibling-dataspaces').length})`]
          ]
            .map(
              ([id, label]) =>
                `<button type="button" class="chip-toggle${state.dsDistrict === id ? ' is-active' : ''}" data-ds-dist="${id}">${label}</button>`
            )
            .join('')}
        </div>
        <span class="match-readout">Showing <strong>${filtered.length}</strong> entities</span>
      </div>

      <!-- Stacked Maturity Distribution Bar -->
      <div class="maturity-bar-stacked" title="Maturity tier share of displayed Layer 3 entities">
        ${[...tiers, { id: 'standard-published', title: 'Published Spec', color: 'var(--m-standard)' }]
          .map(t => {
            const cnt = filtered.filter(e => e.maturity === t.id).length;
            if (!cnt) return '';
            return `<div style="width:${((cnt / total) * 100).toFixed(2)}%;background:${t.color};" title="${t.title}: ${cnt}"></div>`;
          })
          .join('')}
      </div>

      ${
        state.dsLayout === 'matrix'
          ? `
        <div class="swimlane-grid">
          ${tiers
            .map(tier => {
              const items = filtered
                .filter(e => e.maturity === tier.id)
                .sort((a, b) => (a.id === 'catena-x' ? -1 : b.id === 'catena-x' ? 1 : (a.short_name || a.name).localeCompare(b.short_name || b.name)));
              return `
              <div class="swimlane-col" style="--sl-c:${tier.color}">
                <div class="swimlane-head">
                  <div class="swimlane-title"><i class="mat-dot mat-${tier.id}"></i>${tier.title}</div>
                  <span class="swimlane-cnt">${items.length}</span>
                </div>
                <div class="swimlane-sub">${tier.sub}</div>
                ${
                  items.length
                    ? items
                        .map(e => {
                          const fund = extractFunding(e);
                          const end = extractEndDate(e);
                          return `
                        <button type="button" class="ds-card" data-open-kind="entity" data-open-id="${esc(e.id)}">
                          <div class="ds-card-head">
                            <span class="ds-card-name">${esc(e.short_name || e.name)}</span>
                            ${e.v1_status !== 'added' ? `<code class="delta-pill delta-${esc(e.v1_status)}">${DELTA_LABELS[e.v1_status]?.short || e.v1_status}</code>` : ''}
                          </div>
                          ${e.id === 'catena-x' ? `<span class="node-surge-tag">182 → 1,069 active orgs</span>` : ''}
                          <div style="font-size:0.7rem;color:var(--text-secondary);line-height:1.33;">${esc(e.tagline)}</div>
                          <div class="ds-meta-row">
                            <span class="phase-tag">${esc(distShort[e.district] || e.district)}</span>
                            ${e.founded_or_launched ? `<span>Est. ${esc(e.founded_or_launched)}</span>` : ''}
                            ${fund ? `<span class="ds-funding-chip">${esc(fund)}</span>` : ''}
                            ${end ? `<span>End: ${esc(end)}</span>` : ''}
                          </div>
                          <div class="node-cites" style="margin-top:2px;">
                            ${(e.citation_indices || []).slice(0, 3).map(n => `<span class="cite-chip-demo">[${n}]</span>`).join('')}
                          </div>
                        </button>`;
                        })
                        .join('')
                    : `<div class="district-empty">None in this filter</div>`
                }
              </div>`;
            })
            .join('')}
        </div>

        ${
          specTier.length
            ? `
          <div class="specs-rail">
            <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;">
              <strong style="font-family:var(--font-display);font-size:1.05rem;letter-spacing:0.05em;text-transform:uppercase;display:inline-flex;align-items:center;gap:7px;">
                <i class="mat-dot mat-standard-published"></i> Published Protocol &amp; Interoperability Specs (${specTier.length})
              </strong>
              <span style="font-family:var(--font-mono);font-size:0.65rem;color:var(--text-muted);">Normative building blocks rather than live operator networks</span>
            </div>
            <div class="specs-rail-grid">
              ${specTier
                .map(
                  e => `
                <button type="button" class="ds-card" style="--sl-c:var(--m-standard)" data-open-kind="entity" data-open-id="${esc(e.id)}">
                  <div class="ds-card-head">
                    <span class="ds-card-name">${esc(e.name)}</span>
                    <span class="node-cites">${(e.citation_indices || []).slice(0, 2).map(n => `<span class="cite-chip-demo">[${n}]</span>`).join('')}</span>
                  </div>
                  <div style="font-size:0.7rem;color:var(--text-secondary);">${esc(e.tagline)}</div>
                </button>`
                )
                .join('')}
            </div>
          </div>`
            : ''
        }`
          : `
        <div class="data-table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Entity</th>
                <th>Category</th>
                <th>Maturity Tier</th>
                <th>Launched</th>
                <th>Funding / Phase Note</th>
                <th>Summary</th>
                <th>Citations</th>
              </tr>
            </thead>
            <tbody>
              ${filtered
                .map(e => {
                  const fund = extractFunding(e);
                  const end = extractEndDate(e);
                  return `
                  <tr data-open-kind="entity" data-open-id="${esc(e.id)}" style="cursor:pointer;">
                    <td><strong>${esc(e.short_name || e.name)}</strong></td>
                    <td><span class="phase-tag">${esc(distShort[e.district] || e.district)}</span></td>
                    <td><span style="display:inline-flex;align-items:center;gap:6px;white-space:nowrap;"><i class="mat-dot mat-${esc(e.maturity)}"></i>${esc(MATURITY_LABELS[e.maturity] || e.maturity)}</span></td>
                    <td style="font-family:var(--font-mono);font-size:0.7rem;">${esc(e.founded_or_launched || '—')}</td>
                    <td style="font-family:var(--font-mono);font-size:0.69rem;">
                      ${fund ? `<span class="ds-funding-chip">${esc(fund)}</span> ` : ''}
                      ${end ? `<span style="color:var(--text-muted);">End ${esc(end)}</span>` : !fund ? '—' : ''}
                    </td>
                    <td style="font-size:0.73rem;color:var(--text-secondary);">${esc(e.tagline)}</td>
                    <td><div class="node-cites">${citeChipsFromIndices(e.citation_indices, 3)}</div></td>
                  </tr>`;
                })
                .join('')}
            </tbody>
          </table>
        </div>`
      }
    `;
  }

  // ==========================================================================
  // VIEW 6: v1 -> v2 DIFF & COMMUNITY FEEDBACK LEDGER
  // ==========================================================================
  function renderDiffView() {
    const sec = document.getElementById('view-diff');
    if (!sec) return;

    const byV1 = DATA.stats.by_v1_status || {};
    const changedEntities = DATA.entities.filter(e => {
      if (state.diffStatus === 'changed') {
        return ['renamed', 'split_or_divested', 'updated', 'contextualized'].includes(e.v1_status);
      }
      if (state.diffStatus === 'all') return true;
      return e.v1_status === state.diffStatus;
    });

    const filteredFb = DATA.feedback_items.filter(f =>
      state.fbStatus === 'all' ? true : f.status === state.fbStatus
    );

    const statusOrder = { split_or_divested: 0, renamed: 1, contextualized: 2, updated: 3, retained: 4, added: 5 };
    const sortedDiff = [...changedEntities].sort(
      (a, b) => (statusOrder[a.v1_status] ?? 9) - (statusOrder[b.v1_status] ?? 9) || a.name.localeCompare(b.name)
    );

    const v1Color = st =>
      st === 'renamed'
        ? 'var(--c-core)'
        : st === 'split_or_divested'
        ? 'var(--c-consult)'
        : st === 'updated'
        ? 'var(--c-ot)'
        : st === 'contextualized'
        ? 'var(--c-it)'
        : st === 'added'
        ? 'var(--c-oss)'
        : 'var(--text-muted)';

    const headlineDeltas = [
      { k: 'Ministries (May 2025)', v: 'BMWK → BMWE · BMBF → BMFTR · +BMDS', id: 'bmwe', kind: 'entity' },
      { k: 'Corporate Split', v: 'Software AG → Cumulocity (MBO) + IBM', id: 'software-ag', kind: 'entity' },
      { k: 'Standards 2026', v: 'IEC 63278-4:2026 · ISO 23247-5 & -6:2026', id: 'iec-63278-4', kind: 'standard' },
      { k: 'AAS Release 26-01', v: 'AAS v3.2 (+Batch kind) · IDTA-01003-b Units', id: 'idta-01001', kind: 'standard' },
      { k: 'Submodel ID Fix', v: 'AIMC corrected: IDTA 02027 (NOT 02024)', id: 'idta-02027-asset-interfaces-mapping', kind: 'submodel' },
      { k: 'Production Scale', v: 'Catena-X surged 182 → 1,069 active orgs', id: 'catena-x', kind: 'entity' }
    ];

    sec.innerHTML = `
      <div class="plate-header" style="--plate-accent:var(--c-ot)">
        <div>
          <div class="plate-kicker">PLATE VI · PROVENANCE, ERRATA &amp; COMMUNITY ACCOUNTABILITY</div>
          <h1 class="plate-title">v1 (Dec 2025) → v2 (Dec 2026) Diff &amp; Feedback</h1>
          <p class="plate-desc">Full audit trail connecting the December 2025 graphic (<strong>38 mapped entries</strong>) to the expanded dataset (<strong>${DATA.entities.length} entities</strong>) and the community feedback ledger.</p>
        </div>
        <div class="plate-actions">
          <a class="btn-ghost-sm" href="../docs/feedback-resolution.md">Full feedback ledger and sources</a>
          <a class="btn-ghost-sm" href="${esc(safeUrl(DATA.feedback_meta.source_post_url))}" target="_blank" rel="noopener noreferrer">Original LinkedIn Post ↗</a>
        </div>
      </div>

      <!-- Side-by-Side Provenance Comparison -->
      <div class="provenance-grid">
        <div class="blueprint-card">
          <div class="blueprint-card-head">
            <h2 class="blueprint-card-title">Original v1 Graphic (2025-12-16)</h2>
            <span style="font-family:var(--font-mono);font-size:0.64rem;color:var(--text-muted);">38 entries · click to zoom</span>
          </div>
          <div class="v1-frame" id="v1-poster-frame" role="button" tabindex="0" aria-label="Open full-size preview of original v1 graphic">
            <img id="v1-inline-img" src="../assets/original-v1/german-digital-twin-ecosystem-v1-2025.jpg" alt="Original German Digital Twin Ecosystem v1 infographic published December 2025">
            <div class="v1-fallback" id="v1-inline-fallback" hidden>
              <strong>Original v1 image not bundled at relative path</strong>
              <p style="margin:6px 0 0;">Expected <code>../assets/original-v1/german-digital-twin-ecosystem-v1-2025.jpg</code>. Open from the full repository checkout to compare visually.</p>
            </div>
            <span class="v1-zoom-badge">⤢ Zoom full resolution</span>
          </div>
          <p style="margin:8px 0 0;font-size:0.72rem;color:var(--text-muted);">
            Visual errata fixed in v2: stray period in <em>"End-to-End. IoT"</em> (Siemens), casing of <code>HARTING</code> &amp; <code>TRUMPF</code>, Panel B pointer hitting Layer 3 instead of Layer 2 IDTA core, Step 4 pointing only at Academia, and buried OSS toolkit sidebar.
          </p>
        </div>

        <div class="blueprint-card">
          <div class="blueprint-card-head">
            <h2 class="blueprint-card-title">v2.0 Dataset Delta Breakdown (${DATA.entities.length} Entities)</h2>
            <span style="font-family:var(--font-mono);font-size:0.64rem;color:var(--c-oss);">100% accounted</span>
          </div>
          <div class="delta-stat-grid">
            ${[
              ['renamed', 'Renamed', byV1.renamed || 0, 'var(--c-core)'],
              ['split_or_divested', 'Divested', byV1.split_or_divested || 0, 'var(--c-consult)'],
              ['updated', 'Updated', byV1.updated || 0, 'var(--c-ot)'],
              ['contextualized', 'Context.', byV1.contextualized || 0, 'var(--c-it)'],
              ['retained', 'Retained', byV1.retained || 0, 'var(--text-secondary)'],
              ['added', 'Added in v2', byV1.added || 0, 'var(--c-oss)']
            ]
              .map(
                ([k, lbl, val, col]) => `
              <button type="button" class="delta-stat-box" style="--ds-c:${col}" data-diff-status="${k}">
                <div class="delta-stat-val" style="color:${col}">${val}</div>
                <div class="delta-stat-lbl">${lbl}</div>
              </button>`
              )
              .join('')}
          </div>
          <div class="drw-section-title">HEADLINE 2025 → 2026 SHIFTS</div>
          <div class="drw-rel-list">
            ${headlineDeltas
              .map(
                h => `
              <button type="button" class="drw-rel-item" data-open-kind="${h.kind}" data-open-id="${esc(h.id)}">
                <span><strong style="color:var(--text-primary);">${esc(h.k)}:</strong> <span style="color:var(--text-secondary);">${esc(h.v)}</span></span>
                <span style="font-family:var(--font-mono);color:var(--c-core);font-size:0.68rem;">→</span>
              </button>`
              )
              .join('')}
          </div>
        </div>
      </div>

      <!-- Structured v1 -> v2 Entity Diff Cards -->
      <div class="section-subhead">
        <h2>Structured Entity Diff Registry</h2>
        <span class="match-readout">Showing <strong>${sortedDiff.length}</strong> entries</span>
      </div>
      <div class="view-filter-bar">
        <div class="ctrl-group">
          ${[
            ['changed', `All v1 Deltas (${(byV1.renamed || 0) + (byV1.split_or_divested || 0) + (byV1.updated || 0) + (byV1.contextualized || 0)})`],
            ['renamed', `Renamed (${byV1.renamed || 0})`],
            ['split_or_divested', `Divested (${byV1.split_or_divested || 0})`],
            ['updated', `Updated (${byV1.updated || 0})`],
            ['contextualized', `Contextualized (${byV1.contextualized || 0})`],
            ['retained', `Retained (${byV1.retained || 0})`],
            ['added', `Added (${byV1.added || 0})`]
          ]
            .map(
              ([st, lbl]) =>
                `<button type="button" class="chip-toggle${state.diffStatus === st ? ' is-active' : ''}" data-diff-status="${st}">${lbl}</button>`
            )
            .join('')}
        </div>
      </div>

      <div class="diff-cards-grid">
        ${sortedDiff
          .map(
            e => `
          <button type="button" class="diff-card" style="--dc-c:${v1Color(e.v1_status)}" data-open-kind="entity" data-open-id="${esc(e.id)}">
            <div style="display:flex;align-items:center;justify-content:space-between;gap:6px;">
              <code class="delta-pill delta-${esc(e.v1_status)}">${esc(DELTA_LABELS[e.v1_status]?.full || e.v1_status)}</code>
              <span class="node-cites">${(e.citation_indices || []).slice(0, 3).map(n => `<span class="cite-chip-demo">[${n}]</span>`).join('')}</span>
            </div>
            ${e.v1_label && e.v1_status !== 'retained' ? `<div class="diff-old">v1: ${esc(e.v1_label)}</div>` : ''}
            <div class="diff-new">${esc(e.name)}</div>
            <div class="diff-note">${esc(e.v1_note || e.tagline)}</div>
          </button>`
          )
          .join('')}
      </div>

      <!-- LinkedIn Community Feedback Ledger -->
      <div class="section-subhead" id="feedback-ledger-anchor">
        <h2>LinkedIn Community Feedback Ledger (${DATA.feedback_items.length} Items)</h2>
        <div class="ctrl-group">
          <button type="button" class="chip-toggle${state.fbStatus === 'all' ? ' is-active' : ''}" data-fb-status="all">All (${DATA.feedback_items.length})</button>
          ${Object.entries(DATA.stats.by_feedback_status).map(([status, count]) => `
            <button type="button" class="chip-toggle${state.fbStatus === status ? ' is-active' : ''}" data-fb-status="${esc(status)}">${esc(status.replace(/_/g, ' '))} (${count})</button>
          `).join('')}
        </div>
      </div>

      <div class="callout-banner callout-warn" style="margin-bottom:12px;">
        <strong>Transparency &amp; Privacy Notice:</strong> ${esc(DATA.feedback_meta.privacy_note)}
      </div>

      <div class="fb-grid">
        ${filteredFb
          .map(f => {
            const isPartial = f.status === 'partially_addressed';
            return `
            <article class="fb-card${isPartial ? ' is-partial' : ''}">
              <div class="fb-head">
                <span style="display:inline-flex;align-items:center;gap:6px;">
                  <span class="fb-id">${esc(f.id)}</span>
                  <span class="phase-tag">${esc(commentIds(f)[0])}${commentIds(f).length > 1 ? ` +${commentIds(f).length - 1}` : ''}</span>
                  <span class="phase-tag">${esc(f.theme)}</span>
                </span>
                <span class="fb-status fb-status-${esc(f.status)}">${esc(f.status.replace(/_/g, ' '))}</span>
              </div>
              <div style="font-size:0.71rem;color:var(--text-muted);font-family:var(--font-mono);">
                ${esc(f.contributor_label)} · Priority: <strong style="color:var(--text-secondary);">${esc(f.severity_or_priority)}</strong>
              </div>
              <p style="margin:0;font-size:0.79rem;color:var(--text-primary);line-height:1.42;">${esc(f.summary)}</p>
              <div class="fb-action-box">
                <strong style="color:var(--c-dataspace);">v2 Action Taken:</strong> ${esc(f.action_taken)}
              </div>
              <div class="fb-affected">
                ${(f.affected_ids || [])
                  .slice(0, 8)
                  .map(id => {
                    const resolved = resolveAnyRecord(id);
                    return resolved
                      ? `<button type="button" class="affected-pill" data-open-kind="${resolved.kind}" data-open-id="${esc(id)}">${esc(resolved.label)}</button>`
                      : `<span class="phase-tag">${esc(id)}</span>`;
                  })
                  .join('')}
                ${(f.affected_ids || []).length > 8 ? `<button type="button" class="affected-pill" data-open-kind="feedback" data-open-id="${esc(f.id)}">+${f.affected_ids.length - 8} more</button>` : ''}
              </div>
              <div class="tool-foot">
                <button type="button" class="btn-ghost-xs" data-open-kind="feedback" data-open-id="${esc(f.id)}">Full item →</button>
                <span class="node-cites">${citeChipsFromIndices(f.citation_indices, 4)}</span>
              </div>
            </article>`;
          })
          .join('')}
      </div>
    `;

    // Attach graceful image fallback handler without inline JS attributes
    const v1Img = document.getElementById('v1-inline-img');
    const v1Fb = document.getElementById('v1-inline-fallback');
    if (v1Img && v1Fb) {
      v1Img.addEventListener('error', () => {
        v1Img.hidden = true;
        v1Fb.hidden = false;
      });
    }
  }

  function resolveAnyRecord(id) {
    if (entitiesById.has(id)) {
      const e = entitiesById.get(id);
      return { kind: 'entity', record: e, label: e.short_name || e.name };
    }
    if (standardsById.has(id)) {
      const s = standardsById.get(id);
      return { kind: 'standard', record: s, label: s.code };
    }
    if (submodelsById.has(id)) {
      const s = submodelsById.get(id);
      return { kind: 'submodel', record: s, label: s.idta_number };
    }
    if (toolsById.has(id)) {
      const t = toolsById.get(id);
      return { kind: 'tool', record: t, label: t.short_name || t.name };
    }
    if (feedbackById.has(id)) {
      const f = feedbackById.get(id);
      return { kind: 'feedback', record: f, label: f.id };
    }
    return null;
  }

  // ==========================================================================
  // VIEW 7: CITATIONS REGISTRY
  // ==========================================================================
  function renderCitationsView() {
    const sec = document.getElementById('view-citations');
    if (!sec) return;

    const q = state.citSearch.trim().toLowerCase();
    const allTypes = [...new Set(DATA.citations.map(c => c.type).filter(Boolean))].sort();

    let rows = DATA.citations.filter(c => {
      if (state.citTier !== 'all' && c.source_tier !== state.citTier) return false;
      if (state.citType !== 'all' && c.type !== state.citType) return false;
      if (q) {
        const hay = `${c.index} [${c.index}] ${c.key} ${c.title} ${c.authors_or_org} ${c.url} ${c.standard_id || ''} ${c.year || ''}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    if (state.citSort === 'year') {
      rows = [...rows].sort((a, b) => (b.year || 0) - (a.year || 0) || a.index - b.index);
    } else if (state.citSort === 'usage') {
      rows = [...rows].sort(
        (a, b) => (DATA.citation_usage[b.key]?.total || 0) - (DATA.citation_usage[a.key]?.total || 0) || a.index - b.index
      );
    } else if (state.citSort === 'tier') {
      rows = [...rows].sort((a, b) => (a.source_tier || '').localeCompare(b.source_tier || '') || a.index - b.index);
    } else {
      rows = [...rows].sort((a, b) => a.index - b.index);
    }

    const tierCounts = DATA.stats.by_source_tier || {};

    sec.innerHTML = `
      <div class="plate-header" style="--plate-accent:var(--c-eu-gold)">
        <div>
          <div class="plate-kicker">PLATE VII · CANONICAL BIBLIOGRAPHY · 1-TO-1 SYNC WITH REFERENCES.MD</div>
          <h1 class="plate-title">Verified Citations Registry (${DATA.citations.length})</h1>
          <p class="plate-desc">Every numbered index <code>[1]..[${DATA.citations.length}]</code> uses the same numbering as <code>citations/REFERENCES.md</code> and the repository bibliography. <strong>${DATA.stats.citations_verified}/${DATA.stats.citations_total} verified</strong> · 0 orphan references · BibTeX and CSV downloads · copy individual citations in BibTeX, APA or IEEE format.</p>
        </div>
        <div class="plate-actions">
          <button type="button" class="btn-accent-sm" id="dl-bib-btn">↓ Download .bib (${DATA.citations.length})</button>
          <button type="button" class="btn-ghost-sm" id="dl-csv-btn">↓ Export .csv</button>
        </div>
      </div>

      <div class="view-filter-bar">
        <input type="search" class="inline-search" id="cit-search-input" value="${esc(state.citSearch)}" placeholder="Search [42], IDTA, IEC, Catena-X, URL, key…" aria-label="Search verified citations">
        <div class="ctrl-group">
          <button type="button" class="chip-toggle${state.citTier === 'all' ? ' is-active' : ''}" data-cit-tier="all">All (${DATA.citations.length})</button>
          ${Object.entries(TIER_LABELS)
            .map(
              ([k, lbl]) =>
                `<button type="button" class="chip-toggle${state.citTier === k ? ' is-active' : ''}" data-cit-tier="${k}">${lbl} (${tierCounts[k] || 0})</button>`
            )
            .join('')}
        </div>
        <div class="ctrl-group">
          <label class="filter-select-wrap" for="cit-type-select">
            <span class="filter-label">Type</span>
            <select id="cit-type-select" class="filter-select">
              <option value="all">All types</option>
              ${allTypes.map(t => `<option value="${esc(t)}"${state.citType === t ? ' selected' : ''}>${esc(t)}</option>`).join('')}
            </select>
          </label>
          <label class="filter-select-wrap" for="cit-sort-select">
            <span class="filter-label">Sort</span>
            <select id="cit-sort-select" class="filter-select">
              <option value="index"${state.citSort === 'index' ? ' selected' : ''}>Index [1→${DATA.citations.length}]</option>
              <option value="usage"${state.citSort === 'usage' ? ' selected' : ''}>Most Cited ↓</option>
              <option value="year"${state.citSort === 'year' ? ' selected' : ''}>Year ↓</option>
              <option value="tier"${state.citSort === 'tier' ? ' selected' : ''}>Source Tier</option>
            </select>
          </label>
          <span class="match-readout"><strong>${rows.length}</strong> / ${DATA.citations.length}</span>
        </div>
      </div>

      <div class="data-table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Ref</th>
              <th>Source Title, Organization &amp; URL</th>
              <th>Tier / Year</th>
              <th>Cited By (Backlinks)</th>
              <th>Copy</th>
            </tr>
          </thead>
          <tbody>
            ${
              rows.length
                ? rows
                    .map(c => {
                      const usage = DATA.citation_usage[c.key] || {};
                      const links = [];
                      for (const id of usage.entities || []) links.push({ kind: 'entity', id, label: entitiesById.get(id)?.short_name || id });
                      for (const id of usage.standards || []) links.push({ kind: 'standard', id, label: standardsById.get(id)?.code || id });
                      for (const id of usage.submodels || []) links.push({ kind: 'submodel', id, label: submodelsById.get(id)?.idta_number || id });
                      for (const id of usage.tools || []) links.push({ kind: 'tool', id, label: toolsById.get(id)?.short_name || id });
                      for (const id of usage.feedback || []) links.push({ kind: 'feedback', id, label: id });

                      const isHi = state.highlightedCitation === c.index;
                      return `
                      <tr id="cit-row-${c.index}" class="${isHi ? 'is-highlighted' : ''}">
                        <td style="white-space:nowrap;">
                          <span class="cit-idx">[${c.index}]</span>
                          <div class="cit-verified-tag">${c.verified ? '✓ verified' : 'pending'}</div>
                        </td>
                        <td>
                          <a class="cit-title" href="${esc(safeUrl(c.url))}" target="_blank" rel="noopener noreferrer">${esc(c.title)} ↗</a>
                          <div class="cit-org">
                            ${esc(c.authors_or_org)}
                            ${c.standard_id ? ` · <code>${esc(c.standard_id)}</code>` : ''}
                            ${c.version ? ` · <code>v${esc(c.version)}</code>` : ''}
                          </div>
                          <div class="cit-url">${esc(c.url)}</div>
                        </td>
                        <td>
                          <span class="tier-pill tier-${esc(c.source_tier)}">${esc(TIER_LABELS[c.source_tier] || c.source_tier)}</span>
                          <div style="font-family:var(--font-mono);font-size:0.64rem;color:var(--text-muted);margin-top:4px;">${esc(c.year || '—')} · ${esc(c.type)}</div>
                          <div style="font-family:var(--font-mono);font-size:0.57rem;color:var(--text-muted);">acc. ${esc(c.date_accessed || DATA.meta.last_updated)}</div>
                        </td>
                        <td>
                          <div class="backlink-wrap">
                            ${links
                              .slice(0, 6)
                              .map(
                                l =>
                                  `<button type="button" class="backlink-pill" data-open-kind="${l.kind}" data-open-id="${esc(l.id)}" title="${esc(l.kind)}: ${esc(l.label)}">${esc(l.label)}</button>`
                              )
                              .join('')}
                            ${links.length > 6 ? `<span class="phase-tag">+${links.length - 6} more</span>` : ''}
                          </div>
                        </td>
                        <td>
                          <div class="copy-btn-row">
                            <button type="button" class="copy-btn" data-copy-fmt="bib" data-cite-key="${esc(c.key)}">BibTeX</button>
                            <button type="button" class="copy-btn" data-copy-fmt="apa" data-cite-key="${esc(c.key)}">APA</button>
                            <button type="button" class="copy-btn" data-copy-fmt="ieee" data-cite-key="${esc(c.key)}">IEEE</button>
                          </div>
                        </td>
                      </tr>`;
                    })
                    .join('')
                : `<tr><td colspan="5" class="district-empty" style="padding:20px;text-align:center;">No citations match your search query.</td></tr>`
            }
          </tbody>
        </table>
      </div>
    `;
  }

  function jumpToCitation(indexNum) {
    state.citSearch = '';
    state.citTier = 'all';
    state.citType = 'all';
    state.citSort = 'index';
    state.highlightedCitation = Number(indexNum);
    closeDrawer(true);
    switchView('citations', { forceRender: true, keepScroll: true });
    window.requestAnimationFrame(() => {
      const row = document.getElementById(`cit-row-${indexNum}`);
      if (row) row.scrollIntoView({ behavior: 'smooth', block: 'center' });
    });
  }

  // ==========================================================================
  // UNIVERSAL RIGHT-HAND SLIDE-OVER INSPECTOR DRAWER
  // ==========================================================================
  function openDrawer(kind, id, isBack) {
    if (!isBack && state.drawerCurrent && (state.drawerCurrent.kind !== kind || state.drawerCurrent.id !== id)) {
      state.drawerHistory.push(state.drawerCurrent);
      if (state.drawerHistory.length > 25) state.drawerHistory.shift();
    }
    state.drawerCurrent = { kind, id };

    const drawer = document.getElementById('inspector-drawer');
    const backdrop = document.getElementById('drawer-backdrop');
    const accent = document.getElementById('drawer-accent-bar');
    const crumb = document.getElementById('drawer-crumb');
    const title = document.getElementById('drawer-title');
    const subtitle = document.getElementById('drawer-subtitle');
    const body = document.getElementById('drawer-body');
    const backBtn = document.getElementById('drawer-back-btn');
    if (!drawer || !body) return;

    if (backBtn) backBtn.hidden = state.drawerHistory.length === 0;
    if (subtitle) { subtitle.hidden = true; subtitle.textContent = ''; }

    let accentCol = 'var(--c-core)';
    if (kind === 'entity') {
      const e = entitiesById.get(id);
      if (!e) return;
      accentCol = DISTRICT_COLORS[e.district] || 'var(--c-core)';
      const layer = layersById.get(e.layer);
      const dist = districtsById.get(e.district);
      crumb.textContent = `${layer?.short_name || e.layer} · ${dist?.short_name || e.district}`;
      title.textContent = e.name;
      if (e.german_name) {
        subtitle.textContent = e.german_name;
        subtitle.hidden = false;
      }

      const outE = edgesOutByEntity.get(e.id) || [];
      const inE = edgesInByEntity.get(e.id) || [];
      const delta = DELTA_LABELS[e.v1_status];
      const relStds = DATA.standards.filter(s => s.issuing_entity_id === e.id || (s.related_entity_ids || []).includes(e.id));
      const relTools = DATA.tools.filter(t => t.maintainer_entity_id === e.id);

      body.innerHTML = `
        <div class="drw-badges">
          ${e.maturity ? `<span class="drw-badge"><i class="mat-dot mat-${esc(e.maturity)}"></i>${esc(MATURITY_LABELS[e.maturity] || e.maturity)}</span>` : ''}
          ${delta ? `<code class="delta-pill delta-${esc(e.v1_status)}" style="font-size:0.62rem;padding:2px 6px;">v1→v2: ${esc(delta.full)}</code>` : ''}
          ${e.aas_alignment ? `<span class="drw-badge">${esc(e.aas_alignment.replace(/-/g, ' '))}</span>` : ''}
          ${(e.secondary_districts || []).map(sd => `<span class="drw-badge" style="color:var(--c-it);border-color:rgba(167,139,250,0.4);">⇄ Also: ${esc(districtsById.get(sd)?.short_name || sd)}</span>`).join('')}
        </div>

        <p class="drw-tagline">${esc(e.tagline)}</p>

        <div class="drw-actions">
          ${e.url ? `<a class="drw-link-btn drw-link-btn-primary" href="${esc(safeUrl(e.url))}" target="_blank" rel="noopener noreferrer">Official Website ↗</a>` : ''}
          ${e.repo_url ? `<a class="drw-link-btn" href="${esc(safeUrl(e.repo_url))}" target="_blank" rel="noopener noreferrer">Source Repo ↗</a>` : ''}
          <button type="button" class="drw-link-btn" data-highlight-atlas="${esc(e.id)}">Show Arcs on Atlas</button>
        </div>

        ${
          e.v1_note || (e.v1_label && e.v1_status !== 'retained')
            ? `<div class="drw-diff-box">
                <strong style="font-family:var(--font-mono);font-size:0.65rem;letter-spacing:0.06em;">v1 → v2 PROVENANCE NOTE</strong>
                ${e.v1_label ? `<div style="margin-top:3px;font-family:var(--font-mono);font-size:0.69rem;opacity:0.85;">v1 label: <em>${esc(e.v1_label)}</em></div>` : ''}
                ${e.v1_note ? `<div style="margin-top:3px;">${esc(e.v1_note)}</div>` : ''}
              </div>`
            : ''
        }

        <div class="drw-meta-grid">
          <div class="drw-meta-cell"><div class="drw-meta-k">HQ / Region</div><div class="drw-meta-v">${esc(e.hq_location || e.country || '—')}</div></div>
          <div class="drw-meta-cell"><div class="drw-meta-k">Founded / Launched</div><div class="drw-meta-v">${esc(e.founded_or_launched || '—')}</div></div>
          <div class="drw-meta-cell"><div class="drw-meta-k">Entity Type</div><div class="drw-meta-v">${esc((e.entity_type || '—').replace(/-/g, ' '))}</div></div>
          <div class="drw-meta-cell"><div class="drw-meta-k">Poster Status</div><div class="drw-meta-v">${e.featured_in_poster ? `★ Flagship (${DATA.stats.entities_featured})` : `Full Atlas (${DATA.entities.length})`}</div></div>
        </div>

        <div>
          <h3 class="drw-section-title">Role in Ecosystem</h3>
          <p style="margin:0;font-size:0.8rem;color:var(--text-secondary);line-height:1.5;">${esc(e.role_summary)}</p>
        </div>

        ${
          e.key_contributions && e.key_contributions.length
            ? `<div>
                <h3 class="drw-section-title">Key Verified Contributions</h3>
                <ul class="drw-list">${e.key_contributions.map(k => `<li>${esc(k)}</li>`).join('')}</ul>
              </div>`
            : ''
        }

        ${e.notes ? `<div class="drw-note-box"><strong>Editorial Note:</strong> ${esc(e.notes)}</div>` : ''}

        ${
          e.feedback_refs && e.feedback_refs.length
            ? `<div>
                <h3 class="drw-section-title">Linked Community Feedback (${e.feedback_refs.length})</h3>
                <div class="fb-affected">
                  ${e.feedback_refs
                    .map(fid => {
                      const f = feedbackById.get(fid);
                      return `<button type="button" class="affected-pill" data-open-kind="feedback" data-open-id="${esc(fid)}">${esc(fid)}${f ? ` · ${esc(f.source_comment_id)}` : ''}</button>`;
                    })
                    .join('')}
                </div>
              </div>`
            : ''
        }

        ${
          outE.length || inE.length
            ? `<div>
                <h3 class="drw-section-title">Verified Relations (${outE.length + inE.length})</h3>
                <div class="drw-rel-list">
                  ${outE
                    .map(r => {
                      const t = entitiesById.get(r.target);
                      return `
                      <button type="button" class="drw-rel-item" data-open-kind="entity" data-open-id="${esc(r.target)}">
                        <span>
                          <span class="drw-rel-type">→ ${esc(r.type.replace(/_/g, ' '))}</span>
                          <strong style="margin-left:5px;">${esc(t?.short_name || r.target)}</strong>
                          ${r.label ? `<div style="font-size:0.68rem;color:var(--text-muted);margin-top:2px;">${esc(r.label)}</div>` : ''}
                        </span>
                        <span style="color:var(--text-muted);">↗</span>
                      </button>`;
                    })
                    .join('')}
                  ${inE
                    .map(r => {
                      const s = entitiesById.get(r.source);
                      return `
                      <button type="button" class="drw-rel-item" data-open-kind="entity" data-open-id="${esc(r.source)}">
                        <span>
                          <span class="drw-rel-type drw-rel-type-in">← ${esc(r.type.replace(/_/g, ' '))}</span>
                          <strong style="margin-left:5px;">${esc(s?.short_name || r.source)}</strong>
                          ${r.label ? `<div style="font-size:0.68rem;color:var(--text-muted);margin-top:2px;">${esc(r.label)}</div>` : ''}
                        </span>
                        <span style="color:var(--text-muted);">↗</span>
                      </button>`;
                    })
                    .join('')}
                </div>
              </div>`
            : ''
        }

        ${
          relStds.length
            ? `<div>
                <h3 class="drw-section-title">Linked Standards &amp; Specs (${relStds.length})</h3>
                <div class="fb-affected">
                  ${relStds.slice(0, 12).map(s => `<button type="button" class="affected-pill" data-open-kind="standard" data-open-id="${esc(s.id)}">${esc(s.code)}</button>`).join('')}
                </div>
              </div>`
            : ''
        }

        ${
          relTools.length
            ? `<div>
                <h3 class="drw-section-title">Maintained OSS Repos (${relTools.length})</h3>
                <div class="fb-affected">
                  ${relTools.map(t => `<button type="button" class="affected-pill" data-open-kind="tool" data-open-id="${esc(t.id)}">${esc(t.short_name || t.name)}</button>`).join('')}
                </div>
              </div>`
            : ''
        }

        ${drawerCitationsHTML(e.citation_keys, e.citation_indices)}
      `;
    } else if (kind === 'standard') {
      const s = standardsById.get(id);
      if (!s) return;
      accentCol = s.category === 'eu-regulation' ? 'var(--c-eu-gold)' : 'var(--c-bedrock)';
      crumb.textContent = `STANDARD · ${STD_CAT_LABELS[s.category] || s.category}`;
      title.textContent = `${s.code}`;
      subtitle.textContent = s.title;
      subtitle.hidden = false;

      body.innerHTML = `
        <div class="drw-badges">
          <span class="drw-badge">Status: ${esc(s.status)}</span>
          ${s.version_or_edition ? `<span class="drw-badge">${esc(s.version_or_edition)}</span>` : ''}
          ${s.v1_status ? `<code class="delta-pill delta-${esc(s.v1_status)}">${esc(DELTA_LABELS[s.v1_status]?.full || s.v1_status)}</code>` : ''}
        </div>
        <div class="drw-actions">
          ${s.url ? `<a class="drw-link-btn drw-link-btn-primary" href="${esc(safeUrl(s.url))}" target="_blank" rel="noopener noreferrer">Official Reference ↗</a>` : ''}
        </div>
        <div class="drw-meta-grid">
          <div class="drw-meta-cell"><div class="drw-meta-k">Issuing Body</div><div class="drw-meta-v">${esc(s.issuing_body)}</div></div>
          <div class="drw-meta-cell"><div class="drw-meta-k">Published / Effective</div><div class="drw-meta-v">${esc(s.publication_date || s.effective_date || '—')}</div></div>
        </div>
        ${s.v1_note ? `<div class="drw-diff-box"><strong>v1 → v2 Note:</strong> ${esc(s.v1_note)}</div>` : ''}
        <div>
          <h3 class="drw-section-title">Summary</h3>
          <p style="margin:0;font-size:0.8rem;color:var(--text-secondary);line-height:1.5;">${esc(s.summary)}</p>
        </div>
        ${s.aas_relevance ? `<div class="drw-note-box"><strong>AAS Relevance:</strong> ${esc(s.aas_relevance)}</div>` : ''}
        ${
          s.key_milestones && s.key_milestones.length
            ? `<div><h3 class="drw-section-title">Key Milestones</h3><ul class="drw-list">${s.key_milestones.map(m => `<li>${esc(typeof m === 'string' ? m : `${m.date || ''}: ${m.description || m.label || JSON.stringify(m)}`)}</li>`).join('')}</ul></div>`
            : ''
        }
        ${
          s.related_entity_ids && s.related_entity_ids.length
            ? `<div><h3 class="drw-section-title">Related Entities</h3><div class="fb-affected">${s.related_entity_ids.map(eid => `<button type="button" class="affected-pill" data-open-kind="entity" data-open-id="${esc(eid)}">${esc(entitiesById.get(eid)?.short_name || eid)}</button>`).join('')}</div></div>`
            : ''
        }
        ${drawerCitationsHTML(s.citation_keys, s.citation_indices)}
      `;
    } else if (kind === 'submodel') {
      const s = submodelsById.get(id);
      if (!s) return;
      accentCol = s.dpp_relevance === 'core' ? 'var(--c-eu-gold)' : 'var(--c-dataspace)';
      crumb.textContent = `IDTA SUBMODEL TEMPLATE · ${s.idta_number}`;
      title.textContent = s.name;
      subtitle.textContent = `${s.idta_number} · Version ${s.version} · ${s.status}`;
      subtitle.hidden = false;

      body.innerHTML = `
        <div class="drw-badges">
          <span class="dpp-badge dpp-${esc(s.dpp_relevance)}">EU DPP: ${esc(s.dpp_relevance)}</span>
          <span class="drw-badge">${esc(DOMAIN_LABELS[s.domain_group] || s.domain_group)}</span>
          ${s.release_date ? `<span class="drw-badge">Released ${esc(s.release_date)}</span>` : ''}
        </div>
        <p class="drw-tagline">${esc(s.semantic_role)}</p>
        <div class="drw-actions">
          ${s.url ? `<a class="drw-link-btn drw-link-btn-primary" href="${esc(safeUrl(s.url))}" target="_blank" rel="noopener noreferrer">IDTA Content Hub ↗</a>` : ''}
          ${s.repo_url ? `<a class="drw-link-btn" href="${esc(safeUrl(s.repo_url))}" target="_blank" rel="noopener noreferrer">Templates Repo ↗</a>` : ''}
        </div>
        ${s.notes ? `<div class="drw-diff-box"><strong>Verified Note:</strong> ${esc(s.notes)}</div>` : ''}
        ${s.dpp_note ? `<div class="drw-note-box"><strong>DPP Relevance:</strong> ${esc(s.dpp_note)}</div>` : ''}
        <div>
          <h3 class="drw-section-title">Lifecycle Phases</h3>
          <div class="fb-affected">${(s.lifecycle_phases || []).map(p => `<span class="phase-tag">${esc(PHASE_LABELS[p] || p)}</span>`).join('')}</div>
        </div>
        ${
          s.semantic_dictionaries && s.semantic_dictionaries.length
            ? `<div><h3 class="drw-section-title">Semantic Dictionaries</h3><div class="fb-affected">${s.semantic_dictionaries.map(d => `<span class="lang-chip">${esc(d)}</span>`).join('')}</div></div>`
            : ''
        }
        ${drawerCitationsHTML(s.citation_keys, s.citation_indices)}
      `;
    } else if (kind === 'tool') {
      const t = toolsById.get(id);
      if (!t) return;
      accentCol = 'var(--c-oss)';
      crumb.textContent = `OSS REPO · STAGE: ${t.stage.toUpperCase()}`;
      title.textContent = t.name;
      subtitle.textContent = `Maintainer: ${t.maintainer}`;
      subtitle.hidden = false;

      body.innerHTML = `
        <div class="drw-badges">
          <span class="drw-badge"><i class="mat-dot mat-${esc(t.maturity)}"></i>${esc(MATURITY_LABELS[t.maturity] || t.maturity)}</span>
          <span class="tool-lic" style="font-size:0.65rem;padding:2px 6px;">${esc(t.license)}</span>
          ${(t.languages || []).map(l => `<span class="lang-chip">${esc(l)}</span>`).join('')}
        </div>
        <p class="drw-tagline">${esc(t.summary)}</p>
        <div class="drw-actions">
          ${t.repo_url ? `<a class="drw-link-btn drw-link-btn-primary" href="${esc(safeUrl(t.repo_url))}" target="_blank" rel="noopener noreferrer">Open Repository ↗</a>` : ''}
          ${t.url && t.url !== t.repo_url ? `<a class="drw-link-btn" href="${esc(safeUrl(t.url))}" target="_blank" rel="noopener noreferrer">Project Site ↗</a>` : ''}
          ${t.maintainer_entity_id && entitiesById.has(t.maintainer_entity_id) ? `<button type="button" class="drw-link-btn" data-open-kind="entity" data-open-id="${esc(t.maintainer_entity_id)}">Inspect Maintainer</button>` : ''}
        </div>
        ${t.aas_spec_support ? `<div class="drw-meta-cell"><div class="drw-meta-k">Spec / Release Support</div><div class="drw-meta-v" style="font-family:var(--font-mono);font-size:0.74rem;">${esc(t.aas_spec_support)}</div></div>` : ''}
        ${t.notes ? `<div class="drw-diff-box"><strong>Operational Note:</strong> ${esc(t.notes)}</div>` : ''}
        ${t.v1_note ? `<div class="drw-note-box"><strong>v1 → v2 Note:</strong> ${esc(t.v1_note)}</div>` : ''}
        ${drawerCitationsHTML(t.citation_keys, t.citation_indices)}
      `;
    } else if (kind === 'feedback') {
      const f = feedbackById.get(id);
      if (!f) return;
      accentCol = f.status === 'addressed' ? 'var(--c-oss)' : 'var(--c-ot)';
      crumb.textContent = `COMMUNITY FEEDBACK · ${f.id}`;
      title.textContent = `${f.id} · ${f.theme.replace(/-/g, ' ')}`;
      subtitle.textContent = `${f.contributor_label} · Priority: ${f.severity_or_priority}`;
      subtitle.hidden = false;

      body.innerHTML = `
        <div class="drw-badges">
          <span class="fb-status fb-status-${esc(f.status)}">${esc(f.status.replace(/_/g, ' '))}</span>
          ${commentIds(f).map(id => `<span class="drw-badge">${esc(id)}</span>`).join('')}
        </div>
        <div>
          <h3 class="drw-section-title">Community Comment Summary</h3>
          <p style="margin:0;font-size:0.82rem;color:var(--text-primary);line-height:1.48;">${esc(f.summary)}</p>
        </div>
        <div class="drw-note-box" style="border-left-color:var(--c-dataspace);">
          <strong style="color:var(--c-dataspace);">v2 Action Taken:</strong> ${esc(f.action_taken)}
        </div>
        <div>
          <h3 class="drw-section-title">Affected Records (${(f.affected_ids || []).length})</h3>
          <div class="fb-affected">
            ${(f.affected_ids || [])
              .map(aid => {
                const res = resolveAnyRecord(aid);
                return res
                  ? `<button type="button" class="affected-pill" data-open-kind="${res.kind}" data-open-id="${esc(aid)}">${esc(res.label)}</button>`
                  : `<span class="phase-tag">${esc(aid)}</span>`;
              })
              .join('')}
          </div>
        </div>
        ${drawerCitationsHTML(f.citation_keys, f.citation_indices)}
      `;
    }

    accent.style.background = accentCol;
    backdrop.hidden = false;
    window.requestAnimationFrame(() => {
      if (!state.drawerCurrent) return;
      backdrop.classList.add('is-open');
      drawer.classList.add('is-open');
      drawer.setAttribute('aria-hidden', 'false');
    });
    body.scrollTop = 0;
  }

  function drawerCitationsHTML(keys, indices) {
    const cits = [];
    const seen = new Set();
    for (const k of keys || []) {
      const c = citationsByKey.get(k);
      if (c && !seen.has(c.index)) { seen.add(c.index); cits.push(c); }
    }
    for (const idx of indices || []) {
      const c = citationsByIndex.get(idx);
      if (c && !seen.has(c.index)) { seen.add(c.index); cits.push(c); }
    }
    cits.sort((a, b) => a.index - b.index);
    if (!cits.length) return '';

    return `
      <div>
        <h3 class="drw-section-title">Verified Citations (${cits.length})</h3>
        <div class="drw-cit-list">
          ${cits
            .map(
              c => `
            <div class="drw-cit-item">
              <div class="drw-cit-top">
                <a href="${esc(safeUrl(c.url))}" target="_blank" rel="noopener noreferrer" style="font-weight:600;line-height:1.3;">
                  <code style="color:var(--c-core);margin-right:4px;">[${c.index}]</code>${esc(c.title)} ↗
                </a>
              </div>
              <div class="drw-cit-meta">${esc(c.authors_or_org)} · ${esc(c.year || '')} · ${esc(TIER_LABELS[c.source_tier] || c.source_tier)}</div>
              <div class="drw-cit-actions">
                <button type="button" class="copy-btn" data-copy-fmt="bib" data-cite-key="${esc(c.key)}">Copy BibTeX</button>
                <button type="button" class="copy-btn" data-copy-fmt="apa" data-cite-key="${esc(c.key)}">Copy APA</button>
                <button type="button" class="copy-btn" data-jump-cite="${c.index}">In Registry →</button>
              </div>
            </div>`
            )
            .join('')}
        </div>
      </div>`;
  }

  function closeDrawer(keepArcLock) {
    const drawer = document.getElementById('inspector-drawer');
    const backdrop = document.getElementById('drawer-backdrop');
    if (drawer) {
      drawer.classList.remove('is-open');
      drawer.setAttribute('aria-hidden', 'true');
    }
    if (backdrop) {
      backdrop.classList.remove('is-open');
      window.setTimeout(() => {
        if (!drawer?.classList.contains('is-open')) backdrop.hidden = true;
      }, 210);
    }
    state.drawerCurrent = null;
    state.drawerHistory = [];
    if (!keepArcLock && state.lockedEntityId) {
      state.lockedEntityId = null;
      scheduleEdgeRedraw();
    }
  }

  // ==========================================================================
  // SPOTLIGHT GLOBAL SEARCH INDEX
  // ==========================================================================
  const SEARCH_INDEX = [
    ...DATA.entities.map(e => ({
      kind: 'entity',
      id: e.id,
      title: e.name,
      sub: `${districtsById.get(e.district)?.short_name || e.district} · ${e.tagline}`,
      hay: `${e.name} ${e.short_name} ${e.german_name || ''} ${(e.aliases || []).join(' ')} ${e.tagline} ${e.v1_label || ''} ${(e.tags || []).join(' ')}`.toLowerCase()
    })),
    ...DATA.standards.map(s => ({
      kind: 'standard',
      id: s.id,
      title: `${s.code} — ${s.short_name || s.title}`,
      sub: `${s.issuing_body} · ${s.status}`,
      hay: `${s.code} ${s.short_name} ${s.title} ${s.issuing_body} ${s.summary} ${(s.tags || []).join(' ')}`.toLowerCase()
    })),
    ...DATA.submodels.map(s => ({
      kind: 'submodel',
      id: s.id,
      title: `${s.idta_number} — ${s.name}`,
      sub: `v${s.version} · DPP: ${s.dpp_relevance} · ${s.semantic_role}`,
      hay: `${s.idta_number} ${s.name} ${s.short_name} ${s.semantic_role} ${s.notes || ''}`.toLowerCase()
    })),
    ...DATA.tools.map(t => ({
      kind: 'tool',
      id: t.id,
      title: t.name,
      sub: `Stage: ${t.stage} · ${t.license} · ${(t.languages || []).join('/')}`,
      hay: `${t.name} ${t.short_name} ${t.stage} ${t.license} ${(t.languages || []).join(' ')} ${t.summary} ${(t.tags || []).join(' ')}`.toLowerCase()
    })),
    ...DATA.feedback_items.map(f => ({
      kind: 'feedback',
      id: f.id,
      title: `${f.id} (${f.source_comment_id}) — ${f.theme}`,
      sub: f.summary,
      hay: `${f.id} ${commentIds(f).join(' ')} ${f.theme} ${f.summary} ${f.action_taken}`.toLowerCase()
    })),
    ...DATA.citations.map(c => ({
      kind: 'citation',
      id: String(c.index),
      title: `[${c.index}] ${c.title}`,
      sub: `${c.authors_or_org} (${c.year || ''}) · ${c.url}`,
      hay: `[${c.index}] ${c.index} ${c.key} ${c.title} ${c.authors_or_org} ${c.standard_id || ''} ${c.url}`.toLowerCase()
    }))
  ];

  function openSearchModal() {
    const modal = document.getElementById('search-modal');
    const input = document.getElementById('global-search-input');
    if (!modal || !input) return;
    state.searchOpen = true;
    modal.hidden = false;
    input.value = state.searchQuery;
    renderSearchResults();
    window.requestAnimationFrame(() => {
      input.focus();
      input.select();
    });
  }

  function closeSearchModal() {
    const modal = document.getElementById('search-modal');
    if (modal) modal.hidden = true;
    state.searchOpen = false;
  }

  function renderSearchResults() {
    const listEl = document.getElementById('global-search-results');
    const hintEl = document.getElementById('search-count-hint');
    if (!listEl) return;

    const raw = state.searchQuery.trim().toLowerCase();
    const citeNumMatch = raw.match(/^\[?(\d{1,3})\]?$/);
    let hits;

    if (!raw) {
      // Curated quick jumps when empty
      const featuredIds = ['idta', 'catena-x', 'bmwe', 'eclipse-digital-twin', 'software-ag'];
      hits = [
        ...featuredIds.map(id => SEARCH_INDEX.find(x => x.kind === 'entity' && x.id === id)).filter(Boolean),
        SEARCH_INDEX.find(x => x.kind === 'standard' && x.id === 'iec-63278-4'),
        SEARCH_INDEX.find(x => x.kind === 'submodel' && x.id.includes('02027')),
        SEARCH_INDEX.find(x => x.kind === 'tool' && x.id === 'eclipse-basyx'),
        SEARCH_INDEX.find(x => x.kind === 'feedback' && x.id === 'FB-05')
      ].filter(x => x && (state.searchScope === 'all' || x.kind === state.searchScope));
    } else {
      const tokens = raw.split(/\s+/).filter(Boolean);
      hits = SEARCH_INDEX.filter(item => {
        if (state.searchScope !== 'all' && item.kind !== state.searchScope) return false;
        if (citeNumMatch && item.kind === 'citation' && item.id === citeNumMatch[1]) return true;
        return tokens.every(tok => item.hay.includes(tok));
      });
      // Boost exact title prefix or exact citation index
      hits.sort((a, b) => {
        if (citeNumMatch) {
          const ae = a.kind === 'citation' && a.id === citeNumMatch[1] ? 0 : 1;
          const be = b.kind === 'citation' && b.id === citeNumMatch[1] ? 0 : 1;
          if (ae !== be) return ae - be;
        }
        const at = a.title.toLowerCase();
        const bt = b.title.toLowerCase();
        const ap = at.startsWith(raw) ? 0 : at.includes(raw) ? 1 : 2;
        const bp = bt.startsWith(raw) ? 0 : bt.includes(raw) ? 1 : 2;
        return ap - bp;
      });
    }

    state.searchResults = hits.slice(0, 32);
    if (state.searchActiveIdx >= state.searchResults.length) state.searchActiveIdx = 0;

    if (hintEl) {
      hintEl.textContent = raw
        ? `${hits.length} match${hits.length === 1 ? '' : 'es'} (showing ${state.searchResults.length})`
        : `${SEARCH_INDEX.length} verified records indexed`;
    }

    listEl.innerHTML = state.searchResults.length
      ? state.searchResults
          .map(
            (item, i) => `
          <button type="button" role="option" aria-selected="${i === state.searchActiveIdx}" class="search-result-item${i === state.searchActiveIdx ? ' is-active' : ''}" data-sr-idx="${i}">
            <span class="sr-left">
              <div class="sr-title">${esc(item.title)}</div>
              <div class="sr-sub">${esc(item.sub)}</div>
            </span>
            <span class="sr-kind">${esc(item.kind)}</span>
          </button>`
          )
          .join('')
      : `<div class="district-empty" style="padding:24px;text-align:center;">No records matched "${esc(state.searchQuery)}".</div>`;
  }

  function activateSearchResult(idx) {
    const item = state.searchResults[idx];
    if (!item) return;
    closeSearchModal();
    if (item.kind === 'citation') {
      jumpToCitation(Number(item.id));
    } else if (item.kind === 'entity') {
      if (state.view === 'atlas') {
        lockEntityOnAtlas(item.id, true);
      } else {
        openDrawer('entity', item.id);
      }
    } else {
      openDrawer(item.kind, item.id);
    }
  }

  // ==========================================================================
  // EVENT WIRING (Delegated, zero memory leaks)
  // ==========================================================================
  function bindEvents() {
    // Topbar brand & view tabs
    document.getElementById('brand-home')?.addEventListener('click', () => switchView('atlas'));
    document.getElementById('view-nav')?.addEventListener('click', e => {
      const tab = e.target.closest('.nav-tab[data-view]');
      if (tab) switchView(tab.dataset.view);
    });

    // Theme toggle
    document.getElementById('theme-toggle')?.addEventListener('click', () => {
      applyTheme(state.theme === 'dark' ? 'light' : 'dark');
    });

    // Atlas Controls
    document.getElementById('mode-poster')?.addEventListener('click', () => setAtlasMode('poster'));
    document.getElementById('mode-full')?.addEventListener('click', () => setAtlasMode('full'));

    document.getElementById('filter-v1')?.addEventListener('change', e => {
      state.filterV1 = e.target.value;
      renderAtlas();
    });
    document.getElementById('filter-maturity')?.addEventListener('change', e => {
      state.filterMaturity = e.target.value;
      renderAtlas();
    });
    document.getElementById('filter-dual-role')?.addEventListener('click', e => {
      state.filterDualRole = !state.filterDualRole;
      e.currentTarget.classList.toggle('is-active', state.filterDualRole);
      e.currentTarget.setAttribute('aria-pressed', String(state.filterDualRole));
      renderAtlas();
    });
    document.getElementById('filter-feedback')?.addEventListener('click', e => {
      state.filterFeedback = !state.filterFeedback;
      e.currentTarget.classList.toggle('is-active', state.filterFeedback);
      e.currentTarget.setAttribute('aria-pressed', String(state.filterFeedback));
      renderAtlas();
    });
    document.getElementById('toggle-red-thread')?.addEventListener('click', () => {
      setRedThreadStep(state.redThreadStep === 0 ? 1 : 0);
    });
    document.getElementById('rt-prev')?.addEventListener('click', () => {
      setRedThreadStep(state.redThreadStep <= 1 ? 4 : state.redThreadStep - 1);
    });
    document.getElementById('rt-next')?.addEventListener('click', () => {
      setRedThreadStep(state.redThreadStep >= 4 ? 1 : state.redThreadStep + 1);
    });
    document.getElementById('rt-close')?.addEventListener('click', () => setRedThreadStep(0));
    document.getElementById('rt-step-pills')?.addEventListener('click', e => {
      const btn = e.target.closest('.rt-pill[data-step]');
      if (btn) setRedThreadStep(Number(btn.dataset.step));
    });

    document.getElementById('reset-atlas-filters')?.addEventListener('click', () => {
      state.filterV1 = 'all';
      state.filterMaturity = 'all';
      state.filterDualRole = false;
      state.filterFeedback = false;
      state.expandedDistricts.clear();
      state.lockedEntityId = null;
      state.hoveredEntityId = null;
      state.redThreadStep = 0;
      const fv = document.getElementById('filter-v1');
      const fm = document.getElementById('filter-maturity');
      if (fv) fv.value = 'all';
      if (fm) fm.value = 'all';
      document.getElementById('filter-dual-role')?.classList.remove('is-active');
      document.getElementById('filter-dual-role')?.setAttribute('aria-pressed', 'false');
      document.getElementById('filter-feedback')?.classList.remove('is-active');
      document.getElementById('filter-feedback')?.setAttribute('aria-pressed', 'false');
      renderAtlas();
    });

    // Atlas Hover Relation Arcs
    const stageWrap = document.getElementById('atlas-stage-wrap');
    if (stageWrap) {
      stageWrap.addEventListener('focusin', scheduleEdgeRedraw);
      stageWrap.addEventListener('focusout', scheduleEdgeRedraw);
      const syncVisibility = () => stageWrap.toggleAttribute('data-page-hidden', document.hidden);
      document.addEventListener('visibilitychange', syncVisibility);
      syncVisibility();
      stageWrap.addEventListener('mouseover', e => {
        const node = e.target.closest('[data-entity-id]');
        const id = node ? node.dataset.entityId : null;
        if (id !== state.hoveredEntityId) {
          state.hoveredEntityId = id;
          scheduleEdgeRedraw();
        }
      });
      stageWrap.addEventListener('mouseleave', () => {
        if (state.hoveredEntityId !== null) {
          state.hoveredEntityId = null;
          scheduleEdgeRedraw();
        }
      });
    }

    // Drawer controls
    document.getElementById('drawer-close-btn')?.addEventListener('click', () => closeDrawer(true));
    document.getElementById('drawer-backdrop')?.addEventListener('click', () => closeDrawer(true));
    document.getElementById('drawer-back-btn')?.addEventListener('click', () => {
      const prev = state.drawerHistory.pop();
      if (prev) openDrawer(prev.kind, prev.id, true);
    });

    // Spotlight Search modal
    document.getElementById('open-search-btn')?.addEventListener('click', openSearchModal);
    document.getElementById('search-modal')?.addEventListener('click', e => {
      if (e.target.id === 'search-modal') closeSearchModal();
    });
    document.getElementById('global-search-input')?.addEventListener('input', e => {
      state.searchQuery = e.target.value;
      state.searchActiveIdx = 0;
      renderSearchResults();
    });
    document.getElementById('global-search-input')?.addEventListener('keydown', e => {
      if (e.key === 'ArrowDown') {
        e.preventDefault();
        state.searchActiveIdx = Math.min(state.searchResults.length - 1, state.searchActiveIdx + 1);
        renderSearchResults();
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        state.searchActiveIdx = Math.max(0, state.searchActiveIdx - 1);
        renderSearchResults();
      } else if (e.key === 'Enter') {
        e.preventDefault();
        activateSearchResult(state.searchActiveIdx);
      }
    });
    document.getElementById('search-scope-bar')?.addEventListener('click', e => {
      const btn = e.target.closest('.scope-btn[data-scope]');
      if (!btn) return;
      state.searchScope = btn.dataset.scope;
      state.searchActiveIdx = 0;
      document.querySelectorAll('.scope-btn').forEach(b => b.classList.toggle('is-active', b === btn));
      renderSearchResults();
    });
    document.getElementById('global-search-results')?.addEventListener('click', e => {
      const item = e.target.closest('.search-result-item[data-sr-idx]');
      if (item) activateSearchResult(Number(item.dataset.srIdx));
    });

    // Lightbox modal
    const lb = document.getElementById('lightbox-modal');
    document.getElementById('lightbox-close-btn')?.addEventListener('click', () => { if (lb) lb.hidden = true; });
    lb?.addEventListener('click', e => { if (e.target === lb) lb.hidden = true; });

    // Global delegated click handler for dynamic content across all 7 views & drawer
    document.addEventListener('click', e => {
      if (e.target.closest('[data-stop-card]')) return;

      // Inline citation [N] jump
      const citeBtn = e.target.closest('[data-jump-cite]');
      if (citeBtn) {
        e.stopPropagation();
        jumpToCitation(Number(citeBtn.dataset.jumpCite));
        return;
      }

      // Copy BibTeX / APA / IEEE
      const copyBtn = e.target.closest('[data-copy-fmt][data-cite-key]');
      if (copyBtn) {
        e.stopPropagation();
        const c = citationsByKey.get(copyBtn.dataset.citeKey);
        if (!c) return;
        const fmt = copyBtn.dataset.copyFmt;
        if (fmt === 'bib') copyText(formatBibTeX(c), `Copied BibTeX for [${c.index}]`);
        else if (fmt === 'apa') copyText(formatAPA(c), `Copied APA for [${c.index}]`);
        else if (fmt === 'ieee') copyText(formatIEEE(c), `Copied IEEE for [${c.index}]`);
        return;
      }

      // Downloads in Citations view
      if (e.target.closest('#dl-bib-btn')) {
        downloadFile('references.bib', buildFullBibTeX(), 'application/x-bibtex;charset=utf-8');
        return;
      }
      if (e.target.closest('#dl-csv-btn')) {
        downloadFile('citations.csv', buildCitationsCSV(), 'text/csv;charset=utf-8');
        return;
      }

      // Atlas HUD buttons
      if (e.target.closest('#hud-reveal-all')) {
        setAtlasMode('full');
        return;
      }
      if (e.target.closest('#hud-open-drawer') && state.lockedEntityId) {
        openDrawer('entity', state.lockedEntityId);
        return;
      }
      if (e.target.closest('#hud-clear-lock')) {
        state.lockedEntityId = null;
        scheduleEdgeRedraw();
        return;
      }

      // Highlight entity arcs on Atlas from inside Drawer
      const hiAtlas = e.target.closest('[data-highlight-atlas]');
      if (hiAtlas) {
        const eid = hiAtlas.dataset.highlightAtlas;
        closeDrawer(true);
        lockEntityOnAtlas(eid, false);
        return;
      }

      // Expand/collapse single district in Poster Mode
      const expBtn = e.target.closest('[data-expand-district]');
      if (expBtn) {
        state.expandedDistricts.add(expBtn.dataset.expandDistrict);
        renderAtlas();
        return;
      }
      const colBtn = e.target.closest('[data-collapse-district]');
      if (colBtn) {
        state.expandedDistricts.delete(colBtn.dataset.collapseDistrict);
        renderAtlas();
        return;
      }

      // Red Thread step click on layer badges / elevation ruler
      const rtBtn = e.target.closest('[data-rt-step]');
      if (rtBtn) {
        const s = Number(rtBtn.dataset.rtStep);
        setRedThreadStep(state.redThreadStep === s ? 0 : s);
        return;
      }

      // Go-to-view helper buttons
      const gotoBtn = e.target.closest('[data-goto-view]');
      if (gotoBtn) {
        switchView(gotoBtn.dataset.gotoView);
        return;
      }
      if (e.target.closest('#open-all-standards-btn')) {
        state.aasSubTab = 'standards';
        switchView('aas');
        window.requestAnimationFrame(() => {
          document.getElementById('aas-catalog-anchor')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
        });
        return;
      }

      // AAS View controls
      const mmMode = e.target.closest('[data-mm-mode]');
      if (mmMode) {
        state.mmMode = mmMode.dataset.mmMode;
        renderAASView();
        return;
      }
      const mmBlock = e.target.closest('[data-mm-block]');
      if (mmBlock) {
        state.mmSelectedBlock = mmBlock.dataset.mmBlock;
        renderAASView();
        return;
      }
      const aasSub = e.target.closest('[data-aas-subtab]');
      if (aasSub) {
        state.aasSubTab = aasSub.dataset.aasSubtab;
        renderAASView();
        return;
      }

      // Lifecycle View controls
      const lcPhase = e.target.closest('[data-lc-phase]');
      if (lcPhase) {
        state.lcPhase = lcPhase.dataset.lcPhase;
        renderLifecycleView();
        return;
      }
      if (e.target.closest('#lc-toggle-anim')) {
        state.lcPaused = !state.lcPaused;
        renderLifecycleView();
        return;
      }

      // Dataspace Matrix controls
      const dsDist = e.target.closest('[data-ds-dist]');
      if (dsDist) {
        state.dsDistrict = dsDist.dataset.dsDist;
        renderDataspacesView();
        return;
      }
      const dsLay = e.target.closest('[data-ds-layout]');
      if (dsLay) {
        state.dsLayout = dsLay.dataset.dsLayout;
        renderDataspacesView();
        return;
      }

      // Diff View controls
      const diffSt = e.target.closest('[data-diff-status]');
      if (diffSt) {
        state.diffStatus = diffSt.dataset.diffStatus;
        renderDiffView();
        return;
      }
      const fbSt = e.target.closest('[data-fb-status]');
      if (fbSt) {
        state.fbStatus = fbSt.dataset.fbStatus;
        renderDiffView();
        return;
      }
      if (e.target.closest('#v1-poster-frame')) {
        const inlineImg = document.getElementById('v1-inline-img');
        if (lb && inlineImg && !inlineImg.hidden) lb.hidden = false;
        return;
      }

      // Citations tier filter
      const citTier = e.target.closest('[data-cit-tier]');
      if (citTier) {
        state.citTier = citTier.dataset.citTier;
        state.highlightedCitation = null;
        renderCitationsView();
        return;
      }

      // Entity node on Atlas
      const atlasNode = e.target.closest('#atlas-stage-wrap [data-entity-id]');
      if (atlasNode) {
        const eid = atlasNode.dataset.entityId;
        state.lockedEntityId = eid;
        scheduleEdgeRedraw();
        openDrawer('entity', eid);
        const resetBtn = document.getElementById('reset-atlas-filters');
        if (resetBtn) resetBtn.hidden = false;
        return;
      }

      // Universal open record trigger (any view / drawer)
      const openTrig = e.target.closest('[data-open-kind][data-open-id]');
      if (openTrig) {
        openDrawer(openTrig.dataset.openKind, openTrig.dataset.openId);
      }
    });

    // Keyboard activation for role="button" cards (tool cards, v1 frame)
    document.addEventListener('keydown', e => {
      if ((e.key === 'Enter' || e.key === ' ') && e.target.matches('.tool-card[role="button"], #v1-poster-frame')) {
        e.preventDefault();
        e.target.click();
      }
    });

    // Delegated input/change handlers for inline view filters (preserving focus/cursor!)
    document.addEventListener('input', e => {
      const id = e.target.id;
      if (id === 'sm-search-input') {
        const pos = e.target.selectionStart;
        state.smSearch = e.target.value;
        renderAASView();
        const el = document.getElementById('sm-search-input');
        if (el) { el.focus(); el.setSelectionRange(pos, pos); }
      } else if (id === 'std-search-input') {
        const pos = e.target.selectionStart;
        state.stdSearch = e.target.value;
        renderAASView();
        const el = document.getElementById('std-search-input');
        if (el) { el.focus(); el.setSelectionRange(pos, pos); }
      } else if (id === 'cit-search-input') {
        const pos = e.target.selectionStart;
        state.citSearch = e.target.value;
        state.highlightedCitation = null;
        renderCitationsView();
        const el = document.getElementById('cit-search-input');
        if (el) { el.focus(); el.setSelectionRange(pos, pos); }
      }
    });

    document.addEventListener('change', e => {
      const id = e.target.id;
      if (id === 'sm-domain-select') { state.smDomain = e.target.value; renderAASView(); }
      else if (id === 'sm-dpp-select') { state.smDpp = e.target.value; renderAASView(); }
      else if (id === 'sm-phase-select') { state.smPhase = e.target.value; renderAASView(); }
      else if (id === 'std-cat-select') { state.stdCat = e.target.value; renderAASView(); }
      else if (id === 'tool-lang-select') { state.toolLang = e.target.value; renderToolkitView(); }
      else if (id === 'tool-lic-select') { state.toolLicense = e.target.value; renderToolkitView(); }
      else if (id === 'tool-mat-select') { state.toolMaturity = e.target.value; renderToolkitView(); }
      else if (id === 'cit-type-select') { state.citType = e.target.value; renderCitationsView(); }
      else if (id === 'cit-sort-select') { state.citSort = e.target.value; renderCitationsView(); }
    });

    // Global Keyboard Shortcuts (Cmd+K / /, 1-7, Escape)
    document.addEventListener('keydown', e => {
      const inInput = ['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement?.tagName);
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        state.searchOpen ? closeSearchModal() : openSearchModal();
        return;
      }
      if (e.key === 'Escape') {
        if (lb && !lb.hidden) { lb.hidden = true; return; }
        if (state.searchOpen) { closeSearchModal(); return; }
        if (state.drawerCurrent) { closeDrawer(true); return; }
        if (state.lockedEntityId) { state.lockedEntityId = null; scheduleEdgeRedraw(); return; }
        if (state.redThreadStep > 0) { setRedThreadStep(0); return; }
        return;
      }
      if (inInput || e.metaKey || e.ctrlKey || e.altKey) return;
      if (e.key === '/') {
        e.preventDefault();
        openSearchModal();
        return;
      }
      const num = Number(e.key);
      if (num >= 1 && num <= 7) {
        switchView(VIEW_ORDER[num - 1]);
      }
    });

    window.addEventListener('resize', () => {
      if (state.view === 'atlas') scheduleEdgeRedraw();
    });
  }

  // ==========================================================================
  // BOOTSTRAP
  // ==========================================================================
  const savedTheme = storageGet('dt-atlas-theme');
  applyTheme(savedTheme || 'dark');
  document.querySelector('.search-trigger-label').textContent = `Search ${SEARCH_INDEX.length} records…`;
  renderHeroKPIs();
  bindEvents();
  renderAtlas();
  renderedViews.add('atlas');
})();
