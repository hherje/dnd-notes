#!/usr/bin/env python3
"""
Build an interactive graph visualization HTML from the campaign database.

Usage:
    python build_graph.py <campaign> [--output path/to/graph.html]

Produces a self-contained HTML file with embedded D3.js force-directed graph.
No server required — open directly in any browser or host on GitHub Pages.
"""

import json
import sys
from pathlib import Path

# Import from our db module
sys.path.insert(0, str(Path(__file__).parent))
from db import build_graph_data, get_root, get_campaign_dir


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{{CAMPAIGN_NAME}} — Campaign Graph</title>
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }

  body {
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    background: #0a0a0f;
    color: #e0ddd5;
    overflow: hidden;
    height: 100vh;
  }

  #app { display: flex; height: 100vh; }

  /* ---- Sidebar ---- */
  #sidebar {
    width: 320px;
    min-width: 320px;
    background: #12121a;
    border-right: 1px solid #2a2a3a;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    z-index: 10;
  }

  #sidebar-header {
    padding: 20px;
    border-bottom: 1px solid #2a2a3a;
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
  }

  #sidebar-header h1 {
    font-size: 18px;
    color: #c9a959;
    margin-bottom: 4px;
    font-weight: 600;
  }

  #sidebar-header .subtitle {
    font-size: 12px;
    color: #888;
  }

  #search-box {
    padding: 12px 20px;
    border-bottom: 1px solid #2a2a3a;
  }

  #search-box input {
    width: 100%;
    padding: 8px 12px;
    background: #1e1e2e;
    border: 1px solid #3a3a4a;
    border-radius: 6px;
    color: #e0ddd5;
    font-size: 13px;
    outline: none;
  }

  #search-box input:focus {
    border-color: #c9a959;
  }

  #search-box input::placeholder { color: #555; }

  /* Filters */
  #filters {
    padding: 12px 20px;
    border-bottom: 1px solid #2a2a3a;
    max-height: 240px;
    overflow-y: auto;
  }

  #filters h3 {
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 1px;
    color: #888;
    margin-bottom: 8px;
  }

  .filter-section { margin-bottom: 12px; }

  .filter-chip {
    display: inline-block;
    padding: 3px 10px;
    margin: 2px 3px 2px 0;
    border-radius: 12px;
    font-size: 11px;
    cursor: pointer;
    border: 1px solid #3a3a4a;
    background: #1e1e2e;
    color: #aaa;
    transition: all 0.15s;
    user-select: none;
  }

  .filter-chip:hover { border-color: #c9a959; color: #c9a959; }
  .filter-chip.active { background: #c9a959; color: #0a0a0f; border-color: #c9a959; font-weight: 600; }

  /* Entity list */
  #entity-list {
    flex: 1;
    overflow-y: auto;
    padding: 8px 0;
  }

  .entity-item {
    padding: 10px 20px;
    cursor: pointer;
    border-left: 3px solid transparent;
    transition: all 0.15s;
  }

  .entity-item:hover {
    background: #1a1a2e;
    border-left-color: #c9a959;
  }

  .entity-item.selected {
    background: #1e1e35;
    border-left-color: #c9a959;
  }

  .entity-item .name {
    font-size: 13px;
    font-weight: 500;
    margin-bottom: 2px;
  }

  .entity-item .meta {
    font-size: 11px;
    color: #666;
  }

  .entity-item .type-badge {
    display: inline-block;
    padding: 1px 6px;
    border-radius: 3px;
    font-size: 10px;
    font-weight: 600;
    text-transform: uppercase;
    margin-right: 4px;
  }

  /* ---- Graph area ---- */
  #graph-container {
    flex: 1;
    position: relative;
  }

  #graph-svg {
    width: 100%;
    height: 100%;
    cursor: grab;
  }

  #graph-svg:active { cursor: grabbing; }

  /* Tooltip */
  #tooltip {
    position: fixed;
    pointer-events: none;
    background: #1a1a2e;
    border: 1px solid #c9a959;
    border-radius: 8px;
    padding: 14px;
    max-width: 320px;
    font-size: 12px;
    line-height: 1.5;
    box-shadow: 0 8px 32px rgba(0,0,0,0.6);
    opacity: 0;
    transition: opacity 0.15s;
    z-index: 100;
  }

  #tooltip.visible { opacity: 1; }

  #tooltip h4 {
    color: #c9a959;
    margin-bottom: 6px;
    font-size: 14px;
  }

  #tooltip .tt-type {
    font-size: 10px;
    text-transform: uppercase;
    letter-spacing: 1px;
    color: #888;
    margin-bottom: 6px;
  }

  #tooltip .tt-desc {
    color: #bbb;
    margin-bottom: 6px;
  }

  #tooltip .tt-tags span {
    display: inline-block;
    padding: 1px 6px;
    border-radius: 3px;
    font-size: 10px;
    background: #2a2a3a;
    color: #aaa;
    margin: 1px 2px;
  }

  #tooltip .tt-stats {
    margin-top: 6px;
    color: #777;
    font-size: 11px;
  }

  /* Detail panel */
  #detail-panel {
    position: absolute;
    top: 16px;
    right: 16px;
    width: 340px;
    max-height: calc(100vh - 32px);
    background: #12121a;
    border: 1px solid #2a2a3a;
    border-radius: 10px;
    overflow-y: auto;
    box-shadow: 0 8px 32px rgba(0,0,0,0.5);
    display: none;
    z-index: 20;
  }

  #detail-panel.open { display: block; }

  #detail-panel .dp-header {
    padding: 16px 20px;
    border-bottom: 1px solid #2a2a3a;
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
    border-radius: 10px 10px 0 0;
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
  }

  #detail-panel .dp-header h3 {
    color: #c9a959;
    font-size: 16px;
  }

  #detail-panel .dp-close {
    cursor: pointer;
    color: #666;
    font-size: 20px;
    line-height: 1;
    padding: 0 4px;
  }

  #detail-panel .dp-close:hover { color: #c9a959; }

  #detail-panel .dp-section {
    padding: 12px 20px;
    border-bottom: 1px solid #1e1e2e;
  }

  #detail-panel .dp-section h4 {
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 1px;
    color: #888;
    margin-bottom: 6px;
  }

  #detail-panel .dp-desc { color: #bbb; font-size: 13px; line-height: 1.5; }

  #detail-panel .dp-note {
    margin-bottom: 8px;
    padding: 8px 10px;
    background: #1a1a2e;
    border-radius: 6px;
    font-size: 12px;
  }

  #detail-panel .dp-note .note-date {
    font-size: 10px;
    color: #c9a959;
    margin-bottom: 3px;
  }

  #detail-panel .dp-rel {
    padding: 4px 0;
    font-size: 12px;
  }

  #detail-panel .dp-rel a {
    color: #7eb8da;
    text-decoration: none;
    cursor: pointer;
  }

  #detail-panel .dp-rel a:hover { text-decoration: underline; }

  /* Link labels */
  .link-label {
    font-size: 9px;
    fill: #555;
    pointer-events: none;
  }

  /* Stats bar */
  #stats-bar {
    position: absolute;
    bottom: 16px;
    left: 50%;
    transform: translateX(-50%);
    background: #12121ae0;
    border: 1px solid #2a2a3a;
    border-radius: 8px;
    padding: 8px 20px;
    font-size: 11px;
    color: #888;
    z-index: 10;
  }

  #stats-bar span { margin: 0 12px; }
  #stats-bar .hl { color: #c9a959; font-weight: 600; }

  /* Legend */
  .legend-dot {
    display: inline-block;
    width: 10px;
    height: 10px;
    border-radius: 50%;
    margin-right: 4px;
    vertical-align: middle;
  }

  /* Scrollbar */
  ::-webkit-scrollbar { width: 6px; }
  ::-webkit-scrollbar-track { background: transparent; }
  ::-webkit-scrollbar-thumb { background: #3a3a4a; border-radius: 3px; }
  ::-webkit-scrollbar-thumb:hover { background: #4a4a5a; }
</style>
</head>
<body>
<div id="app">
  <div id="sidebar">
    <div id="sidebar-header">
      <h1 id="campaign-title">Campaign Graph</h1>
      <div class="subtitle" id="generated-date"></div>
    </div>
    <div id="search-box">
      <input type="text" id="search-input" placeholder="Search entities...">
    </div>
    <div id="filters">
      <div class="filter-section">
        <h3>Entity Types</h3>
        <div id="type-filters"></div>
      </div>
      <div class="filter-section">
        <h3>Tags</h3>
        <div id="tag-filters"></div>
      </div>
    </div>
    <div id="entity-list"></div>
  </div>

  <div id="graph-container">
    <svg id="graph-svg"></svg>
    <div id="tooltip"></div>
    <div id="detail-panel">
      <div class="dp-header">
        <div>
          <h3 id="dp-name"></h3>
          <div class="tt-type" id="dp-type"></div>
        </div>
        <span class="dp-close" onclick="closeDetail()">&times;</span>
      </div>
      <div id="dp-content"></div>
    </div>
    <div id="stats-bar">
      <span>Nodes: <span class="hl" id="stat-nodes">0</span></span>
      <span>Links: <span class="hl" id="stat-links">0</span></span>
      <span>Types: <span class="hl" id="stat-types">0</span></span>
    </div>
  </div>
</div>

<script>
// ==================== EMBEDDED GRAPH DATA ====================
const GRAPH_DATA = {{GRAPH_DATA}};
// =============================================================

const TYPE_COLORS = {
  characters: '#e06c75',
  locations:  '#61afef',
  quests:     '#e5c07b',
  items:      '#c678dd',
  factions:   '#56b6c2',
  sessions:   '#98c379',
  events:     '#d19a66',
  lore:       '#abb2bf',
};

function getColor(type) {
  return TYPE_COLORS[type] || '#888';
}

function getRadius(node) {
  return Math.max(8, Math.min(24, 8 + node.note_count * 2 + node.relationship_count * 1.5));
}

// ---- State ----
let activeTypes = new Set(GRAPH_DATA.types);
let activeTags = new Set();  // empty = show all
let searchQuery = '';
let selectedNode = null;

// ---- Init sidebar ----
document.getElementById('campaign-title').textContent =
  GRAPH_DATA.campaign.replace(/-/g, ' ').replace(/\b\w/g, c => c.toUpperCase()) + ' — Graph';
document.getElementById('generated-date').textContent =
  'Generated: ' + new Date(GRAPH_DATA.generated).toLocaleDateString();

// Type filter chips
const typeFiltersEl = document.getElementById('type-filters');
GRAPH_DATA.types.forEach(t => {
  const chip = document.createElement('span');
  chip.className = 'filter-chip active';
  chip.textContent = t;
  chip.style.borderColor = getColor(t);
  chip.dataset.type = t;
  chip.onclick = () => toggleTypeFilter(t, chip);
  typeFiltersEl.appendChild(chip);
});

// Tag filter chips
const tagFiltersEl = document.getElementById('tag-filters');
GRAPH_DATA.tags.forEach(t => {
  const chip = document.createElement('span');
  chip.className = 'filter-chip';
  chip.textContent = t;
  chip.dataset.tag = t;
  chip.onclick = () => toggleTagFilter(t, chip);
  tagFiltersEl.appendChild(chip);
});

function toggleTypeFilter(type, chip) {
  if (activeTypes.has(type)) {
    activeTypes.delete(type);
    chip.classList.remove('active');
  } else {
    activeTypes.add(type);
    chip.classList.add('active');
  }
  updateGraph();
}

function toggleTagFilter(tag, chip) {
  if (activeTags.has(tag)) {
    activeTags.delete(tag);
    chip.classList.remove('active');
  } else {
    activeTags.add(tag);
    chip.classList.add('active');
  }
  updateGraph();
}

// Search
document.getElementById('search-input').addEventListener('input', (e) => {
  searchQuery = e.target.value.toLowerCase();
  updateGraph();
});

// ---- Filter logic ----
function getFilteredData() {
  let nodes = GRAPH_DATA.nodes.filter(n => {
    if (!activeTypes.has(n.type)) return false;
    if (activeTags.size > 0 && !n.tags.some(t => activeTags.has(t))) return false;
    if (searchQuery) {
      const hay = (n.name + ' ' + n.description + ' ' + n.tags.join(' ')).toLowerCase();
      if (!hay.includes(searchQuery)) return false;
    }
    return true;
  });

  const nodeIds = new Set(nodes.map(n => n.id));

  let links = GRAPH_DATA.links.filter(l =>
    nodeIds.has(l.source.id || l.source) && nodeIds.has(l.target.id || l.target)
  );

  return { nodes, links };
}

// ---- Entity list ----
function updateEntityList(nodes) {
  const list = document.getElementById('entity-list');
  list.innerHTML = '';
  nodes.forEach(n => {
    const item = document.createElement('div');
    item.className = 'entity-item' + (selectedNode && selectedNode.id === n.id ? ' selected' : '');
    item.innerHTML = `
      <div class="name">
        <span class="type-badge" style="background:${getColor(n.type)}22;color:${getColor(n.type)}">${n.type}</span>
        ${n.name}
      </div>
      <div class="meta">${n.tags.join(', ') || 'no tags'} · ${n.note_count} notes · ${n.relationship_count} links</div>
    `;
    item.onclick = () => focusNode(n.id);
    list.appendChild(item);
  });
}

// ---- D3 Graph ----
const svg = d3.select('#graph-svg');
const width = () => document.getElementById('graph-container').clientWidth;
const height = () => document.getElementById('graph-container').clientHeight;

const g = svg.append('g');

// Zoom
const zoom = d3.zoom()
  .scaleExtent([0.1, 5])
  .on('zoom', (event) => g.attr('transform', event.transform));
svg.call(zoom);

let simulation;
let linkSelection, nodeSelection, labelSelection, linkLabelSelection;

function initGraph() {
  g.selectAll('*').remove();

  // Arrow markers
  const defs = g.append('defs');
  Object.entries(TYPE_COLORS).forEach(([type, color]) => {
    defs.append('marker')
      .attr('id', `arrow-${type}`)
      .attr('viewBox', '0 -5 10 10')
      .attr('refX', 20)
      .attr('refY', 0)
      .attr('markerWidth', 6)
      .attr('markerHeight', 6)
      .attr('orient', 'auto')
      .append('path')
      .attr('d', 'M0,-5L10,0L0,5')
      .attr('fill', color + '66');
  });

  linkSelection = g.append('g').attr('class', 'links').selectAll('line');
  linkLabelSelection = g.append('g').attr('class', 'link-labels').selectAll('text');
  nodeSelection = g.append('g').attr('class', 'nodes').selectAll('g');
  labelSelection = g.append('g').attr('class', 'labels').selectAll('text');

  simulation = d3.forceSimulation()
    .force('link', d3.forceLink().id(d => d.id).distance(120))
    .force('charge', d3.forceManyBody().strength(-300))
    .force('center', d3.forceCenter(width() / 2, height() / 2))
    .force('collision', d3.forceCollide().radius(d => getRadius(d) + 10))
    .on('tick', ticked);

  updateGraph();
}

function updateGraph() {
  const data = getFilteredData();

  // Stats
  document.getElementById('stat-nodes').textContent = data.nodes.length;
  document.getElementById('stat-links').textContent = data.links.length;
  document.getElementById('stat-types').textContent = activeTypes.size;

  // Entity list
  updateEntityList(data.nodes);

  // Links
  linkSelection = g.select('.links').selectAll('line').data(data.links, d => d.source.id + '-' + d.target.id + '-' + d.type);
  linkSelection.exit().remove();
  const linkEnter = linkSelection.enter().append('line')
    .attr('stroke', d => {
      const srcType = (typeof d.source === 'object' ? d.source.type : GRAPH_DATA.nodes.find(n => n.id === d.source)?.type) || 'lore';
      return getColor(srcType) + '44';
    })
    .attr('stroke-width', 1.5)
    .attr('marker-end', d => {
      const srcType = (typeof d.source === 'object' ? d.source.type : GRAPH_DATA.nodes.find(n => n.id === d.source)?.type) || 'lore';
      return d.bidirectional ? null : `url(#arrow-${srcType})`;
    });
  linkSelection = linkEnter.merge(linkSelection);

  // Link labels
  linkLabelSelection = g.select('.link-labels').selectAll('text').data(data.links, d => d.source.id + '-' + d.target.id + '-' + d.type);
  linkLabelSelection.exit().remove();
  const linkLabelEnter = linkLabelSelection.enter().append('text')
    .attr('class', 'link-label')
    .text(d => d.type.replace(/_/g, ' '));
  linkLabelSelection = linkLabelEnter.merge(linkLabelSelection);

  // Nodes
  nodeSelection = g.select('.nodes').selectAll('g').data(data.nodes, d => d.id);
  nodeSelection.exit().remove();
  const nodeEnter = nodeSelection.enter().append('g')
    .call(d3.drag()
      .on('start', dragStart)
      .on('drag', dragging)
      .on('end', dragEnd));

  nodeEnter.append('circle')
    .attr('r', d => getRadius(d))
    .attr('fill', d => getColor(d.type))
    .attr('fill-opacity', 0.8)
    .attr('stroke', d => getColor(d.type))
    .attr('stroke-width', 2)
    .attr('stroke-opacity', 0.3);

  nodeEnter.on('mouseover', showTooltip)
    .on('mousemove', moveTooltip)
    .on('mouseout', hideTooltip)
    .on('click', (event, d) => openDetail(d));

  nodeSelection = nodeEnter.merge(nodeSelection);

  // Labels
  labelSelection = g.select('.labels').selectAll('text').data(data.nodes, d => d.id);
  labelSelection.exit().remove();
  const labelEnter = labelSelection.enter().append('text')
    .attr('text-anchor', 'middle')
    .attr('dy', d => getRadius(d) + 14)
    .attr('fill', '#999')
    .attr('font-size', '11px')
    .attr('pointer-events', 'none')
    .text(d => d.name);
  labelSelection = labelEnter.merge(labelSelection);

  // Update simulation
  simulation.nodes(data.nodes);
  simulation.force('link').links(data.links);
  simulation.alpha(0.8).restart();
}

function ticked() {
  linkSelection
    .attr('x1', d => d.source.x)
    .attr('y1', d => d.source.y)
    .attr('x2', d => d.target.x)
    .attr('y2', d => d.target.y);

  linkLabelSelection
    .attr('x', d => (d.source.x + d.target.x) / 2)
    .attr('y', d => (d.source.y + d.target.y) / 2);

  nodeSelection.attr('transform', d => `translate(${d.x},${d.y})`);

  labelSelection
    .attr('x', d => d.x)
    .attr('y', d => d.y);
}

function dragStart(event, d) {
  if (!event.active) simulation.alphaTarget(0.3).restart();
  d.fx = d.x;
  d.fy = d.y;
}

function dragging(event, d) {
  d.fx = event.x;
  d.fy = event.y;
}

function dragEnd(event, d) {
  if (!event.active) simulation.alphaTarget(0);
  d.fx = null;
  d.fy = null;
}

// ---- Tooltip ----
const tooltip = document.getElementById('tooltip');

function showTooltip(event, d) {
  let html = `<h4>${d.name}</h4>`;
  html += `<div class="tt-type">${d.type}</div>`;
  if (d.description) html += `<div class="tt-desc">${d.description}</div>`;
  if (d.tags.length) html += `<div class="tt-tags">${d.tags.map(t => `<span>${t}</span>`).join('')}</div>`;
  html += `<div class="tt-stats">${d.note_count} notes · ${d.relationship_count} relationships</div>`;
  tooltip.innerHTML = html;
  tooltip.classList.add('visible');
}

function moveTooltip(event) {
  tooltip.style.left = (event.clientX + 16) + 'px';
  tooltip.style.top = (event.clientY - 10) + 'px';
}

function hideTooltip() {
  tooltip.classList.remove('visible');
}

// ---- Detail panel ----
function openDetail(d) {
  selectedNode = d;
  document.getElementById('dp-name').textContent = d.name;
  document.getElementById('dp-type').textContent = d.type;

  let html = '';

  if (d.description) {
    html += `<div class="dp-section"><h4>Description</h4><div class="dp-desc">${d.description}</div></div>`;
  }

  if (d.tags.length) {
    html += `<div class="dp-section"><h4>Tags</h4><div class="tt-tags">${d.tags.map(t => `<span>${t}</span>`).join('')}</div></div>`;
  }

  // Find full entity data from GRAPH_DATA to show relationships
  const links = GRAPH_DATA.links.filter(l =>
    (l.source.id || l.source) === d.id || (l.target.id || l.target) === d.id
  );
  if (links.length) {
    html += `<div class="dp-section"><h4>Relationships (${links.length})</h4>`;
    links.forEach(l => {
      const isSource = (l.source.id || l.source) === d.id;
      const otherId = isSource ? (l.target.id || l.target) : (l.source.id || l.source);
      const otherNode = GRAPH_DATA.nodes.find(n => n.id === otherId);
      const otherName = otherNode ? otherNode.name : otherId;
      const arrow = isSource ? '→' : '←';
      html += `<div class="dp-rel">${arrow} <b>${l.type.replace(/_/g, ' ')}</b> <a onclick="focusNode('${otherId}')">${otherName}</a></div>`;
    });
    html += `</div>`;
  }

  document.getElementById('dp-content').innerHTML = html;
  document.getElementById('detail-panel').classList.add('open');
  updateEntityList(getFilteredData().nodes);
}

function closeDetail() {
  selectedNode = null;
  document.getElementById('detail-panel').classList.remove('open');
  updateEntityList(getFilteredData().nodes);
}

function focusNode(nodeId) {
  const node = simulation.nodes().find(n => n.id === nodeId);
  if (node) {
    openDetail(node);
    // Animate to center on node
    const t = d3.zoomIdentity
      .translate(width() / 2, height() / 2)
      .scale(1.5)
      .translate(-node.x, -node.y);
    svg.transition().duration(750).call(zoom.transform, t);
  }
}

// ---- Resize ----
window.addEventListener('resize', () => {
  simulation.force('center', d3.forceCenter(width() / 2, height() / 2));
  simulation.alpha(0.3).restart();
});

// ---- Boot ----
initGraph();
</script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/d3/7.8.5/d3.min.js"></script>
<script>
  // Re-init after D3 loads (the script above defines everything, D3 runs it)
  // Actually D3 needs to be loaded first. Let's restructure.
</script>
</body>
</html>"""


# The HTML needs D3 loaded BEFORE our code. Let's fix the template structure.
HTML_TEMPLATE_FINAL = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{{CAMPAIGN_NAME}} — Campaign Graph</title>
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }

  body {
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    background: #0a0a0f;
    color: #e0ddd5;
    overflow: hidden;
    height: 100vh;
  }

  #app { display: flex; height: 100vh; }

  #sidebar {
    width: 320px;
    min-width: 320px;
    background: #12121a;
    border-right: 1px solid #2a2a3a;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    z-index: 10;
  }

  #sidebar-header {
    padding: 20px;
    border-bottom: 1px solid #2a2a3a;
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
  }

  #sidebar-header h1 { font-size: 18px; color: #c9a959; margin-bottom: 4px; font-weight: 600; }
  #sidebar-header .subtitle { font-size: 12px; color: #888; }

  #search-box { padding: 12px 20px; border-bottom: 1px solid #2a2a3a; }
  #search-box input {
    width: 100%; padding: 8px 12px; background: #1e1e2e; border: 1px solid #3a3a4a;
    border-radius: 6px; color: #e0ddd5; font-size: 13px; outline: none;
  }
  #search-box input:focus { border-color: #c9a959; }
  #search-box input::placeholder { color: #555; }

  #filters { padding: 12px 20px; border-bottom: 1px solid #2a2a3a; max-height: 240px; overflow-y: auto; }
  #filters h3 { font-size: 11px; text-transform: uppercase; letter-spacing: 1px; color: #888; margin-bottom: 8px; }
  .filter-section { margin-bottom: 12px; }

  .filter-chip {
    display: inline-block; padding: 3px 10px; margin: 2px 3px 2px 0; border-radius: 12px;
    font-size: 11px; cursor: pointer; border: 1px solid #3a3a4a; background: #1e1e2e;
    color: #aaa; transition: all 0.15s; user-select: none;
  }
  .filter-chip:hover { border-color: #c9a959; color: #c9a959; }
  .filter-chip.active { background: #c9a959; color: #0a0a0f; border-color: #c9a959; font-weight: 600; }

  #entity-list { flex: 1; overflow-y: auto; padding: 8px 0; }

  .entity-item {
    padding: 10px 20px; cursor: pointer; border-left: 3px solid transparent; transition: all 0.15s;
  }
  .entity-item:hover { background: #1a1a2e; border-left-color: #c9a959; }
  .entity-item.selected { background: #1e1e35; border-left-color: #c9a959; }
  .entity-item .name { font-size: 13px; font-weight: 500; margin-bottom: 2px; }
  .entity-item .meta { font-size: 11px; color: #666; }
  .entity-item .type-badge {
    display: inline-block; padding: 1px 6px; border-radius: 3px; font-size: 10px;
    font-weight: 600; text-transform: uppercase; margin-right: 4px;
  }

  #graph-container { flex: 1; position: relative; }
  #graph-svg { width: 100%; height: 100%; cursor: grab; }
  #graph-svg:active { cursor: grabbing; }

  #tooltip {
    position: fixed; pointer-events: none; background: #1a1a2e; border: 1px solid #c9a959;
    border-radius: 8px; padding: 14px; max-width: 320px; font-size: 12px; line-height: 1.5;
    box-shadow: 0 8px 32px rgba(0,0,0,0.6); opacity: 0; transition: opacity 0.15s; z-index: 100;
  }
  #tooltip.visible { opacity: 1; }
  #tooltip h4 { color: #c9a959; margin-bottom: 6px; font-size: 14px; }
  #tooltip .tt-type { font-size: 10px; text-transform: uppercase; letter-spacing: 1px; color: #888; margin-bottom: 6px; }
  #tooltip .tt-desc { color: #bbb; margin-bottom: 6px; }
  #tooltip .tt-tags span { display: inline-block; padding: 1px 6px; border-radius: 3px; font-size: 10px; background: #2a2a3a; color: #aaa; margin: 1px 2px; }
  #tooltip .tt-stats { margin-top: 6px; color: #777; font-size: 11px; }

  #detail-panel {
    position: absolute; top: 16px; right: 16px; width: 340px; max-height: calc(100vh - 32px);
    background: #12121a; border: 1px solid #2a2a3a; border-radius: 10px; overflow-y: auto;
    box-shadow: 0 8px 32px rgba(0,0,0,0.5); display: none; z-index: 20;
  }
  #detail-panel.open { display: block; }
  #detail-panel .dp-header {
    padding: 16px 20px; border-bottom: 1px solid #2a2a3a;
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
    border-radius: 10px 10px 0 0; display: flex; justify-content: space-between; align-items: flex-start;
  }
  #detail-panel .dp-header h3 { color: #c9a959; font-size: 16px; }
  #detail-panel .dp-close { cursor: pointer; color: #666; font-size: 20px; line-height: 1; padding: 0 4px; }
  #detail-panel .dp-close:hover { color: #c9a959; }
  #detail-panel .dp-section { padding: 12px 20px; border-bottom: 1px solid #1e1e2e; }
  #detail-panel .dp-section h4 { font-size: 11px; text-transform: uppercase; letter-spacing: 1px; color: #888; margin-bottom: 6px; }
  #detail-panel .dp-desc { color: #bbb; font-size: 13px; line-height: 1.5; }
  #detail-panel .dp-note { margin-bottom: 8px; padding: 8px 10px; background: #1a1a2e; border-radius: 6px; font-size: 12px; }
  #detail-panel .dp-note .note-date { font-size: 10px; color: #c9a959; margin-bottom: 3px; }
  #detail-panel .dp-rel { padding: 4px 0; font-size: 12px; }
  #detail-panel .dp-rel a { color: #7eb8da; text-decoration: none; cursor: pointer; }
  #detail-panel .dp-rel a:hover { text-decoration: underline; }

  .link-label { font-size: 9px; fill: #555; pointer-events: none; }

  #stats-bar {
    position: absolute; bottom: 16px; left: 50%; transform: translateX(-50%);
    background: #12121ae0; border: 1px solid #2a2a3a; border-radius: 8px;
    padding: 8px 20px; font-size: 11px; color: #888; z-index: 10;
  }
  #stats-bar span { margin: 0 12px; }
  #stats-bar .hl { color: #c9a959; font-weight: 600; }

  ::-webkit-scrollbar { width: 6px; }
  ::-webkit-scrollbar-track { background: transparent; }
  ::-webkit-scrollbar-thumb { background: #3a3a4a; border-radius: 3px; }
  ::-webkit-scrollbar-thumb:hover { background: #4a4a5a; }
</style>
</head>
<body>
<div id="app">
  <div id="sidebar">
    <div id="sidebar-header">
      <h1 id="campaign-title">Campaign Graph</h1>
      <div class="subtitle" id="generated-date"></div>
    </div>
    <div id="search-box">
      <input type="text" id="search-input" placeholder="Search entities...">
    </div>
    <div id="filters">
      <div class="filter-section">
        <h3>Entity Types</h3>
        <div id="type-filters"></div>
      </div>
      <div class="filter-section">
        <h3>Tags</h3>
        <div id="tag-filters"></div>
      </div>
    </div>
    <div id="entity-list"></div>
  </div>
  <div id="graph-container">
    <svg id="graph-svg"></svg>
    <div id="tooltip"></div>
    <div id="detail-panel">
      <div class="dp-header">
        <div><h3 id="dp-name"></h3><div class="tt-type" id="dp-type"></div></div>
        <span class="dp-close" onclick="closeDetail()">&times;</span>
      </div>
      <div id="dp-content"></div>
    </div>
    <div id="stats-bar">
      <span>Nodes: <span class="hl" id="stat-nodes">0</span></span>
      <span>Links: <span class="hl" id="stat-links">0</span></span>
      <span>Types: <span class="hl" id="stat-types">0</span></span>
    </div>
  </div>
</div>

<script src="https://cdnjs.cloudflare.com/ajax/libs/d3/7.8.5/d3.min.js"></script>
<script>
// ==================== EMBEDDED GRAPH DATA ====================
const GRAPH_DATA = {{GRAPH_DATA}};
// =============================================================

const TYPE_COLORS = {
  characters: '#e06c75', locations: '#61afef', quests: '#e5c07b', items: '#c678dd',
  factions: '#56b6c2', sessions: '#98c379', events: '#d19a66', lore: '#abb2bf',
};

function getColor(type) { return TYPE_COLORS[type] || '#888'; }
function getRadius(node) { return Math.max(8, Math.min(24, 8 + node.note_count * 2 + node.relationship_count * 1.5)); }

let activeTypes = new Set(GRAPH_DATA.types);
let activeTags = new Set();
let searchQuery = '';
let selectedNode = null;

document.getElementById('campaign-title').textContent =
  GRAPH_DATA.campaign.replace(/-/g, ' ').replace(/\b\w/g, c => c.toUpperCase()) + ' — Graph';
document.getElementById('generated-date').textContent =
  'Generated: ' + new Date(GRAPH_DATA.generated).toLocaleDateString();

const typeFiltersEl = document.getElementById('type-filters');
GRAPH_DATA.types.forEach(t => {
  const chip = document.createElement('span');
  chip.className = 'filter-chip active';
  chip.textContent = t;
  chip.dataset.type = t;
  chip.onclick = () => { activeTypes.has(t) ? (activeTypes.delete(t), chip.classList.remove('active')) : (activeTypes.add(t), chip.classList.add('active')); updateGraph(); };
  typeFiltersEl.appendChild(chip);
});

const tagFiltersEl = document.getElementById('tag-filters');
GRAPH_DATA.tags.forEach(t => {
  const chip = document.createElement('span');
  chip.className = 'filter-chip';
  chip.textContent = t;
  chip.dataset.tag = t;
  chip.onclick = () => { activeTags.has(t) ? (activeTags.delete(t), chip.classList.remove('active')) : (activeTags.add(t), chip.classList.add('active')); updateGraph(); };
  tagFiltersEl.appendChild(chip);
});

document.getElementById('search-input').addEventListener('input', (e) => { searchQuery = e.target.value.toLowerCase(); updateGraph(); });

function getFilteredData() {
  let nodes = GRAPH_DATA.nodes.filter(n => {
    if (!activeTypes.has(n.type)) return false;
    if (activeTags.size > 0 && !n.tags.some(t => activeTags.has(t))) return false;
    if (searchQuery && !(n.name + ' ' + n.description + ' ' + n.tags.join(' ')).toLowerCase().includes(searchQuery)) return false;
    return true;
  });
  const nodeIds = new Set(nodes.map(n => n.id));
  let links = GRAPH_DATA.links.filter(l => nodeIds.has(l.source.id || l.source) && nodeIds.has(l.target.id || l.target));
  return { nodes, links };
}

function updateEntityList(nodes) {
  const list = document.getElementById('entity-list');
  list.innerHTML = '';
  nodes.forEach(n => {
    const item = document.createElement('div');
    item.className = 'entity-item' + (selectedNode && selectedNode.id === n.id ? ' selected' : '');
    item.innerHTML = `<div class="name"><span class="type-badge" style="background:${getColor(n.type)}22;color:${getColor(n.type)}">${n.type}</span>${n.name}</div><div class="meta">${n.tags.join(', ') || 'no tags'} &middot; ${n.note_count} notes &middot; ${n.relationship_count} links</div>`;
    item.onclick = () => focusNode(n.id);
    list.appendChild(item);
  });
}

const svg = d3.select('#graph-svg');
const w = () => document.getElementById('graph-container').clientWidth;
const h = () => document.getElementById('graph-container').clientHeight;
const g = svg.append('g');
const zoomBehavior = d3.zoom().scaleExtent([0.1, 5]).on('zoom', (e) => g.attr('transform', e.transform));
svg.call(zoomBehavior);

let simulation, linkSel, nodeSel, labelSel, linkLabelSel;

function initGraph() {
  g.selectAll('*').remove();
  const defs = g.append('defs');
  Object.entries(TYPE_COLORS).forEach(([type, color]) => {
    defs.append('marker').attr('id', `arrow-${type}`).attr('viewBox', '0 -5 10 10')
      .attr('refX', 20).attr('refY', 0).attr('markerWidth', 6).attr('markerHeight', 6).attr('orient', 'auto')
      .append('path').attr('d', 'M0,-5L10,0L0,5').attr('fill', color + '66');
  });
  g.append('g').attr('class', 'links');
  g.append('g').attr('class', 'link-labels');
  g.append('g').attr('class', 'nodes');
  g.append('g').attr('class', 'labels');

  simulation = d3.forceSimulation()
    .force('link', d3.forceLink().id(d => d.id).distance(120))
    .force('charge', d3.forceManyBody().strength(-300))
    .force('center', d3.forceCenter(w() / 2, h() / 2))
    .force('collision', d3.forceCollide().radius(d => getRadius(d) + 10))
    .on('tick', ticked);
  updateGraph();
}

function updateGraph() {
  const data = getFilteredData();
  document.getElementById('stat-nodes').textContent = data.nodes.length;
  document.getElementById('stat-links').textContent = data.links.length;
  document.getElementById('stat-types').textContent = activeTypes.size;
  updateEntityList(data.nodes);

  // Links
  linkSel = g.select('.links').selectAll('line').data(data.links, d => (d.source.id||d.source)+'-'+(d.target.id||d.target)+'-'+d.type);
  linkSel.exit().remove();
  const linkE = linkSel.enter().append('line')
    .attr('stroke', d => { const st = typeof d.source==='object'?d.source.type:GRAPH_DATA.nodes.find(n=>n.id===d.source)?.type||'lore'; return getColor(st)+'44'; })
    .attr('stroke-width', 1.5);
  linkSel = linkE.merge(linkSel);

  // Link labels
  linkLabelSel = g.select('.link-labels').selectAll('text').data(data.links, d => (d.source.id||d.source)+'-'+(d.target.id||d.target)+'-'+d.type);
  linkLabelSel.exit().remove();
  const llE = linkLabelSel.enter().append('text').attr('class','link-label').text(d=>d.type.replace(/_/g,' '));
  linkLabelSel = llE.merge(linkLabelSel);

  // Nodes
  nodeSel = g.select('.nodes').selectAll('g').data(data.nodes, d => d.id);
  nodeSel.exit().remove();
  const nodeE = nodeSel.enter().append('g').call(d3.drag().on('start',ds).on('drag',dd).on('end',de));
  nodeE.append('circle').attr('r', d=>getRadius(d)).attr('fill', d=>getColor(d.type))
    .attr('fill-opacity',0.8).attr('stroke',d=>getColor(d.type)).attr('stroke-width',2).attr('stroke-opacity',0.3);
  nodeE.on('mouseover',showTT).on('mousemove',moveTT).on('mouseout',hideTT).on('click',(e,d)=>openDetail(d));
  nodeSel = nodeE.merge(nodeSel);

  // Labels
  labelSel = g.select('.labels').selectAll('text').data(data.nodes, d => d.id);
  labelSel.exit().remove();
  const labE = labelSel.enter().append('text').attr('text-anchor','middle').attr('dy',d=>getRadius(d)+14)
    .attr('fill','#999').attr('font-size','11px').attr('pointer-events','none').text(d=>d.name);
  labelSel = labE.merge(labelSel);

  simulation.nodes(data.nodes);
  simulation.force('link').links(data.links);
  simulation.alpha(0.8).restart();
}

function ticked() {
  linkSel.attr('x1',d=>d.source.x).attr('y1',d=>d.source.y).attr('x2',d=>d.target.x).attr('y2',d=>d.target.y);
  linkLabelSel.attr('x',d=>(d.source.x+d.target.x)/2).attr('y',d=>(d.source.y+d.target.y)/2);
  nodeSel.attr('transform',d=>`translate(${d.x},${d.y})`);
  labelSel.attr('x',d=>d.x).attr('y',d=>d.y);
}

function ds(e,d){if(!e.active)simulation.alphaTarget(0.3).restart();d.fx=d.x;d.fy=d.y;}
function dd(e,d){d.fx=e.x;d.fy=e.y;}
function de(e,d){if(!e.active)simulation.alphaTarget(0);d.fx=null;d.fy=null;}

const tooltip = document.getElementById('tooltip');
function showTT(e,d) {
  let h = `<h4>${d.name}</h4><div class="tt-type">${d.type}</div>`;
  if(d.description) h+=`<div class="tt-desc">${d.description}</div>`;
  if(d.tags.length) h+=`<div class="tt-tags">${d.tags.map(t=>`<span>${t}</span>`).join('')}</div>`;
  h+=`<div class="tt-stats">${d.note_count} notes &middot; ${d.relationship_count} relationships</div>`;
  tooltip.innerHTML=h; tooltip.classList.add('visible');
}
function moveTT(e){tooltip.style.left=(e.clientX+16)+'px';tooltip.style.top=(e.clientY-10)+'px';}
function hideTT(){tooltip.classList.remove('visible');}

function openDetail(d) {
  selectedNode = d;
  document.getElementById('dp-name').textContent = d.name;
  document.getElementById('dp-type').textContent = d.type;
  let h = '';
  if(d.description) h+=`<div class="dp-section"><h4>Description</h4><div class="dp-desc">${d.description}</div></div>`;
  if(d.tags.length) h+=`<div class="dp-section"><h4>Tags</h4><div class="tt-tags">${d.tags.map(t=>`<span>${t}</span>`).join('')}</div></div>`;
  const links = GRAPH_DATA.links.filter(l=>(l.source.id||l.source)===d.id||(l.target.id||l.target)===d.id);
  if(links.length){
    h+=`<div class="dp-section"><h4>Relationships (${links.length})</h4>`;
    links.forEach(l=>{
      const isSrc=(l.source.id||l.source)===d.id;
      const oId=isSrc?(l.target.id||l.target):(l.source.id||l.source);
      const oNode=GRAPH_DATA.nodes.find(n=>n.id===oId);
      const oName=oNode?oNode.name:oId;
      h+=`<div class="dp-rel">${isSrc?'→':'←'} <b>${l.type.replace(/_/g,' ')}</b> <a onclick="focusNode('${oId}')">${oName}</a></div>`;
    });
    h+=`</div>`;
  }
  document.getElementById('dp-content').innerHTML=h;
  document.getElementById('detail-panel').classList.add('open');
  updateEntityList(getFilteredData().nodes);
}

function closeDetail(){selectedNode=null;document.getElementById('detail-panel').classList.remove('open');updateEntityList(getFilteredData().nodes);}

function focusNode(nodeId) {
  const node = simulation.nodes().find(n=>n.id===nodeId);
  if(node){openDetail(node);const t=d3.zoomIdentity.translate(w()/2,h()/2).scale(1.5).translate(-node.x,-node.y);svg.transition().duration(750).call(zoomBehavior.transform,t);}
}

window.addEventListener('resize',()=>{simulation.force('center',d3.forceCenter(w()/2,h()/2));simulation.alpha(0.3).restart();});

initGraph();
</script>
</body>
</html>"""


def build_html(campaign: str, output_path: str = None):
    """Build the complete HTML visualization file."""
    data = build_graph_data(campaign)

    campaign_dir = get_campaign_dir(campaign)
    campaign_meta = {}
    campaign_file = campaign_dir / "campaign.json"
    if campaign_file.exists():
        with open(campaign_file) as f:
            campaign_meta = json.load(f)

    campaign_name = campaign_meta.get("name", campaign.replace("-", " ").title())

    html = HTML_TEMPLATE_FINAL.replace("{{GRAPH_DATA}}", json.dumps(data, indent=2))
    html = html.replace("{{CAMPAIGN_NAME}}", campaign_name)

    if not output_path:
        output_path = str(campaign_dir / "graph.html")

    with open(output_path, 'w') as f:
        f.write(html)

    print(f"Graph visualization written to: {output_path}")
    print(f"  Nodes: {len(data['nodes'])}")
    print(f"  Links: {len(data['links'])}")
    print(f"  Types: {data['types']}")
    print(f"  Tags:  {data['tags']}")
    return output_path


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python build_graph.py <campaign> [--output path]")
        sys.exit(1)

    campaign = sys.argv[1]
    output = None
    if "--output" in sys.argv:
        idx = sys.argv.index("--output")
        output = sys.argv[idx + 1]

    build_html(campaign, output)
