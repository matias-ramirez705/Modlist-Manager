# -*- coding: utf-8 -*-
"""
Modlist Manager - Plugin de Mod Organizer 2
============================================

Plugin que abre una interfaz web en el navegador para gestionar, ver y editar
la lista de mods del perfil activo de MO2.

Enfoque:
  - Lee los datos desde el CSV exportado por MO2 (File > Export mod list > CSV).
  - Si el CSV no existe, lo genera automaticamente leyendo meta.ini + modlist.txt.
  - Los comentarios se cargan desde meta.ini de cada mod (campo 'comments').
  - Los DLCs del juego se ocultan automaticamente; la lista parte desde el
    primer separador.
  - El estado activo/inactivo se detecta desde Mod_Estado (+/-/activo/inactivo).
  - UI rediseñada inspirada en fomod_db_explorer (tema azul oscuro, cards).
  - Settings en MO2: puerto, auto-start, debug, rotacion diaria de logs.

Autor: Krou705
Version: 7.0.0
"""

import os
import sys
import json
import re
import csv
import io
import base64
import logging
import threading
import webbrowser
import configparser
import urllib.parse
import urllib.request
import http.server
import socketserver
import mimetypes
import datetime
import struct
from http import HTTPStatus
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    import mobase
except ImportError:
    mobase = None

# ==================== HTML embebido ====================
HTML_CONTENT = r'''<!DOCTYPE html>
<html lang="__LANG__" translate="no">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="google" content="notranslate">
<title>Modlist Manager</title>
<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
:root {
  --bg: #0f1419;
  --card: #1a2029;
  --card-hover: #232b36;
  --border: #2a3441;
  --border-light: #3a4453;
  --text: #e4e7eb;
  --text-dim: #8b95a3;
  --text-muted: #6b7280;
  --accent: #3b82f6;
  --accent-hover: #2563eb;
  --accent-dim: #1e40af;
  --green: #10b981;
  --red: #ef4444;
  --orange: #f59e0b;
  --purple: #a855f7;
  --gray: #6b7280;
  --font: 'Segoe UI', -apple-system, BlinkMacSystemFont, sans-serif;
  --mono: 'SF Mono', Monaco, Consolas, monospace;
  --radius: 10px;
  --radius-sm: 6px;
}
body {
  font-family: var(--font);
  background: var(--bg);
  color: var(--text);
  font-size: 14px;
  line-height: 1.5;
  height: 100vh;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

/* === Topbar === */
.topbar {
  background: var(--card);
  border-bottom: 1px solid var(--border);
  padding: 10px 20px;
  display: flex;
  align-items: center;
  gap: 16px;
  flex-shrink: 0;
}
.topbar .brand {
  font-size: 18px;
  font-weight: 700;
  color: var(--accent);
  display: flex;
  align-items: center;
  gap: 8px;
}
.topbar .brand .logo {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px; height: 28px;
  background: var(--accent);
  color: white;
  border-radius: 6px;
  font-size: 16px;
  font-weight: 800;
}
.topbar .profile-tag {
  background: var(--bg);
  border: 1px solid var(--border);
  padding: 4px 10px;
  border-radius: var(--radius-sm);
  font-size: 12px;
  color: var(--text-dim);
}
.topbar .profile-tag strong { color: var(--text); }
.topbar .spacer { flex: 1; }
.topbar .actions { display: flex; align-items: center; gap: 8px; }
.topbar .refresh-indicator {
  display: flex;
  align-items: center;
  gap: 6px;
  background: var(--bg);
  border: 1px solid var(--border);
  padding: 4px 10px;
  border-radius: var(--radius-sm);
  cursor: pointer;
  font-size: 12px;
  color: var(--text-dim);
}
.topbar .refresh-indicator:hover { background: var(--card-hover); }
.topbar .refresh-indicator .dot {
  width: 8px; height: 8px; border-radius: 50%;
}
.topbar .refresh-indicator .dot.on { background: var(--green); }
.topbar .refresh-indicator .dot.off { background: var(--red); }
.btn {
  background: var(--card-hover);
  border: 1px solid var(--border-light);
  color: var(--text);
  padding: 6px 14px;
  border-radius: var(--radius-sm);
  cursor: pointer;
  font-size: 13px;
  font-family: var(--font);
  transition: all 0.15s;
}
.btn:hover { background: var(--border-light); }
.btn-primary {
  background: var(--accent);
  border-color: var(--accent);
  color: white;
}
.btn-primary:hover { background: var(--accent-hover); }
.btn-danger {
  background: var(--red);
  border-color: var(--red);
  color: white;
}
.btn-sm { padding: 4px 10px; font-size: 12px; }
#card-modlist.selected, #card-csv.selected { border-color: var(--accent) !important; background: rgba(217, 130, 43, 0.1) !important; }
.btn-icon {
  background: transparent;
  border: 1px solid var(--border);
  color: var(--text-dim);
  width: 28px; height: 28px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--radius-sm);
  cursor: pointer;
  font-size: 16px;
}
.btn-icon:hover { background: var(--card-hover); color: var(--text); }

/* === Tabs === */
.tabs {
  background: var(--card);
  border-bottom: 1px solid var(--border);
  display: flex;
  padding: 0 12px;
  flex-shrink: 0;
}
.tab {
  background: transparent;
  border: none;
  border-bottom: 2px solid transparent;
  color: var(--text-dim);
  padding: 12px 18px;
  cursor: pointer;
  font-size: 13px;
  font-weight: 500;
  font-family: var(--font);
  transition: all 0.15s;
}
.tab:hover { color: var(--text); background: var(--card-hover); }
.tab.active {
  color: var(--accent);
  border-bottom-color: var(--accent);
}

/* === Content === */
.content {
  flex: 1;
  overflow: hidden;
  position: relative;
}
.tab-panel {
  display: none;
  height: 100%;
  overflow: auto;
  padding: 16px;
}
.tab-panel.active { display: block; }

/* === Stats grid === */
.stats-bar {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 14px;
  flex-wrap: wrap;
}
.stats-actions {
  margin-left: auto;
  display: flex;
  gap: 12px;
}
.stats-action-col {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
  gap: 10px;
  flex: 1;
}
.stat-box {
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 12px 14px;
}
.stat-label {
  color: var(--text-dim);
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: 4px;
}
.stat-value {
  font-size: 22px;
  font-weight: 700;
}
.stat-value.green { color: var(--green); }
.stat-value.orange { color: var(--orange); }
.stat-value.red { color: var(--red); }
.stat-value.purple { color: var(--purple); }
.stat-value.blue { color: var(--accent); }

/* v6.3.0: stats mas compactos en la pestana de mods, para dejar sitio a la
tarjeta de colores y significados (solo #stats-grid, no otras pestanas) */
#stats-grid {
  grid-template-columns: repeat(5, minmax(76px, 116px));
  flex: 0 1 auto;
}
#stats-grid .stat-box { padding: 6px 10px; }
#stats-grid .stat-label { margin-bottom: 1px; font-size: 10px; }
#stats-grid .stat-value { font-size: 18px; }

/* === v6.3.0: tarjeta de colores y significados === */
.colors-card {
  flex: 1 1 340px;
  min-width: 300px;
  max-width: 780px;
  padding: 8px 10px;
}
.colors-card .stat-label { margin-bottom: 5px; }
.colors-legend-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 4px;
}
.color-cell {
  display: flex;
  align-items: center;
  gap: 6px;
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: 4px;
  padding: 3px 6px;
  cursor: pointer;
  min-width: 0;
  color: var(--text);
  font-size: 11px;
  font-family: var(--font);
  text-align: left;
  line-height: 1.3;
}
.color-cell:hover { border-color: var(--accent); }
.color-cell .sw {
  width: 13px;
  height: 13px;
  border-radius: 3px;
  border: 1px solid rgba(255, 255, 255, 0.35);
  flex: none;
}
.color-cell .txt {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.color-cell.more { justify-content: center; color: var(--accent); gap: 4px; }
.color-cell.none { cursor: default; color: var(--text-dim); }

/* === v6.3.0: tabla de colores en el modal === */
.color-table { width: 100%; border-collapse: collapse; font-size: 12px; }
.color-table th {
  text-align: left;
  color: var(--text-dim);
  font-weight: 600;
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.4px;
  padding: 4px 8px;
  border-bottom: 1px solid var(--border);
  position: sticky;
  top: 0;
  background: var(--card);
}
.color-table td { padding: 4px 8px; border-bottom: 1px solid var(--border); }
.color-table tr.clk { cursor: pointer; }
.color-table tr.clk:hover { background: var(--card-hover); }
.color-table .sw {
  display: inline-block;
  width: 14px;
  height: 14px;
  border-radius: 3px;
  border: 1px solid rgba(255, 255, 255, 0.35);
  vertical-align: middle;
}
.color-table .cnt { color: var(--text-dim); white-space: nowrap; }
.color-table .cell-btn {
  background: none;
  border: 1px solid transparent;
  border-radius: 3px;
  color: var(--accent);
  cursor: pointer;
  padding: 1px 5px;
  font-size: 12px;
  font-family: var(--font);
}
.color-table .cell-btn:hover { border-color: var(--border); background: var(--bg); }

/* === v6.3.0: overlay de carga global === */
.loading-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.55);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 10000;
}
.loading-overlay.hidden { display: none; }
.loading-box {
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 16px 26px;
  display: flex;
  align-items: center;
  gap: 12px;
  color: var(--text);
  font-size: 14px;
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.5);
  max-width: 420px;
}
.loading-spinner {
  width: 18px;
  height: 18px;
  border: 2px solid var(--border);
  border-top-color: var(--accent);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
  flex: none;
}
@keyframes spin { to { transform: rotate(360deg); } }

/* === Controls bar === */
.controls {
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 12px 14px;
  margin-bottom: 14px;
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  align-items: center;
}
.search-input {
  flex: 1;
  min-width: 200px;
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 8px 12px;
  color: var(--text);
  font-size: 13px;
  font-family: var(--font);
}
.search-input:focus { outline: none; border-color: var(--accent); }
.select {
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 7px 10px;
  color: var(--text);
  font-size: 13px;
  font-family: var(--font);
  cursor: pointer;
}
.select:focus { outline: none; border-color: var(--accent); }

/* === CSV missing notice === */
.notice {
  background: var(--card);
  border: 2px solid var(--orange);
  border-radius: var(--radius);
  padding: 20px 24px;
  margin-bottom: 14px;
}
.notice h3 {
  color: var(--orange);
  margin-bottom: 10px;
  font-size: 18px;
}
.notice p { color: var(--text-dim); margin-bottom: 10px; }
.notice ol { color: var(--text-dim); margin-left: 20px; }
.notice ol li { margin-bottom: 6px; }
.notice code {
  background: var(--bg);
  padding: 2px 8px;
  border-radius: 4px;
  color: var(--accent);
  font-family: var(--mono);
  font-size: 12px;
}

/* === Mod table === */
.table-wrap {
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  overflow: auto;
  max-height: calc(100vh - 280px);
}
.mod-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
  /* v6.3.2: layout fijo -> los anchos de columna se respetan al 100%
     (con layout automatico el contenido estiraba las columnas y el
     redimensionado manual no tenia efecto) */
  table-layout: fixed;
}
.mod-table thead {
  position: sticky;
  top: 0;
  z-index: 5;
}
.mod-table th {
  background: var(--card-hover);
  border-bottom: 2px solid var(--border-light);
  padding: 10px 12px;
  /* v6.3.2: titulos de columna centrados (antes solo algunas columnas) */
  text-align: center;
  color: var(--text-dim);
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  font-weight: 600;
  overflow: hidden;
  position: relative;
  min-width: 50px;
}
.mod-table th::after {
  content: "";
  position: absolute;
  top: 0; right: 0; bottom: 0;
  width: 9px;
  cursor: col-resize;
}
.mod-table th:hover::after { background: var(--accent); opacity: 0.4; }
/* v6.3.2: durante el arrastre de una columna no se selecciona texto */
body.mlm-col-resizing { user-select: none; -webkit-user-select: none; cursor: col-resize; }
body.mlm-col-resizing .mod-table tbody { pointer-events: none; }
.mod-table td {
  padding: 7px 12px;
  border-bottom: 1px solid var(--border);
  vertical-align: top;
  /* v6.3.2: con layout fijo, las palabras largas parten en vez de
     desbordarse sobre la columna vecina */
  overflow-wrap: break-word;
}
.mod-table tbody tr:hover { background: var(--card-hover); }

/* Column widths */
.col-status { width: 50px; text-align: center; min-width: 50px; }
.col-priority { width: 80px; text-align: center; min-width: 65px; font-variant-numeric: tabular-nums; padding-left: 10px; padding-right: 6px; }
.col-priority span, .col-priority input { display: inline-block; min-width: 30px; text-align: center; }
.mod-table th.col-priority { text-align: center; padding-left: 10px; padding-right: 6px; }
.col-name { min-width: 200px; width: 300px; }
.col-category { width: 140px; min-width: 80px; }
.col-version { width: 90px; min-width: 60px; }
/* v6.3.0: columna dedicada (pequena) para el punto de color MO2 (meta.ini) */
.col-mo2color { width: 44px; min-width: 36px; text-align: center; }
.col-comment { width: 200px; min-width: 100px; }
.col-comment2 { width: 200px; min-width: 100px; }
.col-link { width: 70px; text-align: center; min-width: 50px; }

/* Status cell */
.status-on { color: var(--green); font-weight: 700; font-size: 14px; }
.status-off { color: var(--text-muted); font-size: 14px; }

/* Separator rows */
tr.sep-row {
  cursor: pointer;
  user-select: none;
}
tr.sep-row td {
  background: var(--sep-bg, linear-gradient(90deg, var(--accent-dim), var(--accent)));
  color: var(--sep-text, white);
  font-weight: 700;
  padding: 10px 12px;
  border-bottom: 2px solid var(--border-light);
  font-size: 14px;
}
tr.sep-row .sep-toggle {
  display: inline-block;
  width: 16px;
  transition: transform 0.15s;
  color: var(--sep-text, white);
}
tr.sep-row.collapsed .sep-toggle { transform: rotate(-90deg); }

/* Mod rows */
tr.mod-row.missing {
  color: var(--red);
}
tr.mod-row.missing .mod-name {
  text-decoration: line-through;
}
tr.mod-row.missing td {
  background: rgba(239, 68, 68, 0.08);
}
.mod-link {
  color: var(--accent);
  text-decoration: none;
  font-size: 12px;
}
.mod-link:hover { text-decoration: underline; }
.badge {
  display: inline-block;
  padding: 1px 7px;
  border-radius: 3px;
  font-size: 10px;
  font-weight: 600;
  text-transform: uppercase;
  margin-left: 6px;
}
.badge-deleted { background: var(--red); color: white; }
td.editable { cursor: pointer; }
td.editable:hover { background: rgba(59, 130, 246, 0.1); }

/* === Panels === */
.panel {
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 18px 20px;
  margin-bottom: 14px;
}
.panel h2 {
  font-size: 18px;
  margin-bottom: 8px;
  color: var(--text);
}
.panel h3 {
  font-size: 15px;
  margin-bottom: 8px;
  color: var(--accent);
}
.panel p { color: var(--text-dim); margin-bottom: 12px; }
.panel-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}
@media (max-width: 900px) { .panel-grid { grid-template-columns: 1fr; } }
.btn-row { display: flex; gap: 8px; margin-bottom: 12px; flex-wrap: wrap; }
textarea, input[type=text]:not(.search-input) {
  width: 100%;
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  color: var(--text);
  padding: 8px 10px;
  font-family: var(--mono);
  font-size: 12px;
  resize: vertical;
}
textarea:focus, input[type=text]:focus { outline: none; border-color: var(--accent); }
.input-row { margin-bottom: 8px; }
hr { border: none; border-top: 1px solid var(--border); margin: 14px 0; }

/* === Editor === */
.editor-controls { display: flex; gap: 8px; margin-bottom: 14px; flex-wrap: wrap; }
.editor-comparison {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
  margin-bottom: 14px;
}
.editor-list {
  list-style: none;
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  max-height: 300px;
  overflow: auto;
  padding: 4px;
}
.editor-list li {
  padding: 5px 8px;
  border-bottom: 1px solid var(--border);
  font-size: 12px;
  font-family: var(--mono);
  word-break: break-all;
}
.editor-list li:last-child { border-bottom: none; }
.editor-diff {
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 12px;
  font-family: var(--mono);
  font-size: 12px;
}
.diff-only-current { color: var(--orange); }
.diff-only-imported { color: var(--accent); }
.diff-match { color: var(--text-muted); }

/* === Nemesis === */
.nem-tabs {
  display: flex;
  border-bottom: 1px solid var(--border);
  margin-bottom: 14px;
}
.nem-tab {
  background: transparent;
  border: none;
  border-bottom: 2px solid transparent;
  color: var(--text-dim);
  padding: 10px 18px;
  cursor: pointer;
  font-size: 13px;
  font-weight: 500;
  font-family: var(--font);
}
.nem-tab:hover { color: var(--text); }
.nem-tab.active {
  color: var(--accent);
  border-bottom-color: var(--accent);
}
.nem-mode-bar {
  display: flex;
  gap: 14px;
  align-items: center;
  margin-bottom: 14px;
  padding: 10px 14px;
  background: var(--card);
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  flex-wrap: wrap;
}
.nem-mode-bar label {
  display: flex;
  align-items: center;
  gap: 5px;
  color: var(--text-dim);
  font-size: 13px;
  cursor: pointer;
}
.nem-table-wrap {
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 14px;
  margin-bottom: 14px;
}
.nem-table { width: 100%; border-collapse: collapse; }
.nem-table th {
  text-align: left;
  padding: 8px 10px;
  background: var(--card-hover);
  color: var(--text-dim);
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}
.nem-table td {
  padding: 7px 10px;
  border-bottom: 1px solid var(--border);
}
.nem-table tr:hover { background: var(--card-hover); }
.nem-table tr.manual-row { background: rgba(59, 130, 246, 0.05); }
.nem-table tr.manual-row input[type=text] {
  width: 100%;
  background: var(--bg);
  border: 1px solid var(--border);
  color: var(--text);
  padding: 4px 8px;
  border-radius: 4px;
  font-family: var(--mono);
  font-size: 12px;
}
.nem-table tr.manual-row input[type=text]:focus { outline: none; border-color: var(--accent); }
.btn-delete-manual {
  background: var(--red);
  color: white;
  border: none;
  width: 24px; height: 24px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
}
.btn-delete-manual:hover { opacity: 0.85; }

/* Boton eliminar mod en la tabla principal */
.btn-delete-mod {
  background: var(--red);
  color: white;
  border: none;
  width: 22px; height: 22px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  line-height: 1;
  margin-left: 6px;
  display: inline-block;
  vertical-align: middle;
}
.btn-delete-mod:hover { opacity: 0.85; }

/* Boton toggle "Ocultar eliminados" - estado activo */
#btn-hide-deleted.active {
  background: var(--accent);
  border-color: var(--accent);
  color: white;
}

/* Boton olvidar en la pestaña de eliminados */
.btn-forget-mod {
  background: var(--red);
  color: white;
  border: none;
  width: 24px; height: 22px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 12px;
  line-height: 1;
  font-weight: 700;
}
.btn-forget-mod:hover { opacity: 0.85; }

/* Badge para "carpeta no encontrada" (no marcada como eliminada) */
.badge-folder-missing {
  background: var(--orange);
  color: white;
}

/* Drag-and-drop */
.mod-table tr.dragging { opacity: 0.5; }
.mod-table tr.drag-over { border-top: 3px solid var(--accent); }
.priority-input:focus { outline: none; border-color: var(--accent); }

/* Boton de color en separadores */
.sep-color-btn {
  background: rgba(255,255,255,0.15);
  border: none;
  color: white;
  cursor: pointer;
  font-size: 14px;
  width: 24px; height: 24px;
  border-radius: 4px;
  margin-right: 8px;
  display: inline-block;
  vertical-align: middle;
}
.sep-color-btn:hover { background: rgba(255,255,255,0.3); }

/* Punto de color MO2 (meta.ini) en su columna dedicada de filas de mods (v6.3.0) */
.mo2-color-dot {
  display: inline-block;
  width: 10px; height: 10px;
  border-radius: 50%;
  border: 1px solid rgba(255,255,255,0.4);
  vertical-align: middle;
  flex-shrink: 0;
}
td.col-mo2color { text-align: center; }

.nem-image-wrap {
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 14px;
  margin-bottom: 14px;
}
.image-upload-row {
  display: flex;
  gap: 8px;
  align-items: center;
  margin-bottom: 12px;
}
.image-upload-row input[type=file] {
  flex: 1;
  background: var(--bg);
  border: 1px solid var(--border);
  padding: 6px;
  border-radius: var(--radius-sm);
  color: var(--text);
}
.nem-images {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 12px;
}
.nem-image-card {
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  overflow: hidden;
}
.nem-image-card img { width: 100%; display: block; cursor: pointer; }
.nem-image-card .image-actions {
  padding: 6px 10px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: var(--card-hover);
  font-size: 12px;
  color: var(--text-dim);
}
.nem-info {
  color: var(--text-dim);
  font-size: 12px;
  padding: 10px 14px;
  background: var(--card);
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
}

/* === Toast === */
.toast {
  position: fixed;
  bottom: 20px;
  right: 20px;
  background: var(--card);
  color: var(--text);
  padding: 12px 18px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-light);
  border-left: 4px solid var(--accent);
  box-shadow: 0 4px 16px rgba(0,0,0,0.4);
  z-index: 1000;
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.2s;
  font-size: 13px;
  max-width: 400px;
}
.toast.show { opacity: 1; }
.toast.error { border-left-color: var(--red); }
.toast.success { border-left-color: var(--green); }
.toast.warning { border-left-color: var(--orange); }

/* === Modal === */
.modal {
  position: fixed;
  inset: 0;
  z-index: 1000;
  display: flex;
  align-items: center;
  justify-content: center;
}
.modal.hidden { display: none; }
.modal-backdrop {
  position: absolute;
  inset: 0;
  background: rgba(0,0,0,0.7);
}
.modal-content {
  position: relative;
  background: var(--card);
  border: 1px solid var(--border-light);
  border-radius: var(--radius);
  width: 520px;
  max-width: 90vw;
  max-height: 90vh;
  /* v6.3.1: columna flexible -> el header y el footer SIEMPRE quedan a la
     vista; solo el cuerpo hace scroll. Asi los botones Guardar/Cancelar
     nunca quedan escondidos abajo. */
  display: flex;
  flex-direction: column;
  overflow: hidden;
  box-shadow: 0 8px 32px rgba(0,0,0,0.5);
}
/* v6.3.1: modal de edicion de mod mas ancho (antes 520px se quedaba corto
   con comentario + notas + color + etiquetas) */
#mod-modal .modal-content { width: 660px; max-width: 96vw; }
.modal-header {
  padding: 14px 18px;
  border-bottom: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex: 0 0 auto;
}
.modal-header h3 { font-size: 16px; color: var(--accent); }
.modal-close {
  background: none;
  border: none;
  color: var(--text-dim);
  font-size: 24px;
  cursor: pointer;
  line-height: 1;
}
.modal-close:hover { color: var(--text); }
.modal-body {
  padding: 18px;
  overflow-y: auto;
  overflow-x: hidden;
  flex: 1 1 auto;
  min-height: 0;
}
.form-row { margin-bottom: 14px; }
.form-row label {
  display: block;
  font-size: 12px;
  color: var(--text-dim);
  margin-bottom: 4px;
  text-transform: uppercase;
  letter-spacing: 0.3px;
}
.form-row input, .form-row textarea {
  width: 100%;
  background: var(--bg);
  border: 1px solid var(--border);
  color: var(--text);
  padding: 7px 10px;
  border-radius: var(--radius-sm);
  font-family: var(--font);
  font-size: 13px;
}
.form-row input:disabled { opacity: 0.5; cursor: not-allowed; }
.form-row input:focus, .form-row textarea:focus { outline: none; border-color: var(--accent); }
.modal-footer {
  padding: 12px 18px;
  border-top: 1px solid var(--border);
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  flex: 0 0 auto;
  background: var(--card);
  border-radius: 0 0 var(--radius) var(--radius);
}

/* === Scrollbar === */
::-webkit-scrollbar { width: 10px; height: 10px; }
::-webkit-scrollbar-track { background: var(--bg); }
::-webkit-scrollbar-thumb { background: var(--border-light); border-radius: 5px; }
::-webkit-scrollbar-thumb:hover { background: var(--text-muted); }

/* === Pestana Duplicados (v6.2.0) === */
/* Fila de la copia GANADORA (la que el juego lee): resaltado verde suave. */
.dup-winner td { background: rgba(76, 175, 80, 0.08) !important; }
/* Ruta relativa del archivo en monospace. */
.dup-file {
  font-family: Consolas, Monaco, monospace;
  font-size: 12px;
  word-break: break-all;
}
/* Badge ×N (numero de copias del archivo). */
.dup-copies { color: var(--orange); font-weight: 600; cursor: help; }
/* Chip con el nombre del mod. */
.mini-mod {
  display: inline-block; background: var(--bg); border: 1px solid var(--border);
  border-radius: 10px; padding: 1px 8px; font-size: 11px; margin: 1px 2px;
  color: var(--text-dim); max-width: 220px; overflow: hidden;
  text-overflow: ellipsis; white-space: nowrap; vertical-align: middle;
}
/* Chip de estado (Aplicada / Sombreada / Maxima). */
.state-chip {
  display: inline-block; border-radius: 10px; padding: 2px 9px;
  font-size: 11px; font-weight: 600; border: 1px solid; white-space: nowrap;
}
/* Anchos de columna de la tabla de duplicados. */
.col-dup-file { min-width: 260px; }
.col-dup-prio { width: 90px; text-align: center; }
.col-dup-size { width: 90px; text-align: right; }
.col-dup-state { width: 110px; }
.col-dup-open { width: 64px; text-align: center; }
/*EXTENSION_CSS*/
</style>
</head>
<body>

<!-- Topbar -->
<div class="topbar">
  <div class="brand">
    <span class="logo">M</span>
    <span>Modlist Manager</span>
  </div>
  <div class="profile-tag">
    <span data-i18n="topbar.profile">Perfil:</span>
    <select id="profile-select" style="background:var(--bg);border:1px solid var(--border);color:var(--text);border-radius:4px;padding:2px 6px;font-size:12px;cursor:pointer;max-width:200px;" data-i18n-title="topbar.profile_select_title" title="Selecciona un perfil para cambiar">
      <option>—</option>
    </select>
    <button id="btn-reload-profiles" data-i18n-title="topbar.reload_profiles_title" title="Recargar lista de perfiles" style="background:var(--bg);border:1px solid var(--border);color:var(--text-dim);border-radius:4px;padding:2px 6px;font-size:12px;cursor:pointer;line-height:1;">↻</button>
  </div>
  <div class="spacer"></div>
  <div class="actions">
    <div class="refresh-indicator" id="refresh-toggle" data-i18n-title="topbar.autorefresh_toggle_title" title="Click to pause/resume auto-refresh">
      <span class="dot on" id="refresh-dot"></span>
      <span id="refresh-label" data-i18n="topbar.autorefresh_on">On</span>
    </div>
    <button class="btn btn-sm" id="btn-refresh" data-i18n="topbar.refresh">Actualizar</button>
    <button class="btn btn-sm" id="btn-settings" data-i18n-title="topbar.settings_title" title="Ajustes" style="font-size:14px;line-height:1;padding:4px 8px;">⚙</button>
  </div>
</div>

<!-- Modal de Ajustes -->
<div id="settings-modal" class="modal hidden">
  <div class="modal-backdrop" onclick="document.getElementById('settings-modal').classList.add('hidden');"></div>
  <div class="modal-content" style="max-width:480px;">
    <div class="modal-header">
      <h2 data-i18n="settings.title">Ajustes</h2>
      <button class="modal-close" onclick="document.getElementById('settings-modal').classList.add('hidden');">x</button>
    </div>
    <div class="modal-body" style="padding:16px;">
      <!-- v6.1.0: selector de idioma de la interfaz -->
      <div style="margin-bottom:16px;padding-bottom:14px;border-bottom:1px solid var(--border);">
        <label style="display:block;font-weight:600;margin-bottom:6px;" data-i18n="settings.ui_language">Interface language</label>
        <select id="settings-ui-language" style="width:100%;background:var(--bg);border:1px solid var(--border);color:var(--text);border-radius:4px;padding:6px 8px;font-size:13px;">
          <option value="auto" data-i18n="settings.lang_auto">Automatic (follow MO2)</option>
        </select>
        <p style="font-size:11px;color:var(--text-dim);margin-top:6px;line-height:1.4;" data-i18n="settings.ui_language_desc">Changes apply immediately. The tooltip texts in MO2's own settings dialog will update on next MO2 restart.</p>
      </div>
      <div style="margin-bottom:16px;">
        <label style="display:block;font-weight:600;margin-bottom:6px;" data-i18n="settings.data_source">Modo de carga de datos</label>
        <select id="settings-data-source" style="width:100%;background:var(--bg);border:1px solid var(--border);color:var(--text);border-radius:4px;padding:6px 8px;font-size:13px;">
          <option value="modlist" data-i18n="settings.ds_modlist">modlist.txt + meta.ini (recomendado)</option>
          <option value="csv" data-i18n="settings.ds_csv">CSV exportado por MO2 (rapido para listas grandes)</option>
        </select>
        <p style="font-size:11px;color:var(--text-dim);margin-top:6px;line-height:1.4;" data-i18n="settings.data_source_desc">Al cambiar este modo, se borra database.json y se recargan los datos desde cero con el nuevo modo. Tus comentarios personales (comment2) y tags se preservan.</p>
      </div>
      <div style="display:flex;gap:8px;justify-content:flex-end;">
        <button class="btn" onclick="document.getElementById('settings-modal').classList.add('hidden');" data-i18n="settings.cancel">Cancelar</button>
        <button class="btn btn-primary" id="btn-save-data-source" data-i18n="settings.apply">Aplicar y recargar</button>
      </div>
    </div>
  </div>
</div>

<!-- Tabs -->
<div class="tabs">
  <button class="tab active" data-tab="modlist" data-i18n="tabs.modlist">Lista de mods</button>
  <button class="tab" data-tab="deleted" data-i18n="tabs.deleted">Eliminados</button>
  <button class="tab" data-tab="nemesis" data-i18n="tabs.nemesis">Nemesis / Pandora / Custom</button>
  <button class="tab" data-tab="backups" data-i18n="tabs.backups">Respaldos</button>
  <button class="tab" data-tab="plugins" data-i18n="tabs.plugins">Plugins</button>
  <button class="tab" data-tab="versions" data-i18n="tabs.versions">Versiones</button>
  <button class="tab" data-tab="duplicates" data-i18n="tabs.duplicates">Duplicados</button>
  <!--EXTENSION_TAB-->
  <button class="tab" data-tab="import_export" data-i18n="tabs.import_export">Importar / Exportar</button>
</div>

<!-- Content -->
<div class="content">

  <!-- Tab: Modlist -->
  <section id="tab-modlist" class="tab-panel active">
    <div class="stats-bar" id="stats-bar">
      <div class="stats-grid" id="stats-grid">
        <div class="stat-box"><div class="stat-label" data-i18n="modlist.stat_total">Total</div><div class="stat-value blue" id="stat-total">0</div></div>
        <div class="stat-box"><div class="stat-label" data-i18n="modlist.stat_active">Activos</div><div class="stat-value green" id="stat-active">0</div></div>
        <div class="stat-box"><div class="stat-label" data-i18n="modlist.stat_inactive">Inactivos</div><div class="stat-value orange" id="stat-inactive">0</div></div>
        <div class="stat-box"><div class="stat-label" data-i18n="modlist.stat_missing">Eliminados</div><div class="stat-value red" id="stat-missing">0</div></div>
        <div class="stat-box"><div class="stat-label" data-i18n="modlist.stat_separators">Separadores</div><div class="stat-value purple" id="stat-separators">0</div></div>
      </div>
      <!-- v6.3.0: tarjeta de colores y significados (clic = editar color/significado;
           "Ver mas" expande la tarjeta para mostrar todos los colores) -->
      <div class="stat-box colors-card" id="colors-card" style="display:none;">
        <div class="stat-label" data-i18n="modlist.colors_card_title">Colores y significado</div>
        <div class="colors-legend-grid" id="colors-legend-grid"></div>
      </div>
      <div class="stats-actions">
        <div class="stats-action-col">
          <button class="btn btn-sm" id="btn-expand-all" data-i18n="modlist.expand_all">Expandir todo</button>
          <button class="btn btn-sm" id="btn-collapse-all" data-i18n="modlist.collapse_all">Contraer todo</button>
        </div>
        <div class="stats-action-col">
          <button class="btn btn-sm" id="btn-hide-deleted" data-i18n="modlist.hide_deleted" data-i18n-title="modlist.hide_deleted_title">Ocultar eliminados</button>
          <button class="btn btn-primary btn-sm" id="btn-sync-mo2" data-i18n="modlist.sync_mo2" data-i18n-title="modlist.sync_mo2_title">Sincronizar desde MO2</button>
          <button class="btn btn-sm" id="btn-refresh-csv" data-i18n="modlist.refresh_csv" data-i18n-title="modlist.refresh_csv_title">Actualizar desde CSV</button>
        </div>
      </div>
    </div>

    <div class="controls">
      <input type="text" class="search-input" id="search-input" data-i18n-placeholder="modlist.search_placeholder" placeholder="Buscar mod...">
      <select class="select" id="filter-separator"><option value="" data-i18n="modlist.filter_all_separators">Todos los separadores</option></select>
      <select class="select" id="filter-status">
        <option value="" data-i18n="modlist.filter_all_status">Todos</option>
        <option value="active" data-i18n="modlist.filter_active">Activos</option>
        <option value="inactive" data-i18n="modlist.filter_inactive">Inactivos</option>
        <option value="missing" data-i18n="modlist.filter_missing">Eliminados</option>
      </select>
      <select class="select" id="filter-category"><option value="" data-i18n="modlist.filter_all_categories">Todas las categorias</option></select>
      <select class="select" id="filter-tags"><option value="" data-i18n="modlist.filter_all_tags">Todas las etiquetas</option></select>
    </div>

    <div class="notice" id="csv-notice" style="display:none;">
      <!-- Selector de modo de carga (se muestra si select_data_source es true) -->
      <div id="select-data-source" style="display:none;text-align:center;padding:20px 0;">
        <h3 style="color:var(--accent);margin-bottom:10px;" data-i18n="datasource.title">How do you want to load your mod list?</h3>
        <p style="color:var(--text-dim);margin-bottom:20px;font-size:13px;" data-i18n="datasource.desc">You can change this later in the plugin settings.</p>
        <div style="display:flex;gap:20px;justify-content:center;flex-wrap:wrap;">
          <div style="background:var(--bg);border:2px solid var(--border);border-radius:8px;padding:20px;max-width:300px;cursor:pointer;" id="card-modlist" onclick="document.getElementById('card-modlist').classList.add('selected');document.getElementById('card-csv').classList.remove('selected');">
            <h4 style="color:var(--accent);margin-bottom:8px;" data-i18n="datasource.modlist_title">Modlist.txt (Recommended)</h4>
            <p style="font-size:12px;color:var(--text-dim);" data-i18n="datasource.modlist_desc">Reads modlist.txt + meta.ini directly. No CSV export needed. Best for lists under 2000 mods.</p>
          </div>
          <div style="background:var(--bg);border:2px solid var(--border);border-radius:8px;padding:20px;max-width:300px;cursor:pointer;" id="card-csv" onclick="document.getElementById('card-csv').classList.add('selected');document.getElementById('card-modlist').classList.remove('selected');">
            <h4 style="color:var(--accent);margin-bottom:8px;" data-i18n="datasource.csv_title">CSV Export (Fast for large lists)</h4>
            <p style="font-size:12px;color:var(--text-dim);" data-i18n="datasource.csv_desc">Requires exporting a CSV from MO2 first. Much faster for 3000+ mods. Priority, comments, and categories come from the CSV.</p>
          </div>
        </div>
        <button type="button" class="btn btn-primary" id="btn-confirm-data-source" style="margin-top:20px;padding:8px 24px;" data-i18n="datasource.confirm">Confirm</button>
      </div>
      <!-- Aviso de CSV faltante (se muestra si data_source=csv y no hay CSV) -->
      <div id="csv-missing-notice" style="display:none;">
        <h3 data-i18n="csv.missing_title">No se encontro el CSV de MO2</h3>
        <p data-i18n="csv.missing_desc">Para que el plugin funcione, necesitas exportar tu lista de mods desde MO2:</p>
        <ol>
          <li data-i18n="csv.missing_step1">En MO2, ve a Open List Options (Opciones de lista abierta) &gt; Export CSV (Exportar lista a CSV)</li>
          <li data-i18n="csv.missing_step2">Selecciona "Todos los mods instalados"</li>
          <li data-i18n="csv.missing_step3">Marca todas las columnas a exportar (especialmente Mod_Prioridad)</li>
          <li><span data-i18n="csv.missing_step4">Guarda el archivo como</span> <strong style="color:var(--accent);">modlist.csv</strong> <button class="btn btn-sm" id="btn-copy-csvname" style="padding:1px 8px;font-size:11px;margin-left:6px;" data-i18n="csv.copy_btn">Copiar</button> <span data-i18n="csv.missing_step4b">en una de estas rutas:</span></li>
        </ol>
        <p style="margin-left:20px;"><span data-i18n="csv.missing_plugin_path">Carpeta del plugin:</span> <code id="csv-expected-path"></code></p>
        <p style="margin-left:20px;"><span data-i18n="csv.missing_mo2_path">Raiz de MO2:</span> <code id="csv-mo2-path"></code></p>
        <p style="margin-top:10px;" data-i18n="csv.missing_step5">Despues pulsa "Actualizar" arriba a la derecha</p>
      </div>
    </div>

    <div class="table-wrap" id="table-wrap">
      <table class="mod-table" id="modlist-table">
        <thead>
          <tr>
            <th class="col-status" data-col="status" data-i18n="modlist.col_status">Act</th>
            <th class="col-priority" data-col="priority" data-i18n="modlist.col_order">#</th>
            <th id="th-trad" style="display:none;width:60px;text-align:center;">Trad</th>
            <th class="col-name" data-col="name" data-i18n="modlist.col_name">Mod</th>
            <th class="col-category" data-col="category" data-i18n="modlist.col_category">Categoria</th>
            <th class="col-version" data-col="version" data-i18n="modlist.col_version">Version</th>
            <th class="col-mo2color" data-col="mo2color" style="width:44px;text-align:center;" data-i18n="modlist.col_mo2color" data-i18n-title="modlist.col_mo2color_title" title="Color MO2">🎨</th>
            <th class="col-comment" data-col="comment" data-i18n="modlist.col_comment">Comentario</th>
            <th class="col-comment2" data-col="comment2" data-i18n="modlist.col_comment2">Notas MO2</th>
            <th class="col-link" data-col="link" data-i18n="modlist.col_link">Link</th>
            <th style="width:40px;text-align:center;">📂</th>
          </tr>
        </thead>
        <tbody id="modlist-tbody"></tbody>
      </table>
    </div>
  </section>

  <!-- Tab: Nemesis -->
  <section id="tab-nemesis" class="tab-panel">
    <div class="nem-tabs">
      <button class="nem-tab active" data-engine="nemesis">Nemesis</button>
      <button class="nem-tab" data-engine="pandora">Pandora</button>
      <button class="nem-tab" data-engine="custom">Custom</button>
    </div>
    <div class="nem-mode-bar">
      <label><input type="checkbox" id="nem-show-table" checked><span data-i18n="nemesis.show_table">Mostrar tabla</span></label>
      <label><input type="checkbox" id="nem-show-image" checked><span data-i18n="nemesis.show_image">Mostrar imagen</span></label>
      <button class="btn btn-sm" id="nem-autodetect" data-i18n="nemesis.autodetect">Auto-detectar</button>
      <button class="btn btn-primary btn-sm" id="nem-add-row" data-i18n="nemesis.add_row">Agregar fila</button>
    </div>
    <div class="nem-table-wrap" id="nem-table-wrap">
      <h3 data-i18n="nemesis.table_title">Mods con animaciones</h3>
      <table class="nem-table">
        <thead><tr>
          <th data-i18n="nemesis.col_active">Activado</th>
          <th data-i18n="nemesis.col_mod">Mod</th>
          <th data-i18n="nemesis.col_folder">Carpeta detectada</th>
          <th data-i18n="nemesis.col_comment">Comentario</th>
          <th data-i18n="nemesis.col_link">Link</th>
          <th data-i18n="nemesis.col_actions">Acciones</th>
        </tr></thead>
        <tbody id="nemesis-tbody"></tbody>
      </table>
    </div>
    <div class="nem-image-wrap" id="nem-image-wrap">
      <h3 data-i18n="nemesis.image_title">Captura del engine</h3>
      <div class="image-upload-row">
        <input type="file" id="nem-image-input" accept="image/*">
        <button class="btn btn-primary" id="nem-image-upload" data-i18n="nemesis.upload">Subir captura</button>
      </div>
      <div id="nemesis-images" class="nem-images"></div>
    </div>
    <div class="nem-info" id="nemesis-info"></div>
  </section>

  <!-- Tab: Respaldos -->
  <section id="tab-backups" class="tab-panel">
    <div class="panel">
      <h2 data-i18n="backups.title">Respaldos</h2>
      <p data-i18n="backups.desc">Crea y restaura respaldos por separado de tu lista de mods y del estado de Nemesis.</p>
      <p id="backups-location" style="font-size:12px;color:var(--text-dim);margin-bottom:10px;"></p>
      <div style="background:var(--bg);border:1px solid var(--border);border-radius:6px;padding:10px;margin-bottom:14px;font-size:12px;color:var(--text-dim);">
        <strong data-i18n="backups.what_backup">Que se respalda:</strong>
        <ul style="margin-left:16px;margin-top:4px;">
          <li data-i18n="backups.what_modlist">Lista de mods: prioridad, nombre, categoria, version, comentario MO2, link</li>
          <li data-i18n="backups.what_memory">Overrides: comentario 2, categoria editada, link editado, etiquetas</li>
          <li data-i18n="backups.what_colors">Colores MO2 de los mods y sus significados</li>
          <li data-i18n="backups.what_nemesis">Nemesis/Pandora/Custom: mods activados, desactivados, manuales</li>
        </ul>
      </div>

      <div class="nem-tabs">
        <button class="nem-tab active" data-backup-type="modlist" data-i18n="backups.modlist_tab">Lista de mods</button>
        <button class="nem-tab" data-backup-type="nemesis" data-i18n="backups.nemesis_tab">Nemesis / Pandora / Custom</button>
      </div>

      <div class="btn-row">
        <button class="btn btn-primary" id="btn-create-backup" data-i18n="backups.create">Crear respaldo</button>
        <button class="btn" id="btn-refresh-backups" data-i18n="backups.refresh">Actualizar lista</button>
      </div>

      <div class="editor-comparison">
        <div>
          <h3 data-i18n="backups.current">Estado actual</h3>
          <div id="backup-current-info" style="background:var(--bg);border:1px solid var(--border);border-radius:6px;padding:12px;font-size:13px;color:var(--text-dim);min-height:80px;"></div>
        </div>
        <div>
          <h3 data-i18n="backups.available">Respaldos disponibles</h3>
          <ul id="backups-list" class="editor-list" style="max-height:300px;"></ul>
        </div>
      </div>

      <div id="backup-detail" class="editor-diff" style="margin-top:14px;"></div>
    </div>
  </section>

  <!-- Tab: Plugins -->
  <section id="tab-plugins" class="tab-panel">
    <div class="panel">
      <h2 data-i18n="plugins.title">Plugin Slots</h2>
      <p data-i18n="plugins.desc">Muestra que mods ocupan slots de plugins (.esp/.esm/.esl) en tu load order. El limite del juego es de 255 plugins activos. Los .esp marcados como ESL (ESPFE) se detectan leyendo la cabecera binaria y se cuentan como Light, no como ESP estandar.</p>
      <div class="stats-grid" id="plugins-stats">
        <div class="stat-box"><div class="stat-label" data-i18n="plugins.total_active">Activos</div><div class="stat-value" style="color:var(--accent);font-size:24px;" id="stat-total-active">0</div></div>
        <div class="stat-box"><div class="stat-label">ESM</div><div class="stat-value purple" id="stat-esm">0</div></div>
        <div class="stat-box"><div class="stat-label">ESP</div><div class="stat-value blue" id="stat-esp">0</div></div>
        <div class="stat-box"><div class="stat-label" data-i18n="plugins.esm_esp">ESM+ESP</div><div class="stat-value orange" id="stat-plugin-slots">0</div></div>
        <div class="stat-box"><div class="stat-label">ESL</div><div class="stat-value green" id="stat-esl">0</div></div>
        <div class="stat-box"><div class="stat-label" data-i18n="plugins.remaining">/ 255</div><div class="stat-value" style="color:var(--text-dim);" id="stat-remaining-slots">255</div></div>
        <div class="stat-box"><div class="stat-label" data-i18n="plugins.mods_with">Mods con plugin</div><div class="stat-value" style="color:var(--accent);" id="stat-mods-with-plugins">0</div></div>
        <div class="stat-box"><div class="stat-label" data-i18n="plugins.mods_without">Mods sin plugin</div><div class="stat-value" style="color:var(--text-muted);" id="stat-mods-without-plugins">0</div></div>
      </div>
      <div class="controls">
        <input type="text" class="search-input" id="plugins-search" data-i18n-placeholder="modlist.search_placeholder" placeholder="Buscar mod...">
        <select class="select" id="plugins-filter">
          <option value="" data-i18n="plugins.filter_all">Todos</option>
          <option value="with" data-i18n="plugins.filter_with">Con plugins</option>
          <option value="without" data-i18n="plugins.filter_without">Sin plugins</option>
          <option value="light" data-i18n="plugins.filter_light">Light (.esl / ESPFE)</option>
          <option value="esp" data-i18n="plugins.filter_esp">ESP estandar</option>
          <option value="standard" data-i18n="plugins.filter_standard">Standard</option>
          <option value="esm" data-i18n="plugins.filter_esm">ESM</option>
          <option value="base" data-i18n="plugins.filter_base">Base Game</option>
        </select>
        <select class="select" id="plugins-sort">
          <option value="name" data-i18n="plugins.sort_name">Ordenar: Nombre</option>
          <option value="count" data-i18n="plugins.sort_count">Ordenar: Cantidad</option>
          <option value="type" data-i18n="plugins.sort_type">Ordenar: Tipo</option>
          <option value="active" data-i18n="plugins.sort_active">Ordenar: Activo</option>
        </select>
        <button class="btn btn-sm" id="btn-plugins-refresh" data-i18n="plugins.scan">Escanear</button>
      </div>
      <div class="table-wrap">
        <table class="mod-table" id="plugins-table">
          <thead><tr>
            <th class="col-status" data-i18n="modlist.col_status">Act</th>
            <th class="col-name" data-i18n="modlist.col_name">Mod</th>
            <th data-i18n="plugins.col_files" style="max-width:400px;">Archivos de plugin</th>
            <th data-i18n="plugins.col_count" style="width:80px;">Cant.</th>
            <th data-i18n="plugins.col_type">Tipo</th>
          </tr></thead>
          <tbody id="plugins-tbody"></tbody>
        </table>
      </div>
    </div>
  </section>

  <!-- Tab: Versions -->
  <section id="tab-versions" class="tab-panel">
    <div class="panel">
      <h2 data-i18n="versions.title">Versiones de mods</h2>

      <!-- Sub-tabs -->
      <div class="nem-tabs" id="versions-subtabs">
        <button class="nem-tab active" data-vsubtab="mods" data-i18n="versions.subtab_mods">Mods</button>
        <button class="nem-tab" data-vsubtab="updated" data-i18n="versions.subtab_updated">Updated</button>
        <button class="nem-tab" data-vsubtab="custom" data-i18n="versions.subtab_custom">Personalizada</button>
        <button class="nem-tab" data-vsubtab="backups" data-i18n="versions.subtab_backups">Respaldos</button>
      </div>

      <!-- Sub-tab: Mods (auto-generated from meta.ini) -->
      <div class="versions-subpanel" id="vsub-mods">
        <p data-i18n="versions.desc">Lista los mods instalados con su ID de Nexus, version actual y enlace directo a la version instalada. El enlace de version permite descargar archivos especificos incluso si el autor los ha archivado, usando el file_id del meta.ini.</p>
        <div class="stats-grid" id="versions-stats">
          <div class="stat-box"><div class="stat-label" data-i18n="versions.total">Total mods</div><div class="stat-value" style="color:var(--accent);font-size:24px;" id="stat-versions-total">0</div></div>
          <div class="stat-box"><div class="stat-label" data-i18n="versions.with_link">Con enlace de version</div><div class="stat-value green" id="stat-versions-with-link">0</div></div>
          <div class="stat-box"><div class="stat-label" data-i18n="versions.without_link">Sin enlace</div><div class="stat-value orange" id="stat-versions-without-link">0</div></div>
          <div class="stat-box"><div class="stat-label" data-i18n="versions.with_nexus_id">Con Nexus ID</div><div class="stat-value blue" id="stat-versions-with-nexus">0</div></div>
          <div class="stat-box"><div class="stat-label" data-i18n="versions.multi_file">Multi-archivo</div><div class="stat-value purple" id="stat-versions-multi">0</div></div>
        </div>
        <div class="controls">
          <input type="text" class="search-input" id="versions-search" data-i18n-placeholder="modlist.search_placeholder" placeholder="Buscar mod...">
          <select class="select" id="versions-filter-sep">
            <option value="" data-i18n="versions.filter_all_sep">Todos los separadores</option>
          </select>
          <select class="select" id="versions-filter-type">
            <option value="" data-i18n="versions.filter_all_types">Todos</option>
            <option value="with_link" data-i18n="versions.filter_with_link">Con enlace de version</option>
            <option value="without_link" data-i18n="versions.filter_without_link">Sin enlace</option>
            <option value="multi" data-i18n="versions.filter_multi">Multi-archivo</option>
          </select>
          <button class="btn btn-sm" id="btn-versions-refresh" data-i18n="versions.refresh">Actualizar</button>
        </div>
        <div class="table-wrap">
          <table class="mod-table" id="versions-table">
            <thead><tr>
              <th class="col-status" data-i18n="versions.col_active">Act</th>
              <th class="col-name" data-i18n="modlist.col_name">Mod</th>
              <th data-i18n="versions.col_nexus_id" style="width:120px;">Nexus ID</th>
              <th data-i18n="versions.col_file_id" style="width:120px;">File ID</th>
              <th class="col-version" data-i18n="modlist.col_version">Version</th>
              <th data-i18n="modlist.col_link" style="min-width:80px;">Link</th>
              <th data-i18n="versions.col_version_link" style="min-width:160px;">Enlace de version</th>
              <th data-i18n="versions.col_separator" style="min-width:140px;">Separador</th>
              <th data-i18n="versions.col_comment" style="min-width:140px;">Comentario</th>
              <th data-i18n="versions.col_actions" style="width:80px;">Acciones</th>
            </tr></thead>
            <tbody id="versions-tbody"></tbody>
          </table>
        </div>
      </div>

      <!-- Sub-tab: Updated (mods whose version changed vs a backup) -->
      <div class="versions-subpanel" id="vsub-updated" style="display:none;">
        <p data-i18n="versions.updated_desc">Compara la base de datos actual con un respaldo anterior y lista los mods cuya version ha cambiado. Usa el desplegable para elegir el respaldo de referencia (manual o auto-respaldo creado al iniciar MO2).</p>
        <div class="stats-grid" id="updated-versions-stats">
          <div class="stat-box"><div class="stat-label" data-i18n="versions.updated_total">Mods actualizados</div><div class="stat-value" style="color:var(--accent);font-size:24px;" id="stat-updated-total">0</div></div>
        </div>
        <div class="controls">
          <label for="version-diff-backup" style="font-size:12px;color:var(--text-dim);" data-i18n="versions.select_backup">Seleccionar respaldo de referencia</label>
          <select class="select" id="version-diff-backup" style="min-width:240px;">
            <option value="" data-i18n="versions.select_backup">Seleccionar respaldo de referencia</option>
          </select>
          <button class="btn btn-sm" id="btn-updated-refresh" data-i18n="versions.refresh">Actualizar</button>
        </div>
        <div class="controls">
          <input type="text" class="search-input" id="updated-search" data-i18n-placeholder="modlist.search_placeholder" placeholder="Buscar mod...">
          <select class="select" id="updated-filter-sep">
            <option value="" data-i18n="versions.filter_all_sep">Todos los separadores</option>
          </select>
        </div>
        <div class="table-wrap">
          <table class="mod-table" id="updated-versions-table">
            <thead><tr>
              <th class="col-status" data-i18n="versions.col_active">Act</th>
              <th class="col-priority" data-i18n="modlist.col_order" style="width:60px;">N°</th>
              <th class="col-name" data-i18n="modlist.col_name">Mod</th>
              <th class="col-version" data-i18n="versions.col_old_version" style="min-width:120px;">Versión antigua</th>
              <th class="col-version" data-i18n="versions.col_current_version" style="min-width:120px;">Versión actual</th>
              <th data-i18n="versions.col_mod_link" style="min-width:140px;">Link mod</th>
              <th data-i18n="versions.col_old_link" style="min-width:160px;">Link versión antigua</th>
              <th data-i18n="versions.col_current_link" style="min-width:160px;">Link versión actual</th>
            </tr></thead>
            <tbody id="updated-versions-tbody"></tbody>
          </table>
        </div>
      </div>

      <!-- Sub-tab: Custom (manual version links) -->
      <div class="versions-subpanel" id="vsub-custom" style="display:none;">
        <p data-i18n="versions.custom_desc">Agrega manualmente enlaces a versiones especificas de mods. Introduce el ID del mod, ID de archivo (file_id) y nombre. El enlace se genera automaticamente. Los datos se guardan en el perfil y pueden respaldarse.</p>
        <div class="stats-grid" id="custom-versions-stats">
          <div class="stat-box"><div class="stat-label" data-i18n="versions.custom_total">Entradas</div><div class="stat-value" style="color:var(--accent);font-size:24px;" id="stat-custom-total">0</div></div>
        </div>
        <div style="background:var(--bg);border:1px solid var(--border);border-radius:6px;padding:12px;margin-bottom:10px;">
          <strong data-i18n="versions.add_entry">Agregar entrada</strong>
          <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:8px;align-items:flex-end;">
            <div>
              <label style="font-size:11px;color:var(--text-dim);" data-i18n="versions.field_mod_name">Nombre del mod</label><br>
              <input type="text" id="cv-mod-name" style="width:200px;background:var(--bg);border:1px solid var(--border);color:var(--text);border-radius:4px;padding:4px 8px;font-size:13px;" data-i18n-placeholder="versions.field_mod_name_ph" placeholder="Interesting NPCs SE">
            </div>
            <div>
              <label style="font-size:11px;color:var(--text-dim);" data-i18n="versions.field_mod_id">Mod ID</label><br>
              <input type="number" id="cv-mod-id" style="width:100px;background:var(--bg);border:1px solid var(--border);color:var(--text);border-radius:4px;padding:4px 8px;font-size:13px;" placeholder="131938">
            </div>
            <div>
              <label style="font-size:11px;color:var(--text-dim);" data-i18n="versions.field_file_id">File ID</label><br>
              <input type="number" id="cv-file-id" style="width:100px;background:var(--bg);border:1px solid var(--border);color:var(--text);border-radius:4px;padding:4px 8px;font-size:13px;" placeholder="731810">
            </div>
            <div>
              <label style="font-size:11px;color:var(--text-dim);" data-i18n="versions.field_version">Version</label><br>
              <input type="text" id="cv-version" style="width:80px;background:var(--bg);border:1px solid var(--border);color:var(--text);border-radius:4px;padding:4px 8px;font-size:13px;" placeholder="4.4.3">
            </div>
            <div>
              <label style="font-size:11px;color:var(--text-dim);" data-i18n="versions.field_comment">Comentario</label><br>
              <input type="text" id="cv-comment" style="width:200px;background:var(--bg);border:1px solid var(--border);color:var(--text);border-radius:4px;padding:4px 8px;font-size:13px;" data-i18n-placeholder="versions.field_comment_ph" placeholder="Version archivada">
            </div>
            <button type="button" class="btn btn-primary btn-sm" id="btn-cv-add" data-i18n="versions.add_btn">Agregar</button>
          </div>
          <div id="cv-preview" style="margin-top:8px;font-size:12px;color:var(--text-dim);"></div>
        </div>
        <div class="controls">
          <input type="text" class="search-input" id="cv-search" data-i18n-placeholder="modlist.search_placeholder" placeholder="Buscar...">
          <button class="btn btn-sm" id="btn-cv-refresh" data-i18n="versions.refresh">Actualizar</button>
        </div>
        <div class="table-wrap">
          <table class="mod-table" id="custom-versions-table">
            <thead><tr>
              <th class="col-name" data-i18n="modlist.col_name">Mod</th>
              <th data-i18n="versions.col_nexus_id" style="width:100px;">Mod ID</th>
              <th data-i18n="versions.col_file_id" style="width:100px;">File ID</th>
              <th class="col-version" data-i18n="modlist.col_version">Version</th>
              <th data-i18n="versions.col_version_link" style="min-width:140px;">Enlace</th>
              <th class="col-comment" data-i18n="versions.col_comment">Comentario</th>
              <th class="col-status" data-i18n="versions.col_delete">Eliminar</th>
            </tr></thead>
            <tbody id="custom-versions-tbody"></tbody>
          </table>
        </div>
      </div>

      <!-- Sub-tab: Backups -->
      <div class="versions-subpanel" id="vsub-backups" style="display:none;">
        <p data-i18n="versions.backups_desc">Crea y restaura respaldos de la lista de mods (con enlaces de version) y de la lista personalizada. Los respaldos se guardan como JSON.</p>
        <div class="controls">
          <button type="button" class="btn btn-primary btn-sm" id="btn-vb-create-mods" data-i18n="versions.backup_mods">Respaldar lista de mods</button>
          <button type="button" class="btn btn-primary btn-sm" id="btn-vb-create-custom" data-i18n="versions.backup_custom">Respaldar lista personalizada</button>
          <button type="button" class="btn btn-sm" id="btn-vb-refresh" data-i18n="versions.refresh">Actualizar</button>
        </div>
        <div class="table-wrap" style="margin-top:10px;">
          <table class="mod-table" id="version-backups-table">
            <thead><tr>
              <th data-i18n="versions.backup_name" style="min-width:200px;">Nombre</th>
              <th data-i18n="versions.backup_type" style="width:120px;">Tipo</th>
              <th data-i18n="versions.backup_entries" style="width:80px;">Entradas</th>
              <th data-i18n="versions.backup_date" style="width:160px;">Fecha</th>
              <th data-i18n="versions.backup_actions" style="width:200px;">Acciones</th>
            </tr></thead>
            <tbody id="version-backups-tbody"></tbody>
          </table>
        </div>
      </div>

    </div>
  </section>

  <!-- Tab: Deleted Mods -->
  <section id="tab-deleted" class="tab-panel">
    <div class="panel">
      <h2 data-i18n="deleted.title">Mods eliminados</h2>
      <p data-i18n="deleted.desc">Estos mods estaban en tu lista pero su carpeta ya no existe en disco. Usa esta vista para aislarlos de la lista principal y decidir si quieres olvidarlos (eliminarlos de la base de datos) o reinstalarlos.</p>
      <div class="stats-grid" id="deleted-stats">
        <div class="stat-box"><div class="stat-label" data-i18n="deleted.total">Total eliminados</div><div class="stat-value red" id="stat-deleted-total">0</div></div>
        <div class="stat-box"><div class="stat-label" data-i18n="deleted.marked">Marcados como eliminados</div><div class="stat-value red" id="stat-deleted-marked">0</div></div>
        <div class="stat-box"><div class="stat-label" data-i18n="deleted.missing_folder">Carpeta no encontrada</div><div class="stat-value orange" id="stat-deleted-missing">0</div></div>
        <div class="stat-box"><div class="stat-label" data-i18n="deleted.with_separator">En un separador</div><div class="stat-value purple" id="stat-deleted-in-sep">0</div></div>
        <div class="stat-box"><div class="stat-label" data-i18n="deleted.no_separator">Sin separador</div><div class="stat-value" style="color:var(--text-dim);" id="stat-deleted-no-sep">0</div></div>
      </div>
      <div class="controls">
        <input type="text" class="search-input" id="deleted-search" data-i18n-placeholder="modlist.search_placeholder" placeholder="Buscar mod...">
        <select class="select" id="deleted-filter-sep">
          <option value="" data-i18n="deleted.filter_all_sep">Todos los separadores</option>
        </select>
        <select class="select" id="deleted-filter-type">
          <option value="" data-i18n="deleted.filter_all_types">Todos los tipos</option>
          <option value="marked" data-i18n="deleted.filter_marked">Marcados como eliminados</option>
          <option value="missing" data-i18n="deleted.filter_missing">Carpeta no encontrada</option>
        </select>
        <button class="btn btn-sm" id="btn-deleted-refresh" data-i18n="deleted.refresh">Actualizar</button>
        <button type="button" class="btn btn-danger btn-sm" id="btn-forget-all" data-i18n="deleted.forget_all" data-i18n-title="deleted.forget_all_title">Olvidar todos</button>
      </div>
      <div class="table-wrap">
        <table class="mod-table" id="deleted-table">
          <thead><tr>
            <th class="col-status" data-i18n="deleted.col_forget">Olvidar</th>
            <th class="col-priority" data-i18n="modlist.col_order">#</th>
            <th class="col-name" data-i18n="modlist.col_name">Mod</th>
            <th class="col-category" data-i18n="modlist.col_category">Categoria</th>
            <th class="col-version" data-i18n="modlist.col_version">Version</th>
            <th class="col-comment" data-i18n="modlist.col_comment">Comentario</th>
            <th class="col-comment2" data-i18n="modlist.col_comment2">Notas MO2</th>
            <th data-i18n="deleted.col_separator" style="min-width:140px;">Separador</th>
            <th data-i18n="deleted.col_reason">Motivo</th>
          </tr></thead>
          <tbody id="deleted-tbody"></tbody>
        </table>
      </div>
    </div>
  </section>

  <!-- Tab: Duplicados (v6.2.0) -->
  <!-- Archivos con la misma ruta relativa presentes en 2+ mods activos.
       El juego SOLO lee la copia del mod con MAYOR prioridad (el mas abajo
       en la lista de MO2); el resto quedan sombreadas. El escaneo es manual:
       el usuario pulsa "Escanear" para generar la tabla. -->
  <section id="tab-duplicates" class="tab-panel">
    <div class="panel">
      <h2 data-i18n="dup.title">Archivos duplicados</h2>
      <p data-i18n="dup.desc">Muestra los archivos que existen en 2 o mas mods activos con la misma ruta relativa. El juego solo lee la copia del mod con MAYOR prioridad (el mas abajo en la lista de MO2); las demas quedan sombreadas y no tienen efecto. Pulsa Escanear para generar la tabla.</p>
      <div class="stats-grid">
        <div class="stat-box"><div class="stat-label" data-i18n="dup.stat_files">Archivos duplicados</div><div class="stat-value blue" id="stat-dup-files">—</div></div>
        <div class="stat-box"><div class="stat-label" data-i18n="dup.stat_shadowed">Copias sombreadas</div><div class="stat-value orange" id="stat-dup-shadowed">—</div></div>
        <div class="stat-box"><div class="stat-label" data-i18n="dup.stat_mods">Mods implicados</div><div class="stat-value purple" id="stat-dup-mods">—</div></div>
      </div>
      <div class="controls">
        <input type="text" class="search-input" id="dup-search" data-i18n-placeholder="dup.search_placeholder" placeholder="Buscar archivo o mod...">
        <!-- v7.0.0: filtro por extension de archivo (se llena tras un escaneo) -->
        <select class="select" id="dup-ext" style="min-width:170px;max-width:220px;">
          <option value="" data-i18n="dup.ext_filter">Todas las extensiones</option>
        </select>
        <span style="align-self:center;font-size:12px;color:var(--text-dim);" id="dup-count"></span>
        <span style="flex:1;"></span>
        <button class="btn btn-primary btn-sm" id="btn-dup-scan" data-i18n="dup.scan">Escanear</button>
      </div>
      <div class="table-wrap">
        <table class="mod-table" id="dup-table">
          <thead><tr>
            <th class="col-dup-file" data-i18n="dup.col_file">Archivo</th>
            <th class="col-dup-mod" data-i18n="dup.col_mod">Mod</th>
            <th class="col-dup-prio" data-i18n="dup.col_priority">Prioridad</th>
            <th class="col-dup-size" data-i18n="dup.col_size">Tamaño</th>
            <th class="col-dup-state" data-i18n="dup.col_state">Estado</th>
            <th class="col-dup-open" data-i18n="dup.col_open">Abrir</th>
          </tr></thead>
          <tbody id="dup-tbody">
            <tr><td colspan="6" style="text-align:center;color:var(--text-muted);padding:20px;" data-i18n="dup.scan_hint">Pulsa Escanear para buscar archivos duplicados entre tus mods activos.</td></tr>
          </tbody>
        </table>
      </div>
      <div style="margin-top:10px;font-size:12px;color:var(--text-dim);" data-i18n="dup.hint">El juego solo lee la copia del mod con mayor prioridad (numero mas alto; Overwrite esta por encima de todo); las demas quedan sombreadas y no tienen efecto.</div>
    </div>
  </section>

  <!-- Tab: Importar / Exportar -->
  <section id="tab-import_export" class="tab-panel">
    <div class="panel">
      <h2 data-i18n="io.title">Importar / Exportar respaldos</h2>
      <p data-i18n="io.desc">Importa o exporta respaldos en formato JSON para compartir o cargar listas desde otras carpetas o perfiles. Puedes exportar tu lista de mods o el estado de Nemesis/Pandora/Custom, e importar respaldos externos.</p>
      <div style="background:var(--bg);border:1px solid var(--border);border-radius:6px;padding:10px;margin-top:10px;font-size:12px;color:var(--text-dim);">
        <strong data-i18n="io.what_export">Que se exporta/importa:</strong>
        <ul style="margin-left:16px;margin-top:4px;">
          <li data-i18n="io.what_modlist">Lista de mods: prioridad, nombre, categoria, version, comentario MO2, link</li>
          <li data-i18n="io.what_memory">Overrides: comentario 2, categoria editada, link editado, etiquetas</li>
          <li data-i18n="io.what_colors">Colores MO2 de los mods y sus significados</li>
          <li data-i18n="io.what_nemesis">Nemesis/Pandora/Custom: mods activados, desactivados, manuales (solo lista, no imagenes)</li>
        </ul>
      </div>
    </div>
    <div class="panel-grid">
      <div class="panel">
        <h3 data-i18n="io.export_title">Exportar respaldo</h3>
        <div class="form-row">
          <label data-i18n="io.export_type">Tipo de respaldo</label>
          <select class="select" id="io-export-type">
            <option value="modlist" data-i18n="io.type_modlist">Lista de mods</option>
            <option value="nemesis" data-i18n="io.type_nemesis">Nemesis / Pandora / Custom (solo lista)</option>
          </select>
        </div>
        <div class="form-row">
          <label data-i18n="io.export_name">Nombre del archivo (sin extension)</label>
          <input type="text" id="io-export-name" data-i18n-placeholder="io.export_name_placeholder" placeholder="mi_respaldo">
        </div>
        <div class="btn-row">
          <button class="btn btn-primary" id="btn-io-export" data-i18n="io.export_btn">Exportar JSON</button>
        </div>
      </div>
      <div class="panel">
        <h3 data-i18n="io.import_title">Importar respaldo</h3>
        <p data-i18n="io.import_desc">Selecciona un archivo JSON de respaldo para cargarlo. Esto reemplazara la lista actual o el estado de Nemesis segun el tipo del archivo.</p>
        <div class="form-row">
          <label data-i18n="io.import_file">Seleccionar archivo JSON</label>
          <input type="file" id="io-import-file" accept=".json">
        </div>
        <div class="btn-row">
          <button class="btn btn-primary" id="btn-io-import" data-i18n="io.import_btn" style="display:none;">Importar JSON</button>
          <button class="btn" id="btn-io-view" data-i18n="io.view_btn" style="display:none;">Ver lista</button>
          <button class="btn" id="btn-io-compare" data-i18n="io.compare_btn" style="display:none;">Comparar con actual</button>
        </div>
        <div id="io-import-result" style="margin-top:10px;font-size:13px;color:var(--text-dim);"></div>
      </div>
    </div>
    <div id="io-view-detail" class="editor-diff" style="margin-top:14px;"></div>
  </section>

  <!--EXTENSION_PANEL-->
</div>

<!-- Modal de color para separadores -->
<div class="modal hidden" id="sep-color-modal">
  <div class="modal-backdrop"></div>
  <div class="modal-content" style="width:380px;">
    <div class="modal-header">
      <h3 data-i18n="modlist.sep_color_title">Color del separador</h3>
      <button class="modal-close" id="sep-color-modal-close">&times;</button>
    </div>
    <div class="modal-body">
      <div class="form-row">
        <label data-i18n="modlist.sep_color_label">Selecciona un color</label>
        <div style="display:flex;gap:10px;align-items:center;">
          <input type="color" id="sep-color-picker" value="#3b82f6" style="width:60px;height:40px;border:none;background:none;cursor:pointer;">
          <input type="text" id="sep-color-hex" value="#3b82f6" style="width:100px;font-family:var(--mono);font-size:13px;text-align:center;">
        </div>
      </div>
      <div class="form-row">
        <label data-i18n="modlist.sep_color_presets">Colores predefinidos</label>
        <div id="sep-color-presets" style="display:grid;grid-template-columns:repeat(8,1fr);gap:6px;"></div>
      </div>
      <div class="form-row">
        <button class="btn btn-sm" id="sep-color-clear" data-i18n="modlist.sep_color_clear">Quitar color</button>
      </div>
      <p style="font-size:11px;color:var(--text-dim);margin:6px 0 0;line-height:1.4;" data-i18n="modlist.sep_color_hint">El color se guarda en el meta.ini del separador, igual que en MO2. Reinicia MO2 para ver el cambio alli.</p>
    </div>
    <div class="modal-footer">
      <button class="btn btn-primary" id="sep-color-save" data-i18n="modal.save">Guardar</button>
      <button class="btn" id="sep-color-cancel" data-i18n="modal.cancel">Cancelar</button>
    </div>
  </div>
</div>

<!-- v6.3.0: Modal de color de UN mod (doble clic en el punto de color).
     Paleta RGB + tabla de todos los colores con su significado (clic en una
     fila = asignar ese color al mod; el boton de la fila abre la edicion
     global del color y su significado). -->
<div class="modal hidden" id="mod-color-modal">
  <div class="modal-backdrop"></div>
  <div class="modal-content" style="width:600px;max-width:95vw;">
    <div class="modal-header">
      <h3 id="mod-color-modal-title">Color MO2</h3>
      <button class="modal-close" id="mod-color-modal-close">&times;</button>
    </div>
    <div class="modal-body">
      <div class="form-row">
        <label data-i18n="modlist.modcolor_pick">Selecciona un color</label>
        <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;">
          <input type="color" id="mod-color-picker" value="#3b82f6" style="width:60px;height:40px;border:none;background:none;cursor:pointer;">
          <input type="text" id="mod-color-hex" value="#3b82f6" style="width:100px;font-family:var(--mono);font-size:13px;text-align:center;">
          <span style="font-size:12px;color:var(--text-dim);"><span data-i18n="modlist.modcolor_meaning">Significado</span>: <span id="mod-color-meaning" style="color:var(--text);"></span></span>
        </div>
      </div>
      <div class="form-row">
        <label data-i18n="modlist.modcolor_presets">Colores predefinidos</label>
        <div id="mod-color-presets" style="display:grid;grid-template-columns:repeat(9,1fr);gap:5px;max-width:360px;"></div>
      </div>
      <div class="form-row">
        <label data-i18n="modlist.modcolor_table">Colores usados (clic para asignar al mod)</label>
        <div style="max-height:200px;overflow:auto;border:1px solid var(--border);border-radius:6px;background:var(--bg);">
          <table class="color-table" id="mod-color-table"></table>
        </div>
      </div>
      <p style="font-size:11px;color:var(--text-dim);margin:6px 0 0;line-height:1.4;" data-i18n="modlist.modcolor_hint">El color se guarda en el meta.ini del mod, igual que en MO2. Reinicia MO2 para ver el cambio alli.</p>
    </div>
    <div class="modal-footer">
      <button class="btn btn-primary" id="mod-color-save" data-i18n="modal.save">Guardar</button>
      <button class="btn" id="mod-color-clear" data-i18n="modlist.modcolor_clear">Quitar color</button>
      <button class="btn" id="mod-color-cancel" data-i18n="modal.cancel">Cancelar</button>
    </div>
  </div>
</div>

<!-- v6.3.0: Modal de edicion global de un color (desde la tarjeta de colores
     o desde la tabla del modal anterior): paleta RGB + significado. Al
     cambiar el color se reescribe el meta.ini de TODOS los mods que usan
     ese color (con overlay de carga mientras tanto). -->
<div class="modal hidden" id="color-edit-modal">
  <div class="modal-backdrop"></div>
  <div class="modal-content" style="width:480px;max-width:95vw;">
    <div class="modal-header">
      <h3 data-i18n="modlist.color_edit_title">Editar color y significado</h3>
      <button class="modal-close" id="color-edit-modal-close">&times;</button>
    </div>
    <div class="modal-body">
      <div class="form-row">
        <label data-i18n="modlist.color_new">Nuevo color</label>
        <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;">
          <span id="color-edit-old-swatch" style="width:22px;height:22px;border-radius:4px;border:1px solid var(--border);display:inline-block;" title=""></span>
          <span style="color:var(--text-dim);font-size:12px;" data-i18n="modlist.color_current">Actual</span>
          <span style="color:var(--text-dim);">&rarr;</span>
          <input type="color" id="color-edit-picker" value="#3b82f6" style="width:60px;height:40px;border:none;background:none;cursor:pointer;">
          <input type="text" id="color-edit-hex" value="#3b82f6" style="width:100px;font-family:var(--mono);font-size:13px;text-align:center;">
        </div>
      </div>
      <div class="form-row">
        <label data-i18n="modlist.modcolor_presets">Colores predefinidos</label>
        <div id="color-edit-presets" style="display:grid;grid-template-columns:repeat(9,1fr);gap:5px;max-width:360px;"></div>
      </div>
      <div class="form-row">
        <label data-i18n="modlist.color_meaning">Significado del color</label>
        <input type="text" id="color-edit-meaning" data-i18n-placeholder="modlist.color_meaning_placeholder" placeholder="p. ej.: Traducido por mi">
      </div>
      <p id="color-edit-count" style="font-size:12px;color:var(--text-dim);margin:4px 0 0;"></p>
      <p style="font-size:11px;color:var(--text-dim);margin:6px 0 0;line-height:1.4;" data-i18n="modlist.color_edit_hint">Al cambiar el color se reescribira el color= del meta.ini de todos los mods que usan este color (los separadores conservan el suyo).</p>
    </div>
    <div class="modal-footer">
      <button class="btn btn-primary" id="color-edit-save" data-i18n="modal.save">Guardar</button>
      <button class="btn" id="color-edit-cancel" data-i18n="modal.cancel">Cancelar</button>
    </div>
  </div>
</div>

<!-- v6.3.0: Overlay de carga global (edicion masiva de colores en meta.ini) -->
<div class="loading-overlay hidden" id="loading-overlay">
  <div class="loading-box">
    <div class="loading-spinner"></div>
    <span id="loading-text">...</span>
  </div>
</div>

<!-- Toast -->
<div class="toast" id="toast"></div>

<!-- Modal -->
<div class="modal hidden" id="mod-modal">
  <div class="modal-backdrop"></div>
  <div class="modal-content">
    <div class="modal-header">
      <h3 id="mod-modal-title">Editar mod</h3>
      <button class="modal-close" id="mod-modal-close">&times;</button>
    </div>
    <div class="modal-body">
      <!-- v6.3.1: campos cortos en 2 columnas para que el modal sea mas
           compacto y los botones Guardar/Cancelar queden a la vista -->
      <div style="display:flex;gap:12px;">
        <div class="form-row" style="flex:2 1 60%;"><label data-i18n="modal.name">Nombre</label><input type="text" id="mod-modal-name" disabled></div>
        <div class="form-row" style="flex:1 1 40%;"><label data-i18n="modal.version">Version</label><input type="text" id="mod-modal-version" disabled></div>
      </div>
      <div style="display:flex;gap:12px;">
        <div class="form-row" style="flex:1 1 50%;"><label data-i18n="modal.category">Categoria (editable)</label><input type="text" id="mod-modal-category"></div>
        <div class="form-row" style="flex:1 1 50%;"><label data-i18n="modal.link">Link</label><input type="text" id="mod-modal-link" placeholder="https://..."></div>
      </div>
      <div class="form-row"><label data-i18n="modal.comment">Comentario MO2</label><textarea id="mod-modal-comment" rows="2"></textarea></div>
      <div class="form-row"><label data-i18n="modal.comment2">Notas MO2</label><textarea id="mod-modal-comment2" rows="3"></textarea></div>
      <div class="form-row"><label data-i18n="modal.mo2_color">Color MO2</label>
        <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
          <input type="color" id="mod-modal-color" value="#3b82f6" style="width:44px;height:32px;border:1px solid var(--border);background:var(--bg);cursor:pointer;border-radius:4px;">
          <input type="text" id="mod-modal-color-hex" value="#3b82f6" style="width:100px;font-family:var(--mono);font-size:12px;text-align:center;background:var(--bg);border:1px solid var(--border);color:var(--text);border-radius:4px;padding:4px 6px;">
          <label style="display:flex;align-items:center;gap:5px;font-size:12px;color:var(--text-dim);cursor:pointer;"><input type="checkbox" id="mod-modal-color-none" style="cursor:pointer;"> <span data-i18n="modal.mo2_color_none">Sin color</span></label>
        </div>
        <div id="mod-modal-color-presets" style="display:grid;grid-template-columns:repeat(9,1fr);gap:5px;margin-top:8px;max-width:440px;"></div>
        <p style="font-size:11px;color:var(--text-dim);margin:6px 0 0;line-height:1.4;" data-i18n="modal.mo2_color_hint">El comentario MO2, el comentario personal (notas) y el color se escriben directamente en el meta.ini del mod. Reinicia MO2 para ver los cambios en su lista.</p>
      </div>
      <div class="form-row"><label data-i18n="modal.tags">Etiquetas (separadas por coma)</label>
        <div style="display:flex;gap:8px;align-items:center;">
          <input type="text" id="mod-modal-tags" style="flex:1;">
          <select class="select" id="mod-modal-tags-selector" style="width:180px;"><option value="" data-i18n="modal.add_tag">+ Anadir etiqueta</option></select>
        </div>
        <div id="mod-modal-tags-chips" style="display:flex;flex-wrap:wrap;gap:4px;margin-top:6px;"></div>
      </div>
    </div>
    <div class="modal-footer">
      <button class="btn btn-primary" id="mod-modal-save" data-i18n="modal.save">Guardar</button>
      <button class="btn" id="mod-modal-cancel" data-i18n="modal.cancel">Cancelar</button>
    </div>
  </div>
</div>

<script>
// ==================== utils.js ====================
function escapeHtml(s){if(s===null||s===undefined)return"";return String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#039;");}
function showToast(m,t="info",d=3000){const e=document.getElementById("toast");e.textContent=m;e.className="toast show "+t;clearTimeout(e._t);e._t=setTimeout(()=>{e.className="toast "+t;},d);}
// v6.3.0: overlay de carga global (edicion masiva de colores en meta.ini,
// restauracion de respaldos con colores, etc.)
function showLoading(t){const o=document.getElementById("loading-overlay");if(!o)return;document.getElementById("loading-text").textContent=t||"...";o.classList.remove("hidden");}
function hideLoading(){const o=document.getElementById("loading-overlay");if(o)o.classList.add("hidden");}
function debounce(fn,ms){let t=null;return function(...a){clearTimeout(t);t=setTimeout(()=>fn.apply(this,a),ms);};}
function formatBytes(b){if(b<1024)return b+" B";if(b<1048576)return(b/1024).toFixed(1)+" KB";return(b/1048576).toFixed(1)+" MB";}
function fileToBase64(f){return new Promise((res,rej)=>{const r=new FileReader();r.onload=()=>{const i=r.result.indexOf(",");res(i>=0?r.result.slice(i+1):r.result);};r.onerror=rej;r.readAsDataURL(f);});}
function downloadTextFile(f,t,m="text/plain"){const b=new Blob([t],{type:m+";charset=utf-8"});const u=URL.createObjectURL(b);const a=document.createElement("a");a.href=u;a.download=f;document.body.appendChild(a);a.click();document.body.removeChild(a);URL.revokeObjectURL(u);}
window.AppState={state:null,lastImported:null,settings:{},paused:false,currentNemesisEngine:"nemesis"};

// ==================== i18n.js ====================
const I18n={current:"es",translations:{},
  async init(){await this.load();},
  async load(){try{const r=await fetch("/i18n.json");if(!r.ok)throw 0;const d=await r.json();this.translations=d.strings||{};this.current=d.language||"es";this.apply();document.dispatchEvent(new CustomEvent("i18n:changed",{detail:{lang:this.current}}));}catch(e){console.error("i18n load error",e);}},
  t(k){return this.translations[k]||k;},
  apply(){document.querySelectorAll("[data-i18n]").forEach(e=>{e.textContent=this.t(e.getAttribute("data-i18n"));});document.querySelectorAll("[data-i18n-placeholder]").forEach(e=>{e.placeholder=this.t(e.getAttribute("data-i18n-placeholder"));});document.querySelectorAll("[data-i18n-title]").forEach(e=>{e.title=this.t(e.getAttribute("data-i18n-title"));});document.title=this.t("app.title");}
};
window.I18n=I18n;

// ==================== api.js ====================
const Api={
  async getState(){const r=await fetch("/api/state");const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async refreshFromCsv(){const r=await fetch("/api/refresh_from_csv",{method:"POST"});const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async refreshFromMo2(){const r=await fetch("/api/refresh_from_mo2",{method:"POST"});const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async generateCsv(){const r=await fetch("/api/generate_csv",{method:"POST"});const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async reorderMods(names){const r=await fetch("/api/reorder",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({names})});const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async updatePriority(name,priority){const r=await fetch(`/api/mods/${encodeURIComponent(name)}/priority`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({priority})});const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async updateMod(n,o){const r=await fetch("/api/mods/"+encodeURIComponent(n),{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(o)});const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async getModMeta(n){const r=await fetch("/api/mod_meta/"+encodeURIComponent(n));const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async getModColors(){const r=await fetch("/api/mod_colors");const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async setModMetaColor(n,rgb){const r=await fetch("/api/mod_meta/"+encodeURIComponent(n)+"/color",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(rgb===null?{clear:true}:{rgb:rgb})});const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async getColorMeanings(){const r=await fetch("/api/color_meanings");const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async setColorMeaning(color,meaning){const r=await fetch("/api/color_meanings",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({color:color,meaning:meaning})});const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async editColor(oldColor,newColor,meaning){const r=await fetch("/api/color_edit",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({old_color:oldColor,new_color:newColor,meaning:meaning})});const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async forgetMod(n){const r=await fetch("/api/mods/"+encodeURIComponent(n)+"/forget",{method:"POST"});const d=await r.json();if(!d.ok)throw new Error(d.error);return d;},
  async forgetAllMods(names){const r=await fetch("/api/mods/forget_all",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({names})});const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async setCollapse(s,c){const r=await fetch("/api/collapse/"+encodeURIComponent(s),{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({collapsed:c})});const d=await r.json();if(!d.ok)throw new Error(d.error);return d;},
  async setCollapseBatch(states){const r=await fetch("/api/collapse_batch",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({states:states})});const d=await r.json();if(!d.ok)throw new Error(d.error);return d;},
  async listSnapshots(type="modlist"){const r=await fetch(`/api/backups?type=${type}`);const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async createSnapshot(type="modlist"){const r=await fetch(`/api/backups?type=${type}`,{method:"POST"});const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async deleteSnapshot(f){const r=await fetch("/api/backups/"+encodeURIComponent(f),{method:"DELETE"});const d=await r.json();if(!d.ok)throw new Error(d.error);return d;},
  async getBackup(f){const r=await fetch("/api/backups/"+encodeURIComponent(f));const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async restoreBackup(f,opts={}){const r=await fetch("/api/backups/"+encodeURIComponent(f),{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(opts)});const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async restoreFromJson(db,opts={}){const r=await fetch("/api/restore_json",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({database:db,...opts})});const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async exportList(f){const r=await fetch("/api/export?format="+f);const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async importText(t){const r=await fetch("/api/import",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({text:t})});const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async importUrl(u){const r=await fetch("/api/import/url",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({url:u})});const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async getNemesis(){const r=await fetch("/api/nemesis");const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async saveNemesis(d){const r=await fetch("/api/nemesis",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(d)});const j=await r.json();if(!j.ok)throw new Error(j.error);return j;},
  async uploadNemesisImage(f,b){const r=await fetch("/api/nemesis/image",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({filename:f,data_base64:b})});const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async deleteNemesisImage(f){const r=await fetch("/api/nemesis/image/"+encodeURIComponent(f),{method:"DELETE"});const d=await r.json();if(!d.ok)throw new Error(d.error);return d;},
  async getSettings(){const r=await fetch("/api/settings");const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async getMemory(){const r=await fetch("/api/memory");const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async saveSettings(s){const r=await fetch("/api/settings",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(s)});const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async getCustomVersions(){const r=await fetch("/api/custom_versions");const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async addCustomVersion(e){const r=await fetch("/api/custom_versions",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(e)});const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async updateCustomVersion(i,e){const r=await fetch("/api/custom_versions/"+i,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(e)});const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async deleteCustomVersion(i){const r=await fetch("/api/custom_versions/"+i,{method:"DELETE"});const d=await r.json();if(!d.ok)throw new Error(d.error);return d;},
  async getVersionComments(){const r=await fetch("/api/version_comments");const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async saveVersionComment(modName,comment){const r=await fetch("/api/version_comments",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({mod_name:modName,comment:comment})});const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async listVersionBackups(){const r=await fetch("/api/version_backups");const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async createVersionBackup(t,l){const r=await fetch("/api/version_backups",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({type:t,label:l||""})});const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async getVersionBackup(f){const r=await fetch("/api/version_backups/"+encodeURIComponent(f));const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async restoreVersionBackup(f){const r=await fetch("/api/version_backups/"+encodeURIComponent(f),{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({restore:true})});const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async deleteVersionBackup(f){const r=await fetch("/api/version_backups/"+encodeURIComponent(f),{method:"DELETE"});const d=await r.json();if(!d.ok)throw new Error(d.error);return d;},
  async listModlistBackups(){const r=await fetch("/api/list_modlist_backups");const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
  async getVersionDiff(backupFilename){const r=await fetch("/api/version_diff?backup="+encodeURIComponent(backupFilename));const d=await r.json();if(!d.ok)throw new Error(d.error);return d.data;},
};
window.Api=Api;

// ==================== modlist.js ====================
const ModlistTab={filters:{search:"",separator:"",status:"",category:"",tags:""},lastState:null,editingMod:null,hideDeleted:false,_delegationInit:false,_lastStateHash:"",mo2Colors:{},_metaColor:undefined,_modalColorEventsBound:false,colorMeanings:{},_colorsExpanded:false,_modColorMod:null,_colorEditOld:null,_modColorModalInit:false,_colorEditModalInit:false,
  init(){
    // Configurar event delegation en el tbody (una sola vez)
    this.initDelegation();
    // v6.3.0: colores MO2 (meta.ini) de todos los mods, para los puntos de
    // la lista y para saber el color actual al abrir el modal de edicion.
    this.loadMo2Colors();
    // v6.3.0: registro de significados + tarjeta de colores + modales de color
    this.loadColorMeanings();
    this.initColorsCard();
    this.initModColorModal();
    this.initColorEditModal();
    this.initModalColorEvents();
    // Cargar preferencia "ocultar eliminados" desde localStorage
    this.hideDeleted=localStorage.getItem("mlm_hide_deleted")==="1";
    const hbtn=document.getElementById("btn-hide-deleted");
    if(this.hideDeleted)hbtn.classList.add("active");
    hbtn.addEventListener("click",()=>{
      this.hideDeleted=!this.hideDeleted;
      localStorage.setItem("mlm_hide_deleted",this.hideDeleted?"1":"0");
      hbtn.classList.toggle("active",this.hideDeleted);
      this.render();
    });
    document.getElementById("search-input").addEventListener("input",debounce(e=>{this.filters.search=e.target.value.toLowerCase();this.render();},200));
    document.getElementById("filter-separator").addEventListener("change",e=>{
      this.filters.separator=e.target.value;
      const sepName=e.target.value;
      if(sepName&&this.lastState){
        // Optimizacion: actualizar estado local inmediatamente
        for(const s of this.lastState.sections){
          if(s.separator){
            const shouldCollapse=s.separator.name!==sepName;
            if(s.collapsed!==shouldCollapse){
              s.collapsed=shouldCollapse;
              Api.setCollapse(s.separator.name,shouldCollapse).catch(()=>{});
            }
          }
        }
        this.render();
        // Sincronizar hash local para evitar re-render del polling
        this._lastStateHash=this._computeStateHash(this.lastState);
        // Hacer scroll hasta el separador
        setTimeout(()=>{
          const row=document.querySelector(`tr.sep-row[data-modname="${CSS.escape(sepName)}"]`);
          if(row)row.scrollIntoView({behavior:"smooth",block:"start"});
        },100);
      }else if(this.lastState){
        // "Todos los separadores": expandir todo
        for(const s of this.lastState.sections){
          if(s.separator&&s.collapsed){
            s.collapsed=false;
            Api.setCollapse(s.separator.name,false).catch(()=>{});
          }
        }
        this.render();
        // Sincronizar hash local para evitar re-render del polling
        this._lastStateHash=this._computeStateHash(this.lastState);
      }else{
        this.render();
      }
    });
    document.getElementById("filter-status").addEventListener("change",e=>{this.filters.status=e.target.value;this.render();});
    document.getElementById("filter-category").addEventListener("change",e=>{this.filters.category=e.target.value;this.render();});
    document.getElementById("filter-tags").addEventListener("change",e=>{this.filters.tags=e.target.value;this.render();});
    document.getElementById("btn-expand-all").addEventListener("click",async()=>{
      if(!this.lastState)return;
      // Construir el estado de colapso completo (todos expandidos = false)
      // y guardarlo en una sola llamada batch. Esto evita la race condition
      // de disparar N llamadas /api/collapse/ concurrentes que se pisan entre si.
      const states={};
      for(const s of this.lastState.sections){
        if(s.separator){
          s.collapsed=false;
          states[s.separator.name]=false;
        }
      }
      this.render();
      try{await Api.setCollapseBatch(states);}catch(e){}
      // Sincronizar hash local con el estado actual para evitar re-render del polling
      this._lastStateHash=this._computeStateHash(this.lastState);
    });
    document.getElementById("btn-collapse-all").addEventListener("click",async()=>{
      if(!this.lastState)return;
      // Construir el estado de colapso completo (todos colapsados = true)
      // y guardarlo en una sola llamada batch.
      const states={};
      for(const s of this.lastState.sections){
        if(s.separator){
          s.collapsed=true;
          states[s.separator.name]=true;
        }
      }
      this.render();
      try{await Api.setCollapseBatch(states);}catch(e){}
      // Sincronizar hash local con el estado actual para evitar re-render del polling
      this._lastStateHash=this._computeStateHash(this.lastState);
    });
    document.getElementById("btn-sync-mo2").addEventListener("click",async()=>{
      if(!confirm(I18n.t("modlist.confirm_sync_mo2")))return;
      try{
        showToast(I18n.t("modlist.syncing_mo2"),"info");
        const r=await Api.refreshFromMo2();
        showToast(I18n.t("modlist.synced_mo2")+": "+r.updated+" mods","success");
        await this.refresh(true);
      }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
    });
    document.getElementById("btn-refresh-csv").addEventListener("click",async()=>{
      if(!confirm(I18n.t("modlist.confirm_refresh_csv")))return;
      try{
        showToast(I18n.t("modlist.refreshing_csv"),"info");
        const r=await Api.refreshFromCsv();
        showToast(I18n.t("modlist.refreshed_csv")+": "+r.updated+" mods","success");
        await this.refresh(true);
      }catch(e){
        if(e.message==="csv_not_found"){
          showToast(I18n.t("csv.not_found_warning"),"warning");
          this._lastStateHash="";
          await this.refresh(true);
        }else{
          showToast(I18n.t("topbar.error")+": "+e.message,"error");
        }
      }
    });
    document.getElementById("mod-modal-close").addEventListener("click",()=>this.closeModal());
    const btnCopyCsv=document.getElementById("btn-copy-csvname");
    if(btnCopyCsv)btnCopyCsv.addEventListener("click",()=>{navigator.clipboard.writeText("modlist.csv").then(()=>showToast(I18n.t("csv.copied")+": modlist.csv","success")).catch(()=>{});});
    document.getElementById("mod-modal-cancel").addEventListener("click",()=>this.closeModal());
    document.getElementById("mod-modal-save").addEventListener("click",()=>this.saveMod());
    document.querySelector("#mod-modal .modal-backdrop").addEventListener("click",()=>this.closeModal());
    document.getElementById("mod-modal-tags-selector").addEventListener("change",(e)=>{
      if(!e.target.value)return;
      const input=document.getElementById("mod-modal-tags");
      const tags=input.value.split(",").map(s=>s.trim()).filter(Boolean);
      if(!tags.includes(e.target.value)){tags.push(e.target.value);}
      input.value=tags.join(", ");
      this.renderTagChips(tags);
      this.populateTagSelector(tags);
      e.target.value="";
    });
    document.getElementById("mod-modal-tags").addEventListener("input",()=>{
      const tags=document.getElementById("mod-modal-tags").value.split(",").map(s=>s.trim()).filter(Boolean);
      this.renderTagChips(tags);
      this.populateTagSelector(tags);
    });
    document.addEventListener("i18n:changed",()=>{if(this.lastState)this.render();});
    this.initResizableColumns();
  },
  loadMo2Colors(){
    // Carga {nombre: "#rrggbb"} de /api/mod_colors. Los colores de MO2
    // (incluidos los de separadores) se recargan al actualizar/sincronizar;
    // solo se re-renderiza si el mapa de colores realmente cambio.
    Api.getModColors().then(c=>{
      const prev=this.mo2Colors||{};
      const next=c||{};
      let changed=Object.keys(prev).length!==Object.keys(next).length;
      if(!changed){for(const k in next){if(prev[k]!==next[k]){changed=true;break;}}}
      this.mo2Colors=next;
      if(changed&&this.lastState)this.render();
      else if(changed)this.renderColorsCard();
    }).catch(()=>{});
  },
  // ==================== v6.3.0: colores y significados ====================
  loadColorMeanings(){
    // Registro {"#rrggbb": "significado"} desde /api/color_meanings
    Api.getColorMeanings().then(d=>{
      this.colorMeanings=(d&&d.meanings)||{};
      this.renderColorsCard();
      // v6.3.1: los tooltips de los puntos de color de la lista usan los
      // significados -> re-renderizar si la tabla ya se dibujo (para que
      // muestren el nombre del color o "No definido" sin esperar al polling).
      if(this.lastState&&this._renderedOnce)this.render();
    }).catch(()=>{});
  },
  _sepNames(){
    const s=new Set();
    if(this.lastState){for(const m of this.lastState.mods){if(m.is_separator&&m.name)s.add(m.name);}}
    return s;
  },
  _distinctColors(){
    // Colores distintos de mods (sin separadores: sus colores son visuales
    // por seccion, no parte de la leyenda). [{hex,meaning,count}] por uso.
    const sepNames=this._sepNames();
    const counts={};
    for(const name in this.mo2Colors){
      if(sepNames.has(name))continue;
      const c=this.mo2Colors[name];
      if(!c)continue;
      counts[c]=(counts[c]||0)+1;
    }
    return Object.keys(counts).map(hex=>({hex:hex,meaning:this.colorMeanings[hex]||"",count:counts[hex]}))
      .sort((a,b)=>b.count-a.count||(a.hex<b.hex?-1:1));
  },
  renderColorsCard(){
    // Tarjeta "Colores y significado": hasta 8 celdas (7 colores + "ver mas");
    // al expandir muestra todos. Clic en un color = editar color/significado.
    const card=document.getElementById("colors-card");
    const grid=document.getElementById("colors-legend-grid");
    if(!card||!grid)return;
    const colors=this._distinctColors();
    if(!colors.length){card.style.display="none";grid.innerHTML="";return;}
    card.style.display="";
    const MAX=7;
    const expanded=this._colorsExpanded===true;
    let html="";
    const cell=(c)=>{
      const txt=c.meaning||c.hex;
      const tip=(c.meaning?escapeHtml(c.meaning)+" — ":"")+c.hex+" · "+I18n.t("modlist.color_used_by").replace("{n}",c.count);
      return `<button type="button" class="color-cell" data-color="${c.hex}" title="${tip}"><span class="sw" style="background:${c.hex};"></span><span class="txt">${escapeHtml(txt)}</span></button>`;
    };
    if(!expanded&&colors.length>MAX+1){
      for(let i=0;i<MAX;i++)html+=cell(colors[i]);
      html+=`<button type="button" class="color-cell more" data-more="1">${I18n.t("modlist.colors_more").replace("{n}",colors.length-MAX)}</button>`;
    }else{
      for(const c of colors)html+=cell(c);
      if(colors.length>MAX+1){
        html+=`<button type="button" class="color-cell more" data-more="1">${I18n.t("modlist.colors_less")}</button>`;
      }
    }
    grid.innerHTML=html;
  },
  initColorsCard(){
    // Delegacion en la tarjeta: celda de color = editar; "ver mas/menos" = expandir/contraer
    const grid=document.getElementById("colors-legend-grid");
    if(!grid)return;
    grid.addEventListener("click",(e)=>{
      if(!e.target||!e.target.closest)return;
      const more=e.target.closest(".color-cell.more");
      if(more){this._colorsExpanded=!this._colorsExpanded;this.renderColorsCard();return;}
      const cell=e.target.closest(".color-cell");
      if(cell&&cell.dataset.color)this.openColorEditModal(cell.dataset.color);
    });
  },
  _presetsList(){
    // Paleta clasica del selector de Qt/MO2 (+ blanco/gris)
    return ["#ff0000","#aa0000","#ff8000","#ffa500","#ffff00","#808000",
            "#00ff00","#008000","#005500","#00ffff","#008080","#0000ff",
            "#00007f","#000080","#800080","#ff00ff","#808080","#ffffff"];
  },
  openModColorModal(m){
    // Modal de color de UN mod (doble clic en su celda de color): paleta RGB
    // + tabla con todos los colores y su significado. El significado se ve
    // junto al picker; clic en una fila de la tabla asigna ese color al mod.
    this._modColorMod=m;
    const modal=document.getElementById("mod-color-modal");
    const picker=document.getElementById("mod-color-picker");
    const hex=document.getElementById("mod-color-hex");
    document.getElementById("mod-color-modal-title").textContent=I18n.t("modlist.modcolor_title")+": "+(m.display_name||m.name);
    const current=(this.mo2Colors&&this.mo2Colors[m.name])||null;
    const start=current||"#3b82f6";
    picker.value=start;hex.value=start;
    picker.oninput=()=>{hex.value=picker.value;this._syncModColorMeaning(picker.value);};
    hex.oninput=()=>{
      if(/^#[0-9a-fA-F]{6}$/.test(hex.value)){
        picker.value=hex.value.toLowerCase();this._syncModColorMeaning(picker.value);
      }
    };
    const wrap=document.getElementById("mod-color-presets");
    wrap.innerHTML="";
    for(const c of this._presetsList()){
      const sw=document.createElement("button");
      sw.type="button";
      sw.style.cssText=`background:${c};width:100%;height:20px;border:1px solid rgba(255,255,255,0.3);border-radius:3px;cursor:pointer;padding:0;display:block;`;
      sw.title=c+(this.colorMeanings[c]?" — "+this.colorMeanings[c]:"");
      sw.addEventListener("click",()=>{picker.value=c;hex.value=c;this._syncModColorMeaning(c);});
      wrap.appendChild(sw);
    }
    this._renderModColorTable(start);
    this._syncModColorMeaning(start);
    modal.classList.remove("hidden");
  },
  _syncModColorMeaning(color){
    // Muestra junto al picker el significado del color seleccionado
    const el=document.getElementById("mod-color-meaning");
    if(!el)return;
    el.textContent=this.colorMeanings[color]||I18n.t("modlist.modcolor_no_meaning");
  },
  _renderModColorTable(activeColor){
    const tb=document.getElementById("mod-color-table");
    if(!tb)return;
    const colors=this._distinctColors();
    if(!colors.length){
      tb.innerHTML=`<tr><td style="color:var(--text-dim);padding:8px;">—</td></tr>`;
      return;
    }
    let html=`<thead><tr><th style="width:26px;"></th><th>${I18n.t("modlist.color_meaning")}</th><th style="width:40px;" class="cnt">Nº</th><th style="width:34px;"></th></tr></thead><tbody>`;
    for(const c of colors){
      const txt=c.meaning?escapeHtml(c.meaning):`<span style="color:var(--text-dim);">${c.hex}</span>`;
      const rowStyle=(c.hex===activeColor)?' style="background:var(--card-hover);"':"";
      html+=`<tr class="clk" data-color="${c.hex}"${rowStyle}><td><span class="sw" style="background:${c.hex};"></span></td><td>${txt}</td><td class="cnt">${c.count}</td><td><button type="button" class="cell-btn" data-edit-color="${c.hex}" title="${I18n.t("modlist.modcolor_table_edit")}">&#9998;</button></td></tr>`;
    }
    html+="</tbody>";
    tb.innerHTML=html;
  },
  initModColorModal(){
    // Eventos del modal de color de un mod (una sola vez)
    if(this._modColorModalInit)return;
    this._modColorModalInit=true;
    const modal=document.getElementById("mod-color-modal");
    document.getElementById("mod-color-modal-close").addEventListener("click",()=>modal.classList.add("hidden"));
    document.getElementById("mod-color-cancel").addEventListener("click",()=>modal.classList.add("hidden"));
    document.querySelector("#mod-color-modal .modal-backdrop").addEventListener("click",()=>modal.classList.add("hidden"));
    // Tabla: clic en fila = asignar ese color al mod; boton = editar global
    document.getElementById("mod-color-table").addEventListener("click",(e)=>{
      if(!e.target||!e.target.closest)return;
      const btn=e.target.closest("[data-edit-color]");
      if(btn){
        e.stopPropagation();
        modal.classList.add("hidden");
        this.openColorEditModal(btn.dataset.editColor);
        return;
      }
      const tr=e.target.closest("tr.clk");
      if(!tr||!tr.dataset.color)return;
      const c=tr.dataset.color;
      document.getElementById("mod-color-picker").value=c;
      document.getElementById("mod-color-hex").value=c;
      this._syncModColorMeaning(c);
      const tb=document.getElementById("mod-color-table");
      tb.querySelectorAll("tr.clk").forEach(x=>x.removeAttribute("style"));
      tr.style.background="var(--card-hover)";
    });
    document.getElementById("mod-color-save").addEventListener("click",async()=>{
      const m=this._modColorMod;
      if(!m)return;
      const color=document.getElementById("mod-color-picker").value.toLowerCase();
      const old=(this.mo2Colors&&this.mo2Colors[m.name])||null;
      if(color===old){modal.classList.add("hidden");return;}
      try{
        const rgb=[parseInt(color.slice(1,3),16),parseInt(color.slice(3,5),16),parseInt(color.slice(5,7),16)];
        const res=await Api.setModMetaColor(m.name,rgb);
        if(!this.mo2Colors)this.mo2Colors={};
        this.mo2Colors[m.name]=color;
        modal.classList.add("hidden");
        if(res&&res.meta_saved)showToast(I18n.t("modal.restart_mo2"),"warning",8000);
        else showToast(I18n.t("modal.saved_ok"),"success");
        this.renderColorsCard();
        if(this.lastState)this.render();
      }catch(err){showToast(I18n.t("topbar.error")+": "+err.message,"error");}
    });
    document.getElementById("mod-color-clear").addEventListener("click",async()=>{
      const m=this._modColorMod;
      if(!m)return;
      try{
        const res=await Api.setModMetaColor(m.name,null);
        if(this.mo2Colors)delete this.mo2Colors[m.name];
        modal.classList.add("hidden");
        if(res&&res.meta_saved)showToast(I18n.t("modal.restart_mo2"),"warning",8000);
        else showToast(I18n.t("modal.saved_ok"),"success");
        this.renderColorsCard();
        if(this.lastState)this.render();
      }catch(err){showToast(I18n.t("topbar.error")+": "+err.message,"error");}
    });
  },
  openColorEditModal(hex){
    // Modal de edicion GLOBAL de un color: paleta RGB + significado. Si se
    // cambia el color, se reescribe el meta.ini de todos los mods que usan
    // ese color (con overlay de carga mientras tanto).
    this._colorEditOld=hex;
    const modal=document.getElementById("color-edit-modal");
    const picker=document.getElementById("color-edit-picker");
    const hexIn=document.getElementById("color-edit-hex");
    const oldSw=document.getElementById("color-edit-old-swatch");
    oldSw.style.background=hex;
    oldSw.title=hex;
    picker.value=hex;hexIn.value=hex;
    picker.oninput=()=>{hexIn.value=picker.value;};
    hexIn.oninput=()=>{
      if(/^#[0-9a-fA-F]{6}$/.test(hexIn.value)){picker.value=hexIn.value.toLowerCase();}
    };
    document.getElementById("color-edit-meaning").value=this.colorMeanings[hex]||"";
    const colors=this._distinctColors();
    const cur=colors.find(c=>c.hex===hex);
    document.getElementById("color-edit-count").textContent=I18n.t("modlist.color_edit_count_hint").replace("{n}",cur?cur.count:0);
    const wrap=document.getElementById("color-edit-presets");
    wrap.innerHTML="";
    for(const c of this._presetsList()){
      const sw=document.createElement("button");
      sw.type="button";
      sw.style.cssText=`background:${c};width:100%;height:20px;border:1px solid rgba(255,255,255,0.3);border-radius:3px;cursor:pointer;padding:0;display:block;`;
      sw.title=c+(this.colorMeanings[c]?" — "+this.colorMeanings[c]:"");
      sw.addEventListener("click",()=>{picker.value=c;hexIn.value=c;});
      wrap.appendChild(sw);
    }
    modal.classList.remove("hidden");
  },
  initColorEditModal(){
    // Eventos del modal de edicion global de color (una sola vez)
    if(this._colorEditModalInit)return;
    this._colorEditModalInit=true;
    const modal=document.getElementById("color-edit-modal");
    document.getElementById("color-edit-modal-close").addEventListener("click",()=>modal.classList.add("hidden"));
    document.getElementById("color-edit-cancel").addEventListener("click",()=>modal.classList.add("hidden"));
    document.querySelector("#color-edit-modal .modal-backdrop").addEventListener("click",()=>modal.classList.add("hidden"));
    document.getElementById("color-edit-save").addEventListener("click",async()=>{
      const old=this._colorEditOld;
      if(!old)return;
      let neu=document.getElementById("color-edit-picker").value.toLowerCase();
      const hexIn=document.getElementById("color-edit-hex");
      const hexVal=hexIn.value.trim().toLowerCase();
      if(/^#[0-9a-f]{6}$/.test(hexVal))neu=hexVal;
      const meaning=document.getElementById("color-edit-meaning").value.trim();
      const curMeaning=this.colorMeanings[old]||"";
      try{
        if(neu!==old){
          // Cambiar el color en TODOS los mods que lo usan: reescritura
          // masiva de meta.ini -> overlay de carga mientras se edita
          showLoading(I18n.t("modlist.colors_editing_meta"));
          let res;
          try{
            res=await Api.editColor(old,neu,meaning);
          }catch(err){hideLoading();throw err;}
          hideLoading();
          this.colorMeanings=(res&&res.meanings)||this.colorMeanings;
          const sepNames=this._sepNames();
          for(const n in this.mo2Colors){
            if(this.mo2Colors[n]===old&&!sepNames.has(n))this.mo2Colors[n]=neu;
          }
          showToast(I18n.t("modlist.colors_updated").replace("{n}",res?res.updated:0)+" — "+I18n.t("modal.restart_mo2"),"warning",8000);
        }else{
          if(meaning===curMeaning){modal.classList.add("hidden");return;}
          const res=await Api.setColorMeaning(neu,meaning);
          this.colorMeanings=(res&&res.meanings)||this.colorMeanings;
          showToast(I18n.t("modal.saved_ok"),"success");
        }
        modal.classList.add("hidden");
        this.renderColorsCard();
        if(this.lastState)this.render();
      }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
    });
  },
  initModalColorEvents(){
    // Eventos del editor de color MO2 del modal (se enganchan una sola vez)
    if(this._modalColorEventsBound)return;
    this._modalColorEventsBound=true;
    const picker=document.getElementById("mod-modal-color");
    const hex=document.getElementById("mod-modal-color-hex");
    const none=document.getElementById("mod-modal-color-none");
    picker.addEventListener("input",()=>{none.checked=false;this._metaColor=picker.value;hex.value=picker.value;});
    hex.addEventListener("change",()=>{
      let v=hex.value.trim();
      if(/^#[0-9a-fA-F]{6}$/.test(v)){
        this._metaColor=v.toLowerCase();picker.value=this._metaColor;none.checked=false;
      }else if(/^[0-9a-fA-F]{6}$/.test(v)){
        this._metaColor=("#"+v).toLowerCase();hex.value=this._metaColor;picker.value=this._metaColor;none.checked=false;
      }else{
        this._applyModalColor(); // valor invalido: restaurar
      }
    });
    none.addEventListener("change",()=>{
      if(none.checked){this._metaColor=null;}
      else if(/^#[0-9a-fA-F]{6}$/.test(hex.value)){this._metaColor=hex.value.toLowerCase();}
    });
  },
  _applyModalColor(){
    // Sincroniza picker / hex / checkbox "Sin color" con this._metaColor
    const picker=document.getElementById("mod-modal-color");
    const hex=document.getElementById("mod-modal-color-hex");
    const none=document.getElementById("mod-modal-color-none");
    const c=this._metaColor;
    const valid=typeof c==="string"&&/^#[0-9a-fA-F]{6}$/.test(c);
    if(valid){picker.value=c.toLowerCase();hex.value=c.toLowerCase();}
    none.checked=!valid;
  },
  _renderColorPresets(){
    // Paleta de colores predefinidos (incluye los colores "clasicos" del
    // selector de Qt/MO2: verde oscuro, azul oscuro y rojo oscuro).
    const wrap=document.getElementById("mod-modal-color-presets");
    if(!wrap||wrap.childElementCount)return;
    const presets=["#ff0000","#aa0000","#ff8000","#ffa500","#ffff00","#808000",
                   "#00ff00","#008000","#005500","#00ffff","#008080","#0000ff",
                   "#00007f","#000080","#800080","#ff00ff","#808080","#ffffff"];
    for(const c of presets){
      const sw=document.createElement("button");
      sw.type="button";
      sw.style.cssText=`background:${c};width:100%;height:20px;border:1px solid rgba(255,255,255,0.3);border-radius:3px;cursor:pointer;padding:0;display:block;`;
      sw.title=c;
      sw.addEventListener("click",()=>{this._metaColor=c;this._applyModalColor();});
      wrap.appendChild(sw);
    }
  },
  initDelegation(){
    // Event delegation: un solo set de listeners en el tbody en lugar de uno por fila
    // Esto reduce drasticamente el uso de memoria para listas grandes (4000+ mods)
    if(this._delegationInit)return;
    this._delegationInit=true;
    const tb=document.getElementById("modlist-tbody");
    if(!tb)return;
    // Helper: encontrar el <tr> mas cercano a un elemento
    const findTr=(el)=>{
      while(el&&el.tagName!=="TR"){el=el.parentElement;}
      return el;
    };
    // Helper: encontrar un mod por nombre en lastState
    const findMod=(name)=>{
      if(!this.lastState)return null;
      for(const m of this.lastState.mods){if(m.name===name)return m;}
      return null;
    };
    // Click: manejar boton eliminar, boton color de separador, toggle de separador
    tb.addEventListener("click",async(e)=>{
      // Boton eliminar mod (solo mods eliminados)
      if(e.target.classList.contains("btn-delete-mod")){
        e.stopPropagation();
        const modname=e.target.dataset.modname;
        if(!confirm(I18n.t("modlist.confirm_delete")))return;
        try{
          await Api.forgetMod(modname);
          showToast(I18n.t("modlist.deleted_ok"),"success");
          await this.refresh();
        }catch(err){showToast(I18n.t("topbar.error")+": "+err.message,"error");}
        return;
      }
      // Boton de color de separador
      if(e.target.classList.contains("sep-color-btn")){
        e.stopPropagation();
        this.openSepColorModal(e.target.dataset.sepName);
        return;
      }
      // Click en fila de separador: toggle expandir/contraer
      const tr=findTr(e.target);
      if(tr&&tr.classList.contains("sep-row")){
        const sepName=tr.dataset.modname;
        const sec=this.lastState.sections.find(s=>s.separator&&s.separator.name===sepName);
        if(sec){
          // Optimizacion: actualizar estado local y re-renderizar inmediatamente
          // sin esperar a la llamada API. Guardar en backend en segundo plano.
          sec.collapsed=!sec.collapsed;
          this.render();
          // Sincronizar hash local para evitar re-render del polling
          this._lastStateHash=this._computeStateHash(this.lastState);
          // Guardar en backend sin esperar (fire and forget)
          Api.setCollapse(sepName,sec.collapsed).catch(()=>{});
        }
      }
    });
    // Doble click: abrir modal para editar
    tb.addEventListener("dblclick",(e)=>{
      // v6.3.0: doble clic en la celda del punto de color -> modal de color
      // (paleta RGB + tabla de colores con significado), no el modal del mod
      if(e.target.closest){
        const cCell=e.target.closest("td.col-mo2color");
        if(cCell){
          const ctr=findTr(cCell);
          const cname=ctr&&ctr.dataset.modname;
          if(cname){const cmod=findMod(cname);if(cmod)this.openModColorModal(cmod);}
          return;
        }
      }
      const tr=findTr(e.target);
      if(!tr)return;
      const modname=tr.dataset.modname;
      if(!modname)return;
      const mod=findMod(modname);
      if(mod)this.openModal(mod);
    });
    // Change: input de prioridad
    tb.addEventListener("change",async(e)=>{
      if(e.target.classList.contains("priority-input")){
        const modname=e.target.dataset.modname;
        const newPrio=parseInt(e.target.value);
        if(isNaN(newPrio))return;
        try{
          const d=await Api.updatePriority(modname,newPrio);
          showToast(I18n.t("modlist.priority_updated"),"success");
          // v6.3.2: avisar si no se pudo escribir modlist.txt (MO2 no
          // reflejar el cambio al refrescar)
          if(d&&d.modlist_txt_updated===false){
            showToast(I18n.t("modlist.modlist_txt_error").replace("{error}",d.modlist_txt_error||"?"),"warning");
          }
          await this.refresh();
        }catch(err){showToast(I18n.t("topbar.error")+": "+err.message,"error");}
      }
    });
    // Click en input de prioridad: parar propagacion (no toggle separador)
    tb.addEventListener("click",(e)=>{
      if(e.target.classList.contains("priority-input"))e.stopPropagation();
    });
    // Drag-and-drop: delegado en el tbody
    tb.addEventListener("dragstart",(e)=>{
      const tr=findTr(e.target);
      if(!tr)return;
      const modname=tr.dataset.modname;
      this._draggedMod=modname;
      tr.classList.add("dragging");
      e.dataTransfer.effectAllowed="move";
      e.dataTransfer.setData("text/plain",modname);
    });
    tb.addEventListener("dragend",(e)=>{
      const tr=findTr(e.target);
      if(tr)tr.classList.remove("dragging");
      this._draggedMod=null;
      document.querySelectorAll(".drag-over").forEach(el=>el.classList.remove("drag-over"));
    });
    tb.addEventListener("dragover",(e)=>{
      e.preventDefault();
      e.dataTransfer.dropEffect="move";
    });
    tb.addEventListener("dragenter",(e)=>{
      const tr=findTr(e.target);
      if(!tr)return;
      if(this._draggedMod&&tr.dataset.modname!==this._draggedMod){
        e.preventDefault();
        document.querySelectorAll(".drag-over").forEach(el=>el.classList.remove("drag-over"));
        tr.classList.add("drag-over");
      }
    });
    tb.addEventListener("dragleave",(e)=>{
      const tr=findTr(e.target);
      if(tr&&!tr.contains(e.relatedTarget)){
        tr.classList.remove("drag-over");
      }
    });
    tb.addEventListener("drop",async(e)=>{
      e.preventDefault();
      const tr=findTr(e.target);
      if(!tr)return;
      tr.classList.remove("drag-over");
      const targetName=tr.dataset.modname;
      if(!this._draggedMod||this._draggedMod===targetName)return;
      await this.reorderMods(this._draggedMod,targetName);
    });
    // Click en boton de carpeta
    tb.addEventListener("click",async(e)=>{
      if(e.target.classList.contains("modlist-folder-btn")){
        e.stopPropagation();
        const modname=e.target.dataset.modname;
        try{
          const r=await fetch("/api/open_mod_folder/"+encodeURIComponent(modname),{method:"POST"});
          const d=await r.json();
          if(!d.ok)throw new Error(d.error);
        }catch(err){showToast(I18n.t("topbar.error")+": "+err.message,"error");}
      }
    });
  },
  initResizableColumns(){
    // v6.3.2: redimensionado REAL de columnas: arrastrar el borde derecho
    // del encabezado (la zona del asa ::after). Antes solo existia el cursor
    // col-resize pero el ancho nunca cambiaba. Los anchos se guardan en la
    // configuracion del plugin (settings.json via /api/settings) para que
    // se recuerden; localStorage queda como respaldo heredado.
    const t=document.getElementById("modlist-table");if(!t)return;
    const thead=t.querySelector("thead");if(!thead)return;
    let drag=null;
    thead.addEventListener("mousedown",(e)=>{
      if(e.button!==0)return;
      const th=e.target.closest("th");if(!th)return;
      const rect=th.getBoundingClientRect();
      // solo iniciar si el mouse esta en la zona del borde derecho
      if(rect.right-e.clientX>9)return;
      e.preventDefault();
      const minW=parseFloat(getComputedStyle(th).minWidth);
      drag={th,startX:e.clientX,startW:rect.width,min:(isNaN(minW)||minW<24?24:minW)};
      document.body.classList.add("mlm-col-resizing");
    });
    document.addEventListener("mousemove",(e)=>{
      if(!drag)return;
      let w=drag.startW+(e.clientX-drag.startX);
      if(w<drag.min)w=drag.min;
      drag.th.style.width=w+"px";
      e.preventDefault();
    });
    const endDrag=()=>{
      if(!drag)return;
      drag=null;
      document.body.classList.remove("mlm-col-resizing");
      this.saveColumnWidths();
    };
    document.addEventListener("mouseup",endDrag);
    // aplicar los anchos guardados en la configuracion del plugin
    this.applyColumnWidths();
  },
  async applyColumnWidths(){
    // v6.3.2: prioridad: configuracion del plugin (settings.json); si no hay,
    // respaldo heredado de localStorage; si tampoco, anchos CSS por defecto.
    const t=document.getElementById("modlist-table");if(!t)return;
    let w=null;
    try{
      const s=await Api.getSettings();
      if(s&&s.modlist_cols&&Object.keys(s.modlist_cols).length)w=s.modlist_cols;
    }catch(e){}
    if(!w){
      try{const r=localStorage.getItem("mlm_col_widths");if(r)w=JSON.parse(r);}catch(e){}
    }
    if(!w||typeof w!=="object")return;
    t.querySelectorAll("thead th[data-col]").forEach(th=>{
      const c=th.dataset.col;
      if(w[c]&&isFinite(w[c])&&w[c]>0)th.style.width=w[c]+"px";
    });
  },
  saveColumnWidths(){
    const t=document.getElementById("modlist-table");if(!t)return;
    const w={};
    t.querySelectorAll("thead th[data-col]").forEach(th=>{
      const x=th.getBoundingClientRect().width;
      if(x>0)w[th.dataset.col]=Math.round(x);
    });
    // v6.3.2: respaldo local instantaneo + configuracion del plugin
    // (settings.json) para que los anchos se recuerden siempre
    try{localStorage.setItem("mlm_col_widths",JSON.stringify(w));}catch(e){}
    Api.saveSettings({modlist_cols:w}).catch(()=>{});
  },
  async refresh(force=false){
    try{
      const s=await Api.getState();
      // Optimizacion: si los datos no cambiaron, no re-renderizar
      // (evita re-render innecesario durante el polling cada 5s)
      // A menos que se fuerce (force=true) despues de sincronizar/actualizar
      const hash=this._computeStateHash(s);
      const filtersChanged=hash!==this._lastStateHash;
      this.lastState=s;AppState.state=s;
      this._lastStateHash=hash;
      this.populateFilters(s);
      if(filtersChanged||!this._renderedOnce||force){
        this._renderedOnce=true;
        this.render();
      }
      // v6.3.0: recargar los colores de meta.ini al actualizar/sincronizar o
      // cuando el estado cambio, para ver los colores editados en MO2 sin
      // reiniciar el plugin (solo re-renderiza si algun color cambio).
      if(filtersChanged||force){
        this.loadMo2Colors();
      }
    }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
  },
  _computeStateHash(s){
    // Hash simple: combina stats + numero de mods + updated_at + filtros activos
    // + estado de colapso de separadores + orden de mods (para detectar movimientos)
    const st=s.stats||{};
    const f=this.filters;
    // Incluir estado de colapso de separadores en el hash
    const collapseState=(s.sections||[]).map(sec=>sec.collapsed?"1":"0").join("");
    // Incluir el orden de los mods (primeras letras de cada nombre) para detectar movimientos
    const modOrder=(s.sections||[]).flatMap(sec=>sec.mods||[]).map(m=>(m.priority||0)+":"+(m.name||"").substring(0,5)).join("|");
    return JSON.stringify({
      t:st.total,a:st.active,i:st.inactive,m:st.missing,s:st.separators,
      ua:s.updated_at||"",
      fs:f.search+f.status+f.category+f.tags,
      hd:this.hideDeleted?"1":"0",
      cs:collapseState,
      mo:modOrder
    });
  },
  render(){
    if(!this.lastState)return;
    const st=this.lastState;
    // CSV missing
    const notice=document.getElementById("csv-notice");
    const tw=document.getElementById("table-wrap");
    const sg=document.getElementById("stats-grid");
    if(st.csv_missing){
      notice.style.display="block";tw.style.display="none";sg.style.display="none";
      document.getElementById("csv-expected-path").textContent=st.csv_expected_path||"";
      document.getElementById("csv-mo2-path").textContent=st.csv_mo2_path||"";
      // Mostrar selector de modo o aviso de CSV faltante
      const selDs=document.getElementById("select-data-source");
      const csvMiss=document.getElementById("csv-missing-notice");
      if(st.select_data_source){
        // Primera vez: mostrar selector
        selDs.style.display="block";
        csvMiss.style.display="none";
        // Configurar boton de confirmacion
        const btn=document.getElementById("btn-confirm-data-source");
        if(!btn._init){
          btn._init=true;
          btn.addEventListener("click",async()=>{
            const modlistCard=document.getElementById("card-modlist");
            const csvCard=document.getElementById("card-csv");
            let source="";
            if(modlistCard.classList.contains("selected"))source="modlist";
            else if(csvCard.classList.contains("selected"))source="csv";
            else{showToast(I18n.t("datasource.select_warning"),"warning");return;}
            try{
              const r=await fetch("/api/set_data_source",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({source:source})});
              const d=await r.json();
              if(!d.ok)throw new Error(d.error);
              showToast(I18n.t("datasource.set_ok")+": "+source,"success");
              this._lastStateHash=""; // forzar refresh
              await this.refresh(true);
            }catch(e){showToast("Error: "+e.message,"error");}
          });
        }
      }else{
        // Modo CSV sin CSV: mostrar aviso
        selDs.style.display="none";
        csvMiss.style.display="block";
      }
      return;
    }
    notice.style.display="none";tw.style.display="";sg.style.display="";
    document.getElementById("stat-total").textContent=st.stats.total;
    document.getElementById("stat-active").textContent=st.stats.active;
    document.getElementById("stat-inactive").textContent=st.stats.inactive;
    document.getElementById("stat-missing").textContent=st.stats.missing;
    document.getElementById("stat-separators").textContent=st.stats.separators;
    const tb=document.getElementById("modlist-tbody");
    // Cargar configuracion de colores de separadores
    const sepColors=this.loadSepColors();
    // Construir todas las filas como strings HTML para insercion batch
    const htmlParts=[];
    const hasActiveFilters=this.filters.search||this.filters.status||this.filters.category||this.filters.tags;
    for(const sec of st.sections){
      const mods=sec.collapsed&&!hasActiveFilters?[]:sec.mods.filter(m=>this.matchFilters(m));
      // Si hay filtros activos y no hay mods que coincidan en esta seccion,
      // saltar el separador tambien (no mostrar separadores vacios al filtrar)
      if(hasActiveFilters&&mods.length===0&&!sec.separator)continue;
      if(hasActiveFilters&&mods.length===0&&sec.separator)continue;
      if(sec.separator){
        htmlParts.push(this.renderSeparatorHtml(sec,sepColors));
      }
      if(sec.collapsed&&!hasActiveFilters)continue;
      // v6.3.0: color efectivo del separador = el de SU meta.ini (el mismo que
      // usa MO2); si no tiene, el color local (localStorage) como herencia.
      // Las filas de mods bajo el separador usan el MISMO color efectivo que
      // la fila del separador, para que al cambiar el color (en MO2 o en el
      // plugin) el degradado de toda la seccion se actualice.
      let effSepColor=null;
      if(sec.separator){
        const metaSepColor=this.mo2Colors&&this.mo2Colors[sec.separator.name];
        const legacySep=sepColors[sec.separator.name];
        effSepColor=metaSepColor||(legacySep&&legacySep.color)||null;
      }
      for(let i=0;i<mods.length;i++){
        const m=mods[i];
        m._rowColor=null;
        m._rowTextColor=null;
        if(effSepColor){
          m._rowColor=this.alternateColor(effSepColor,i%2===0);
        }
        htmlParts.push(this.renderModRowHtml(m));
      }
    }
    // Insercion batch: una sola operacion innerHTML en lugar de miles de appendChild
    // Si la lista es muy grande, renderizar en chunks para no congelar el UI
    const CHUNK_THRESHOLD=800;  // arriba de esto, renderizar en chunks
    if(htmlParts.length<=CHUNK_THRESHOLD){
      tb.innerHTML=htmlParts.join("");
    }else{
      // Renderizado por chunks: primeros N, luego el resto via requestAnimationFrame
      const CHUNK_SIZE=600;
      tb.innerHTML=htmlParts.slice(0,CHUNK_SIZE).join("");
      // Anadir indicador de carga
      const loadRow=document.createElement("tr");
      loadRow.id="modlist-load-more";
      loadRow.innerHTML=`<td colspan="${window.Extensions?11:10}" style="text-align:center;color:var(--accent);padding:12px;font-size:13px;">${I18n.t("modlist.loading_more").replace("{count}",htmlParts.length-CHUNK_SIZE)}</td>`;
      tb.appendChild(loadRow);
      let offset=CHUNK_SIZE;
      const renderChunk=()=>{
        const end=Math.min(offset+CHUNK_SIZE,htmlParts.length);
        // Quitar indicador de carga anterior
        const lr=document.getElementById("modlist-load-more");
        if(lr)lr.remove();
        // Insertar siguiente chunk
        const chunkHtml=htmlParts.slice(offset,end).join("");
        tb.insertAdjacentHTML("beforeend",chunkHtml);
        offset=end;
        if(offset<htmlParts.length){
          // Anadir indicador de carga para el siguiente chunk
          const lr2=document.createElement("tr");
          lr2.id="modlist-load-more";
          lr2.innerHTML=`<td colspan="${window.Extensions?11:10}" style="text-align:center;color:var(--accent);padding:12px;font-size:13px;">${I18n.t("modlist.loading_more").replace("{count}",htmlParts.length-offset)}</td>`;
          tb.appendChild(lr2);
          requestAnimationFrame(renderChunk);
        }
      };
      requestAnimationFrame(renderChunk);
    }
    // v6.3.0: tarjeta de colores y significados (depende de mo2Colors +
    // colorMeanings; se refresca en cada render)
    this.renderColorsCard();
  },
  loadSepColors(){
    try{
      const raw=localStorage.getItem("mlm_sep_colors");
      return raw?JSON.parse(raw):{};
    }catch(e){return {};}
  },
  saveSepColors(colors){
    try{localStorage.setItem("mlm_sep_colors",JSON.stringify(colors));}catch(e){}
  },
  autoTextColor(hex){
    // Calcula la luminancia del color de fondo:
    // si es claro (lum > 0.6), el texto debe ser negro para que se lea
    try{
      const h=hex.replace("#","");
      const r=parseInt(h.substr(0,2),16);
      const g=parseInt(h.substr(2,2),16);
      const b=parseInt(h.substr(4,2),16);
      const lum=(0.299*r+0.587*g+0.114*b)/255;
      return lum>0.6?"#000000":"#ffffff";
    }catch(e){return "#ffffff";}
  },
  alternateColor(hex,alt){
    // Genera un tono mas claro o mas oscuro del color base
    try{
      const h=hex.replace("#","");
      const r=parseInt(h.substr(0,2),16);
      const g=parseInt(h.substr(2,2),16);
      const b=parseInt(h.substr(4,2),16);
      if(alt){
        // Mas claro
        const nr=Math.min(255,r+40);
        const ng=Math.min(255,g+40);
        const nb=Math.min(255,b+40);
        return`rgb(${nr},${ng},${nb},0.15)`;
      }else{
        // Mas oscuro
        const nr=Math.max(0,r-20);
        const ng=Math.max(0,g-20);
        const nb=Math.max(0,b-20);
        return`rgb(${nr},${ng},${nb},0.15)`;
      }
    }catch(e){return null;}
  },
  openSepColorModal(sepName){
    const colors=this.loadSepColors();
    // v6.3.0: el color actual es el del meta.ini del separador (el mismo que
    // usa MO2); el color local (localStorage) solo es herencia cuando el
    // separador no tiene color en MO2.
    const metaColor=(this.mo2Colors&&this.mo2Colors[sepName])||null;
    const legacy=colors[sepName];
    const currentColor=metaColor||(legacy?legacy.color:"#3b82f6");
    this._editingSepName=sepName;
    const modal=document.getElementById("sep-color-modal");
    const picker=document.getElementById("sep-color-picker");
    const hexInput=document.getElementById("sep-color-hex");
    picker.value=currentColor;
    hexInput.value=currentColor;
    // Sincronizar picker <-> hex input
    picker.oninput=()=>{hexInput.value=picker.value;};
    hexInput.oninput=()=>{
      if(/^#[0-9a-fA-F]{6}$/.test(hexInput.value)){picker.value=hexInput.value;}
    };
    // Generar colores predefinidos
    const presets=document.getElementById("sep-color-presets");
    presets.innerHTML="";
    const presetColors=["#ef4444","#f59e0b","#10b981","#3b82f6","#8b5cf6","#ec4899","#06b6d4","#84cc16","#f97316","#6366f1","#14b8a6","#a855f7","#eab308","#22c55e","#64748b","#dc2626"];
    for(const c of presetColors){
      const sw=document.createElement("div");
      sw.style.background=c;
      sw.style.width="100%";sw.style.height="28px";
      sw.style.borderRadius="4px";sw.style.cursor="pointer";
      sw.style.border="2px solid transparent";
      sw.title=c;
      sw.addEventListener("click",()=>{
        picker.value=c;hexInput.value=c;
        presets.querySelectorAll("div").forEach(d=>d.style.border="2px solid transparent");
        sw.style.border="2px solid white";
      });
      if(c.toLowerCase()===currentColor.toLowerCase())sw.style.border="2px solid white";
      presets.appendChild(sw);
    }
    modal.classList.remove("hidden");
    // Configurar botones (solo una vez)
    if(!this._sepColorModalInit){
      this._sepColorModalInit=true;
      document.getElementById("sep-color-modal-close").addEventListener("click",()=>modal.classList.add("hidden"));
      document.getElementById("sep-color-cancel").addEventListener("click",()=>modal.classList.add("hidden"));
      document.querySelector("#sep-color-modal .modal-backdrop").addEventListener("click",()=>modal.classList.add("hidden"));
      document.getElementById("sep-color-save").addEventListener("click",async()=>{
        const color=document.getElementById("sep-color-picker").value;
        if(!this._editingSepName)return;
        const sep=this._editingSepName;
        const colors=this.loadSepColors();
        // v6.3.0: el color se escribe en el meta.ini del separador (misma
        // codificacion @Variant que usa MO2). El color local queda como
        // espejo/herencia por si la carpeta del separador desaparece.
        let metaSaved=false;
        try{
          const rgb=[parseInt(color.slice(1,3),16),parseInt(color.slice(3,5),16),parseInt(color.slice(5,7),16)];
          const res=await Api.setModMetaColor(sep,rgb);
          if(res&&res.meta_saved)metaSaved=true;
          if(!this.mo2Colors)this.mo2Colors={};
          this.mo2Colors[sep]=color.toLowerCase();
        }catch(e){
          showToast(I18n.t("topbar.error")+": "+e.message,"error");
        }
        colors[sep]={color:color,text:this.autoTextColor(color)};
        this.saveSepColors(colors);
        modal.classList.add("hidden");
        if(metaSaved)showToast(I18n.t("modal.restart_mo2"),"warning",8000);
        this.render();
      });
      document.getElementById("sep-color-clear").addEventListener("click",async()=>{
        if(!this._editingSepName)return;
        const sep=this._editingSepName;
        const colors=this.loadSepColors();
        delete colors[sep];
        this.saveSepColors(colors);
        // v6.3.0: quitar el color TAMBIEN del meta.ini del separador
        // (escribe el QColor invalido, igual que hace MO2)
        let metaSaved=false;
        try{
          const res=await Api.setModMetaColor(sep,null);
          if(res&&res.meta_saved)metaSaved=true;
          if(this.mo2Colors)delete this.mo2Colors[sep];
        }catch(e){
          showToast(I18n.t("topbar.error")+": "+e.message,"error");
        }
        modal.classList.add("hidden");
        if(metaSaved)showToast(I18n.t("modal.restart_mo2"),"warning",8000);
        this.render();
      });
    }
  },
  renderModRowHtml(m){
    // Devuelve el HTML de una fila de mod (sin event listeners - usa event delegation)
    const cls=m.missing||m.deleted_from_disk?"mod-row missing":"mod-row";
    const rowStyle=m._rowColor?` style="background:${m._rowColor};"`:"";
    const draggable=m.deleted_from_disk?"":" draggable=\"true\"";
    const statusChar=m.active?"X":"O";
    const statusClass=m.active?"status-on":"status-off";
    const orderText=m.order_number!=null?m.order_number:"—";
    const cat=m.category_override||m.category||"";
    // Link: usar link_override si existe, sino m.link (que ya incluye url del meta.ini)
    const link=m.link_override||m.link||"";
    let linkHtml="";
    if(link)linkHtml=`<a href="${escapeHtml(link)}" target="_blank" rel="noopener" class="mod-link">${I18n.t("modlist.open_link")}</a>`;
    const badge=(m.deleted_from_disk)?`<span class="badge badge-deleted">${I18n.t("modlist.badge_deleted")}</span>`:"";
    const statusContent=m.deleted_from_disk
      ?`<button type="button" class="btn-delete-mod" data-modname="${escapeHtml(m.name)}" title="${I18n.t("modlist.delete_row")}">&times;</button>`
      :`<span class="${statusClass}">${statusChar}</span>`;
    const priorityHtml=m.deleted_from_disk
      ?`<span>${orderText}</span>`
      :`<input type="number" class="priority-input" value="${m.order_number!=null?m.order_number:''}" data-modname="${escapeHtml(m.name)}" min="0" style="width:70px;background:var(--bg);border:1px solid var(--border);color:var(--text);text-align:center;border-radius:3px;padding:2px 6px;font-size:12px;">`;
    // Columna Trad (solo si la extension esta instalada)
    let tradCellHtml="";
    if(window.Extensions){
      const td=(window._tradData||{})[m.name]||{};
      const tType=td.translation_type||"";
      const BADGE_LABELS={T:"TR",D:"DSD",M:"MCM",S:"SC",O:"SK",OT:"OT",NO:"NO"};
      const BADGE_COLORS={T:"#2196F3",D:"#4CAF50",M:"#FF9800",S:"#9C27B0",O:"#E91E63",OT:"#00BCD4",NO:"#607D8B"};
      const badge=tType?`<span class="trad-badge" style="background:${BADGE_COLORS[tType]||"#999"};color:white;">${BADGE_LABELS[tType]||tType}</span>`:`<span class="trad-badge trad-badge-none">—</span>`;
      tradCellHtml=`<td style="text-align:center;width:60px;">${badge}</td>`;
    }
    // Boton de carpeta
    const folderBtn=`<td style="text-align:center;width:40px;"><button type="button" class="btn btn-sm modlist-folder-btn" data-modname="${escapeHtml(m.name)}" title="Abrir carpeta" style="padding:2px 4px;font-size:11px;">📂</button></td>`;
    // v6.3.0: punto de color MO2 (meta.ini) en SU propia columna, entre
    // Version y Comentario MO2 (columna pequena, solo el circulo)
    // v6.3.1: el tooltip muestra el nombre (significado) asignado al color,
    // o "No definido" si el usuario todavia no le puso nombre.
    const mo2c=this.mo2Colors&&this.mo2Colors[m.name];
    const mo2Name=(this.colorMeanings&&this.colorMeanings[mo2c])||I18n.t("modlist.color_no_name");
    const mo2Dot=mo2c?`<span class="mo2-color-dot" style="background:${mo2c};" title="${I18n.t("modlist.mo2_color")}: ${mo2c} — ${escapeHtml(mo2Name)}"></span>`:"";
    const mo2Cell=`<td class="col-mo2color">${mo2Dot}</td>`;
    return `<tr class="${cls}" data-modname="${escapeHtml(m.name)}"${draggable}${rowStyle}><td class="col-status">${statusContent}</td><td class="col-priority">${priorityHtml}</td>${tradCellHtml}<td class="col-name editable">${escapeHtml(m.display_name||m.name)}${badge}</td><td class="col-category editable">${escapeHtml(cat)}</td><td class="col-version">${escapeHtml(m.version||"")}</td>${mo2Cell}<td class="col-comment">${escapeHtml(m.comment||"")}</td><td class="col-comment2 editable">${escapeHtml(m.comment2||"")}</td><td class="col-link">${linkHtml}</td>${folderBtn}</tr>`;
  },
  renderSeparatorHtml(sec,sepColors){
    // Devuelve el HTML de una fila de separador (sin event listeners - usa event delegation)
    const sep=sec.separator;
    const cls="sep-row"+(sec.collapsed?" collapsed":"");
    // v6.3.0: el color del separador es el de SU meta.ini (color=, igual que
    // MO2). Si el separador no tiene color en MO2, se usa como herencia el
    // color local (localStorage) guardado con el boton de color del plugin.
    const metaColor=this.mo2Colors&&this.mo2Colors[sep.name];
    const legacyColor=sepColors[sep.name];
    let styleAttr="";
    if(metaColor){
      styleAttr=` style="--sep-bg:${metaColor};--sep-text:${this.autoTextColor(metaColor)};"`;
    }else if(legacyColor&&legacyColor.color){
      styleAttr=` style="--sep-bg:${legacyColor.color};--sep-text:${this.autoTextColor(legacyColor.color)};"`;
    }
    // v6.3.0: el texto junto al separador prioriza la nota (notes=, comentario
    // personal) y usa el comentario MO2 (comments=) si no hay nota
    const sepNote=sep.comment2||sep.comment||"";
    const sepComment=sepNote?` <span style="opacity:0.7;font-weight:400;font-size:12px;">— ${escapeHtml(sepNote)}</span>`:"";
    const colorBtn=`<button type="button" class="sep-color-btn" data-sep-name="${escapeHtml(sep.name)}" title="${I18n.t("modlist.sep_color")}">🎨</button>`;
    // Colspan: 9 columnas base (+1 Trad si extension, ya incluida en la base)
    // + 1 carpeta = 10 o 11 (v6.3.0: +1 por la columna dedicada de color MO2)
    const colspan=window.Extensions?11:10;
    return `<tr class="${cls}" data-modname="${escapeHtml(sep.name)}" draggable="true"${styleAttr}><td colspan="${colspan}">${colorBtn}<span class="sep-toggle">${sec.collapsed?"▶":"▼"}</span> ${escapeHtml(sep.display_name||sep.name)}${sepComment}</td></tr>`;
  },
  matchFilters(m){
    if(m.is_separator)return true;
    // "Ocultar eliminados": si esta activado, filtrar mods missing o deleted_from_disk
    // (excepto cuando el filtro de status es "missing", para poder verlos al buscar eliminados)
    if(this.hideDeleted&&this.filters.status!=="missing"&&(m.missing||m.deleted_from_disk))return false;
    if(this.filters.search){
      const hay=(m.name+" "+(m.display_name||"")+" "+(m.category||"")+" "+(m.comment||"")+" "+(m.comment2||"")).toLowerCase();
      if(!hay.includes(this.filters.search))return false;
    }
    if(this.filters.status==="active"&&!m.active)return false;
    if(this.filters.status==="inactive"&&m.active)return false;
    if(this.filters.status==="missing"&&!(m.missing||m.deleted_from_disk))return false;
    if(this.filters.category){const c=m.category_override||m.category||"";if(c!==this.filters.category)return false;}
    if(this.filters.tags){if(!(m.tags||[]).includes(this.filters.tags))return false;}
    return true;
  },
  populateFilters(s){
    const ss=document.getElementById("filter-separator");const cs=ss.value;
    ss.innerHTML=`<option value="">${I18n.t("modlist.filter_all_separators")}</option>`;
    for(const sec of s.sections){if(sec.separator){const o=document.createElement("option");o.value=sec.separator.name;o.textContent=sec.separator.display_name||sec.separator.name;ss.appendChild(o);}}
    ss.value=cs;
    const cts=document.getElementById("filter-category");const cc=cts.value;
    const set=new Set();
    for(const m of s.mods){const c=m.category_override||m.category;if(c)set.add(c);}
    cts.innerHTML=`<option value="">${I18n.t("modlist.filter_all_categories")}</option>`;
    for(const c of Array.from(set).sort()){const o=document.createElement("option");o.value=c;o.textContent=c;cts.appendChild(o);}
    cts.value=cc;
    // Poblar filtro de etiquetas
    const ts=document.getElementById("filter-tags");const tc=ts.value;
    const tagSet=new Set();
    for(const m of s.mods){if(m.tags){for(const t of m.tags){if(t)tagSet.add(t);}}}
    ts.innerHTML=`<option value="">${I18n.t("modlist.filter_all_tags")}</option>`;
    for(const t of Array.from(tagSet).sort()){const o=document.createElement("option");o.value=t;o.textContent=t;ts.appendChild(o);}
    ts.value=tc;
  },
  openModal(m){
    this.editingMod=m;
    document.getElementById("mod-modal-title").textContent=I18n.t("modal.title_edit")+": "+(m.display_name||m.name);
    document.getElementById("mod-modal-name").value=m.display_name||m.name;
    document.getElementById("mod-modal-category").value=m.category_override||m.category||"";
    document.getElementById("mod-modal-version").value=m.version||"";
    document.getElementById("mod-modal-link").value=m.link_override||m.link||"";
    document.getElementById("mod-modal-comment").value=m.comment||"";
    document.getElementById("mod-modal-comment2").value=m.comment2||"";
    // v6.3.0: color MO2 actual. undefined = aun no cargado (no se enviara);
    // mientras llega la respuesta se muestra el color de la lista de puntos.
    this._metaColor=undefined;
    this._renderColorPresets();
    this._metaColor=(this.mo2Colors&&this.mo2Colors[m.name])||null;
    this._applyModalColor();
    // Cargar el estado REAL del meta.ini (comentario, nota y color): la DB
    // interna puede estar desactualizada si el usuario edito en MO2 y solo
    // hubo light_sync. Si el mod no tiene meta.ini, se queda con lo de la DB.
    Api.getModMeta(m.name).then(meta=>{
      if(this.editingMod!==m)return; // cerro el modal o cambio de mod
      if(meta&&meta.has_meta){
        document.getElementById("mod-modal-comment").value=meta.comments||"";
        // v6.3.0: Comentario Personal = nota (notes=) del meta.ini. Solo se
        // reemplaza el valor si el meta.ini TIENE la clave notes; si no la
        // tiene, se conserva el valor heredado del plugin (memory.json).
        if(meta.notes!==null&&meta.notes!==undefined){
          document.getElementById("mod-modal-comment2").value=meta.notes;
        }
        this._metaColor=meta.color||null;
        this._applyModalColor();
      }
    }).catch(()=>{});
    const currentTags=(m.tags||[]).slice();
    document.getElementById("mod-modal-tags").value=currentTags.join(", ");
    // Llenar selector de etiquetas existentes
    this.populateTagSelector(currentTags);
    this.renderTagChips(currentTags);
    document.getElementById("mod-modal").classList.remove("hidden");
  },
  populateTagSelector(currentTags){
    const sel=document.getElementById("mod-modal-tags-selector");
    sel.innerHTML=`<option value="">${I18n.t("modal.add_tag")}</option>`;
    if(!this.lastState)return;
    const tagSet=new Set();
    for(const m of this.lastState.mods){if(m.tags){for(const t of m.tags){if(t)tagSet.add(t);}}}
    for(const t of Array.from(tagSet).sort()){
      if(!currentTags.includes(t)){
        const o=document.createElement("option");o.value=t;o.textContent=t;sel.appendChild(o);
      }
    }
  },
  renderTagChips(tags){
    const wrap=document.getElementById("mod-modal-tags-chips");
    wrap.innerHTML="";
    for(const t of tags){
      const chip=document.createElement("span");
      chip.style.cssText="background:var(--accent);color:white;padding:2px 8px;border-radius:10px;font-size:11px;cursor:pointer;display:inline-flex;align-items:center;gap:4px;";
      chip.innerHTML=`${escapeHtml(t)} <span style="opacity:0.7;font-size:14px;">&times;</span>`;
      chip.title=I18n.t("modal.remove_tag");
      chip.addEventListener("click",()=>{
        const idx=tags.indexOf(t);
        if(idx>=0){tags.splice(idx,1);document.getElementById("mod-modal-tags").value=tags.join(", ");this.renderTagChips(tags);this.populateTagSelector(tags);}
      });
      wrap.appendChild(chip);
    }
  },
  closeModal(){document.getElementById("mod-modal").classList.add("hidden");this.editingMod=null;},
  async saveMod(){
    if(!this.editingMod)return;
    const name=this.editingMod.name;
    const o={
      category:document.getElementById("mod-modal-category").value,
      comment:document.getElementById("mod-modal-comment").value,
      comment2:document.getElementById("mod-modal-comment2").value,
      link_override:document.getElementById("mod-modal-link").value,
      tags:document.getElementById("mod-modal-tags").value.split(",").map(s=>s.trim()).filter(Boolean)
    };
    // v6.3.0: color MO2 seleccionado (undefined = no se pudo cargar el estado
    // real del meta.ini -> no tocarlo; null = sin color; "#rrggbb" = color)
    const metaColor=this._metaColor;
    try{
      let metaChanged=false;
      const res=await Api.updateMod(name,o);
      // v6.3.0: meta_saved = comentario MO2 (comments=), meta2_saved = nota
      // (notes=). Si cualquiera de los dos se escribio en meta.ini, MO2 debe
      // reiniciarse para ver los cambios.
      if(res&&(res.meta_saved||res.meta2_saved))metaChanged=true;
      // Guardar el color en meta.ini solo si se cargo el estado y cambio
      if(metaColor!==undefined){
        const cur=(this.mo2Colors&&this.mo2Colors[name])||null;
        if((metaColor||null)!==(cur||null)){
          const cres=await Api.setModMetaColor(name,
            metaColor?[parseInt(metaColor.slice(1,3),16),parseInt(metaColor.slice(3,5),16),parseInt(metaColor.slice(5,7),16)]:null);
          if(cres&&cres.meta_saved)metaChanged=true;
          if(!this.mo2Colors)this.mo2Colors={};
          if(metaColor)this.mo2Colors[name]=metaColor;else delete this.mo2Colors[name];
        }
      }
      this.closeModal();
      // Notificacion: si algo se escribio en meta.ini, MO2 debe reiniciarse
      // para ver los cambios (comentarios y colores no se recargan en vivo).
      if(metaChanged){
        showToast(I18n.t("modal.restart_mo2"),"warning",8000);
      }else{
        showToast(I18n.t("modal.saved_ok"),"success");
      }
      // El hash de estado no incluye los colores: re-renderizar siempre que
      // cambio el mapa de colores para que los puntos se actualicen al instante.
      if(metaColor!==undefined&&this.lastState)this.render();
      // v6.3.1: refresh forzado — el comentario y las notas editados deben
      // verse EN LA LISTA inmediatamente al guardar (antes la tabla no se
      // re-dibujaba porque el hash no detectaba ese tipo de cambio).
      await this.refresh(true);
    }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
  },
  async reorderMods(draggedName,targetName){
    // Construir nueva lista de nombres en orden: mover dragged antes de target
    if(!this.lastState)return;
    const allMods=this.lastState.mods;
    const names=[];
    for(const m of allMods){
      if(m.name===draggedName)continue;
      if(m.name===targetName)names.push(draggedName);
      names.push(m.name);
    }
    try{
      const d=await Api.reorderMods(names);
      showToast(I18n.t("modlist.reordered"),"success");
      // v6.3.2: avisar si no se pudo escribir modlist.txt (MO2 no
      // reflejar el movimiento al refrescar)
      if(d&&d.modlist_txt_updated===false){
        showToast(I18n.t("modlist.modlist_txt_error").replace("{error}",d.modlist_txt_error||"?"),"warning");
      }
      await this.refresh();
    }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
  },
};
window.ModlistTab=ModlistTab;

// ==================== import_export.js ====================
const ImportExportTab={
  loadedData:null,
  init(){
    document.getElementById("btn-io-export").addEventListener("click",()=>this.exportBackup());
    document.getElementById("btn-io-import").addEventListener("click",()=>this.doImport());
    document.getElementById("btn-io-view").addEventListener("click",()=>this.viewLoaded());
    document.getElementById("btn-io-compare").addEventListener("click",()=>this.compareLoaded());
    document.getElementById("io-import-file").addEventListener("change",()=>this.loadFile());
  },
  async exportBackup(){
    const type=document.getElementById("io-export-type").value;
    let name=document.getElementById("io-export-name").value.trim();
    if(!name)name=`respaldo_${type}_${new Date().toISOString().slice(0,10)}`;
    try{
      let data;
      if(type==="nemesis"){
        const n=await Api.getNemesis();
        data={type:"nemesis",created_at:new Date().toISOString(),profile:AppState.state?AppState.state.profile:"",nemesis:n.stored};
      }else{
        const s=await Api.getState();
        const memory=await Api.getMemory();
        // v6.3.0: incluir colores MO2 de los mods + significados
        const colors=await Api.getModColors();
        let colorMeanings={};
        try{const md=await Api.getColorMeanings();colorMeanings=(md&&md.meanings)||{};}catch(e){}
        data={type:"modlist",created_at:new Date().toISOString(),profile:s.profile,database:{mods:s.mods},memory:memory,colors:colors,color_meanings:colorMeanings};
      }
      downloadTextFile(`${name}.json`,JSON.stringify(data,null,2),"application/json");
      showToast(I18n.t("io.exported"),"success");
    }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
  },
  async loadFile(){
    const fileInput=document.getElementById("io-import-file");
    const result=document.getElementById("io-import-result");
    const detail=document.getElementById("io-view-detail");
    detail.innerHTML="";
    document.getElementById("btn-io-view").style.display="none";
    document.getElementById("btn-io-compare").style.display="none";
    document.getElementById("btn-io-import").style.display="none";
    this.loadedData=null;
    if(!fileInput.files||!fileInput.files.length){
      result.textContent="";
      return;
    }
    const file=fileInput.files[0];
    try{
      const text=await file.text();
      const data=JSON.parse(text);
      if(!data.type){
        result.style.color="var(--red)";
        result.textContent=I18n.t("io.invalid_no_type");
        return;
      }
      this.loadedData=data;
      // Mostrar info del archivo sin importar
      let info="";
      if(data.type==="modlist"){
        const mods=(data.database||{}).mods||[];
        const seps=mods.filter(m=>m.is_separator).length;
        info=`${I18n.t("io.type_label")}: ${I18n.t("io.type_modlist")} | ${I18n.t("backups.profile")}: ${data.profile||"?"} | ${I18n.t("modlist.stat_total")}: ${mods.length-seps} | ${I18n.t("modlist.stat_separators")}: ${seps} | ${I18n.t("backups.created")}: ${data.created_at||"?"}`;
      }else if(data.type==="nemesis"){
        const engs=Object.keys((data.nemesis||{}).engines||{});
        info=`${I18n.t("io.type_label")}: ${I18n.t("io.type_nemesis")} | ${I18n.t("backups.profile")}: ${data.profile||"?"} | ${I18n.t("nemesis.engine")}: ${engs.join(", ")||"-"} | ${I18n.t("backups.created")}: ${data.created_at||"?"}`;
      }
      result.style.color="var(--text-dim)";
      result.textContent=info;
      // Mostrar botones ver/comparar/importar
      if(data.type==="modlist"){
        document.getElementById("btn-io-view").style.display="";
        document.getElementById("btn-io-compare").style.display="";
      }
      document.getElementById("btn-io-import").style.display="";
    }catch(e){
      result.style.color="var(--red)";
      result.textContent=I18n.t("io.read_error")+": "+e.message;
    }
  },
  async doImport(){
    if(!this.loadedData){
      showToast(I18n.t("io.load_file_first"),"warning");
      return;
    }
    const result=document.getElementById("io-import-result");
    const data=this.loadedData;
    try{
      if(data.type==="nemesis"){
        const nemesis=data.nemesis||{};
        await Api.saveNemesis(nemesis);
        result.style.color="var(--green)";
        result.textContent=I18n.t("io.imported_count")+": "+Object.keys(nemesis.engines||{}).length+" "+I18n.t("nemesis.engine");
        if(NemesisTab.data)await NemesisTab.refresh();
        showToast(I18n.t("io.imported_ok"),"success");
      }else if(data.type==="modlist"){
        const db=data.database||{};
        if(!db.mods){
          result.style.color="var(--red)";
          result.textContent=I18n.t("io.invalid_no_mods");
          return;
        }
        const restoreComments=confirm(I18n.t("backups.restore_comments"));
        if(restoreComments===false){
          // Usuario cancelo: no importar nada
          result.style.color="var(--orange)";
          result.textContent=I18n.t("io.import_cancelled");
          return;
        }
        // v6.3.0: colores MO2 + significados incluidos en el JSON exportado
        const opts={restore_memory:restoreComments,memory:data.memory||{},colors:data.colors||{},color_meanings:data.color_meanings||{}};
        const hasColors=(data.colors&&Object.keys(data.colors).length>0)||(data.color_meanings&&Object.keys(data.color_meanings).length>0);
        if(hasColors){
          opts.restore_colors=confirm(I18n.t("io.restore_colors"));
        }
        let r=null;
        try{
          // v6.3.1: la importacion tambien reescribe comments=/notes= (y
          // colores si aplica) en los meta.ini de los mods existentes
          showLoading(I18n.t("backups.restoring_meta"));
          r=await Api.restoreFromJson(data.database,opts);
          hideLoading();
        }catch(e2){hideLoading();throw e2;}
        await new Promise(r2=>setTimeout(r2,300));
        result.style.color="var(--green)";
        result.textContent=I18n.t("io.imported_count")+": "+db.mods.length;
        if(r&&r.meta_touched>0){
          showToast(I18n.t("backups.meta_texts_restored").replace("{n}",r.meta_touched),"warning",8000);
        }
        if(r&&r.colors_updated>0){
          showToast(I18n.t("backups.colors_restored").replace("{n}",r.colors_updated),"warning",8000);
        }
        ModlistTab.colorMeanings={};
        await ModlistTab.loadColorMeanings();
        await ModlistTab.refresh(true);
        showToast(I18n.t("io.imported_ok"),"success");
      }else{
        result.style.color="var(--red)";
        result.textContent=I18n.t("io.unknown_type")+": "+data.type;
        return;
      }
      // Limpiar
      document.getElementById("io-import-file").value="";
      document.getElementById("btn-io-view").style.display="none";
      document.getElementById("btn-io-compare").style.display="none";
      document.getElementById("btn-io-import").style.display="none";
      this.loadedData=null;
    }catch(e){
      result.style.color="var(--red)";
      result.textContent="Error: "+e.message;
      showToast(I18n.t("topbar.error")+": "+e.message,"error");
    }
  },
  viewLoaded(){
    if(!this.loadedData)return;
    BackupsTab._viewData(this.loadedData,document.getElementById("io-view-detail"));
  },
  async compareLoaded(){
    if(!this.loadedData)return;
    await BackupsTab._compareData(this.loadedData,document.getElementById("io-view-detail"));
  },
};
window.ImportExportTab=ImportExportTab;

// ==================== editor.js ====================
const BackupsTab={
  currentType:"modlist",
  init(){
    document.getElementById("btn-create-backup").addEventListener("click",()=>this.create());
    document.getElementById("btn-refresh-backups").addEventListener("click",()=>this.refresh());
    document.querySelectorAll("[data-backup-type]").forEach(b=>{
      b.addEventListener("click",()=>{
        document.querySelectorAll("[data-backup-type]").forEach(x=>x.classList.remove("active"));
        b.classList.add("active");
        this.currentType=b.dataset.backupType;
        this.refresh();
      });
    });
  },
  async refresh(){
    try{
      const type=this.currentType;
      // Mostrar ubicacion de respaldos
      if(AppState.state&&AppState.state.store_dir){
        document.getElementById("backups-location").innerHTML=`${I18n.t("backups.location")}: <code>${AppState.state.store_dir}\\backups</code>`;
      }
      // Cargar estado actual segun el tipo
      if(type==="nemesis"){
        const n=await Api.getNemesis();
        const info=document.getElementById("backup-current-info");
        const engines=n.detected.engines;
        const stored=n.stored.engines||{};
        let html=`<strong>${I18n.t("backups.profile")}</strong>: ${AppState.state?AppState.state.profile:"?"}<br>`;
        for(const eng of["nemesis","pandora","custom"]){
          const det=engines[eng]||[];
          const st=stored[eng]||{};
          const enabled=(st.enabled||[]).length;
          const disabled=(st.disabled||[]).length;
          const manual=(st.manual||[]).length;
          html+=`<strong>${eng}</strong>: ${det.length} ${I18n.t("nemesis.detected")}, ${enabled} ${I18n.t("nemesis.enabled")}, ${disabled} ${I18n.t("nemesis.disabled")}, ${manual} ${I18n.t("nemesis.manual")}<br>`;
        }
        info.innerHTML=html;
      }else{
        const s=await Api.getState();
        const info=document.getElementById("backup-current-info");
        info.innerHTML=`<strong>${I18n.t("backups.profile")}</strong>: ${s.profile}<br>
          <strong>${I18n.t("modlist.stat_total")}</strong>: ${s.stats.total}<br>
          <strong>${I18n.t("modlist.stat_active")}</strong>: ${s.stats.active}<br>
          <strong>${I18n.t("modlist.stat_separators")}</strong>: ${s.stats.separators}<br>
          <strong>${I18n.t("modlist.stat_missing")}</strong>: ${s.stats.missing}`;
      }
      // Cargar lista de respaldos del tipo actual
      const backups=await Api.listSnapshots(type);
      const ul=document.getElementById("backups-list");
      ul.innerHTML="";
      if(!backups.length){
        ul.innerHTML=`<li style="text-align:center;color:var(--text-muted);">${I18n.t("backups.none")}</li>`;
        return;
      }
      for(const b of backups){
        const li=document.createElement("li");
        li.style.display="flex";
        li.style.justifyContent="space-between";
        li.style.alignItems="center";
        const stats=b.stats||{};
        let desc="";
        if(type==="nemesis"){
          desc=I18n.t("backups.nemesis_tab");
        }else{
          desc=`${stats.total||0} ${I18n.t("modlist.stat_total")}, ${stats.active||0} ${I18n.t("modlist.stat_active")}, ${stats.separators||0} ${I18n.t("modlist.stat_separators")}`;
        }
        li.innerHTML=`<div><strong>${b.created_at}</strong><br><span style="color:var(--text-dim);font-size:11px;">${desc}</span></div>`;
        const btns=document.createElement("div");
        btns.style.display="flex";btns.style.gap="4px";
        const btnView=document.createElement("button");
        btnView.className="btn btn-sm";btnView.textContent=I18n.t("backups.view");
        btnView.addEventListener("click",()=>this.view(b.file));
        const btnCompare=document.createElement("button");
        btnCompare.className="btn btn-sm";btnCompare.textContent=I18n.t("backups.compare");
        btnCompare.addEventListener("click",()=>this.compare(b.file));
        const btnRestore=document.createElement("button");
        btnRestore.className="btn btn-sm btn-primary";btnRestore.textContent=I18n.t("backups.restore");
        btnRestore.addEventListener("click",()=>this.restore(b.file));
        const btnDelete=document.createElement("button");
        btnDelete.className="btn btn-sm btn-danger";btnDelete.textContent="×";
        btnDelete.title=I18n.t("backups.delete");
        btnDelete.addEventListener("click",()=>this.delete(b.file));
        btns.appendChild(btnView);btns.appendChild(btnCompare);
        btns.appendChild(btnRestore);btns.appendChild(btnDelete);
        li.appendChild(btns);
        ul.appendChild(li);
      }
    }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
  },
  async create(){
    try{
      const r=await Api.createSnapshot(this.currentType);
      showToast(I18n.t("backups.created")+": "+r.created_at,"success");
      await this.refresh();
    }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
  },
  async view(file){
    try{
      const data=await Api.getBackup(file);
      this._viewData(data,document.getElementById("backup-detail"));
    }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
  },
  _viewData(data,d){
    d.innerHTML="";
      const header=document.createElement("div");
      header.style.marginBottom="8px";
      header.innerHTML=`<strong>${I18n.t("backups.created")}</strong>: ${data.created_at||""} | <strong>${I18n.t("backups.profile")}</strong>: ${data.profile||""}`;
      d.appendChild(header);
      if(data.type==="nemesis"){
        // Vista como tabla para nemesis
        const nemesis=data.nemesis||{};
        const engines=nemesis.engines||{};
        const nemComments=this.loadNemCommentsBackup();
        // Combinar todos los mods de todos los engines en una tabla
        const allRows=[];
        for(const eng of["nemesis","pandora","custom"]){
          const st=engines[eng]||{};
          const enabled=new Set(st.enabled||[]);
          const disabled=new Set(st.disabled||[]);
          const manual=st.manual||[];
          // Mods detectados (enabled + disabled)
          for(const modname of[...enabled,...disabled]){
            allRows.push({engine:eng,modname,active:enabled.has(modname),folder:"",comment:nemComments[eng+"|"+modname]||"",manual:false});
          }
          // Mods manuales
          for(const m of manual){
            allRows.push({engine:eng,modname:m.modname,active:m.enabled,folder:m.folder,comment:m.comment||"",manual:true});
          }
        }
        const wrap=document.createElement("div");
        wrap.style.maxHeight="calc(100vh - 280px)";wrap.style.overflow="auto";
        wrap.style.background="var(--bg)";wrap.style.borderRadius="6px";
        const tbl=document.createElement("table");
        tbl.className="nem-table";
        tbl.style.width="100%";
        tbl.innerHTML=`<thead><tr><th>${I18n.t("nemesis.engine")}</th><th>${I18n.t("nemesis.col_active")}</th><th>${I18n.t("nemesis.col_mod")}</th><th>${I18n.t("nemesis.col_folder")}</th><th>${I18n.t("nemesis.col_comment")}</th></tr></thead>`;
        const tb=document.createElement("tbody");
        for(const r of allRows){
          const tr=document.createElement("tr");
          if(r.manual)tr.className="manual-row";
          tr.innerHTML=`<td>${r.engine}</td><td>${r.active?"X":"O"}</td><td>${escapeHtml(r.modname)}</td><td><code>${escapeHtml(r.folder||"")}</code></td><td>${escapeHtml(r.comment||"")}</td>`;
          tb.appendChild(tr);
        }
        tbl.appendChild(tb);
        wrap.appendChild(tbl);
        d.appendChild(wrap);
      }else{
        // Vista como tabla para modlist
        const db=data.database||{};
        let mods=db.mods||[];
        // Filtrar DLCs: empezar desde el primer separador
        const firstSepIdx=mods.findIndex(m=>m.is_separator);
        if(firstSepIdx>=0)mods=mods.slice(firstSepIdx);
        const wrap=document.createElement("div");
        wrap.style.maxHeight="calc(100vh - 280px)";wrap.style.overflow="auto";
        wrap.style.background="var(--bg)";wrap.style.borderRadius="6px";
        const tbl=document.createElement("table");
        tbl.className="mod-table";
        tbl.style.width="100%";
        tbl.innerHTML=`<thead><tr><th class="col-status">${I18n.t("modlist.col_status")}</th><th class="col-priority">${I18n.t("modlist.col_order")}</th><th class="col-name">${I18n.t("modlist.col_name")}</th><th class="col-category">${I18n.t("modlist.col_category")}</th><th class="col-version">${I18n.t("modlist.col_version")}</th><th class="col-mo2color" title="${I18n.t("modlist.col_mo2color_title")}">${I18n.t("modlist.col_mo2color")}</th><th class="col-comment">${I18n.t("modlist.col_comment")}</th><th class="col-comment2">${I18n.t("modlist.col_comment2")}</th><th class="col-link">${I18n.t("modlist.col_link")}</th></tr></thead>`;
        const tb=document.createElement("tbody");
        // v6.3.1: columna de color MO2 del respaldo (data.colors). El tooltip
        // muestra el nombre del color o "No definido".
        const bakColors2=(data.colors&&typeof data.colors==="object")?data.colors:{};
        const meanings2=(window.ModlistTab&&ModlistTab.colorMeanings)||{};
        const bakColorCell=(name)=>{
          const hex=bakColors2[name];
          if(!hex)return `<td style="width:26px;"></td>`;
          const nm=meanings2[hex]||I18n.t("modlist.color_no_name");
          return `<td style="text-align:center;width:26px;"><span class="mo2-color-dot" style="background:${hex};" title="${I18n.t("modlist.mo2_color")}: ${hex} — ${escapeHtml(nm)}"></span></td>`;
        };
        for(const m of mods){
          const tr=document.createElement("tr");
          if(m.is_separator){
            tr.className="sep-row";
            tr.innerHTML=`<td colspan="9"><span class="sep-toggle">▼</span> ${escapeHtml(m.display_name||m.name)}</td>`;
          }else{
            if(m.deleted_from_disk)tr.className="missing";
            const link=m.link_override||m.link||"";
            const linkHtml=link?`<a href="${escapeHtml(link)}" target="_blank" rel="noopener" class="mod-link">Abrir</a>`:"";
            tr.innerHTML=`<td class="col-status ${m.active?"status-on":"status-off"}">${m.active?"X":"O"}</td><td class="col-priority">${m.priority!=null?m.priority:"—"}</td><td class="col-name">${escapeHtml(m.display_name||m.name)}</td><td class="col-category">${escapeHtml(m.category||"")}</td><td class="col-version">${escapeHtml(m.version||"")}</td>${bakColorCell(m.name)}<td class="col-comment">${escapeHtml(m.comment||"")}</td><td class="col-comment2">${escapeHtml(m.comment2||"")}</td><td class="col-link">${linkHtml}</td>`;
          }
          tb.appendChild(tr);
        }
        tbl.appendChild(tb);
        // Habilitar contraer/expandir separadores en la vista de backup
        this._enableSepToggle(tb);
        wrap.appendChild(tbl);
        d.appendChild(wrap);
      }
  },
  _enableSepToggle(tb){
    // Click en fila de separador: contraer/expandir mods debajo hasta el siguiente separador
    tb.addEventListener("click",(e)=>{
      const tr=e.target.closest("tr");
      if(!tr||!tr.classList.contains("sep-row"))return;
      const toggle=tr.querySelector(".sep-toggle");
      let collapsed=toggle&&toggle.textContent==="▶";
      // Alternar estado
      collapsed=!collapsed;
      if(toggle)toggle.textContent=collapsed?"▶":"▼";
      // Mostrar/ocultar filas siguientes hasta el siguiente separador
      let next=tr.nextElementSibling;
      while(next&&!next.classList.contains("sep-row")){
        next.style.display=collapsed?"none":"";
        next=next.nextElementSibling;
      }
    });
  },
  loadNemCommentsBackup(){try{const r=localStorage.getItem("mlm_nem_comments");return r?JSON.parse(r):{};}catch(e){return {};}},
  async compare(file){
    try{
      const data=await Api.getBackup(file);
      await this._compareData(data,document.getElementById("backup-detail"));
    }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
  },
  async _compareData(data,d){
      d.innerHTML="";
      const header=document.createElement("div");
      header.style.marginBottom="8px";
      header.innerHTML=`<strong>${I18n.t("backups.comparing")}</strong>: ${data.created_at||""}`;
      d.appendChild(header);
      // Contenedor split vertical con tablas
      const split=document.createElement("div");
      split.style.display="grid";
      split.style.gridTemplateColumns="1fr 1fr";
      split.style.gap="12px";
      // Columna izquierda: actual
      const left=document.createElement("div");
      left.innerHTML=`<h3 style="color:var(--accent);margin-bottom:6px;">${I18n.t("backups.current")}</h3>`;
      const leftWrap=document.createElement("div");
      leftWrap.style.maxHeight="calc(100vh - 320px)";leftWrap.style.overflow="auto";
      leftWrap.style.background="var(--bg)";leftWrap.style.borderRadius="6px";
      // Columna derecha: respaldo
      const right=document.createElement("div");
      right.innerHTML=`<h3 style="color:var(--accent);margin-bottom:6px;">${I18n.t("backups.backup")}</h3>`;
      const rightWrap=document.createElement("div");
      rightWrap.style.maxHeight="calc(100vh - 320px)";rightWrap.style.overflow="auto";
      rightWrap.style.background="var(--bg)";rightWrap.style.borderRadius="6px";

      if(data.type==="nemesis"){
        // Comparar nemesis con tablas
        const currentNem=await Api.getNemesis();
        const nemComments=this.loadNemCommentsBackup();
        const buildNemTable=(nemData,label)=>{
          const engines=(nemData.engines||nemData.stored?.engines||{});
          const rows=[];
          for(const eng of["nemesis","pandora","custom"]){
            const st=engines[eng]||{};
            const enabled=new Set(st.enabled||[]);
            const disabled=new Set(st.disabled||[]);
            const manual=st.manual||[];
            for(const modname of[...enabled,...disabled]){
              rows.push({engine:eng,modname,active:enabled.has(modname),comment:nemComments[eng+"|"+modname]||""});
            }
            for(const m of manual){
              rows.push({engine:eng,modname:m.modname,active:m.enabled,comment:m.comment||""});
            }
          }
          const tbl=document.createElement("table");
          tbl.className="nem-table";tbl.style.width="100%";tbl.style.fontSize="12px";
          tbl.innerHTML=`<thead><tr><th>${I18n.t("nemesis.engine")}</th><th>${I18n.t("modlist.col_status")}</th><th>${I18n.t("nemesis.col_mod")}</th><th>${I18n.t("nemesis.col_comment")}</th></tr></thead>`;
          const tb=document.createElement("tbody");
          for(const r of rows){
            const tr=document.createElement("tr");
            tr.innerHTML=`<td>${r.engine}</td><td>${r.active?"X":"O"}</td><td>${escapeHtml(r.modname)}</td><td>${escapeHtml(r.comment||"")}</td>`;
            tb.appendChild(tr);
          }
          tbl.appendChild(tb);
          return tbl;
        };
        leftWrap.appendChild(buildNemTable(currentNem.stored,"actual"));
        const bakNem=data.nemesis||{};
        rightWrap.appendChild(buildNemTable(bakNem,"respaldo"));
      }else{
        // Comparar modlist con tablas
        const curState=await Api.getState();
        const curMods=curState.mods;
        const bakModsRaw=(data.database||{}).mods||[];
        // Filtrar DLCs: empezar desde el primer separador
        const filterFromFirstSep=(mods)=>{
          const idx=mods.findIndex(m=>m.is_separator);
          return idx>=0?mods.slice(idx):mods;
        };
        const bakMods=filterFromFirstSep(bakModsRaw);
        const curNames=new Set(curMods.map(m=>m.name));
        const bakNames=new Set(bakMods.map(m=>m.name));
        // Maps por nombre para comparar versiones
        const curVersions={};for(const m of curMods){curVersions[m.name]=m.version||"";}
        const bakVersions={};for(const m of bakMods){bakVersions[m.name]=m.version||"";}
        // v6.3.1: columna de color MO2 en la comparacion — muestra el color
        // de cada mod en el estado actual y el que tenia en el respaldo
        // (incluido en el respaldo desde v6.3.0). El tooltip muestra el
        // nombre del color o "No definido".
        let curColors={},colorMeanings={};
        try{curColors=await Api.getModColors()||{};}catch(e){}
        try{const md=await Api.getColorMeanings();colorMeanings=(md&&md.meanings)||{};}catch(e){}
        const bakColors=(data.colors&&typeof data.colors==="object")?data.colors:{};
        const colorTip=(hex)=>`${I18n.t("modlist.mo2_color")}: ${hex} — ${escapeHtml(colorMeanings[hex]||I18n.t("modlist.color_no_name"))}`;
        const colorCellHtml=(hex)=>hex
          ?`<td style="text-align:center;width:26px;"><span class="mo2-color-dot" style="background:${hex};" title="${colorTip(hex)}"></span></td>`
          :`<td style="width:26px;"></td>`;
        const buildModTable=(mods,otherNames,isCurrent)=>{
          const tbl=document.createElement("table");
          tbl.className="mod-table";tbl.style.width="100%";tbl.style.fontSize="12px";
          tbl.innerHTML=`<thead><tr><th class="col-status">${I18n.t("modlist.col_status")}</th><th class="col-priority">${I18n.t("modlist.col_order")}</th><th class="col-name">${I18n.t("modlist.col_name")}</th><th class="col-version">${I18n.t("modlist.col_version")}</th><th class="col-mo2color" title="${I18n.t("modlist.col_mo2color_title")}">${I18n.t("modlist.col_mo2color")}</th><th class="col-comment">${I18n.t("modlist.col_comment")}</th></tr></thead>`;
          const tb=document.createElement("tbody");
          for(const m of mods){
            const tr=document.createElement("tr");
            if(m.is_separator){
              tr.className="sep-row";
              tr.innerHTML=`<td colspan="6"><span class="sep-toggle">▼</span> ${escapeHtml(m.display_name||m.name)}</td>`;
            }else{
              // Prioridad 1: si esta marcado como deleted_from_disk en la actual -> rojo
              if(isCurrent&&m.deleted_from_disk){
                tr.style.background="rgba(239,68,68,0.15)";
                tr.style.textDecoration="line-through";
              // Prioridad 2: mod que solo esta en esta lista (no en la otra)
              }else if(!otherNames.has(m.name)){
                if(isCurrent){
                  tr.style.background="rgba(16,185,129,0.15)";  // verde: nuevo en actual
                }else{
                  tr.style.background="rgba(239,68,68,0.15)";  // rojo: eliminado (solo en respaldo)
                  tr.style.textDecoration="line-through";
                }
              }
              if(m.deleted_from_disk)tr.classList.add("missing");
              // Comparar version: si difiere, marcar celda en amarillo
              let versionStyle="";
              let versionTitle="";
              if(otherNames.has(m.name)){
                const myVer=m.version||"";
                const otherVer=isCurrent?bakVersions[m.name]:curVersions[m.name];
                if(myVer&&otherVer&&myVer!==otherVer){
                  versionStyle="background:rgba(245,158,11,0.25);font-weight:600;";
                  versionTitle=` title="${I18n.t("backups.version_diff")} ${escapeHtml(otherVer)}"`;
                }
              }
              const cHex=isCurrent?(curColors[m.name]||""):(bakColors[m.name]||"");
              tr.innerHTML=`<td class="col-status ${m.active?"status-on":"status-off"}">${m.active?"X":"O"}</td><td class="col-priority">${m.priority!=null?m.priority:"—"}</td><td class="col-name">${escapeHtml(m.display_name||m.name)}</td><td class="col-version" style="${versionStyle}"${versionTitle}>${escapeHtml(m.version||"")}</td>${colorCellHtml(cHex)}<td class="col-comment">${escapeHtml(m.comment||"")}</td>`;
            }
            tb.appendChild(tr);
          }
          tbl.appendChild(tb);
          // Habilitar contraer/expandir separadores en tabla de comparacion
          this._enableSepToggle(tb);
          return tbl;
        };
        leftWrap.appendChild(buildModTable(curMods,bakNames,true));
        rightWrap.appendChild(buildModTable(bakMods,curNames,false));
      }
      left.appendChild(leftWrap);
      right.appendChild(rightWrap);
      split.appendChild(left);
      split.appendChild(right);
      d.appendChild(split);
      // Sincronizar scroll entre izquierda y derecha (con toggle)
      let syncing=false;
      let scrollSyncOn=true;
      const syncLeft=()=>{
        if(syncing||!scrollSyncOn)return;syncing=true;
        rightWrap.scrollTop=leftWrap.scrollTop;
        setTimeout(()=>syncing=false,10);
      };
      const syncRight=()=>{
        if(syncing||!scrollSyncOn)return;syncing=true;
        leftWrap.scrollTop=rightWrap.scrollTop;
        setTimeout(()=>syncing=false,10);
      };
      leftWrap.addEventListener("scroll",syncLeft);
      rightWrap.addEventListener("scroll",syncRight);
      // Boton toggle para sincronizar scroll
      const syncBtn=document.createElement("button");
      syncBtn.className="btn btn-sm";
      syncBtn.style.marginBottom="8px";
      syncBtn.textContent="🔒 "+I18n.t("backups.scroll_sync_on");
      syncBtn.addEventListener("click",()=>{
        scrollSyncOn=!scrollSyncOn;
        syncBtn.textContent=scrollSyncOn?("🔒 "+I18n.t("backups.scroll_sync_on")):("🔓 "+I18n.t("backups.scroll_sync_off"));
      });
      d.insertBefore(syncBtn,d.firstChild);
      // Leyenda
      const legend=document.createElement("div");
      legend.style.marginTop="8px";
      legend.style.fontSize="11px";
      legend.style.color="var(--text-dim)";
      if(data.type==="modlist"){
        legend.innerHTML=`<span style="color:var(--green);">${I18n.t("backups.legend_new")}</span> | <span style="color:var(--red);">${I18n.t("backups.legend_deleted")}</span> | <span style="background:rgba(245,158,11,0.4);padding:1px 6px;border-radius:3px;">${I18n.t("backups.legend_version")}</span>`;
      }
      d.appendChild(legend);
  },
  async restore(file){
    let backupType="modlist";
    let data=null;
    try{
      data=await Api.getBackup(file);
      backupType=data.type||"modlist";
    }catch(e){}

    let opts={};
    if(backupType==="modlist"){
      const restoreList=confirm(I18n.t("backups.restore_list"));
      if(!restoreList)return;
      const restoreOverrides=confirm(I18n.t("backups.restore_comments"));
      if(restoreOverrides===false){
        // Solo restaurar database, mantener overrides actuales
        opts={restore_database:true,restore_memory:false};
      }else{
        // Restaurar database + overrides del respaldo
        opts={restore_database:true,restore_memory:true};
      }
      // v6.3.0: restaurar colores MO2 + significados (reescribe meta.ini)
      const hasColors=data&&((data.colors&&Object.keys(data.colors).length>0)||(data.color_meanings&&Object.keys(data.color_meanings).length>0));
      if(hasColors){
        opts.restore_colors=confirm(I18n.t("backups.restore_colors"));
      }
    }else{
      if(!confirm(I18n.t("backups.confirm_restore")))return;
    }
    try{
      // v6.3.1: la restauracion puede reescribir los meta.ini (comentarios,
      // notas y/o colores de cientos de mods): mostrar overlay de carga
      const willRewriteMeta=opts.restore_database||opts.restore_colors;
      if(willRewriteMeta)showLoading(I18n.t("backups.restoring_meta"));
      const r=await Api.restoreBackup(file,opts);
      hideLoading();
      await new Promise(r=>setTimeout(r,300));
      showToast(I18n.t("backups.restored"),"success");
      if(r&&r.meta_touched>0){
        showToast(I18n.t("backups.meta_texts_restored").replace("{n}",r.meta_touched),"warning",8000);
      }
      if(r&&r.colors_updated>0){
        showToast(I18n.t("backups.colors_restored").replace("{n}",r.colors_updated),"warning",8000);
      }
      if(r.type==="nemesis"){
        if(NemesisTab.data)await NemesisTab.refresh();
      }else{
        ModlistTab.colorMeanings={}; // recargar significados restaurados
        await ModlistTab.loadColorMeanings();
        await ModlistTab.refresh(true);
      }
    }catch(e){hideLoading();showToast(I18n.t("topbar.error")+": "+e.message,"error");}
  },
  async delete(file){
    if(!confirm(I18n.t("backups.confirm_delete")))return;
    try{
      await Api.deleteSnapshot(file);
      showToast(I18n.t("backups.deleted"),"success");
      await this.refresh();
    }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
  },
};
window.BackupsTab=BackupsTab;

// ==================== nemesis.js ====================
const NemesisTab={data:null,localState:{},
  init(){
    document.querySelectorAll(".nem-tab").forEach(b=>b.addEventListener("click",()=>{document.querySelectorAll(".nem-tab").forEach(x=>x.classList.remove("active"));b.classList.add("active");AppState.currentNemesisEngine=b.dataset.engine;this.render();}));
    document.getElementById("nem-show-table").addEventListener("change",e=>{document.getElementById("nem-table-wrap").style.display=e.target.checked?"":"none";this.saveSettings();});
    document.getElementById("nem-show-image").addEventListener("change",e=>{document.getElementById("nem-image-wrap").style.display=e.target.checked?"":"none";this.saveSettings();});
    document.getElementById("nem-autodetect").addEventListener("click",()=>this.refresh());
    document.getElementById("nem-add-row").addEventListener("click",()=>this.addRow());
    document.getElementById("nem-image-upload").addEventListener("click",()=>this.uploadImage());
    document.addEventListener("i18n:changed",()=>{if(this.data)this.render();});
  },
  async refresh(){
    try{
      this.data=await Api.getNemesis();
      this.localState=this.data.stored.engines||{};
      for(const e of["nemesis","pandora","custom"]){if(!this.localState[e])this.localState[e]={enabled:[],disabled:[],manual:[]};if(!this.localState[e].manual)this.localState[e].manual=[];}
      const s=await Api.getSettings();const ns=s.nemesis||{};
      document.getElementById("nem-show-table").checked=ns.showTable!==false;
      document.getElementById("nem-show-image").checked=ns.showImage!==false;
      document.getElementById("nem-table-wrap").style.display=ns.showTable!==false?"":"none";
      document.getElementById("nem-image-wrap").style.display=ns.showImage!==false?"":"none";
      this.render();
    }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
  },
  addRow(){
    const e=AppState.currentNemesisEngine;
    const st=this.localState[e]||{enabled:[],disabled:[],manual:[]};
    st.manual=st.manual||[];
    st.manual.push({modname:"",folder:"",enabled:false});
    this.localState[e]=st;this.persist();this.render();
    const tb=document.getElementById("nemesis-tbody");const lr=tb.lastElementChild;
    if(lr){const i=lr.querySelector("input[type=text]");if(i)i.focus();}
  },
  render(){
    if(!this.data)return;
    const e=AppState.currentNemesisEngine;
    const det=this.data.detected.engines[e]||[];
    const st=this.localState[e]||{enabled:[],disabled:[],manual:[]};
    const known=new Set([...(st.enabled||[]),...(st.disabled||[]),...(st.manual||[]).map(m=>m.modname)]);
    for(const m of det){if(!known.has(m.modname)){st.disabled=st.disabled||[];st.disabled.push(m.modname);}}
    const info=document.getElementById("nemesis-info");
    const lr=this.data.detected.last_run[e];
    info.innerHTML=`<strong>${I18n.t("nemesis.engine")}</strong>: ${e} &nbsp;|&nbsp; <strong>${I18n.t("nemesis.detected")}</strong>: ${det.length} &nbsp;|&nbsp; <strong>${I18n.t("nemesis.last_run")}</strong>: ${lr||"—"}`;
    const tb=document.getElementById("nemesis-tbody");tb.innerHTML="";
    const es=new Set(st.enabled||[]);
    // Cargar comentarios de mods nemesis desde settings
    const nemComments=this.loadNemComments();
    // Cargar links de mods desde la database (AppState.state.mods)
    const modLinks={};
    if(AppState.state&&AppState.state.mods){
      for(const mod of AppState.state.mods){
        const link=mod.link_override||mod.link||"";
        if(link)modLinks[mod.name]=link;
      }
    }
    for(const m of det){
      const tr=document.createElement("tr");
      const comment=nemComments[e+"|"+m.modname]||"";
      // Buscar link del mod en la database
      const link=modLinks[m.modname]||"";
      const linkHtml=link?`<a href="${escapeHtml(link)}" target="_blank" rel="noopener" class="mod-link">${I18n.t("modlist.open_link")}</a>`:"";
      tr.innerHTML=`<td><input type="checkbox" ${es.has(m.modname)?"checked":""}></td><td>${escapeHtml(m.modname)}</td><td><code>${escapeHtml(m.folder)}</code></td><td><input type="text" class="nem-comment-input" data-engine="${escapeHtml(e)}" data-modname="${escapeHtml(m.modname)}" value="${escapeHtml(comment)}" placeholder="${I18n.t("nemesis.col_comment")}"></td><td>${linkHtml}</td><td></td>`;
      tr.querySelector("input[type=checkbox]").addEventListener("change",ev=>this.toggleMod(e,m.modname,ev.target.checked));
      const commentInput=tr.querySelector(".nem-comment-input");
      commentInput.addEventListener("input",ev=>this.setNemComment(e,m.modname,ev.target.value));
      commentInput.addEventListener("blur",()=>this.saveNemComments());
      tb.appendChild(tr);
    }
    const mm=st.manual||[];
    for(let i=0;i<mm.length;i++){
      const m=mm[i];
      const tr=document.createElement("tr");tr.className="manual-row";
      // Para manuales: si hay link, mostrar clickable; sino, input editable
      let linkHtml="";
      if(m.link){
        linkHtml=`<a href="${escapeHtml(m.link)}" target="_blank" rel="noopener" class="mod-link">${I18n.t("modlist.open_link")}</a>`;
      }
      // Si es custom y no hay link, mostrar input editable
      const linkCell=(e==="custom"&&!m.link)
        ?`<input type="text" data-field="link" value="${escapeHtml(m.link||"")}" placeholder="https://...">`
        :linkHtml;
      tr.innerHTML=`<td><input type="checkbox" ${m.enabled?"checked":""}></td>
        <td><input type="text" data-field="modname" value="${escapeHtml(m.modname||"")}" placeholder="${I18n.t("nemesis.col_mod")}"></td>
        <td><input type="text" data-field="folder" value="${escapeHtml(m.folder||"")}" placeholder="${I18n.t("nemesis.col_folder")}"></td>
        <td><input type="text" data-field="comment" value="${escapeHtml(m.comment||"")}" placeholder="${I18n.t("nemesis.col_comment")}"></td>
        <td>${linkCell}</td>
        <td><button class="btn-delete-manual" title="${I18n.t("nemesis.delete_row")}">&times;</button></td>`;
      tr.querySelector("input[type=checkbox]").addEventListener("change",ev=>{mm[i].enabled=ev.target.checked;this.localState[e].manual=mm;this.persist();});
      tr.querySelectorAll("input[type=text]").forEach(inp=>{inp.addEventListener("input",ev=>{mm[i][ev.target.dataset.field]=ev.target.value;this.localState[e].manual=mm;});inp.addEventListener("blur",()=>this.persist());});
      tr.querySelector(".btn-delete-manual").addEventListener("click",()=>{mm.splice(i,1);this.localState[e].manual=mm;this.persist();this.render();});
      tb.appendChild(tr);
    }
    if(!det.length&&!mm.length){const tr=document.createElement("tr");tr.innerHTML=`<td colspan="6" style="text-align:center;color:var(--text-muted)">${I18n.t("nemesis.no_mods_detected")}</td>`;tb.appendChild(tr);}
    this.renderImages();
  },
  toggleMod(e,n,en){const st=this.localState[e]||{enabled:[],disabled:[]};st.enabled=st.enabled||[];st.disabled=st.disabled||[];if(en){if(!st.enabled.includes(n))st.enabled.push(n);st.disabled=st.disabled.filter(x=>x!==n);}else{if(!st.disabled.includes(n))st.disabled.push(n);st.enabled=st.enabled.filter(x=>x!==n);}this.localState[e]=st;this.persist();},
  async persist(){try{await Api.saveNemesis({engines:this.localState,images:this.data.stored.images||[]});}catch(e){console.error(e);}},
  loadNemComments(){try{const r=localStorage.getItem("mlm_nem_comments");return r?JSON.parse(r):{};}catch(e){return {};}},
  setNemComment(engine,modname,comment){
    const comments=this.loadNemComments();
    const key=engine+"|"+modname;
    if(comment){comments[key]=comment;}else{delete comments[key];}
    // No guardar inmediatamente, se guarda en blur
    this._nemCommentsCache=comments;
  },
  saveNemComments(){
    if(this._nemCommentsCache){
      try{localStorage.setItem("mlm_nem_comments",JSON.stringify(this._nemCommentsCache));}catch(e){}
    }
  },
  async renderImages(){
    const w=document.getElementById("nemesis-images");w.innerHTML="";
    const imgs=this.data.images||[];
    if(!imgs.length){w.innerHTML=`<p style="color:var(--text-muted);grid-column:1/-1">${I18n.t("nemesis.no_images")}</p>`;return;}
    for(const img of imgs){
      const c=document.createElement("div");c.className="nem-image-card";
      c.innerHTML=`<img src="/api/nemesis/image/${encodeURIComponent(img.filename)}" alt="${escapeHtml(img.filename)}"><div class="image-actions"><span>${escapeHtml(img.filename)} (${formatBytes(img.size)})</span><button class="btn-delete-manual">&times;</button></div>`;
      c.querySelector("button").addEventListener("click",async()=>{if(!confirm(I18n.t("nemesis.confirm_delete_image")))return;try{await Api.deleteNemesisImage(img.filename);showToast(I18n.t("nemesis.image_deleted"),"success");await this.refresh();}catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}});
      w.appendChild(c);
    }
  },
  async uploadImage(){
    const i=document.getElementById("nem-image-input");
    if(!i.files||!i.files.length){showToast(I18n.t("nemesis.select_image"),"warning");return;}
    const f=i.files[0];
    try{const b=await fileToBase64(f);await Api.uploadNemesisImage(f.name,b);showToast(I18n.t("nemesis.image_uploaded"),"success");i.value="";await this.refresh();}catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
  },
  async saveSettings(){const t=document.getElementById("nem-show-table").checked;const i=document.getElementById("nem-show-image").checked;try{await Api.saveSettings({nemesis:{showTable:t,showImage:i}});}catch(e){console.error(e);}},
};
window.NemesisTab=NemesisTab;

// ==================== deleted.js ====================
const DeletedTab={
  data:null,search:"",filterSep:"",filterType:"",lastState:null,_loaded:false,
  init(){
    document.getElementById("btn-deleted-refresh").addEventListener("click",()=>{this._loaded=false;this.refresh();});
    document.getElementById("deleted-search").addEventListener("input",debounce(e=>{this.search=e.target.value.toLowerCase();this.render();},200));
    document.getElementById("deleted-filter-sep").addEventListener("change",e=>{this.filterSep=e.target.value;this.render();});
    document.getElementById("deleted-filter-type").addEventListener("change",e=>{this.filterType=e.target.value;this.render();});
    document.getElementById("btn-forget-all").addEventListener("click",()=>this.forgetAll());
    document.addEventListener("i18n:changed",()=>{if(this.data)this.render();});
  },
  async refresh(){
    // Si ya tenemos datos cargados, no recargar — solo re-renderizar
    // (el boton Actualizar fuerza recarga via _loaded=false)
    if(this._loaded&&this.data){
      this.render();
      return;
    }
    const btn=document.getElementById("btn-deleted-refresh");
    const oldText=btn.textContent;
    btn.textContent=I18n.t("deleted.scanning");
    btn.disabled=true;
    const tb=document.getElementById("deleted-tbody");
    tb.innerHTML=`<tr><td colspan="9" style="text-align:center;color:var(--accent);padding:30px;">${I18n.t("deleted.scanning")}</td></tr>`;
    try{
      const s=await Api.getState();
      this.lastState=s;
      // Aplanar la lista de mods eliminados, etiquetando cada uno con su separador
      const deletedMods=[];
      for(const sec of s.sections){
        const sepName=sec.separator?(sec.separator.display_name||sec.separator.name):"";
        const sepKey=sec.separator?sec.separator.name:"";
        for(const m of sec.mods){
          if(m.missing||m.deleted_from_disk){
            deletedMods.push({...m,_sepName:sepName,_sepKey:sepKey});
          }
        }
      }
      this.data=deletedMods;
      this._loaded=true;
      this.populateSepFilter();
      this.render();
    }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
    btn.textContent=oldText;
    btn.disabled=false;
  },
  populateSepFilter(){
    const sel=document.getElementById("deleted-filter-sep");
    const cur=sel.value;
    const set=new Set();
    for(const m of (this.data||[])){if(m._sepName)set.add(m._sepName);}
    sel.innerHTML=`<option value="">${I18n.t("deleted.filter_all_sep")}</option>`;
    for(const s of Array.from(set).sort()){const o=document.createElement("option");o.value=s;o.textContent=s;sel.appendChild(o);}
    sel.value=cur;
  },
  render(){
    if(!this.data){
      const tb=document.getElementById("deleted-tbody");
      tb.innerHTML=`<tr><td colspan="9" style="text-align:center;color:var(--text-muted);padding:20px;">${I18n.t("deleted.none")}</td></tr>`;
      return;
    }
    // Estadisticas
    const total=this.data.length;
    const marked=this.data.filter(m=>m.deleted_from_disk).length;
    const missing=this.data.filter(m=>!m.deleted_from_disk&&m.missing).length;
    const inSep=this.data.filter(m=>m._sepName).length;
    const noSep=total-inSep;
    document.getElementById("stat-deleted-total").textContent=total;
    document.getElementById("stat-deleted-marked").textContent=marked;
    document.getElementById("stat-deleted-missing").textContent=missing;
    document.getElementById("stat-deleted-in-sep").textContent=inSep;
    document.getElementById("stat-deleted-no-sep").textContent=noSep;
    // Filtrar
    let mods=this.data.slice();
    if(this.filterSep){mods=mods.filter(m=>m._sepName===this.filterSep);}
    if(this.filterType==="marked"){mods=mods.filter(m=>m.deleted_from_disk);}
    else if(this.filterType==="missing"){mods=mods.filter(m=>!m.deleted_from_disk&&m.missing);}
    if(this.search){
      const q=this.search;
      mods=mods.filter(m=>(m.name+" "+(m.display_name||"")+" "+(m.category||"")+" "+(m.comment||"")+" "+(m.comment2||"")).toLowerCase().includes(q));
    }
    // Renderizar tabla
    const tb=document.getElementById("deleted-tbody");
    tb.innerHTML="";
    if(!mods.length){
      tb.innerHTML=`<tr><td colspan="9" style="text-align:center;color:var(--text-muted);padding:20px;">${I18n.t("deleted.none_filtered")}</td></tr>`;
      return;
    }
    for(const m of mods){
      const tr=document.createElement("tr");
      tr.className="mod-row missing";
      tr.dataset.modname=m.name;
      const cat=m.category_override||m.category||"";
      const badge=m.deleted_from_disk
        ?`<span class="badge badge-deleted">${I18n.t("modlist.badge_deleted")}</span>`
        :`<span class="badge badge-folder-missing">${I18n.t("deleted.badge_folder_missing")}</span>`;
      const reason=m.deleted_from_disk
        ?`<span style="color:var(--red);font-size:11px;">${I18n.t("deleted.reason_marked")}</span>`
        :`<span style="color:var(--orange);font-size:11px;">${I18n.t("deleted.reason_missing")}</span>`;
      const orderText=m.order_number!=null?m.order_number:"—";
      const sepText=m._sepName?escapeHtml(m._sepName):`<span style="color:var(--text-muted);">—</span>`;
      tr.innerHTML=`
        <td class="col-status"><button type="button" class="btn-forget-mod" data-modname="${escapeHtml(m.name)}" title="${I18n.t("deleted.forget_row")}">&times;</button></td>
        <td class="col-priority"><span>${orderText}</span></td>
        <td class="col-name">${escapeHtml(m.display_name||m.name)}${badge}</td>
        <td class="col-category">${escapeHtml(cat)}</td>
        <td class="col-version">${escapeHtml(m.version||"")}</td>
        <td class="col-comment">${escapeHtml(m.comment||"")}</td>
        <td class="col-comment2">${escapeHtml(m.comment2||"")}</td>
        <td>${sepText}</td>
        <td>${reason}</td>`;
      // Evento del boton olvidar
      const fbtn=tr.querySelector(".btn-forget-mod");
      fbtn.addEventListener("click",async(e)=>{
        e.stopPropagation();
        await this.forgetOne(m.name);
      });
      tb.appendChild(tr);
    }
  },
  async forgetOne(modname){
    if(!confirm(I18n.t("deleted.confirm_forget_one")))return;
    try{
      await Api.forgetMod(modname);
      showToast(I18n.t("deleted.forgotten_one"),"success");
      this._loaded=false;  // invalidar cache para recargar
      await this.refresh();
      // Tambien refrescar la lista principal
      await ModlistTab.refresh();
    }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
  },
  async forgetAll(){
    if(!this.data||!this.data.length){
      showToast(I18n.t("deleted.none_to_forget"),"info");
      return;
    }
    // Aplicar los mismos filtros que la vista actual
    let mods=this.data.slice();
    if(this.filterSep){mods=mods.filter(m=>m._sepName===this.filterSep);}
    if(this.filterType==="marked"){mods=mods.filter(m=>m.deleted_from_disk);}
    else if(this.filterType==="missing"){mods=mods.filter(m=>!m.deleted_from_disk&&m.missing);}
    if(this.search){
      const q=this.search;
      mods=mods.filter(m=>(m.name+" "+(m.display_name||"")+" "+(m.category||"")+" "+(m.comment||"")+" "+(m.comment2||"")).toLowerCase().includes(q));
    }
    if(!mods.length){
      showToast(I18n.t("deleted.none_to_forget"),"info");
      return;
    }
    const names=mods.map(m=>m.name);
    const msg=I18n.t("deleted.confirm_forget_all").replace("{count}",names.length);
    if(!confirm(msg))return;
    const btn=document.getElementById("btn-forget-all");
    const oldText=btn.textContent;
    btn.textContent=I18n.t("deleted.forgetting");
    btn.disabled=true;
    try{
      const r=await Api.forgetAllMods(names);
      const forgotten=r.forgotten||0;
      const notFound=(r.not_found||[]).length;
      let toastMsg=I18n.t("deleted.forgotten_all").replace("{count}",forgotten);
      if(notFound>0)toastMsg+=" ("+notFound+" "+I18n.t("deleted.not_found")+")";
      showToast(toastMsg,"success");
      this._loaded=false;  // invalidar cache para recargar
      await this.refresh();
      await ModlistTab.refresh();
    }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
    btn.textContent=oldText;
    btn.disabled=false;
  },
};
window.DeletedTab=DeletedTab;

// ==================== versions.js ====================
const VersionsTab={
  data:null,search:"",filterSep:"",filterType:"",lastState:null,
  activeSubtab:"mods",
  customData:null,customSearch:"",
  backupsData:null,
  init(){
    // Sub-tab switching
    document.querySelectorAll("#versions-subtabs .nem-tab").forEach(btn=>{
      btn.addEventListener("click",()=>this.switchSubtab(btn.dataset.vsubtab));
    });
    // Mods sub-tab
    document.getElementById("btn-versions-refresh").addEventListener("click",()=>this.refresh());
    document.getElementById("versions-search").addEventListener("input",debounce(e=>{this.search=e.target.value.toLowerCase();this.render();},200));
    document.getElementById("versions-filter-sep").addEventListener("change",e=>{this.filterSep=e.target.value;this.render();});
    document.getElementById("versions-filter-type").addEventListener("change",e=>{this.filterType=e.target.value;this.render();});
    // Custom sub-tab
    document.getElementById("btn-cv-add").addEventListener("click",()=>this.addCustomEntry());
    document.getElementById("btn-cv-refresh").addEventListener("click",()=>this.refreshCustom());
    document.getElementById("cv-search").addEventListener("input",debounce(e=>{this.customSearch=e.target.value.toLowerCase();this.renderCustom();},200));
    // Live preview of generated link
    ["cv-mod-id","cv-file-id"].forEach(id=>{
      document.getElementById(id).addEventListener("input",()=>this.updateCvPreview());
    });
    // Backups sub-tab
    document.getElementById("btn-vb-create-mods").addEventListener("click",()=>this.createBackup("mods"));
    document.getElementById("btn-vb-create-custom").addEventListener("click",()=>this.createBackup("custom"));
    document.getElementById("btn-vb-refresh").addEventListener("click",()=>this.refreshBackups());
    document.addEventListener("i18n:changed",()=>{if(this.data)this.render();});
    // Updated sub-tab (delegado al modulo VersionsUpdatedTab)
    if(window.VersionsUpdatedTab&&VersionsUpdatedTab.init)VersionsUpdatedTab.init();
  },
  switchSubtab(name){
    this.activeSubtab=name;
    document.querySelectorAll("#versions-subtabs .nem-tab").forEach(b=>b.classList.toggle("active",b.dataset.vsubtab===name));
    document.querySelectorAll(".versions-subpanel").forEach(p=>p.style.display="none");
    const panel=document.getElementById("vsub-"+name);
    if(panel)panel.style.display="";
    if(name==="mods"&&!this.data)this.refresh();
    if(name==="custom"&&!this.customData)this.refreshCustom();
    if(name==="backups")this.refreshBackups();
    if(name==="updated"&&window.VersionsUpdatedTab&&VersionsUpdatedTab.refresh)VersionsUpdatedTab.refresh();
  },
  async refresh(){
    const btn=document.getElementById("btn-versions-refresh");
    const oldText=btn.textContent;
    btn.textContent=I18n.t("versions.loading");
    btn.disabled=true;
    const tb=document.getElementById("versions-tbody");
    tb.innerHTML=`<tr><td colspan="9" style="text-align:center;color:var(--accent);padding:30px;">${I18n.t("versions.loading")}</td></tr>`;
    try{
      const s=await Api.getState();
      this.lastState=s;
      // Cargar comentarios de version (separados de los de MO2)
      this.versionComments=await Api.getVersionComments();
      const versionMods=[];
      for(const sec of s.sections){
        const sepName=sec.separator?(sec.separator.display_name||sec.separator.name):"";
        for(const m of sec.mods){
          if(m.is_separator)continue;
          if(m.deleted_from_disk)continue;
          versionMods.push({...m,_sepName:sepName});
        }
      }
      this.data=versionMods;
      this.populateSepFilter();
      this.render();
    }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
    btn.textContent=oldText;
    btn.disabled=false;
  },
  populateSepFilter(){
    const sel=document.getElementById("versions-filter-sep");
    const cur=sel.value;
    const set=new Set();
    for(const m of (this.data||[])){if(m._sepName)set.add(m._sepName);}
    sel.innerHTML=`<option value="">${I18n.t("versions.filter_all_sep")}</option>`;
    for(const s of Array.from(set).sort()){const o=document.createElement("option");o.value=s;o.textContent=s;sel.appendChild(o);}
    sel.value=cur;
  },
  render(){
    if(!this.data){
      const tb=document.getElementById("versions-tbody");
      tb.innerHTML=`<tr><td colspan="10" style="text-align:center;color:var(--text-muted);padding:20px;">${I18n.t("versions.none")}</td></tr>`;
      return;
    }
    const total=this.data.length;
    const withLink=this.data.filter(m=>m.version_links&&m.version_links.length>0).length;
    const withoutLink=total-withLink;
    const withNexus=this.data.filter(m=>m.nexus_id&&m.nexus_id!=="0").length;
    const multi=this.data.filter(m=>m.file_ids&&m.file_ids.length>1).length;
    document.getElementById("stat-versions-total").textContent=total;
    document.getElementById("stat-versions-with-link").textContent=withLink;
    document.getElementById("stat-versions-without-link").textContent=withoutLink;
    document.getElementById("stat-versions-with-nexus").textContent=withNexus;
    document.getElementById("stat-versions-multi").textContent=multi;
    let mods=this.data.slice();
    if(this.filterSep){mods=mods.filter(m=>m._sepName===this.filterSep);}
    if(this.filterType==="with_link"){mods=mods.filter(m=>m.version_links&&m.version_links.length>0);}
    else if(this.filterType==="without_link"){mods=mods.filter(m=>!m.version_links||m.version_links.length===0);}
    else if(this.filterType==="multi"){mods=mods.filter(m=>m.file_ids&&m.file_ids.length>1);}
    if(this.search){
      const q=this.search;
      mods=mods.filter(m=>(m.name+" "+(m.display_name||"")+" "+(m.nexus_id||"")+" "+(m.version||"")+" "+(m.file_ids||[]).join(" ")).toLowerCase().includes(q));
    }
    const tb=document.getElementById("versions-tbody");
    tb.innerHTML="";
    if(!mods.length){
      tb.innerHTML=`<tr><td colspan="10" style="text-align:center;color:var(--text-muted);padding:20px;">${I18n.t("versions.none_filtered")}</td></tr>`;
      return;
    }
    const vComments=this.versionComments||{};
    const CHUNK_SIZE=800;
    const renderChunk=(start)=>{
      const end=Math.min(start+CHUNK_SIZE,mods.length);
      const parts=[];
      for(let i=start;i<end;i++){
        const m=mods[i];
        const statusChar=m.active?"X":"O";
        const statusClass=m.active?"status-on":"status-off";
        const nexusId=m.nexus_id&&m.nexus_id!=="0"?escapeHtml(m.nexus_id):`<span style="color:var(--text-muted);">—</span>`;
        const fileIds=m.file_ids&&m.file_ids.length>0
          ?m.file_ids.map(fid=>escapeHtml(fid)).join(", ")
          :`<span style="color:var(--text-muted);">—</span>`;
        const versionText=m.version?escapeHtml(m.version):`<span style="color:var(--text-muted);">—</span>`;
        // Link del mod (pagina general del mod en Nexus, no la version especifica)
        let modLinkHtml="";
        if(m.link){
          modLinkHtml=`<a href="${escapeHtml(m.link)}" target="_blank" rel="noopener" class="mod-link">${I18n.t("versions.open_link")}</a>`;
        }else if(m.nexus_id&&m.nexus_id!=="0"){
          modLinkHtml=`<a href="https://www.nexusmods.com/skyrimspecialedition/mods/${escapeHtml(m.nexus_id)}" target="_blank" rel="noopener" class="mod-link">${I18n.t("versions.open_link")}</a>`;
        }else{
          modLinkHtml=`<span style="color:var(--text-muted);">—</span>`;
        }
        let versionLinkHtml="";
        if(m.version_links&&m.version_links.length>0){
          if(m.version_links.length===1){
            versionLinkHtml=`<a href="${escapeHtml(m.version_links[0])}" target="_blank" rel="noopener" class="mod-link">${I18n.t("versions.open_link")}</a>`;
          }else{
            versionLinkHtml=m.version_links.map((vl,idx)=>`<a href="${escapeHtml(vl)}" target="_blank" rel="noopener" class="mod-link" style="display:inline-block;margin:1px 4px;">[${escapeHtml(m.file_ids[idx])}]</a>`).join("");
          }
        }else{
          versionLinkHtml=`<span style="color:var(--text-muted);">—</span>`;
        }
        const sepText=m._sepName?escapeHtml(m._sepName):`<span style="color:var(--text-muted);">—</span>`;
        const vc=vComments[m.name]||"";
        const commentInner=vc?escapeHtml(vc):`<span style="color:var(--text-muted);">—</span>`;
        const commentCell=`<td class="col-comment editable-comment" data-modname="${escapeHtml(m.name)}" title="${I18n.t("versions.comment_placeholder")}" style="cursor:text;">${commentInner}</td>`;
        const copyBtn=`<button type="button" class="btn btn-sm btn-primary cv-copy-btn" data-modname="${escapeHtml(m.name)}" title="${I18n.t("versions.copy_to_custom_title")}" style="padding:2px 8px;font-size:11px;">↗</button>`;
        parts.push(`<tr class="mod-row"><td class="col-status"><span class="${statusClass}">${statusChar}</span></td><td class="col-name">${escapeHtml(m.display_name||m.name)}</td><td style="font-family:monospace;font-size:12px;">${nexusId}</td><td style="font-family:monospace;font-size:12px;">${fileIds}</td><td class="col-version">${versionText}</td><td class="col-link">${modLinkHtml}</td><td>${versionLinkHtml}</td><td>${sepText}</td>${commentCell}<td style="text-align:center;">${copyBtn}</td></tr>`);
      }
      if(start===0){tb.innerHTML=parts.join("");}else{tb.insertAdjacentHTML("beforeend",parts.join(""))}
      if(end<mods.length){requestAnimationFrame(()=>renderChunk(end));}
    };
    renderChunk(0);
    // Event delegation para comentarios editables y boton copiar
    if(!this._modsDelegationInit){
      this._modsDelegationInit=true;
      tb.addEventListener("dblclick",(e)=>{
        const td=e.target.closest(".editable-comment");
        if(td)this.editVersionComment(td);
      });
      tb.addEventListener("click",(e)=>{
        if(e.target.classList.contains("cv-copy-btn")){
          this.copyToCustom(e.target.dataset.modname);
        }
      });
    }
  },
  editVersionComment(td){
    const modName=td.dataset.modname;
    const oldVal=this.versionComments[modName]||"";
    const input=document.createElement("input");
    input.type="text";
    input.value=oldVal;
    input.style.cssText="width:100%;box-sizing:border-box;background:var(--bg);border:1px solid var(--accent);color:var(--text);border-radius:3px;padding:2px 4px;font-size:12px;";
    td.innerHTML="";
    td.appendChild(input);
    input.focus();
    input.select();
    let saved=false;
    const save=async()=>{
      if(saved)return;
      saved=true;
      const newVal=input.value.trim();
      try{
        await Api.saveVersionComment(modName,newVal);
        this.versionComments[modName]=newVal;
        showToast(I18n.t("versions.comment_saved"),"success");
      }catch(e){showToast(I18n.t("versions.comment_save_error"),"error");}
      this.render();
    };
    input.addEventListener("blur",save);
    input.addEventListener("keydown",(e)=>{
      if(e.key==="Enter"){e.preventDefault();input.blur();}
      if(e.key==="Escape"){saved=true;this.render();}
    });
  },
  async copyToCustom(modName){
    if(!this.lastState)return;
    const m=this.lastState.mods.find(x=>x.name===modName);
    if(!m){showToast(I18n.t("topbar.error")+": mod not found","error");return;}
    const modId=m.nexus_id&&m.nexus_id!=="0"?m.nexus_id:"";
    const fileIds=m.file_ids||[];
    const fileId=fileIds.length>0?fileIds[0]:"";
    const version=m.version||"";
    const vc=this.versionComments[modName]||"";
    try{
      await Api.addCustomVersion({
        mod_name:m.display_name||m.name,
        mod_id:modId,
        file_id:fileId,
        version:version,
        comment:vc
      });
      if(!fileId){
        showToast(I18n.t("versions.copy_no_fileid"),"info");
      }else{
        showToast(I18n.t("versions.copied_ok"),"success");
      }
    }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
  },
  // === Custom sub-tab ===
  updateCvPreview(){
    const modId=document.getElementById("cv-mod-id").value.trim();
    const fileId=document.getElementById("cv-file-id").value.trim();
    const preview=document.getElementById("cv-preview");
    if(modId&&fileId){
      preview.innerHTML=`<span style="color:var(--green);">URL: </span><code style="font-size:11px;">https://www.nexusmods.com/skyrimspecialedition/mods/${escapeHtml(modId)}?tab=files&file_id=${escapeHtml(fileId)}</code>`;
    }else{
      preview.textContent="";
    }
  },
  async addCustomEntry(){
    const modName=document.getElementById("cv-mod-name").value.trim();
    const modId=document.getElementById("cv-mod-id").value.trim();
    const fileId=document.getElementById("cv-file-id").value.trim();
    const version=document.getElementById("cv-version").value.trim();
    const comment=document.getElementById("cv-comment").value.trim();
    if(!modName||!modId||!fileId){
      showToast(I18n.t("versions.error_fields_required"),"warning");
      return;
    }
    try{
      await Api.addCustomVersion({mod_name:modName,mod_id:modId,file_id:fileId,version:version,comment:comment});
      showToast(I18n.t("versions.entry_added"),"success");
      document.getElementById("cv-mod-name").value="";
      document.getElementById("cv-mod-id").value="";
      document.getElementById("cv-file-id").value="";
      document.getElementById("cv-version").value="";
      document.getElementById("cv-comment").value="";
      document.getElementById("cv-preview").textContent="";
      await this.refreshCustom();
    }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
  },
  async refreshCustom(){
    const btn=document.getElementById("btn-cv-refresh");
    const oldText=btn.textContent;
    btn.textContent=I18n.t("versions.loading");
    btn.disabled=true;
    try{
      this.customData=await Api.getCustomVersions();
      this.renderCustom();
    }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
    btn.textContent=oldText;
    btn.disabled=false;
  },
  renderCustom(){
    if(!this.customData){
      const tb=document.getElementById("custom-versions-tbody");
      tb.innerHTML=`<tr><td colspan="7" style="text-align:center;color:var(--text-muted);padding:20px;">${I18n.t("versions.none")}</td></tr>`;
      return;
    }
    document.getElementById("stat-custom-total").textContent=this.customData.length;
    let entries=this.customData;
    if(this.customSearch){
      const q=this.customSearch;
      entries=entries.filter(e=>(e.mod_name+" "+e.mod_id+" "+e.file_id+" "+e.version+" "+e.comment).toLowerCase().includes(q));
    }
    const tb=document.getElementById("custom-versions-tbody");
    tb.innerHTML="";
    if(!entries.length){
      tb.innerHTML=`<tr><td colspan="7" style="text-align:center;color:var(--text-muted);padding:20px;">${I18n.t("versions.none_filtered")}</td></tr>`;
      return;
    }
    entries.forEach((e,idx)=>{
      const tr=document.createElement("tr");
      tr.className="mod-row";
      const linkHtml=e.link?`<a href="${escapeHtml(e.link)}" target="_blank" rel="noopener" class="mod-link">${I18n.t("versions.open_link")}</a>`:"—";
      // File ID editable (toda la celda es clickable)
      const fileIdInner=e.file_id?escapeHtml(e.file_id):`<span style="color:var(--text-muted);">—</span>`;
      const fileIdCell=`<td class="editable-fileid" data-idx="${idx}" title="${I18n.t("versions.comment_placeholder")}" style="font-family:monospace;font-size:12px;cursor:text;">${fileIdInner}</td>`;
      // Comentario editable (toda la celda es clickable)
      const commentInner=e.comment?escapeHtml(e.comment):`<span style="color:var(--text-muted);">—</span>`;
      const commentCell=`<td class="col-comment editable-cvcomment" data-idx="${idx}" title="${I18n.t("versions.comment_placeholder")}" style="cursor:text;">${commentInner}</td>`;
      tr.innerHTML=`<td class="col-name">${escapeHtml(e.mod_name||"")}</td><td style="font-family:monospace;font-size:12px;">${escapeHtml(e.mod_id||"")}</td>${fileIdCell}<td class="col-version">${escapeHtml(e.version||"")}</td><td>${linkHtml}</td>${commentCell}<td class="col-status"><button type="button" class="btn-forget-mod" data-idx="${idx}" title="${I18n.t("versions.delete_entry")}">&times;</button></td>`;
      tr.querySelector(".btn-forget-mod").addEventListener("click",async()=>{
        if(!confirm(I18n.t("versions.confirm_delete_entry")))return;
        try{
          await Api.deleteCustomVersion(idx);
          showToast(I18n.t("versions.entry_deleted"),"success");
          await this.refreshCustom();
        }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
      });
      tb.appendChild(tr);
    });
    // Event delegation para celdas editables (comentario y file_id)
    if(!this._customDelegationInit){
      this._customDelegationInit=true;
      tb.addEventListener("dblclick",(e)=>{
        const td=e.target.closest(".editable-cvcomment");
        if(td){this.editCustomCell(td,"comment");return;}
        const tdFid=e.target.closest(".editable-fileid");
        if(tdFid){this.editCustomCell(tdFid,"file_id");}
      });
    }
  },
  editCustomCell(td,field){
    const idx=parseInt(td.dataset.idx);
    const oldVal=this.customData[idx]?.[field]||"";
    const input=document.createElement("input");
    input.type=field==="file_id"?"number":"text";
    input.value=oldVal;
    input.style.cssText="width:100%;box-sizing:border-box;background:var(--bg);border:1px solid var(--accent);color:var(--text);border-radius:3px;padding:2px 4px;font-size:12px;";
    if(field==="file_id")input.style.fontFamily="monospace";
    td.innerHTML="";
    td.appendChild(input);
    input.focus();
    input.select();
    let saved=false;
    const save=async()=>{
      if(saved)return;
      saved=true;
      const newVal=input.value.trim();
      try{
        const payload={};
        payload[field]=newVal;
        await Api.updateCustomVersion(idx,payload);
        if(this.customData[idx])this.customData[idx][field]=newVal;
        // Si se actualizo file_id, regenerar el link
        if(field==="file_id"&&this.customData[idx]){
          const modId=this.customData[idx].mod_id||"";
          if(modId&&newVal){
            this.customData[idx].link=`https://www.nexusmods.com/skyrimspecialedition/mods/${modId}?tab=files&file_id=${newVal}`;
          }else{
            this.customData[idx].link="";
          }
        }
        showToast(I18n.t("versions.comment_saved"),"success");
      }catch(e){showToast(I18n.t("versions.comment_save_error"),"error");}
      this.renderCustom();
    };
    input.addEventListener("blur",save);
    input.addEventListener("keydown",(e)=>{
      if(e.key==="Enter"){e.preventDefault();input.blur();}
      if(e.key==="Escape"){saved=true;this.renderCustom();}
    });
  },
  // === Backups sub-tab ===
  async refreshBackups(){
    const btn=document.getElementById("btn-vb-refresh");
    const oldText=btn.textContent;
    btn.textContent=I18n.t("versions.loading");
    btn.disabled=true;
    try{
      this.backupsData=await Api.listVersionBackups();
      this.renderBackups();
    }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
    btn.textContent=oldText;
    btn.disabled=false;
  },
  renderBackups(){
    const tb=document.getElementById("version-backups-tbody");
    tb.innerHTML="";
    if(!this.backupsData||!this.backupsData.length){
      tb.innerHTML=`<tr><td colspan="5" style="text-align:center;color:var(--text-muted);padding:20px;">${I18n.t("versions.no_backups")}</td></tr>`;
      return;
    }
    for(const b of this.backupsData){
      const tr=document.createElement("tr");
      const typeLabel=b.type==="mods"?"Mods":b.type==="custom"?"Personalizada":b.type;
      const typeColor=b.type==="mods"?"var(--blue)":"var(--purple)";
      tr.innerHTML=`<td>${escapeHtml(b.label||b.filename)}</td><td style="color:${typeColor};font-weight:600;">${typeLabel}</td><td style="text-align:center;">${b.entries}</td><td style="font-size:12px;color:var(--text-dim);">${escapeHtml(b.created_at||"")}</td><td></td>`;
      const actionsTd=tr.querySelector("td:last-child");
      const btnView=document.createElement("button");
      btnView.type="button";
      btnView.className="btn btn-sm btn-primary";
      btnView.style.marginRight="4px";
      btnView.textContent=I18n.t("versions.btn_view");
      btnView.addEventListener("click",()=>this.viewBackup(b.filename));
      const btnRestore=document.createElement("button");
      btnRestore.type="button";
      btnRestore.className="btn btn-sm";
      btnRestore.style.marginRight="4px";
      btnRestore.textContent=I18n.t("versions.btn_restore");
      btnRestore.disabled=b.type!=="custom";
      btnRestore.title=b.type!=="custom"?I18n.t("versions.restore_custom_only"):"";
      btnRestore.addEventListener("click",()=>this.restoreBackup(b.filename));
      const btnDelete=document.createElement("button");
      btnDelete.type="button";
      btnDelete.className="btn btn-sm btn-danger";
      btnDelete.textContent="×";
      btnDelete.addEventListener("click",()=>this.deleteBackup(b.filename));
      actionsTd.appendChild(btnView);
      actionsTd.appendChild(btnRestore);
      actionsTd.appendChild(btnDelete);
      tb.appendChild(tr);
    }
  },
  async createBackup(type){
    try{
      const r=await Api.createVersionBackup(type,"");
      showToast(I18n.t("versions.backup_created").replace("{count}",r.entries)+" ("+type+")","success");
      await this.refreshBackups();
    }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
  },
  async viewBackup(filename){
    try{
      const data=await Api.getVersionBackup(filename);
      // Mostrar en una ventana modal simple
      const entries=data.entries||[];
      const win=window.open("","_blank","width=900,height=600");
      if(!win){showToast(I18n.t("versions.popup_blocked"),"error");return;}
      const typeLabel=data.type==="mods"?"Mods":data.type==="custom"?"Custom":"Unknown";
      let html=`<!DOCTYPE html><html><head><meta charset="utf-8"><title>Backup: ${escapeHtml(filename)}</title><style>body{font-family:monospace;background:#1a1a2e;color:#e0e0e0;padding:20px;}table{border-collapse:collapse;width:100%;font-size:13px;}th,td{border:1px solid #333;padding:6px 10px;text-align:left;}th{background:#16213e;}tr:nth-child(even){background:#1a1a2e;}tr:nth-child(odd){background:#16213e;}h2{color:#D9822B;}a{color:#D9822B;}</style></head><body>`;
      html+=`<h2>Backup: ${escapeHtml(filename)}</h2>`;
      html+=`<p>Type: ${typeLabel} | Entries: ${entries.length} | Date: ${escapeHtml(data.created_at||"")}</p>`;
      if(data.type==="mods"){
        html+="<table><tr><th>Name</th><th>Nexus ID</th><th>File IDs</th><th>Version</th><th>Links</th></tr>";
        for(const e of entries){
          const links=(e.version_links||[]).map(l=>`<a href="${escapeHtml(l)}" target="_blank">[${escapeHtml((e.file_ids||[])[0]||"")}]</a>`).join(" ");
          html+=`<tr><td>${escapeHtml(e.name||"")}</td><td>${escapeHtml(e.nexus_id||"")}</td><td>${escapeHtml((e.file_ids||[]).join(", "))}</td><td>${escapeHtml(e.version||"")}</td><td>${links}</td></tr>`;
        }
      }else{
        html+="<table><tr><th>Name</th><th>Mod ID</th><th>File ID</th><th>Version</th><th>Link</th><th>Comment</th></tr>";
        for(const e of entries){
          html+=`<tr><td>${escapeHtml(e.mod_name||"")}</td><td>${escapeHtml(e.mod_id||"")}</td><td>${escapeHtml(e.file_id||"")}</td><td>${escapeHtml(e.version||"")}</td><td>${e.link?`<a href="${escapeHtml(e.link)}" target="_blank">Open</a>`:""}</td><td>${escapeHtml(e.comment||"")}</td></tr>`;
        }
      }
      html+="</table></body></html>";
      win.document.write(html);
      win.document.close();
    }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
  },
  async restoreBackup(filename){
    if(!confirm(I18n.t("versions.confirm_restore")))return;
    try{
      await Api.restoreVersionBackup(filename);
      showToast(I18n.t("versions.restored_ok"),"success");
      await this.refreshCustom();
    }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
  },
  async deleteBackup(filename){
    if(!confirm(I18n.t("versions.confirm_delete_backup")))return;
    try{
      await Api.deleteVersionBackup(filename);
      showToast(I18n.t("versions.backup_deleted"),"success");
      await this.refreshBackups();
    }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
  },
};
window.VersionsTab=VersionsTab;

// ==================== versions_updated.js ====================
// Sub-pestaña "Actualizadas" dentro de la pestana Versions.
// Compara la DB actual contra un respaldo anterior (manual o auto-backup)
// y lista los mods cuya version ha cambiado.
const VersionsUpdatedTab={
  data:null,            // lista de mods con version cambiada (cacheada)
  backups:null,         // lista de respaldos disponibles para el dropdown
  filters:{search:"",separator:""},
  selectedBackup:"",
  _initDone:false,
  init(){
    if(this._initDone)return;
    this._initDone=true;
    const btn=document.getElementById("btn-updated-refresh");
    if(btn)btn.addEventListener("click",()=>this.refresh());
    const search=document.getElementById("updated-search");
    if(search)search.addEventListener("input",debounce(e=>{this.filters.search=e.target.value.toLowerCase();this.render();},200));
    const sepFilter=document.getElementById("updated-filter-sep");
    if(sepFilter)sepFilter.addEventListener("change",e=>{this.filters.separator=e.target.value;this.render();});
    const backupSel=document.getElementById("version-diff-backup");
    if(backupSel)backupSel.addEventListener("change",e=>{this.selectedBackup=e.target.value;this.refresh();});
    document.addEventListener("i18n:changed",()=>{if(this.data)this.render();if(this.backups)this.populateBackupDropdown();});
  },
  async refresh(){
    const btn=document.getElementById("btn-updated-refresh");
    const oldText=btn?btn.textContent:"";
    if(btn){btn.textContent=I18n.t("versions.loading");btn.disabled=true;}
    const tb=document.getElementById("updated-versions-tbody");
    if(tb&&this.selectedBackup){
      tb.innerHTML=`<tr><td colspan="8" style="text-align:center;color:var(--accent);padding:30px;">${I18n.t("versions.loading")}</td></tr>`;
    }
    try{
      const sel=document.getElementById("version-diff-backup");
      const curSel=sel?sel.value:this.selectedBackup;
      if(curSel){
        // getVersionDiff devuelve {updates:[...], backups:[...]}
        const r=await Api.getVersionDiff(curSel);
        this.data=r.updates||[];
        this.backups=r.backups||this.backups;
        this.selectedBackup=curSel;
        this.populateBackupDropdown();
        this.populateFilters();
        this.render();
      }else{
        // No hay respaldo seleccionado: cargar lista de respaldos y mostrar prompt
        if(!this.backups){
          this.backups=await Api.listModlistBackups();
        }
        this.data=null;
        this.populateBackupDropdown();
        this.render();
      }
    }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
    if(btn){btn.textContent=oldText;btn.disabled=false;}
  },
  populateBackupDropdown(){
    const sel=document.getElementById("version-diff-backup");
    if(!sel)return;
    const cur=this.selectedBackup||sel.value;
    sel.innerHTML=`<option value="">${I18n.t("versions.select_backup")}</option>`;
    if(this.backups&&this.backups.length){
      for(const b of this.backups){
        const o=document.createElement("option");
        o.value=b.filename||"";
        const isAuto=(b.filename||"").startsWith("auto_backup_");
        const tag=isAuto?` (${I18n.t("versions.auto_backup")})`:"";
        const dateStr=b.date||b.created_at||"";
        const count=b.entries!=null?b.entries:0;
        o.textContent=`${b.label||b.filename||""}${tag} — ${dateStr} (${count})`;
        sel.appendChild(o);
      }
    }
    // Mantener la seleccion actual si sigue presente
    let found=false;
    for(const opt of sel.options){if(opt.value===cur){found=true;break;}}
    sel.value=found?cur:"";
  },
  populateFilters(){
    const sel=document.getElementById("updated-filter-sep");
    if(!sel)return;
    const cur=this.filters.separator;
    const set=new Set();
    for(const m of (this.data||[])){if(m._sepName)set.add(m._sepName);}
    sel.innerHTML=`<option value="">${I18n.t("versions.filter_all_sep")}</option>`;
    for(const s of Array.from(set).sort()){
      const o=document.createElement("option");
      o.value=s;o.textContent=s;
      sel.appendChild(o);
    }
    sel.value=cur;
  },
  _renderLinkList(links,fileIds){
    if(links&&links.length>0){
      if(links.length===1){
        return `<a href="${escapeHtml(links[0])}" target="_blank" rel="noopener" class="mod-link">${I18n.t("versions.open_link")}</a>`;
      }
      return links.map((vl,idx)=>`<a href="${escapeHtml(vl)}" target="_blank" rel="noopener" class="mod-link" style="display:inline-block;margin:1px 4px;">[${escapeHtml((fileIds&&fileIds[idx])||"")}]</a>`).join("");
    }
    return `<span style="color:var(--text-muted);">—</span>`;
  },
  render(){
    const tb=document.getElementById("updated-versions-tbody");
    if(!tb)return;
    const totalEl=document.getElementById("stat-updated-total");
    if(totalEl)totalEl.textContent=(this.data||[]).length;
    const sel=document.getElementById("version-diff-backup");
    if(!sel||!sel.value){
      tb.innerHTML=`<tr><td colspan="8" style="text-align:center;color:var(--text-muted);padding:20px;">${I18n.t("versions.no_backup_selected")}</td></tr>`;
      return;
    }
    if(!this.data||!this.data.length){
      tb.innerHTML=`<tr><td colspan="8" style="text-align:center;color:var(--text-muted);padding:20px;">${I18n.t("versions.no_updates")}</td></tr>`;
      return;
    }
    let mods=this.data.slice();
    if(this.filters.separator){
      mods=mods.filter(m=>m._sepName===this.filters.separator);
    }
    if(this.filters.search){
      const q=this.filters.search;
      mods=mods.filter(m=>(m.name+" "+(m.display_name||"")+" "+(m.nexus_id||"")+" "+(m.current_version||"")+" "+(m.old_version||"")).toLowerCase().includes(q));
    }
    if(!mods.length){
      tb.innerHTML=`<tr><td colspan="8" style="text-align:center;color:var(--text-muted);padding:20px;">${I18n.t("versions.none_filtered")}</td></tr>`;
      return;
    }
    tb.innerHTML="";
    const CHUNK_SIZE=400;
    const renderChunk=(start)=>{
      const end=Math.min(start+CHUNK_SIZE,mods.length);
      const parts=[];
      for(let i=start;i<end;i++){
        const m=mods[i];
        if(m.is_separator){
          // Renderizar como separador (no como mod normal)
          const sepName=m.display_name||m.name||"";
          parts.push(`<tr class="sep-row" data-modname="${escapeHtml(m.name)}"><td colspan="8" style="font-weight:700;color:#ffffff;background:#1a5fb4;padding:10px 12px;border-top:2px solid #155099;border-bottom:2px solid #155099;font-size:13px;">${escapeHtml(sepName)}</td></tr>`);
          continue;
        }
        const statusChar=m.active?"X":"O";
        const statusClass=m.active?"status-on":"status-off";
        const name=m.display_name||m.name||"";
        const oldVersion=m.old_version?escapeHtml(m.old_version):`<span style="color:var(--text-muted);">—</span>`;
        const curVersion=m.current_version?escapeHtml(m.current_version):`<span style="color:var(--text-muted);">—</span>`;
        let modLinkHtml="";
        if(m.link){
          modLinkHtml=`<a href="${escapeHtml(m.link)}" target="_blank" rel="noopener" class="mod-link">${I18n.t("versions.open_link")}</a>`;
        }else if(m.nexus_id&&m.nexus_id!=="0"){
          modLinkHtml=`<a href="https://www.nexusmods.com/skyrimspecialedition/mods/${escapeHtml(m.nexus_id)}" target="_blank" rel="noopener" class="mod-link">${I18n.t("versions.open_link")}</a>`;
        }else{
          modLinkHtml=`<span style="color:var(--text-muted);">—</span>`;
        }
        const oldLinksHtml=this._renderLinkList(m.old_version_links,m.old_file_ids);
        const curLinksHtml=this._renderLinkList(m.current_version_links,m.current_file_ids);
        parts.push(`<tr class="mod-row"><td class="col-status"><span class="${statusClass}">${statusChar}</span></td><td class="col-priority">${escapeHtml(String(m.priority!=null?m.priority:""))}</td><td class="col-name">${escapeHtml(name)}</td><td class="col-version">${oldVersion}</td><td class="col-version">${curVersion}</td><td>${modLinkHtml}</td><td>${oldLinksHtml}</td><td>${curLinksHtml}</td></tr>`);
      }
      if(start===0){tb.innerHTML=parts.join("");}else{tb.insertAdjacentHTML("beforeend",parts.join(""))}
      if(end<mods.length){requestAnimationFrame(()=>renderChunk(end));}
    };
    renderChunk(0);
  },
};
window.VersionsUpdatedTab=VersionsUpdatedTab;

// ==================== plugins.js ====================
const PluginsTab={
  data:null,filter:"",sort:"name",search:"",_loaded:false,
  init(){
    document.getElementById("btn-plugins-refresh").addEventListener("click",()=>{this._loaded=false;this.refresh();});
    document.getElementById("plugins-search").addEventListener("input",debounce(e=>{this.search=e.target.value.toLowerCase();this.render();},200));
    document.getElementById("plugins-filter").addEventListener("change",e=>{this.filter=e.target.value;this.render();});
    document.getElementById("plugins-sort").addEventListener("change",e=>{this.sort=e.target.value;this.render();});
  },
  async refresh(){
    // Si ya tenemos datos cargados, no recargar — solo re-renderizar
    // (el boton Escanear fuerza recarga via _loaded=false)
    if(this._loaded&&this.data){
      this.render();
      return;
    }
    const btn=document.getElementById("btn-plugins-refresh");
    const oldText=btn.textContent;
    btn.textContent=I18n.t("plugins.scanning");
    btn.disabled=true;
    const tb=document.getElementById("plugins-tbody");
    tb.innerHTML=`<tr><td colspan="5" style="text-align:center;color:var(--accent);padding:30px;">${I18n.t("plugins.scanning")}</td></tr>`;
    try{
      const r=await fetch("/api/plugins");
      const d=await r.json();
      if(!d.ok)throw new Error(d.error);
      this.data=d.data;
      this._loaded=true;
      this.render();
    }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
    btn.textContent=oldText;
    btn.disabled=false;
  },
  render(){
    if(!this.data)return;
    const s=this.data.stats;
    document.getElementById("stat-total-active").textContent=s.total_active;
    document.getElementById("stat-esp").textContent=s.total_esp;
    document.getElementById("stat-esl").textContent=s.total_esl;
    document.getElementById("stat-esm").textContent=s.total_esm;
    document.getElementById("stat-plugin-slots").textContent=s.total_slots;
    document.getElementById("stat-remaining-slots").textContent=s.remaining;
    document.getElementById("stat-mods-with-plugins").textContent=s.mods_with;
    document.getElementById("stat-mods-without-plugins").textContent=s.mods_without;
    const tb=document.getElementById("plugins-tbody");
    tb.innerHTML="";
    let mods=this.data.mods||[];
    // Filtros
    if(this.filter==="with"){mods=mods.filter(m=>m.count>0);}
    else if(this.filter==="without"){mods=mods.filter(m=>m.count===0);}
    else if(this.filter==="light"){mods=mods.filter(m=>m.type==="Light"||m.type==="ESPFE"||m.type==="ESPFE + Light"||m.type==="Mixed");}
    else if(this.filter==="esp"){mods=mods.filter(m=>m.files&&m.files.some(f=>(f.type||"esp")==="esp"));}
    else if(this.filter==="standard"){mods=mods.filter(m=>m.type==="Standard");}
    else if(this.filter==="esm"){mods=mods.filter(m=>m.files&&m.files.some(f=>f.type==="esm"));}
    else if(this.filter==="base"){mods=mods.filter(m=>m.type==="Base Game");}
    if(this.search){mods=mods.filter(m=>(m.display_name||m.name).toLowerCase().includes(this.search));}
    // Ordenamiento
    const SORT_ORDER={"Standard":0,"Light":1,"ESPFE":2,"ESPFE + Light":3,"Mixed":4,"Base Game":5,"None":6};
    if(this.sort==="name"){
      mods.sort((a,b)=>(a.display_name||a.name).localeCompare(b.display_name||b.name));
    }else if(this.sort==="count"){
      mods.sort((a,b)=>(b.count||0)-(a.count||0));
    }else if(this.sort==="type"){
      mods.sort((a,b)=>(SORT_ORDER[a.type||"None"]??99)-(SORT_ORDER[b.type||"None"]??99));
    }else if(this.sort==="active"){
      mods.sort((a,b)=>(b.active?1:0)-(a.active?1:0));
    }
    // Color para Standard (azul, igual que ESP en la columna de archivos)
    const STD_COLOR="var(--blue)";
    for(const m of mods){
      const tr=document.createElement("tr");
      if(!m.active)tr.style.opacity="0.5";
      const filesHtml=m.files.map(f=>{
        const t=f.type||"esp";
        // Color: esl/ESPFE = verde, esm = morado, esp estandar = azul (igual que Standard)
        const c=t==="esl"?"var(--green)":t==="esl_flagged"?"var(--green)":t==="esm"?"var(--purple)":STD_COLOR;
        const label=t==="esl_flagged"?" (ESPFE)":t==="esl"?" (ESL)":"";
        return `<code style="display:inline-block;margin:1px 4px;color:${c};">${escapeHtml(f.name)}${label}</code>`;
      }).join("");
      // Color del TYPE: solo None es gris; Standard es azul
      let typeColor;
      if(m.type==="ESPFE"||m.type==="Light"||m.type==="ESPFE + Light")typeColor="var(--green)";
      else if(m.type==="Mixed")typeColor="var(--orange)";
      else if(m.type==="Base Game")typeColor="var(--accent)";
      else if(m.type==="Standard")typeColor=STD_COLOR;
      else typeColor="var(--text-dim)"; // None
      const typeFontWeight=(m.type==="ESPFE"||m.type==="Light"||m.type==="ESPFE + Light"||m.type==="Standard")?"600":"400";
      tr.innerHTML=`<td class="col-status ${m.active?"status-on":"status-off"}">${m.active?"X":"O"}</td><td class="col-name">${escapeHtml(m.display_name||m.name)}</td><td>${filesHtml||"—"}</td><td style="text-align:center;font-weight:600;">${m.count||"—"}</td><td style="color:${typeColor};font-weight:${typeFontWeight};">${m.type||"—"}</td>`;
      tb.appendChild(tr);
    }
    if(!mods.length){const tr=document.createElement("tr");tr.innerHTML=`<td colspan="5" style="text-align:center;color:var(--text-muted);padding:20px;">${I18n.t("plugins.none")}</td>`;tb.appendChild(tr);}
  },
};
window.PluginsTab=PluginsTab;

// ==================== tabs/duplicates.js (v6.2.0) ====================
// Pestana Duplicados: archivos con la misma ruta relativa presentes en
// 2+ mods activos. El escaneo es MANUAL (boton "Escanear"): recorrer todas
// las carpetas de mods puede tardar en listas grandes, por lo que NO se
// auto-escanea al entrar en la pestana (solo se re-renderiza el cache).
const DuplicatesTab={
  data:null,search:"",ext:"",

  init(){
    // Boton Escanear: dispara el escaneo en el servidor.
    document.getElementById("btn-dup-scan").addEventListener("click",()=>this.scan());
    // Buscador con debounce (archivo o mod).
    document.getElementById("dup-search").addEventListener("input",debounce(e=>{
      this.search=(e.target.value||"").toLowerCase();
      this.render();
    },200));
    // v7.0.0: filtro por extension de archivo.
    document.getElementById("dup-ext").addEventListener("change",e=>{
      this.ext=e.target.value||"";
      this.render();
    });
  },

  // v7.0.0: extension de un archivo (".esp") o null si no tiene (un dotfile
  // como ".gitignore" cuenta como "sin extension").
  _extOf(path){
    const b=(path||"").split("/").pop();
    const i=b.lastIndexOf(".");
    if(i<=0)return null;
    return b.slice(i).toLowerCase();
  },

  // v7.0.0: reconstruye el dropdown de extensiones a partir del ultimo
  // escaneo: una opcion por extension presente entre los duplicados, con el
  // numero de archivos que la usan. Mantiene la seleccion si sigue existiendo.
  _buildExtOptions(){
    const sel=document.getElementById("dup-ext");
    if(!sel)return;
    const prev=sel.value;
    const counts={};
    ((this.data&&this.data.groups)||[]).forEach(g=>{
      const e=this._extOf(g.path)||"(none)";
      counts[e]=(counts[e]||0)+1;
    });
    let html=`<option value="">${I18n.t("dup.ext_filter")}</option>`;
    Object.keys(counts)
      .sort((a,b)=>counts[b]-counts[a]||a.localeCompare(b))
      .forEach(e=>{
        const label=(e==="(none)")?I18n.t("dup.ext_none"):e;
        html+=`<option value="${escapeHtml(e)}">${escapeHtml(label)} (${counts[e]})</option>`;
      });
    sel.innerHTML=html;
    // Mantener la extension seleccionada si todavia existe tras el reescaneo.
    const ok=Array.from(sel.options).some(o=>o.value===prev);
    sel.value=ok?prev:"";
    this.ext=ok?prev:"";
  },

  async scan(){
    const btn=document.getElementById("btn-dup-scan");
    const old=btn.textContent;
    btn.textContent=I18n.t("dup.scanning");
    btn.disabled=true;
    const tb=document.getElementById("dup-tbody");
    tb.innerHTML=`<tr><td colspan="6" style="text-align:center;color:var(--accent);padding:30px;">${I18n.t("dup.scanning")}</td></tr>`;
    try{
      const r=await fetch("/api/scan_duplicates");
      const d=await r.json();
      if(!d.ok)throw new Error(d.error);
      this.data=d.data;
      this._buildExtOptions();
      this.render();
      showToast(I18n.t("dup.scan_done").replace("{n}",this.data.stats.files),"success");
    }catch(e){
      showToast(I18n.t("topbar.error")+": "+e.message,"error");
      tb.innerHTML="";
    }
    btn.textContent=old;
    btn.disabled=false;
  },

  render(){
    const tb=document.getElementById("dup-tbody");
    // Sin datos todavia: mostrar hint de escaneo.
    if(!this.data){
      tb.innerHTML=`<tr><td colspan="6" style="text-align:center;color:var(--text-muted);padding:20px;">${I18n.t("dup.scan_hint")}</td></tr>`;
      return;
    }
    // v7.0.0: las stats reflejan los grupos VISIBLES (con el filtro de
    // extension y la busqueda aplicados); sin filtros coinciden con los
    // totales del escaneo.
    let groups=this.data.groups||[];
    // Filtro por extension (v7.0.0): "(none)" agrupa a los archivos sin
    // extension.
    if(this.ext){
      groups=groups.filter(g=>{
        const e=this._extOf(g.path);
        return this.ext==="(none)"?e===null:e===this.ext;
      });
    }
    // Filtrar por busqueda (archivo o mod).
    const q=this.search;
    if(q){
      groups=groups.filter(g=>{
        const hay=((g.path||"")+" "+(g.rows||[]).map(r=>r.mod).join(" ")).toLowerCase();
        return hay.includes(q);
      });
    }
    let shadowedVis=0;
    const modsVis=new Set();
    groups.forEach(g=>{
      shadowedVis+=Math.max(0,(g.copies||1)-1);
      (g.rows||[]).forEach(r=>modsVis.add(r.mod));
    });
    document.getElementById("stat-dup-files").textContent=groups.length;
    document.getElementById("stat-dup-shadowed").textContent=shadowedVis;
    document.getElementById("stat-dup-mods").textContent=modsVis.size;
    document.getElementById("dup-count").textContent=I18n.t("dup.count").replace("{n}",groups.length);
    if(!groups.length){
      tb.innerHTML=`<tr><td colspan="6" style="text-align:center;color:var(--text-muted);padding:20px;">${I18n.t((this.data.groups||[]).length===0?"dup.empty":"dup.no_match")}</td></tr>`;
      return;
    }
    // Guardar los grupos visibles: los botones "Abrir" pasan indices
    // (gi, ri) en el onclick, sin incrustar rutas absolutas (con posibles
    // comillas/espacios) en el HTML.
    this._vis=groups;
    let html="";
    groups.forEach((g,gi)=>{
      (g.rows||[]).forEach((r,ri)=>{
        const first=(ri===0);
        // Archivo: la ruta completa en la primera fila del grupo (que es la
        // copia GANADORA); el resto muestran un indicador con la ruta en el
        // tooltip.
        const fileCell=first
          ?`<span class="dup-file">${escapeHtml(g.path)}</span> <span class="dup-copies" title="${escapeHtml(I18n.t("dup.copies_tooltip").replace("{n}",g.copies))}">×${g.copies}</span>`
          :`<span style="color:var(--text-dim);cursor:help;" title="${escapeHtml(g.path)}">↳</span>`;
        // Prioridad: numero de la columna izquierda de MO2; Overwrite no
        // tiene numero (esta por encima de todos).
        const prioCell=(r.priority==null)
          ?`<span class="state-chip" style="border-color:var(--orange);color:var(--orange);">${escapeHtml(I18n.t("dup.priority_top"))}</span>`
          :String(r.priority);
        const sizeCell=formatBytes(r.size||0);
        // Estado: aplicada (la que el juego lee) o sombreada.
        const stHtml=r.winner
          ?`<span class="state-chip" style="border-color:var(--green);color:var(--green);" title="${escapeHtml(I18n.t("dup.winner_tt"))}">✓ ${escapeHtml(I18n.t("dup.state_winner"))}</span>`
          :`<span class="state-chip" style="border-color:var(--border);color:var(--text-muted);" title="${escapeHtml(I18n.t("dup.shadowed_tt"))}">${escapeHtml(I18n.t("dup.state_shadowed"))}</span>`;
        // Boton "Abrir ubicacion": cada copia vive en la carpeta de un mod
        // distinto; el servidor valida la ruta contra el inventario del
        // ultimo escaneo.
        const openBtn=(r.path)
          ?`<button class="btn btn-sm" title="${escapeHtml(I18n.t("dup.open_tt"))}" onclick="DuplicatesTab.openLocation(${gi},${ri})">📂</button>`
          :"";
        html+=`<tr${r.winner?' class="dup-winner"':''}>
          <td class="col-dup-file">${fileCell}</td>
          <td><span class="mini-mod" title="${escapeHtml(r.mod||"")}">${escapeHtml(r.mod||"?")}</span></td>
          <td class="col-dup-prio">${prioCell}</td>
          <td class="col-dup-size">${sizeCell}</td>
          <td class="col-dup-state">${stHtml}</td>
          <td class="col-dup-open">${openBtn}</td>
        </tr>`;
      });
    });
    tb.innerHTML=html;
  },

  async openLocation(gi,ri){
    // Abrir en el explorador la ubicacion de ESTA copia (la ganadora o
    // cualquiera de las sombreadas). Por indice: nunca se incrusta la ruta
    // absoluta en el onclick.
    const g=this._vis&&this._vis[gi];
    const r=g&&(g.rows||[])[ri];
    if(!r||!r.path)return;
    try{
      const resp=await fetch("/api/dup_open_location",{
        method:"POST",
        headers:{"Content-Type":"application/json"},
        body:JSON.stringify({path:r.path})
      });
      const d=await resp.json();
      if(!d.ok)throw new Error(d.error);
    }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
  },
};
window.DuplicatesTab=DuplicatesTab;

// ==================== app.js ====================
const App={pollMs:3000,pollTimer:null,
  async init(){
    await I18n.init();
    ModlistTab.init();DeletedTab.init();VersionsTab.init();ImportExportTab.init();NemesisTab.init();BackupsTab.init();PluginsTab.init();DuplicatesTab.init();
    // Inicializar extensiones si existen
    if(window.Extensions&&Extensions.init)Extensions.init();
    document.querySelectorAll(".tab").forEach(b=>b.addEventListener("click",()=>this.switchTab(b.dataset.tab)));
    document.getElementById("btn-refresh").addEventListener("click",async()=>{
      // v6.3.0: "Actualizar" hace una sincronizacion completa con MO2:
      // relee modlist.txt y el meta.ini de cada mod/separador (comentarios,
      // notas y colores editados en MO2 se reflejan en el plugin). El cache
      // interno por mtime+size hace que las llamadas repetidas sean rapidas.
      const btn=document.getElementById("btn-refresh");
      if(btn.disabled)return;
      btn.disabled=true;
      try{
        await Api.refreshFromMo2();
        await this.refreshAll();
      }catch(e){
        showToast(I18n.t("topbar.error")+": "+e.message,"error");
        try{await this.refreshAll();}catch(_e){}
      }finally{
        btn.disabled=false;
      }
    });
    document.getElementById("refresh-toggle").addEventListener("click",()=>this.togglePause());
    // Dropdown de perfiles: cambiar de perfil al seleccionar
    document.getElementById("profile-select").addEventListener("change",async(e)=>{
      const profileName=e.target.value;
      if(!profileName)return;
      try{
        const r=await fetch("/api/switch_profile",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({name:profileName})});
        const d=await r.json();
        if(!d.ok)throw new Error(d.error);
        showToast(d.data.message,"success");
        // Invalidar cache y forzar refresh completo
        // (read_modlist() creara la DB del nuevo perfil si no existe,
        //  o sincronizara con modlist.txt si ya existe)
        ModlistTab._lastStateHash="";
        ModlistTab._renderedOnce=false;
        this._lastProfileShown=null;  // forzar reload del dropdown
        await this.refreshAll();
      }catch(e){
        showToast(I18n.t("topbar.error")+": "+e.message,"error");
        // Volver a cargar la lista de perfiles (el cambio fallo)
        if(AppState.state)await this.updateProfileSelect(AppState.state.profile);
      }
    });
    // Boton recargar lista de perfiles (por si el usuario creo uno nuevo en MO2)
    document.getElementById("btn-reload-profiles").addEventListener("click",async()=>{
      try{
        if(AppState.state){
          this._lastProfileShown=null;  // forzar reload del dropdown
          await this.updateProfileSelect(AppState.state.profile);
          showToast(I18n.t("topbar.profiles_reloaded")||"Perfiles recargados","success");
        }
      }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
    });
    // Boton Ajustes (engranaje): abrir modal de data_source
    document.getElementById("btn-settings").addEventListener("click",async()=>{
      const modal=document.getElementById("settings-modal");
      // Pre-seleccionar el modo actual
      const cur=AppState.state&&(AppState.state.data_source||"");
      const sel=document.getElementById("settings-data-source");
      if(cur)sel.value=cur;
      // v6.1.0: poblar el selector de idioma con los disponibles
      try{
        const r=await fetch("/api/available_languages");
        const d=await r.json();
        if(d.ok&&d.data){
          const langSel=document.getElementById("settings-ui-language");
          // Conservar la opcion "auto" que ya esta en el HTML
          const autoOpt=langSel.querySelector('option[value="auto"]');
          langSel.innerHTML="";
          langSel.appendChild(autoOpt);
          (d.data.languages||[]).forEach(l=>{
            const o=document.createElement("option");
            o.value=l.code;
            o.textContent=l.name+" ("+l.code+")";
            langSel.appendChild(o);
          });
          langSel.value=d.data.current||"auto";
        }
      }catch(e){console.error("Failed to load languages",e);}
      modal.classList.remove("hidden");
    });
    // v6.1.0: cambiar idioma en caliente desde el modal de ajustes
    document.getElementById("settings-ui-language").addEventListener("change",async(e)=>{
      const lang=e.target.value;
      try{
        const r=await fetch("/api/set_language",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({lang})});
        const d=await r.json();
        if(!d.ok)throw new Error(d.error);
        // Actualizar el diccionario i18n del lado del cliente
        I18n.translations=(d.data&&d.data.strings)||{};
        I18n.current=(d.data&&d.data.language)||lang;
        // Re-aplicar traducciones a todos los elementos data-i18n del DOM
        I18n.apply();
        // Actualizar el atributo lang del <html> para que el navegador
        // no ofrezca traducir desde el idioma equivocado
        document.documentElement.lang=I18n.current;
        // Mostrar toast en el nuevo idioma
        showToast(I18n.t("settings.lang_applied")||"Language changed","success");
        // Cerrar el modal para que el usuario vea el resultado en la UI principal
        document.getElementById("settings-modal").classList.add("hidden");
      }catch(err){showToast((I18n.t("topbar.error")||"Error")+": "+err.message,"error");}
    });
    // Boton "Aplicar y recargar" del modal de ajustes
    document.getElementById("btn-save-data-source").addEventListener("click",async()=>{
      const sel=document.getElementById("settings-data-source");
      const newSource=sel.value;
      try{
        const r=await fetch("/api/set_data_source",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({source:newSource})});
        const d=await r.json();
        if(!d.ok)throw new Error(d.error);
        document.getElementById("settings-modal").classList.add("hidden");
        showToast(I18n.t("settings.applied")||"Modo cambiado, recargando...","success");
        // Forzar refresh completo (la DB fue borrada, se recreara con el nuevo modo)
        ModlistTab._lastStateHash="";
        ModlistTab._renderedOnce=false;
        await this.refreshAll();
      }catch(e){showToast(I18n.t("topbar.error")+": "+e.message,"error");}
    });
    document.addEventListener("keydown",e=>{if(e.key==="Escape")document.getElementById("mod-modal").classList.add("hidden");});
    await this.refreshAll();this.startPolling();
  },
  switchTab(n){
    document.querySelectorAll(".tab").forEach(b=>b.classList.remove("active"));
    document.querySelector(`[data-tab="${n}"]`).classList.add("active");
    document.querySelectorAll(".tab-panel").forEach(p=>p.classList.remove("active"));
    document.getElementById(`tab-${n}`).classList.add("active");
    if(n==="nemesis"&&!NemesisTab.data)NemesisTab.refresh();
    if(n==="backups")BackupsTab.refresh();
    if(n==="deleted")DeletedTab.refresh();
    if(n==="versions"&&!VersionsTab.data)VersionsTab.refresh();
    if(n==="versions"&&window.VersionsUpdatedTab&&VersionsTab.activeSubtab==="updated"&&VersionsUpdatedTab.refresh)VersionsUpdatedTab.refresh();
    if(n==="plugins")PluginsTab.refresh();  // refresh() usa cache si _loaded=true
    // Duplicados: NO auto-escanear (el escaneo es manual). Solo re-renderizar
    // el cache existente; si nunca se escaneo, render() muestra el hint.
    if(n==="duplicates")DuplicatesTab.render();
    // Notificar a extensiones del cambio de pestana
    if(window.Extensions&&Extensions.switchTab)Extensions.switchTab(n);
  },
  async refreshAll(){
    try{
      await ModlistTab.refresh();
      this._fetchErrors=0;  // reset contador de errores
      this.hideReconnectOverlay();
      if(AppState.state){
        // Solo recargar el dropdown de perfiles si el perfil activo cambio.
        // Esto evita llamar a /api/profiles en cada polling (cada 3-8s),
        // reduciendo I/O y logs innecesarios.
        const cur=AppState.state.profile;
        if(this._lastProfileShown!==cur){
          this._lastProfileShown=cur;
          await this.updateProfileSelect(cur);
        }
      }
      // Ajustar intervalo de polling segun tamano de la lista
      // Desde v4.2.0: el auto-refresh usa "light sync" (solo lee modlist.txt,
      // no lee meta.ini de cada mod). Ademas cachea mtime+size de modlist.txt:
      // si el archivo no cambio, el poll es solo un stat() = instantaneo.
      // Por eso los intervalos pueden ser mas cortos que antes.
      // - Sin cambios en modlist.txt: solo stat() + return cache = ~0ms
      // - Con cambios en modlist.txt: leer modlist.txt + sync = ~50-100ms
      if(AppState.state&&AppState.state.stats){
        const total=AppState.state.stats.total||0;
        const newPollMs=total>2000?8000:total>1000?5000:3000;
        if(newPollMs!==this.pollMs){
          this.pollMs=newPollMs;
          this.startPolling();  // reiniciar con nuevo intervalo
        }
      }
      if(document.getElementById("tab-nemesis").classList.contains("active"))await NemesisTab.refresh();
    }catch(e){
      this._fetchErrors=(this._fetchErrors||0)+1;
      if(this._fetchErrors>=2){
        this.showReconnectOverlay();
      }
    }
  },
  showReconnectOverlay(){
    if(document.getElementById("reconnect-overlay"))return;
    const overlay=document.createElement("div");
    overlay.id="reconnect-overlay";
    overlay.style.cssText="position:fixed;inset:0;background:rgba(15,20,25,0.95);z-index:5000;display:flex;align-items:center;justify-content:center;flex-direction:column;gap:16px;";
    overlay.innerHTML=`
      <div style="font-size:20px;font-weight:700;color:var(--red);">${I18n.t("reconnect.title")}</div>
      <div style="color:var(--text-dim);font-size:14px;text-align:center;max-width:400px;">
        ${I18n.t("reconnect.desc")}
      </div>
      <button class="btn btn-primary" id="btn-reconnect" style="font-size:14px;padding:10px 24px;">${I18n.t("reconnect.retry")}</button>
    `;
    document.body.appendChild(overlay);
    document.getElementById("btn-reconnect").addEventListener("click",async()=>{
      const btn=document.getElementById("btn-reconnect");
      btn.textContent=I18n.t("reconnect.connecting");
      btn.disabled=true;
      try{
        const r=await fetch("/api/state");
        if(r.ok){
          overlay.remove();
          this._fetchErrors=0;
          await this.refreshAll();
        }else{
          btn.textContent=I18n.t("reconnect.retry");
          btn.disabled=false;
        }
      }catch(e){
        btn.textContent=I18n.t("reconnect.retry");
        btn.disabled=false;
      }
    });
  },
  hideReconnectOverlay(){
    const o=document.getElementById("reconnect-overlay");
    if(o)o.remove();
  },
  startPolling(){
    this.stopPolling();
    this.pollTimer=setInterval(()=>{if(!AppState.paused)this.refreshAll();},this.pollMs);
    // Heartbeat: cada 30s enviar ping para mantener el servidor vivo
    this.heartbeatTimer=setInterval(()=>{fetch("/api/state",{method:"GET"}).catch(()=>{});},30000);
  },
  stopPolling(){
    if(this.pollTimer){clearInterval(this.pollTimer);this.pollTimer=null;}
    if(this.heartbeatTimer){clearInterval(this.heartbeatTimer);this.heartbeatTimer=null;}
  },
  async updateProfileSelect(currentProfile){
    const sel=document.getElementById("profile-select");
    if(!sel)return;
    try{
      const r=await fetch("/api/profiles");
      const d=await r.json();
      if(!d.ok||!d.data){
        // Error: dejar el dropdown visible pero con un solo option
        sel.innerHTML=`<option value="">${I18n.t("topbar.profile_error")||"Error"}</option>`;
        sel.disabled=true;
        return;
      }
      const profiles=d.data;
      if(profiles.length===0){
        // No se encontraron perfiles (carpeta profiles no existe)
        sel.innerHTML=`<option value="">${I18n.t("topbar.no_profiles")||"Sin perfiles"}</option>`;
        sel.disabled=true;
        return;
      }
      // Construir opciones del dropdown
      sel.innerHTML="";
      for(const p of profiles){
        const o=document.createElement("option");
        o.value=p.name;
        o.textContent=p.name+(p.current?` (${I18n.t("topbar.profile_current")||"actual"})`:"");
        if(p.name===currentProfile)o.selected=true;
        sel.appendChild(o);
      }
      // Si solo hay 1 perfil, deshabilitar el dropdown (no hay a donde cambiar)
      // pero seguir mostrandolo para que el usuario sepa cual perfil esta activo
      sel.disabled=(profiles.length<=1);
    }catch(e){
      console.error("[PROFILE] Error loading profiles:",e);
      sel.innerHTML=`<option value="">${I18n.t("topbar.profile_error")||"Error"}</option>`;
      sel.disabled=true;
    }
  },
  togglePause(){
    AppState.paused=!AppState.paused;
    const d=document.getElementById("refresh-dot");const l=document.getElementById("refresh-label");
    if(AppState.paused){d.className="dot off";l.textContent=I18n.t("topbar.autorefresh_off");showToast(I18n.t("topbar.paused"),"warning");}
    else{d.className="dot on";l.textContent=I18n.t("topbar.autorefresh_on");showToast(I18n.t("topbar.resumed"),"success");this.refreshAll();}
  },
};
document.addEventListener("DOMContentLoaded",()=>App.init());
//EXTENSION_JS
</script>
</body>
</html>
'''


# ==================== Core: ModlistReader ====================


def clean_sep_name(name: str) -> str:
    """Limpia el nombre de un separador removiendo '_separator' y '_' inicial.

    MO2 nombra los separadores como '_Nombre_separator' internamente.
    Esta funcion devuelve solo 'Nombre' para mostrar al usuario.
    """
    if not name:
        return ""
    display = name
    # Remover sufijo _separator (case insensitive)
    if display.lower().endswith("_separator"):
        display = display[:-len("_separator")]
    # Remover prefijo _
    while display.startswith("_"):
        display = display[1:]
    # Limpiar cualquier _separator restante en el medio
    display = display.replace("_separator", "")
    return display.strip()


# ==================== MO2 meta.ini codec (Qt5 compatible) ====================
# MO2 lee y escribe meta.ini con QSettings(IniFormat). Para que MO2 lea
# correctamente lo que este plugin escribe (y viceversa) hay que replicar el
# formato de Qt5 exactamente:
#
# 1) QColor: QSettings lo guarda como "@Variant(...)" con los bytes del
#    QDataStream (version Qt_4_0, la que usa variantToString para @Variant):
#      [tipo: 00 00 00 43][spec: 00|01][alpha u16be][r u16be][g u16be][b u16be][pad u16be]
#    donde cada canal u16be vale (componente_8bits * 257) y spec=00 (Invalid)
#    significa "sin color". Verificado byte a byte contra muestras reales de
#    meta.ini y contra PyQt5 (QSettings IniFormat + QDataStream).
#
# 2) Escapado de valores: igual que iniEscapedString() de Qt5 - \0 \a \b \f
#    \n \r \t \v \" \\ y \xNN (hexadecimal en minusculas, sin ceros a la
#    izquierda) para todo lo que no sea ASCII imprimible. Regla
#    "escapeNextIfDigit": tras un escape \xNN o \0, si el siguiente caracter
#    es un digito hexadecimal TAMBIEN se escapa (el lector de Qt consume los
#    hexadecimales de forma voraz); la regla se propaga en cascada.
#
# 3) Comillas: los valores de texto se escriben SIEMPRE entre comillas
#    dobles (el lector de Qt acepta ambos formatos y asi se evitan problemas
#    con espacios iniciales/finales, comas, '=' y ';'). El valor @Variant
#    queda sin comillas, igual que lo escribe MO2.
#
# 4) Lectura: replica iniUnescapedStringList() (escapes cortos, \x voraz,
#    octales, comillas) y stringToVariant() (@@x -> x, @String(x) -> x,
#    @Invalid() -> vacio) tal como los lee MO2.

_QT_HEX_CHARS = set("0123456789abcdefABCDEF")


def _qt_escape_units(units):
    """Escapa una secuencia de enteros (unidades UTF-16 o bytes) igual que
    QSettingsPrivate::iniEscapedString() de Qt5 sin codec: todo lo que no es
    ASCII imprimible se escapa. Implementa la regla escapeNextIfDigit con
    cascada (tras un escape, el siguiente digito hex tambien se escapa)."""
    out = []
    escape_next_if_digit = False
    for ch in units:
        if escape_next_if_digit and chr(ch) in _QT_HEX_CHARS:
            # Qt hace 'continue' sin limpiar el flag: la regla se propaga
            out.append("\\x%x" % ch)
            continue
        escape_next_if_digit = False
        if ch == 0x00:
            out.append("\\0")
            escape_next_if_digit = True
        elif ch == 0x07:
            out.append("\\a")
        elif ch == 0x08:
            out.append("\\b")
        elif ch == 0x0C:
            out.append("\\f")
        elif ch == 0x0A:
            out.append("\\n")
        elif ch == 0x0D:
            out.append("\\r")
        elif ch == 0x09:
            out.append("\\t")
        elif ch == 0x0B:
            out.append("\\v")
        elif ch in (0x22, 0x5C):  # " y \
            out.append("\\" + chr(ch))
        elif 0x20 <= ch <= 0x7E:
            out.append(chr(ch))
        else:
            out.append("\\x%x" % ch)
            escape_next_if_digit = True
    return "".join(out)


def _qt_ini_render_value(escaped):
    """Anade las comillas dobles solo cuando Qt las pondria (variantToString
    no toca este paso; lo hace iniEscapedString): si el valor escapado
    contiene ';', ',' o '=', o empieza/termina con espacio. En cualquier otro
    caso el valor se escribe sin comillas, byte a byte como MO2."""
    if not escaped:
        return '""'
    if (";" in escaped or "," in escaped or "=" in escaped
            or escaped[0] == " " or escaped[-1] == " "):
        return '"' + escaped + '"'
    return escaped


def qt_ini_escape_string(text):
    """Valor listo para meta.ini de un QString: escapado igual que QSettings
    (variantToString + iniEscapedString). Si el texto empieza con '@', Qt le
    antepone otra '@' para que el lector no lo interprete como una forma
    especial (@Variant, @Invalid, ...). El resultado es siempre ASCII puro
    (todo caracter no ASCII se escapa), seguro ante cualquier codec."""
    if text is None:
        text = ""
    text = text.replace("\x00", "")  # QChar nulo no es representable aqui
    if not text:
        return ""  # Qt escribe el valor vacio sin comillas: comments=
    if text.startswith("@"):
        text = "@" + text
    # QString es UTF-16: iterar por unidades (los caracteres astrales se
    # dividen en pares sustitutos, igual que hace Qt).
    data = text.encode("utf-16-le")
    units = struct.unpack("<%dH" % (len(data) // 2), data)
    return _qt_ini_render_value(_qt_escape_units(units))


def qt_ini_unescape_string(raw):
    """Interpreta un valor de meta.ini igual que el lector de QSettings
    (iniUnescapedStringList + stringToVariant): soporta valores con o sin
    comillas, escapes cortos, \\x hex voraz, octales y las formas especiales
    que empiezan con '@' (@@x -> x, @String(x) -> x, @Invalid() -> vacio,
    @Variant(...)/@ByteArray(...)/etc. -> vacio, que es lo que ve MO2 al
    hacer .toString() sobre un QVariant no-texto)."""
    if raw is None:
        return ""
    s = raw.strip(" \t")
    if not s:
        return ""
    out = []
    i = 0
    n = len(s)
    quoted = s.startswith('"')
    if quoted:
        i = 1
    while i < n:
        c = s[i]
        if c == '"':
            # cierre de comillas: Qt ignora el resto de la linea
            break
        if c != "\\":
            out.append(c)
            i += 1
            continue
        i += 1
        if i >= n:
            break
        e = s[i]
        i += 1
        if e == "a":
            out.append("\a")
        elif e == "b":
            out.append("\b")
        elif e == "f":
            out.append("\f")
        elif e == "n":
            out.append("\n")
        elif e == "r":
            out.append("\r")
        elif e == "t":
            out.append("\t")
        elif e == "v":
            out.append("\v")
        elif e == '"':
            out.append('"')
        elif e == "'":
            out.append("'")
        elif e == "?":
            out.append("?")
        elif e == "\\":
            out.append("\\")
        elif e == "x":
            # hexadecimal voraz (StHexEscape de Qt; trunca a 16 bits)
            val = 0
            while i < n and s[i] in "0123456789abcdefABCDEF":
                val = (val * 16 + int(s[i], 16)) & 0xFFFF
                i += 1
            out.append(chr(val))
        elif "0" <= e <= "7":
            # octal voraz (StOctEscape de Qt; trunca a 16 bits)
            val = int(e)
            while i < n and "0" <= s[i] <= "7":
                val = (val * 8 + int(s[i])) & 0xFFFF
                i += 1
            out.append(chr(val))
        elif e == "\n":
            pass  # continuacion de linea (no ocurre en valores de meta.ini)
        elif e == "\r":
            if i < n and s[i] == "\n":
                i += 1
        else:
            pass  # caracter tras '\' ignorado (comportamiento de Qt)
    result = "".join(out)
    # Reunir pares sustitutos (Qt escribe cada unidad UTF-16 por separado;
    # p.ej. un emoji queda como \xd83c\xdfa8). Python los quiere como un
    # unico punto de codigo.
    try:
        result = result.encode("utf-16-le", "surrogatepass").decode("utf-16")
    except (UnicodeEncodeError, UnicodeDecodeError):
        pass
    if not quoted:
        # sin comillas: Qt recorta los espacios finales
        result = result.rstrip(" \t")
    # Formas especiales que empiezan con '@' (stringToVariant de Qt)
    if result.startswith("@@"):
        result = result[1:]
    elif result.startswith("@String(") and result.endswith(")") and len(result) >= 9:
        result = result[8:-1]
    elif result == "@Invalid()":
        result = ""
    elif result.startswith("@") and (
            result.startswith("@Variant(") or result.startswith("@ByteArray(")
            or result.startswith("@DateTime(") or result.startswith("@Rect(")
            or result.startswith("@Size(") or result.startswith("@Point(")):
        # no es un QString: MO2 lo leeria como QVariant no-texto -> vacio
        result = ""
    return result


def _try_utf8_fixup(s):
    """Si MO2 escribio el meta.ini con codec UTF-8, los caracteres no-ASCII
    aparecen como bytes literales que al leerse como latin-1 quedan como
    mojibake. Intenta repararlos; si no aplica, devuelve el texto tal cual."""
    if all(ord(c) < 0x80 for c in s):
        return s
    try:
        return s.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return s


def qt_color_variant_value(rgb=None):
    """Valor para la linea color= de meta.ini. rgb=(r,g,b) con componentes
    0-255 escribe un color RGB opaco; rgb=None escribe el QColor invalido
    (sin color), exactamente igual que hace MO2 al quitar el color."""
    if rgb is None:
        payload = b"\x00\x00\x00\x43\x00" + b"\xff\xff" + b"\x00\x00" * 4
    else:
        r, g, b = (int(v) & 0xFF for v in rgb)
        payload = b"\x00\x00\x00\x43\x01" + b"\xff\xff"
        payload += struct.pack(">H", r * 257)
        payload += struct.pack(">H", g * 257)
        payload += struct.pack(">H", b * 257)
        payload += b"\x00\x00"
    # Las comillas (si el payload escapado contiene ; , =) envuelven TODO el
    # valor "@Variant(...)", igual que hace iniEscapedString sobre el string
    # completo que produjo variantToString.
    return _qt_ini_render_value("@Variant(" + _qt_escape_units(payload) + ")")


def qt_parse_color_variant(raw):
    """Interpreta el valor de la linea color= de meta.ini (tal cual aparece
    en el archivo). Devuelve (r, g, b) con componentes 0-255, o None si no
    hay color valido (sin linea, QColor invalido u otros espacios de color)."""
    if not raw:
        return None
    s = raw.strip()
    if len(s) >= 2 and s.startswith('"') and s.endswith('"'):
        s = s[1:-1]
    if not (s.startswith("@Variant(") and s.endswith(")") and len(s) > 10):
        return None
    inner = s[len("@Variant("):-1]
    # desescapar: entre comillas para forzar el modo "quoted" del lector
    text = qt_ini_unescape_string('"' + inner + '"')
    try:
        data = text.encode("latin-1")
    except UnicodeEncodeError:
        return None
    if len(data) < 15 or data[0:4] != b"\x00\x00\x00\x43":
        return None
    if data[4] != 0x01:  # 0 = Invalid (sin color); otros specs no soportados
        return None

    def _u16(o):
        return (data[o] << 8) | data[o + 1]
    # alpha en [5:7] (ignorado, siempre opaco en MO2) y pad en [13:15]
    return (round(_u16(7) / 257), round(_u16(9) / 257), round(_u16(11) / 257))


# ----- Editor quirurgico de meta.ini (preserva el resto del archivo) -----

def _ini_line_info(line):
    """Clasifica una linea (bytes) de un ini: ('section', nombre) | ('comment', '')
    | ('key', clave) | ('blank', '') | ('other', '')."""
    t = line.strip()
    if not t:
        return ("blank", "")
    if t.startswith(b"["):
        return ("section", t)
    if t.startswith(b";") or t.startswith(b"#"):
        return ("comment", "")
    eq = t.find(b"=")
    if eq > 0:
        return ("key", t[:eq].strip())
    return ("other", "")


def _line_ending(line):
    """Final de linea de una linea keepends: b'\\r\\n' | b'\\n' | b'\\r' | b''."""
    if line.endswith(b"\r\n"):
        return b"\r\n"
    if line.endswith(b"\n"):
        return b"\n"
    if line.endswith(b"\r"):
        return b"\r"
    return b""


def _atomic_write_bytes(path, data):
    """Escritura atomica: archivo temporal en la misma carpeta + os.replace."""
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def meta_ini_get_value(mod_dir, key):
    """Devuelve el valor CRUDO (sin desescapar, tal cual en el archivo) de
    `key=` dentro de [General] en el meta.ini del mod, o None si no existe.
    La busqueda de la clave es case-insensitive (QSettings con IniFormat en
    Windows compara claves sin distinguir mayusculas). Tolerante al BOM UTF-8
    (algunos editores lo anaden)."""
    mp = Path(mod_dir) / "meta.ini"
    try:
        data = mp.read_bytes()
    except Exception:
        return None
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]  # BOM UTF-8: no romper la deteccion de [General]
    in_general = False
    for line in data.splitlines():
        kind, payload = _ini_line_info(line)
        if kind == "section":
            in_general = payload.lower() == b"[general]"
            continue
        if not in_general or kind != "key":
            continue
        if payload.lower() == key.lower().encode("ascii"):
            return line.strip().split(b"=", 1)[1].strip().decode("latin-1", "replace")
    return None


def meta_ini_set_value(mod_dir, key, value):
    """Escribe `key=value` dentro de [General] en el meta.ini del mod,
    preservando el resto del archivo byte a byte (BOM, finales de linea
    CRLF/LF, orden de claves, secciones y claves desconocidas). Si la clave
    existe (en cualquier combinacion de mayusculas) se reemplaza in situ; si
    no, se inserta al final de las claves de [General]. Si no existe la
    seccion, se crea al inicio. Escritura atomica. Devuelve True si el
    archivo cambio."""
    mp = Path(mod_dir) / "meta.ini"
    try:
        data = mp.read_bytes()
    except FileNotFoundError:
        data = None
    except Exception:
        raise
    # key y value siempre son ASCII (el escape de qt_ini_escape_string /
    # qt_color_variant_value garantiza ASCII puro)
    new_line = ("%s=%s" % (key, value)).encode("ascii")

    if data is None or not data.strip():
        # sin meta.ini o vacio: crear uno minimo
        bom = b"\xef\xbb\xbf"
        prefix = bom if (data is not None and data.startswith(bom)) else b""
        _atomic_write_bytes(mp, prefix + b"[General]\r\n" + new_line + b"\r\n")
        return True

    bom = b"\xef\xbb\xbf"
    had_bom = data.startswith(bom)
    body = data[len(bom):] if had_bom else data
    lines = body.splitlines(keepends=True)
    key_b = key.lower().encode("ascii")

    # localizar la seccion [General] y su rango [gen_start+1, gen_end)
    gen_start = None
    gen_end = len(lines)
    for idx, ln in enumerate(lines):
        kind, payload = _ini_line_info(ln)
        if kind == "section":
            if gen_start is None:
                if payload.lower() == b"[general]":
                    gen_start = idx
            else:
                gen_end = idx
                break

    if gen_start is None:
        # no hay [General]: crearla al inicio del archivo
        out = [b"[General]\r\n", new_line + b"\r\n"]
        out.extend(lines)
        new_data = (bom if had_bom else b"") + b"".join(out)
    else:
        # reconstruir la seccion [General] reemplazando/insertando la clave
        section = []
        replaced = False
        for idx in range(gen_start + 1, gen_end):
            ln = lines[idx]
            kind, payload = _ini_line_info(ln)
            if kind == "key" and payload.lower() == key_b:
                if not replaced:
                    section.append(new_line + _line_ending(ln))
                    replaced = True
                # duplicados por mayusculas/minusculas: se descartan
                continue
            section.append(ln)
        if not replaced:
            # insertar tras la ultima linea de clave; si no hay, tras la cabecera
            insert_at = 0
            for j in range(len(section) - 1, -1, -1):
                if _ini_line_info(section[j])[0] == "key":
                    insert_at = j + 1
                    break
            prev = section[insert_at - 1] if insert_at > 0 else lines[gen_start]
            ending = _line_ending(prev) or _line_ending(lines[gen_start]) or b"\r\n"
            section.insert(insert_at, new_line + ending)
        out = []
        out.extend(lines[:gen_start + 1])
        out.extend(section)
        out.extend(lines[gen_end:])
        new_data = (bom if had_bom else b"") + b"".join(out)

    changed = new_data != data
    if changed:
        _atomic_write_bytes(mp, new_data)
    return changed


def meta_ini_read_comment(mod_dir):
    """Lee comments= del meta.ini del mod tal como lo mostraria MO2
    (desescapando comillas, \\n, \\xNN, etc.). Devuelve None si no hay
    meta.ini o si el mod no tiene la clave comments."""
    raw = meta_ini_get_value(mod_dir, "comments")
    if raw is None:
        return None
    return _try_utf8_fixup(qt_ini_unescape_string(raw))


# ==================== v6.3.0: notes= de MO2 (QTextEdit HTML) ====================

def qt_notes_to_text(value):
    """Extrae el texto visible de una nota de MO2 (campo notes= del meta.ini).

    MO2 guarda las notas como HTML de QTextEdit:
      notes="<!DOCTYPE HTML PUBLIC ...><html><head>...<style ...>...</style>
      </head><body style="..."><p style="...">texto real</p></body></html>"
    Este interprete devuelve solo el texto que MO2 muestra en la pestana
    Notes: el contenido de <body> con cada <p>/<li>/<br> como un salto de
    linea, sin etiquetas y con las entidades HTML desescapadas.
    Si el valor no parece HTML se devuelve tal cual (texto plano)."""
    if not value:
        return ""
    s = value
    if "<" not in s:
        return s
    # Recortar hasta <body ...> si existe (descarta doctype/head/style)
    m = re.search(r"<body\b[^>]*>", s, re.IGNORECASE)
    if m:
        s = s[m.end():]
        if "</body>" in s.lower():
            s = s[:s.lower().rindex("</body>")]
    else:
        # sin <body>: descartar igualmente un <style>...</style> y la cabecera
        m = re.search(r"</(head|style)\s*>", s, re.IGNORECASE)
        if m:
            s = s[m.end():]
    s = re.sub(r"<style\b.*?</style\s*>", "", s, flags=re.IGNORECASE | re.DOTALL)
    # Qt escribe saltos de linea crudos ENTRE bloques (">...</p>\n<p...<") que
    # NO son contenido visible (toPlainText no los cuenta): quitarlos.
    s = re.sub(r">[ \t]*\n[ \t]*<", "><", s)
    # Bloque vacio de Qt: <p style="-qt-paragraph-type:empty; ..."><br /></p>
    # es UNA linea vacia (el <br> es del serializador, no contenido): quitar
    # el <br> para no contar dos saltos.
    s = re.sub(r"(<p\b[^>]*-qt-paragraph-type:\s*empty[^>]*>)[ \t]*(?:<br\s*/?>)?[ \t]*(</p>)",
               r"\1\2", s, flags=re.IGNORECASE)
    # <br> y cierre de parrafo/item/fila de tabla = salto de linea
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.IGNORECASE)
    s = re.sub(r"</\s*(p|li|tr|h[1-6]|div)\s*>", "\n", s, flags=re.IGNORECASE)
    # el resto de etiquetas fuera
    s = re.sub(r"<[^>]+>", "", s)
    # entidades HTML (&amp; &lt; &#xa0; &nbsp; ...)
    s = html_unescape_strict(s)
    # &nbsp; y otros espacios duros -> espacio normal
    s = s.replace("\xa0", " ")
    # Preservar el contenido de cada linea tal cual lo muestra MO2: no se
    # recortan los espacios de los bordes (una nota " ." o ". " se lee igual
    # que en MO2). Solo se quita UN salto de linea estructural al inicio
    # (entre <body> y el primer <p>) y UNO al final (que genera el ultimo
    # </p>); las lineas vacias del usuario (interiores o repetidas) se
    # conservan.
    lines = s.split("\n")
    if lines and lines[0] == "":
        lines.pop(0)
    if lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines)


def html_unescape_strict(s):
    """Desescapa entidades HTML sin depender de html.parser (no importado)."""
    out = s
    entities = {"&lt;": "<", "&gt;": ">", "&quot;": '"', "&apos;": "'",
                "&nbsp;": " ", "&amp;": "&"}
    for k in sorted(entities, reverse=True):
        out = out.replace(k, entities[k])
    # entidades numericas &#NN; y &#xHH;
    def _repl(m):
        try:
            if m.group(1).lower().startswith("x"):
                return chr(int(m.group(1)[1:], 16))
            return chr(int(m.group(1)))
        except (ValueError, OverflowError):
            return m.group(0)
    out = re.sub(r"&#(x[0-9a-fA-F]+|[0-9]{1,6});", _repl, out)
    return out


def qt_text_to_notes_html(text):
    """Envuelve texto plano en el HTML exacto de QTextEdit que usa MO2 para
    el campo notes= del meta.ini (misma cabecera, mismo <style> y mismo
    <p style=...> por linea, con font Segoe UI 9pt como en MO2).

    Cada linea del texto se convierte en un <p>; el texto se escapa como
    HTML (& < >) para que sea seguro. Las lineas VACIAS se serializan como
    lo hace Qt (<p style="-qt-paragraph-type:empty; ..."><br /></p>) para
    que MO2 las muestre como linea vacia real (un <p></p> vacio es
    ignorado por el parser de Qt). Con texto vacio se genera el mismo
    documento con un parrafo vacio (igual que hace QTextEdit)."""
    if text is None:
        text = ""
    lines = str(text).replace("\r\n", "\n").replace("\r", "\n").split("\n")
    parts = []
    for ln in lines:
        if ln == "":
            # linea vacia: Qt la escribe como bloque vacio con <br />
            parts.append('<p style="-qt-paragraph-type:empty; '
                         'margin-top:0px; margin-bottom:0px; '
                         'margin-left:0px; margin-right:0px; '
                         '-qt-block-indent:0; text-indent:0px;"><br /></p>')
            continue
        esc = (ln.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
        parts.append('<p style=" margin-top:0px; margin-bottom:0px; '
                     'margin-left:0px; margin-right:0px; -qt-block-indent:0; '
                     'text-indent:0px;">%s</p>' % esc)
    return ('<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.0//EN" '
            '"http://www.w3.org/TR/REC-html40/strict.dtd">\n'
            '<html><head><meta name="qrichtext" content="1" />'
            '<meta charset="utf-8" /><style type="text/css">\n'
            'p, li { white-space: pre-wrap; }\n'
            'hr { height: 1px; border-width: 0; }\n'
            'li.unchecked::marker { content: "\\2610"; }\n'
            'li.checked::marker { content: "\\2612"; }\n'
            '</style></head><body style=" font-family:\'Segoe UI\'; '
            'font-size:9pt; font-weight:400; font-style:normal;">\n'
            + "".join(parts) + '</body></html>')


def meta_ini_read_notes(mod_dir):
    """Lee notes= del meta.ini del mod y devuelve SOLO el texto visible (sin
    el HTML de QTextEdit), tal como lo muestra MO2 en su pestana Notes.
    Devuelve None si no hay meta.ini o si el mod no tiene la clave notes."""
    raw = meta_ini_get_value(mod_dir, "notes")
    if raw is None:
        return None
    return _try_utf8_fixup(qt_notes_to_text(qt_ini_unescape_string(raw)))


class ModlistReader:
    """Lee y gestiona la lista de mods usando database.json como fuente de verdad.

    Arquitectura:
        - database.json (en <profile>/ModlistManager/): base de datos principal.
          Contiene TODOS los mods con sus datos completos (nombre, prioridad,
          categoria, version, comentario, link, etc.). Es la fuente de verdad.
        - modlist.txt (en <profile>/): se lee en cada actualizacion para detectar
          mods nuevos (instalados) o eliminados (desinstalados). Solo aporta el
          nombre y el estado activo/inactivo; no sobrescribe los datos guardados.
        - CSV de MO2 (modlist.csv): SOLO se usa para importar/inicializar la base
          de datos la primera vez, o cuando el usuario pulsa "Actualizar desde CSV".
          Aporta datos que modlist.txt no tiene: categoria, version, nexus_id, url.

    Flujo:
        1. Si database.json existe: cargarlo como base.
           - Sincronizar con modlist.txt: anadir mods nuevos, marcar eliminados.
           - NO sobrescribir datos guardados (categoria, comentario, etc.).
        2. Si database.json NO existe:
           - Si CSV existe: importarlo para crear database.json.
           - Si no: generar CSV desde modlist.txt + meta.ini, luego importarlo.
        3. El usuario puede pulsar "Actualizar desde CSV" para forzar la
           re-importacion de datos desde el CSV (version, categoria, etc.).
    """

    def __init__(self, base_path, profile_dir, organizer=None, logger=None):
        self.base_path = Path(base_path)
        self.profile_dir = Path(profile_dir)
        self.organizer = organizer
        self.logger = logger
        # BUG 2 fix: usar organizer.modsPath() si esta disponible, no basePath()/mods.
        # MO2 permite al usuario reubicar el directorio de mods (Settings -> Paths).
        # Si el organizer no esta disponible o falla, usar basePath()/mods como fallback.
        mods_dir = None
        if organizer is not None:
            try:
                mp = Path(organizer.modsPath())
                if mp.exists():
                    mods_dir = mp
            except Exception:
                pass
        if mods_dir is None:
            mods_dir = self.base_path / "mods"
        self.mods_dir = mods_dir
        self.store_dir = self.profile_dir / "ModlistManager"
        self.db_path = self.store_dir / "database.json"

    # ------------------------------------------------------------------ #
    # API publica
    # ------------------------------------------------------------------ #
    def read_modlist(self, force_csv_import=False, light_sync=False):
        """Lee la lista de mods desde database.json, sincronizando con modlist.txt.

        Args:
            force_csv_import: si True, re-importa datos desde el CSV (version,
                              categoria, nexus, etc.) sin perder comentarios
                              del usuario ni el orden.
            light_sync: si True, MODO OPTIMIZADO para auto-refresh (polling):
                              solo lee modlist.txt para actualizar orden, estado
                              activo y separadores. NO lee meta.ini de cada mod
                              (evita cientos/thousands de lecturas en disco).
                              Los comentarios y demas datos se actualizan solo
                              con los botones manuales "Sincronizar desde MO2"
                              o "Actualizar desde CSV".
                              Ademas cachea mtime+size de modlist.txt: si el
                              archivo no cambio desde la ultima llamada, NO hace
                              nada (ni siquiera lo relee).
        """
        # Asegurar que existe el directorio del store
        self.store_dir.mkdir(parents=True, exist_ok=True)

        # Determinar modo de carga desde la configuracion del plugin
        data_source = ''
        try:
            if self.organizer is not None:
                val = self.organizer.pluginSetting("Modlist Manager", 'data_source')
                if val:
                    data_source = str(val).strip().lower()
        except Exception:
            pass
        self.data_source = data_source

        db = self._load_database()

        # Si no hay base de datos y no se ha seleccionado modo de carga
        if db is None and not data_source:
            # Primera vez: mostrar aviso pidiendo seleccionar modo de carga
            return {
                "profile": self.profile_dir.name,
                "mods": [], "separators": [],
                "stats": {"total":0,"active":0,"inactive":0,"separators":0,"missing":0},
                "csv_missing": True,
                "csv_expected_path": str(self.store_dir / "modlist.csv"),
                "csv_mo2_path": str(self.base_path / "modlist.csv"),
                "select_data_source": True,
            }

        # Si no hay base de datos
        if db is None:
            if data_source == 'csv':
                # Modo CSV: buscar CSV exportado por MO2 (rapido para listas grandes)
                csv_path = self._find_csv()
                if csv_path is None:
                    return {
                        "profile": self.profile_dir.name,
                        "mods": [], "separators": [],
                        "stats": {"total":0,"active":0,"inactive":0,"separators":0,"missing":0},
                        "csv_missing": True,
                        "csv_expected_path": str(self.store_dir / "modlist.csv"),
                        "csv_mo2_path": str(self.base_path / "modlist.csv"),
                    }
                csv_mods = self._parse_csv(csv_path)
                db = {"mods": csv_mods, "created_at": self._now_iso(),
                      "updated_at": self._now_iso()}
                self._save_database(db)
            else:
                # Modo modlist: crear DB desde modlist.txt + meta.ini
                ordered = self._read_ordered_mods()
                if ordered:
                    cats = self._read_categories()
                    db = {"mods": [], "created_at": self._now_iso(),
                          "updated_at": self._now_iso()}
                    for name, active, priority, is_dlc in ordered:
                        mod_dir = self.mods_dir / name
                        meta = self._read_meta_ini(mod_dir)
                        is_sep = self._is_separator(name, meta)
                        if is_sep:
                            display = clean_sep_name(meta.get("name", "") or name)
                            db["mods"].append({
                                "name": name, "display_name": display, "active": active,
                                "priority": priority, "raw_index": priority, "is_separator": True,
                                "missing": not mod_dir.exists(), "deleted_from_disk": False,
                                "category": "", "category_id": "", "version": "",
                                "comment": meta.get("comments", ""), "comment2": "", "link": "",
                                "nexus_id": "", "tags": [], "mod_path": str(mod_dir),
                                "is_dlc": False,
                            })
                        else:
                            nexus_id = self._normalize_nexus_id(meta.get("modid", ""))
                            link = self._build_nexus_link(nexus_id, meta.get("url", ""))
                            file_ids = meta.get("file_ids", [])
                            version_links = self._build_version_links(nexus_id, file_ids)
                            db["mods"].append({
                                "name": name, "display_name": meta.get("name", name), "active": active,
                                "priority": priority, "raw_index": priority, "is_separator": False,
                                "missing": not mod_dir.exists(), "deleted_from_disk": False,
                                "category": self._resolve_category(meta.get("category", ""), cats), "category_id": "",
                                "version": meta.get("version", ""), "installation": "",
                                "comment": meta.get("comments", ""), "comment2": "",
                                "link": link, "nexus_id": nexus_id, "tags": [],
                                "mod_path": str(mod_dir),
                                "file_ids": file_ids, "version_links": version_links,
                                "is_dlc": is_dlc,
                            })
                    self._save_database(db)
                else:
                    return {
                        "profile": self.profile_dir.name,
                        "mods": [], "separators": [],
                        "stats": {"total":0,"active":0,"inactive":0,"separators":0,"missing":0},
                        "csv_missing": True,
                        "csv_expected_path": str(self.store_dir / "modlist.csv"),
                        "csv_mo2_path": str(self.base_path / "modlist.csv"),
                    }

        # Si se fuerza import desde CSV
        if force_csv_import:
            csv_mods = self._read_csv_mods()
            if csv_mods is not None:
                db = self._merge_csv_into_db(db, csv_mods)
                self._save_database(db)

        # Sincronizacion con modlist.txt:
        # - light_sync=True  : MODO OPTIMIZADO para polling. Solo lee modlist.txt,
        #                      NO lee meta.ini. Cachea mtime para saltar procesamiento
        #                      si modlist.txt no cambio. Usado por auto-refresh.
        # - light_sync=False : sincronizacion completa. Lee meta.ini de cada mod
        #                      nuevo y enriquece comentarios. Usado por botones manuales.
        if light_sync and db is not None:
            # Auto-refresh optimizado: solo orden/activos/separadores
            changed = self._sync_order_only(db)
            if changed:
                self._save_database(db)
        else:
            # Sincronizar con modlist.txt (mods nuevos/eliminados, estado activo)
            db = self._sync_with_modlist_txt(db)
            # Enriquecer comentarios desde meta.ini SOLO si no se forzo import desde CSV
            # (cuando se importa desde CSV, los comentarios ya vienen del CSV y no deben
            # sobrescribirse con los del meta.ini)
            if not force_csv_import:
                self._enrich_comments_from_meta(db)
            self._save_database(db)

        # Aplicar filtros
        mods = db.get("mods", [])
        mods = self._filter_dlcs(mods)

        active_count = sum(1 for m in mods if m.get("active") and not m.get("is_separator"))
        separators = [m for m in mods if m.get("is_separator")]
        return {
            "profile": self.profile_dir.name,
            "mods": mods,
            "separators": separators,
            "stats": {
                "total": len(mods),
                "active": active_count,
                "inactive": len(mods) - active_count - len(separators),
                "separators": len(separators),
                "missing": sum(1 for m in mods if m.get("missing", False)),
            },
            "db_path": str(self.db_path),
            "csv_path": str(csv_path) if (csv_path := self._find_csv()) else None,
            # v6.3.1: exponer updated_at de la DB para que la UI detecte
            # cambios de comentarios/notas (el hash del polling lo incluye;
            # antes siempre venia vacio y la lista no se refrescaba al guardar)
            "updated_at": db.get("updated_at", "") if isinstance(db, dict) else "",
        }

    def read_modlist_with_memory(self, memory, light_sync=False):
        """Lee mods y aplica overrides del usuario (comentario 2, categoria, etc.).

        Args:
            memory: diccionario con overrides del usuario cargado desde memory.json.
            light_sync: si True, usa sincronizacion ligera (solo modlist.txt,
                        sin leer meta.ini). Optimizado para auto-refresh/polling.
        """
        data = self.read_modlist(light_sync=light_sync)
        by_name = {m["name"]: m for m in data["mods"]}

        # Aplicar overrides
        mem_mods = memory.get("mods", {})
        for modname, o in mem_mods.items():
            if modname in by_name:
                m = by_name[modname]
                m["category_override"] = o.get("category")
                # v6.3.0: el Comentario Personal es la nota (notes=) del
                # meta.ini. El override de memory.json solo se usa como valor
                # heredado cuando el meta.ini del mod NO tiene la clave notes
                # (mods que nunca se editaron con el nuevo sistema).
                if not m.get("_notes_meta"):
                    m["comment2"] = o.get("comment2", "")
                m["link_override"] = o.get("link_override")
                m["tags"] = o.get("tags", [])

        # Recalcular stats por si se anadieron overrides
        data["stats"] = self._calc_stats(data["mods"])
        return data

    # ------------------------------------------------------------------ #
    # Database.json management
    # ------------------------------------------------------------------ #
    def _load_database(self):
        """Carga database.json. Devuelve None si no existe."""
        if not self.db_path.exists():
            return None
        try:
            return json.loads(self.db_path.read_text(encoding="utf-8"))
        except Exception as e:
            if self.logger:
                self.logger.warning("Error cargando database.json: %s" % e)
            return None

    def _save_database(self, db):
        """Guarda database.json atomicamente."""
        try:
            db["updated_at"] = self._now_iso()
            tmp = self.db_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(db, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(str(tmp), str(self.db_path))
        except Exception as e:
            if self.logger:
                self.logger.exception("Error guardando database.json: %s" % e)

    @staticmethod
    def _now_iso():
        return datetime.datetime.now().isoformat(timespec="seconds")

    # ------------------------------------------------------------------ #
    # CSV reading (solo para inicializar o forzar actualizacion)
    # ------------------------------------------------------------------ #
    def _find_csv(self):
        """Busca el CSV de MO2 en varias ubicaciones.

        Orden de busqueda:
        1. <profile>/ModlistManager/modlist.csv (CSV generado por el plugin)
        2. <MO2>/modlist.csv (CSV exportado por MO2 manualmente)
        3. <profile>/modlist.csv
        """
        for c in [self.store_dir / "modlist.csv",
                  self.base_path / "modlist.csv",
                  self.profile_dir / "modlist.csv",
                  self.base_path / "Modlist.csv",
                  self.base_path / "MODLIST.csv"]:
            if c.exists() and c.stat().st_size > 0:
                return c
        return None

    def _read_csv_mods(self):
        """Lee el CSV de MO2 y devuelve lista de mods normalizada. None si no hay CSV."""
        csv_path = self._find_csv()
        if csv_path is None:
            return None
        return self._parse_csv(csv_path)

    def _parse_csv(self, csv_path):
        try:
            text = csv_path.read_text(encoding="utf-8-sig", errors="replace")
        except Exception:
            return []
        reader = csv.reader(io.StringIO(text))
        rows = list(reader)
        if len(rows) < 2:
            return []
        headers = [h.strip() for h in rows[0]]
        col_map = self._detect_columns(headers)
        mods = []
        for row in rows[1:]:
            if not row or all(not c.strip() for c in row):
                continue
            mod = self._build_mod_from_csv_row(row, col_map)
            if mod:
                mods.append(mod)
        mods.sort(key=lambda m: m["priority"])
        return mods

    def _detect_columns(self, headers):
        col_map = {}
        keywords = {
            "priority": ["prioridad", "priority"],
            "name": ["mod_nombre", "mod_name", "nombre", "name"],
            "state": ["mod_estado", "mod_state", "estado", "state", "status", "active"],
            "notes": ["columna_notas", "notes", "notas", "note", "comment"],
            "category": ["categoria_primaria", "category", "categoria"],
            "nexus_id": ["nexus_id", "nexusid", "modid"],
            "nexus_url": ["nexus_url", "nexusurl", "url"],
            "version": ["mod_version", "version"],
            "install_date": ["fecha_instalacion", "installation", "fecha"],
        }
        for key, words in keywords.items():
            for i, h in enumerate(headers):
                hl = h.lower()
                for w in words:
                    if w in hl:
                        col_map[key] = i
                        break
                if key in col_map:
                    break
        return col_map

    def _build_mod_from_csv_row(self, row, col_map):
        def get(key, default=""):
            idx = col_map.get(key)
            if idx is None or idx >= len(row):
                return default
            val = row[idx]
            # Limpiar comillas envolventes que MO2 anade a campos con espacios
            # El modulo csv de Python ya quita las comillas externas, pero MO2
            # a veces anade comillas dobles escapadas (ej: ""texto"") que quedan
            val = val.strip()
            # Si el valor empieza y termina con comilla, quitarlas
            if len(val) >= 2 and val[0] == '"' and val[-1] == '"':
                val = val[1:-1]
            # Tambien limpiar comillas dobles escapadas ("" -> ")
            val = val.replace('""', '"')
            return val.strip()

        try:
            priority = int(get("priority", "0"))
        except ValueError:
            priority = 0
        name = get("name")
        if not name:
            return None

        state_raw = get("state").lower().strip()
        active = state_raw in ("+","activo","active","checked","yes","true","1","x","on","enabled","v","\u2713")
        if state_raw == "-":
            active = False

        notes = get("notes")
        category = get("category")
        nexus_id = get("nexus_id")
        nexus_url = get("nexus_url")
        if not nexus_url and nexus_id and nexus_id != "0":
            nexus_url = f"https://www.nexusmods.com/skyrimspecialedition/mods/{nexus_id}"
        version = get("version")
        install_date = get("install_date")

        # Detectar si es un DLC o contenido del Creation Club.
        # En el CSV exportado por MO2, los DLCs y contenido del Creation Club
        # tienen prefijos especificos en el nombre:
        # - "DLC: <nombre>" (ej: "DLC: Dawnguard", "DLC: Dragonborn")
        # - "Creation Club: <nombre>" (ej: "Creation Club: ccvsvsse004-beafarmer")
        # En el modlist.txt, estos mods se marcan con el prefijo '*' en lugar de
        # '+' o '-'. Pero el CSV no tiene esa distincion, asi que usamos los
        # prefijos del nombre para detectarlos.
        name_stripped = name.strip()
        is_dlc = (name_stripped.lower().startswith("creation club:")
                  or name_stripped.lower().startswith("dlc:"))

        is_sep = name.lower().endswith("_separator")
        # El sufijo '_separator' es el unico indicador de separador.
        # MO2 lo usa exclusivamente para marcar separadores — ningun mod
        # normal tendria ese sufijo (romperia la lista de mods en MO2).

        display_name = name
        if is_sep:
            display_name = clean_sep_name(name)

        mod_dir = self.mods_dir / name
        missing = not mod_dir.exists()

        if is_sep:
            return {
                "name": name, "display_name": display_name, "active": active,
                "priority": priority, "raw_index": priority, "is_separator": True,
                "missing": missing, "deleted_from_disk": False, "category": "",
                "category_id": "", "version": "", "comment": notes, "comment2": "",
                "link": "", "nexus_id": "", "tags": [], "mod_path": str(mod_dir),
                "is_dlc": False,
            }
        return {
            "name": name, "display_name": display_name, "active": active,
            "priority": priority, "raw_index": priority, "is_separator": False,
            "missing": missing, "deleted_from_disk": False, "category": category,
            "category_id": "", "version": version, "installation": install_date,
            "comment": notes, "comment2": "", "link": nexus_url, "nexus_id": nexus_id,
            "tags": [], "mod_path": str(mod_dir),
            "is_dlc": is_dlc,
        }

    # ------------------------------------------------------------------ #
    # Sync con modlist.txt (no sobrescribe datos guardados)
    # ------------------------------------------------------------------ #
    def _sync_with_modlist_txt(self, db):
        """Sincroniza database.json con modlist.txt.

        - Mods nuevos en modlist.txt: se anaden a la DB (datos desde meta.ini).
        - Mods eliminados de modlist.txt:
          * Si es un mod normal: se marca deleted_from_disk=True y missing=True,
            pero se mantiene en la DB (con todos sus datos) para referencia.
          * Si es un separador: se ELIMINA completamente de la DB (los separadores
            no tienen datos valiosos que preservar).
        - Mods que siguen: se actualiza el estado activo/inactivo desde modlist.txt.
        - NO se sobrescriben: categoria, comentario, version, link, etc. guardados.
        """
        ordered = self._read_ordered_mods()
        if not ordered:
            return db

        cats = self._read_categories()
        mods = db.get("mods", [])

        # Normalizar nombres de separadores para comparar
        def norm(n):
            return n[:-len("_separator")] if n.lower().endswith("_separator") else n
        installed = set(name for name, _, _, _ in ordered)
        installed_norm = {norm(n) for n in installed}

        # Construir map de estado activo y prioridad desde modlist.txt
        active_states = {}
        priority_map = {}
        dlc_flags = {}
        for name, active, priority, is_dlc in ordered:
            active_states[name] = active
            priority_map[name] = priority
            dlc_flags[name] = is_dlc

        # Separar mods que siguen de los que se eliminaron
        # Los separadores eliminados se descartan; los mods eliminados se marcan
        kept_mods = []
        for mod in mods:
            name = mod["name"]
            name_norm = norm(name)
            # Si el mod sigue instalado
            if name in installed or name_norm in installed_norm:
                mod["deleted_from_disk"] = False
                mod_dir = self.mods_dir / name
                mod["missing"] = not mod_dir.exists()
                # Actualizar prioridad desde el orden de modlist.txt
                if name in priority_map:
                    mod["priority"] = priority_map[name]
                    mod["raw_index"] = priority_map[name]
                # Actualizar estado activo desde modlist.txt
                if name in active_states:
                    mod["active"] = active_states[name]
                elif name_norm in active_states:
                    mod["active"] = active_states[name_norm]
                # Actualizar flag is_dlc desde modlist.txt (lineas con '*')
                if name in dlc_flags:
                    mod["is_dlc"] = dlc_flags[name]
                # Si el mod existe en disco y NO es separador, leer meta.ini
                # para extraer file_ids y version_links (estos datos no estan
                # en el CSV inicial, solo en el meta.ini de cada mod)
                if not mod.get("is_separator") and mod_dir.exists():
                    meta = self._read_meta_ini(mod_dir)
                    # Actualizar categoria resolviendo ID a nombre
                    if not mod.get("category_override"):
                        cat_val = meta.get("category", "")
                        if cat_val:
                            mod["category"] = self._resolve_category(cat_val, cats)
                    file_ids = meta.get("file_ids", [])
                    mod["file_ids"] = file_ids
                    nexus_id = self._normalize_nexus_id(mod.get("nexus_id", "") or meta.get("modid", ""))
                    mod["version_links"] = self._build_version_links(nexus_id, file_ids)
                    # Si el mod era un stub (anadido por light sync sin datos),
                    # poblar TODOS los campos desde meta.ini
                    if mod.get("_pending_meta_sync"):
                        mod["nexus_id"] = nexus_id
                        mod["link"] = self._build_nexus_link(nexus_id, meta.get("url", ""))
                        if not mod.get("version"):
                            mod["version"] = meta.get("version", "")
                        if not mod.get("comment"):
                            mod["comment"] = meta.get("comments", "")
                        mod["display_name"] = meta.get("name", name)
                        mod["installation"] = meta.get("installation", "")
                # Limpiar flag _pending_meta_sync: el mod fue procesado con
                # meta.ini completo (o es separador/existente)
                mod.pop("_pending_meta_sync", None)
                kept_mods.append(mod)
            else:
                # Mod fue eliminado
                if mod.get("is_separator"):
                    # Separador eliminado: descartar completamente
                    continue
                else:
                    # Mod eliminado: mantener con marca de deleted_from_disk
                    mod["deleted_from_disk"] = True
                    mod["missing"] = True
                    mod["active"] = False
                    kept_mods.append(mod)

        mods = kept_mods
        db_names = {m["name"] for m in mods}
        db_names_norm = {norm(n) for n in db_names}

        # Anadir mods nuevos (en modlist.txt pero no en DB)
        # Omitir mods que el usuario ha olvidado explicitamente (db["_forgotten"])
        forgotten = set(db.get("_forgotten", []))
        for name in installed:
            name_norm = norm(name)
            if name in db_names or name_norm in db_names_norm:
                continue
            mod_dir = self.mods_dir / name
            # Si el mod fue olvidado por el usuario Y la carpeta no existe en
            # disco, no volver a agregarlo. Si la carpeta existe (el usuario
            # reinstalo el mod), si agregarlo y quitarlo de _forgotten.
            if name in forgotten and not mod_dir.exists():
                continue
            if name in forgotten and mod_dir.exists():
                # El mod fue reinstalado: quitar de forgotten para que vuelva a la normalidad
                forgotten.discard(name)
            meta = self._read_meta_ini(mod_dir)
            # Usar prioridad del orden de modlist.txt
            priority = priority_map.get(name, 999999)
            is_sep = self._is_separator(name, meta)
            active = active_states.get(name, True)
            if is_sep:
                display = clean_sep_name(meta.get("name", "") or name)
                mods.append({
                    "name": name, "display_name": display, "active": active,
                    "priority": priority, "raw_index": priority, "is_separator": True,
                    "missing": not mod_dir.exists(), "deleted_from_disk": False,
                    "category": "", "category_id": "", "version": "",
                    "comment": meta.get("comments", ""), "comment2": "", "link": "",
                    "nexus_id": "", "tags": [], "mod_path": str(mod_dir),
                    "is_dlc": False,
                })
            else:
                nexus_id = self._normalize_nexus_id(meta.get("modid", ""))
                link = self._build_nexus_link(nexus_id, meta.get("url", ""))
                file_ids = meta.get("file_ids", [])
                version_links = self._build_version_links(nexus_id, file_ids)
                mods.append({
                    "name": name, "display_name": meta.get("name", name), "active": active,
                    "priority": priority, "raw_index": priority, "is_separator": False,
                    "missing": not mod_dir.exists(), "deleted_from_disk": False,
                    "category": self._resolve_category(meta.get("category", ""), cats), "category_id": "",
                    "version": meta.get("version", ""), "installation": "",
                    "comment": meta.get("comments", ""), "comment2": "",
                    "link": link, "nexus_id": nexus_id, "tags": [],
                    "mod_path": str(mod_dir),
                    "file_ids": file_ids, "version_links": version_links,
                    "is_dlc": dlc_flags.get(name, False),
                })

        # Re-ordenar por prioridad
        mods.sort(key=lambda m: m["priority"])
        db["mods"] = mods
        # Guardar la lista de forgotten actualizada (puede haber cambiado si
        # algun mod fue reinstalado)
        db["_forgotten"] = sorted(forgotten)
        return db

    def _sync_order_only(self, db):
        """Sincronizacion LIGERA para auto-refresh (polling optimizado).

        Solo lee modlist.txt. NO lee meta.ini de ningun mod.

        Actualiza:
          - Prioridad (orden de las lineas en modlist.txt)
          - Estado activo/inactivo
          - Flag `missing` (verificando si la carpeta existe, sin leer meta.ini)
          - Mods nuevos: anadidos como STUB con datos vacios y flag
            `_pending_meta_sync=True`. El usuario debe usar "Sincronizar desde
            MO2" o "Actualizar desde CSV" para poblar los datos completos.
          - Mods eliminados: marcados como deleted_from_disk (o eliminados
            completamente si son separadores).

        NO actualiza (se actualizan solo con botones manuales):
          - version, categoria, nexus_id, link, comentarios MO2,
            file_ids, version_links.

        Optimizacion adicional: cachea mtime+size de modlist.txt. Si el archivo
        no cambio desde la ultima llamada, retorna False inmediatamente sin
        procesar nada (sin leer modlist.txt, sin iterar la DB).

        Returns:
            True si se detectaron cambios (la DB fue modificada, el llamador
            deberia guardarla). False si modlist.txt no cambio desde la ultima
            llamada (la DB no se toco, no hace falta guardarla).
        """
        path = self.profile_dir / "modlist.txt"
        if not path.exists():
            return False
        try:
            st = path.stat()
        except Exception:
            return False

        # Cache check: si modlist.txt no cambio desde la ultima vez, no hacer nada
        cur_mtime = st.st_mtime
        cur_size = st.st_size
        if (getattr(self, "_modlist_mtime_cache", 0) == cur_mtime and
            getattr(self, "_modlist_size_cache", 0) == cur_size):
            return False

        # Actualizar cache antes de procesar (incluso si algo falla despues,
        # no queremos re-intentar en cada poll)
        self._modlist_mtime_cache = cur_mtime
        self._modlist_size_cache = cur_size

        ordered = self._read_ordered_mods()
        if not ordered:
            return False

        mods = db.get("mods", [])

        def norm(n):
            return n[:-len("_separator")] if n.lower().endswith("_separator") else n
        installed = set(name for name, _, _, _ in ordered)
        installed_norm = {norm(n) for n in installed}

        # Mapas de estado activo y prioridad desde modlist.txt
        active_states = {}
        priority_map = {}
        dlc_flags = {}
        for name, active, priority, is_dlc in ordered:
            active_states[name] = active
            priority_map[name] = priority
            dlc_flags[name] = is_dlc

        # Procesar mods existentes en la DB
        kept_mods = []
        for mod in mods:
            name = mod["name"]
            name_norm = norm(name)
            if name in installed or name_norm in installed_norm:
                # Mod sigue instalado: actualizar prioridad y estado activo
                mod["deleted_from_disk"] = False
                mod_dir = self.mods_dir / name
                mod["missing"] = not mod_dir.exists()
                if name in priority_map:
                    mod["priority"] = priority_map[name]
                    mod["raw_index"] = priority_map[name]
                if name in active_states:
                    mod["active"] = active_states[name]
                elif name_norm in active_states:
                    mod["active"] = active_states[name_norm]
                # Actualizar flag is_dlc desde modlist.txt (lineas con '*')
                if name in dlc_flags:
                    mod["is_dlc"] = dlc_flags[name]
                # Limpiar flag _pending_meta_sync si el mod sigue en la lista
                # (solo se setea para mods nuevos, no para los que ya estaban)
                kept_mods.append(mod)
            else:
                # Mod fue eliminado de modlist.txt
                if mod.get("is_separator"):
                    # Separador eliminado: descartar completamente
                    continue
                else:
                    # Mod eliminado: mantener con marca de deleted_from_disk
                    mod["deleted_from_disk"] = True
                    mod["missing"] = True
                    mod["active"] = False
                    kept_mods.append(mod)

        mods = kept_mods
        db_names = {m["name"] for m in mods}
        db_names_norm = {norm(n) for n in db_names}

        # Anadir mods nuevos detectados en modlist.txt (sin leer meta.ini)
        forgotten = set(db.get("_forgotten", []))
        for name in installed:
            name_norm = norm(name)
            if name in db_names or name_norm in db_names_norm:
                continue
            mod_dir = self.mods_dir / name
            # Respetar la lista de forgotten
            if name in forgotten and not mod_dir.exists():
                continue
            if name in forgotten and mod_dir.exists():
                forgotten.discard(name)
            priority = priority_map.get(name, 999999)
            active = active_states.get(name, True)
            # Heuristica sin meta.ini: SOLO sufijo _separator.
            # El prefijo '_' NO es indicador de separador (falsos positivos
            # con mods como '_Fuse00_ArmorRagnar_Vanilla').
            is_sep = name.lower().endswith("_separator")
            if is_sep:
                display = clean_sep_name(name)
                mods.append({
                    "name": name, "display_name": display, "active": active,
                    "priority": priority, "raw_index": priority, "is_separator": True,
                    "missing": not mod_dir.exists(), "deleted_from_disk": False,
                    "category": "", "category_id": "", "version": "",
                    "comment": "", "comment2": "", "link": "",
                    "nexus_id": "", "tags": [], "mod_path": str(mod_dir),
                    "_pending_meta_sync": True,
                    "is_dlc": False,
                })
            else:
                # Stub de mod nuevo: datos vacios, pendiente de sync manual
                mods.append({
                    "name": name, "display_name": name, "active": active,
                    "priority": priority, "raw_index": priority, "is_separator": False,
                    "missing": not mod_dir.exists(), "deleted_from_disk": False,
                    "category": "", "category_id": "", "version": "",
                    "comment": "", "comment2": "", "link": "",
                    "nexus_id": "", "tags": [], "mod_path": str(mod_dir),
                    "_pending_meta_sync": True,
                    "is_dlc": dlc_flags.get(name, False),
                })

        # Re-ordenar por prioridad
        mods.sort(key=lambda m: m["priority"])
        db["mods"] = mods
        db["_forgotten"] = sorted(forgotten)
        return True

    def _read_active_states(self):
        """Lee modlist.txt y devuelve {name: bool_active}."""
        path = self.profile_dir / "modlist.txt"
        if not path.exists():
            return {}
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except Exception:
            return {}
        states = {}
        for raw in text.splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line[0] in ("+", "-", "*"):
                states[line[1:].strip()] = (line[0] in ("+", "*"))
        return states

    def _read_installed_mod_names(self):
        """Lee modlist.txt y devuelve un set con los nombres de mods instalados."""
        return set(self._read_active_states().keys())

    def _read_ordered_mods(self):
        """Lee modlist.txt y devuelve una lista ordenada de tuplas.

        Cada tupla es (name, active, priority, is_dlc).

        Formato de modlist.txt de MO2:
        - Lineas que empiezan con '+' = mod activo
        - Lineas que empiezan con '-' = mod inactivo
        - Lineas que empiezan con '*' = DLC / plugin del juego (siempre activo)
          MO2 usa '*' para marcar DLCs oficiales (Skyrim.esm, Update.esm,
          Dawnguard.esm, etc.) y contenido del Creation Club.

        La prioridad se infiere del orden de las lineas en modlist.txt.
        MO2 guarda modlist.txt en orden INVERSO: la ultima linea tiene
        prioridad 0, la primera tiene la prioridad mas alta.
        Formula: priority = total_lines - line_number (0-indexed)
        Esto replica el campo Mod_Prioridad del CSV exportado por MO2.
        """
        path = self.profile_dir / "modlist.txt"
        if not path.exists():
            return []
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except Exception:
            return []
        lines = []
        for raw in text.splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line[0] in ("+", "-", "*"):
                name = line[1:].strip()
                active = line[0] in ("+", "*")
                is_dlc = (line[0] == "*")
                lines.append((name, active, is_dlc))
        total = len(lines)
        # Asignar prioridad: ultima linea = 0, primera = total-1
        result = []
        for i, (name, active, is_dlc) in enumerate(lines):
            priority = total - 1 - i
            result.append((name, active, priority, is_dlc))
        return result

    # ------------------------------------------------------------------ #
    # Helpers reutilizables (construyen nexus_id, link, version_links)
    # ------------------------------------------------------------------ #
    @staticmethod
    def _normalize_nexus_id(raw_nexus_id):
        """Normaliza un nexus_id leido de meta.ini o CSV.
        Devuelve "" si es None, "0", o vacio. Sino devuelve el string sin espacios."""
        if not raw_nexus_id:
            return ""
        nid = str(raw_nexus_id).strip()
        if nid == "0":
            return ""
        return nid

    @staticmethod
    def _build_nexus_link(nexus_id, fallback_url=""):
        """Construye la URL del mod en Nexus.
        Si hay nexus_id, devuelve la URL canonica.
        Si no, devuelve fallback_url (url del meta.ini o "" si no hay)."""
        if nexus_id:
            return f"https://www.nexusmods.com/skyrimspecialedition/mods/{nexus_id}"
        return fallback_url or ""

    @staticmethod
    def _build_version_links(nexus_id, file_ids):
        """Construye la lista de enlaces de version especifica a partir de
        nexus_id y file_ids. Si no hay nexus_id o file_ids, devuelve []."""
        if not nexus_id or not file_ids:
            return []
        return [
            f"https://www.nexusmods.com/skyrimspecialedition/mods/{nexus_id}?tab=files&file_id={fid}"
            for fid in file_ids
        ]

    @staticmethod
    def _norm_sep_name(name):
        """Normaliza nombres de separadores para comparacion.
        Si el nombre termina en '_separator' (case-insensitive), lo quita."""
        return name[:-len("_separator")] if name.lower().endswith("_separator") else name

    # ------------------------------------------------------------------ #
    # Merge CSV into DB (forzar actualizacion de datos sin perder comentarios)
    # ------------------------------------------------------------------ #
    def _merge_csv_into_db(self, db, csv_mods):
        """Merge datos del CSV en la DB existente (actualizacion forzada).

        Actualizar desde CSV = recargar todo desde MO2.
        Sobrescribe: priority, category, version, nexus_id, link, comment, active.
        Mantiene: comment2 (comentario personal del usuario), tags.
        Elimina: mods que estan en la DB pero no en el CSV (mods eliminados de MO2).
        NO mantiene: category_override, link_override (se resetean a los del CSV).
        """
        db_mods = db.get("mods", [])
        csv_by_name = {m["name"]: m for m in csv_mods}

        # Normalizar nombres de separadores
        def norm(n):
            return n[:-len("_separator")] if n.lower().endswith("_separator") else n
        csv_by_name_norm = {norm(n): m for n, m in csv_by_name.items()}

        # Conjunto de nombres del CSV para saber que mantener
        csv_names = set()
        csv_names_norm = set()
        for m in csv_mods:
            csv_names.add(m["name"])
            csv_names_norm.add(norm(m["name"]))

        # Filtrar: solo mantener mods de la DB que esten en el CSV
        # (preservando comment2 y tags del usuario)
        kept_mods = []
        for mod in db_mods:
            name = mod["name"]
            name_norm = norm(name)
            if name in csv_names or name_norm in csv_names_norm:
                # El mod esta en el CSV: actualizar datos forzadamente
                csv_mod = csv_by_name.get(name) or csv_by_name_norm.get(name_norm)
                if csv_mod:
                    mod["priority"] = csv_mod["priority"]
                    mod["raw_index"] = csv_mod["raw_index"]
                    mod["category"] = csv_mod.get("category", "")
                    mod["category_override"] = None
                    mod["version"] = csv_mod.get("version", "")
                    mod["nexus_id"] = csv_mod.get("nexus_id", "")
                    mod["link"] = csv_mod.get("link", "")
                    mod["link_override"] = None
                    mod["comment"] = csv_mod.get("comment", "")
                    mod["active"] = csv_mod.get("active", False)
                    mod["missing"] = csv_mod.get("missing", False)
                    mod["deleted_from_disk"] = False
                    # Actualizar flag is_dlc desde el CSV
                    # (en CSV se detecta por prefijo "Creation Club:" o "DLC:")
                    mod["is_dlc"] = csv_mod.get("is_dlc", False)
                    # NO tocar: comment2, tags (esos son del usuario)
                # Leer meta.ini para extraer file_ids y version_links
                # (estos datos no estan en el CSV, solo en el meta.ini)
                if not mod.get("is_separator"):
                    mod_dir = self.mods_dir / name
                    if mod_dir.exists():
                        meta = self._read_meta_ini(mod_dir)
                        file_ids = meta.get("file_ids", [])
                        mod["file_ids"] = file_ids
                        nexus_id = self._normalize_nexus_id(mod.get("nexus_id", "") or meta.get("modid", ""))
                        mod["version_links"] = self._build_version_links(nexus_id, file_ids)
                # CSV import: el mod tiene datos completos del CSV, limpiar flag
                mod.pop("_pending_meta_sync", None)
                kept_mods.append(mod)
            # Si el mod no esta en el CSV, se descarta (eliminado de MO2)

        # Anadir mods del CSV que no estan en la DB (mods nuevos)
        # Si el mod estaba en _forgotten pero ahora esta en el CSV, quitarlo de
        # _forgotten (el usuario esta re-importando intencionalmente)
        db_names = {m["name"] for m in kept_mods}
        db_names_norm = {norm(n) for n in db_names}
        forgotten = set(db.get("_forgotten", []))
        for csv_mod in csv_mods:
            name = csv_mod["name"]
            name_norm = norm(name)
            if name in db_names or name_norm in db_names_norm:
                continue
            # Leer meta.ini para extraer file_ids y version_links
            # (no estan en el CSV, solo en el meta.ini de cada mod)
            if not csv_mod.get("is_separator"):
                mod_dir = self.mods_dir / name
                if mod_dir.exists():
                    meta = self._read_meta_ini(mod_dir)
                    file_ids = meta.get("file_ids", [])
                    csv_mod["file_ids"] = file_ids
                    nexus_id = self._normalize_nexus_id(csv_mod.get("nexus_id", "") or meta.get("modid", ""))
                    csv_mod["version_links"] = self._build_version_links(nexus_id, file_ids)
            kept_mods.append(csv_mod)
            # Quitar de _forgotten si estaba (re-importacion intencional)
            forgotten.discard(name)
            forgotten.discard(name_norm)

        # Re-ordenar
        kept_mods.sort(key=lambda m: m["priority"])
        db["mods"] = kept_mods
        # Guardar _forgotten actualizado
        if "_forgotten" in db or forgotten:
            db["_forgotten"] = sorted(forgotten)
        return db

    # ------------------------------------------------------------------ #
    # Refresh from MO2 (lee meta.ini de todos los mods como MO2 hace)
    # ------------------------------------------------------------------ #
    def refresh_from_mo2(self):
        """Lee meta.ini de todos los mods instalados y actualiza database.json.

        Esto es equivalente a lo que hace MO2 cuando exportas a CSV:
        lee modlist.txt para saber que mods estan instalados y su estado,
        y lee meta.ini de cada mod para obtener version, categoria,
        nexus_id, link y comentarios.

        La prioridad se obtiene del ORDEN de las lineas en modlist.txt
        (igual que MO2 lo hace al exportar a CSV con Mod_Prioridad).

        Actualiza database.json SIN perder los overrides del usuario
        (comentario 2, categoria editada, link editado, tags).
        """
        db = self._load_database()
        if db is None:
            # Si no hay DB, crearla desde cero leyendo meta.ini
            db = {"mods": [], "created_at": self._now_iso(), "updated_at": self._now_iso()}

        # Usar _read_ordered_mods para obtener prioridad del orden de modlist.txt
        ordered = self._read_ordered_mods()
        cats = self._read_categories()
        # Construir dict de prioridades, estados activos y flags DLC
        priority_map = {}
        active_states = {}
        dlc_flags = {}
        for name, active, priority, is_dlc in ordered:
            priority_map[name] = priority
            active_states[name] = active
            dlc_flags[name] = is_dlc

        def norm(n):
            return n[:-len("_separator")] if n.lower().endswith("_separator") else n

        db_mods = db.get("mods", [])
        db_by_name = {}
        db_by_name_norm = {}
        for m in db_mods:
            db_by_name[m["name"]] = m
            db_by_name_norm[norm(m["name"])] = m

        updated_mods = []
        seen_names = set()

        # Primero: procesar todos los mods instalados (en orden de modlist.txt)
        # La prioridad viene del orden de las lineas en modlist.txt

        # Cargar lista de forgotten para no volver a agregar mods olvidados
        forgotten = set(db.get("_forgotten", []))

        for name, active, priority, is_dlc in ordered:
            name_norm = norm(name)
            mod_dir = self.mods_dir / name
            meta = self._read_meta_ini(mod_dir)

            is_sep = self._is_separator(name, meta)

            # Buscar si ya existe en la DB
            existing = db_by_name.get(name) or db_by_name_norm.get(name_norm)

            if existing:
                # Actualizar prioridad desde el orden de modlist.txt
                existing["priority"] = priority
                existing["raw_index"] = priority
                # Tambien actualizar: estado activo, version, nexus, link, comentario
                existing["active"] = active
                existing["deleted_from_disk"] = False
                existing["missing"] = not mod_dir.exists()
                existing["is_dlc"] = is_dlc

                # Version: siempre actualizar desde meta.ini
                existing["version"] = meta.get("version", existing.get("version", ""))

                # Categoria: actualizar desde meta.ini resolviendo ID a nombre
                if not existing.get("category_override"):
                    cat_val = meta.get("category", "")
                    if cat_val:
                        existing["category"] = self._resolve_category(cat_val, cats)

                # Nexus ID y link: solo si no hay override
                nexus_id = self._normalize_nexus_id(meta.get("modid", ""))
                if nexus_id:
                    existing["nexus_id"] = nexus_id
                if not existing.get("link_override"):
                    existing["link"] = self._build_nexus_link(nexus_id, meta.get("url", "") or existing.get("link", ""))

                # file_ids y version_links desde [installedFiles] del meta.ini
                file_ids = meta.get("file_ids", [])
                existing["file_ids"] = file_ids
                existing["version_links"] = self._build_version_links(nexus_id, file_ids)

                # Comentario MO2 (comments=): meta.ini SIEMPRE es la fuente de
                # la verdad. v6.3.0: se quito el flag _comment_user_edited que
                # impedia ver en el plugin los cambios hechos en MO2.
                if mod_dir.exists():
                    meta_comment = (meta.get("comments", "") or "").strip()
                    existing["comment"] = meta_comment
                    # Comentario personal (notes=): la nota de MO2 manda sobre
                    # el valor heredado del plugin (memory.json). _notes_meta
                    # marca que el meta.ini TIENE la clave notes (aunque este
                    # vacia), para que el override antiguo no la tape.
                    if "notes" in meta:
                        existing["comment2"] = meta["notes"]
                        existing["_notes_meta"] = True
                    else:
                        existing.pop("_notes_meta", None)

                # Display name para separadores
                if is_sep:
                    existing["display_name"] = clean_sep_name(existing.get("display_name", name))

                # Limpiar flag _pending_meta_sync: este mod fue procesado con
                # meta.ini completo, ya no esta pendiente de sync manual
                existing.pop("_pending_meta_sync", None)

                updated_mods.append(existing)
                seen_names.add(existing["name"])
            else:
                # Mod nuevo: usar prioridad del orden de modlist.txt
                # Si el mod fue olvidado por el usuario Y la carpeta no existe,
                # no volver a agregarlo. Si la carpeta existe (reinstalado),
                # agregarlo y quitarlo de _forgotten.
                if name in forgotten and not mod_dir.exists():
                    continue
                if name in forgotten and mod_dir.exists():
                    forgotten.discard(name)
                # Usar la prioridad del orden de modlist.txt
                if is_sep:
                    display = clean_sep_name(meta.get("name", "") or name)
                    new_mod = {
                        "name": name, "display_name": display, "active": active,
                        "priority": priority, "raw_index": priority, "is_separator": True,
                        "missing": not mod_dir.exists(), "deleted_from_disk": False,
                        "category": "", "category_id": "", "version": "",
                        "comment": meta.get("comments", ""), "comment2": meta.get("notes", ""), "link": "",
                        "nexus_id": "", "tags": [], "mod_path": str(mod_dir),
                        "is_dlc": False,
                    }
                    # v6.3.0: separadores tambien usan notes= como comentario
                    # personal cuando el meta.ini la trae
                    if "notes" in meta:
                        new_mod["_notes_meta"] = True
                else:
                    nexus_id = self._normalize_nexus_id(meta.get("modid", ""))
                    link = self._build_nexus_link(nexus_id, meta.get("url", ""))
                    file_ids = meta.get("file_ids", [])
                    version_links = self._build_version_links(nexus_id, file_ids)
                    new_mod = {
                        "name": name, "display_name": meta.get("name", name), "active": active,
                        "priority": priority, "raw_index": priority, "is_separator": False,
                        "missing": not mod_dir.exists(), "deleted_from_disk": False,
                        "category": self._resolve_category(meta.get("category", ""), cats), "category_id": "",
                        "version": meta.get("version", ""), "installation": "",
                        "comment": meta.get("comments", ""), "comment2": meta.get("notes", ""),
                        "link": link, "nexus_id": nexus_id, "tags": [],
                        "mod_path": str(mod_dir),
                        "file_ids": file_ids, "version_links": version_links,
                        "is_dlc": is_dlc,
                    }
                    # v6.3.0: marcar si el meta.ini trae la clave notes (la
                    # nota de MO2 tiene prioridad sobre el valor heredado)
                    if "notes" in meta:
                        new_mod["_notes_meta"] = True
                    # Limpiar flag _pending_meta_sync: mod nuevo ya tiene datos completos
                    new_mod.pop("_pending_meta_sync", None)
                updated_mods.append(new_mod)
                seen_names.add(name)

        # Segundo: mantener mods eliminados (para referencia) y descartar separadores eliminados
        for mod in db_mods:
            name = mod["name"]
            name_norm = norm(name)
            if name in seen_names or name_norm in seen_names:
                continue  # ya procesado arriba
            # Este mod ya no esta instalado
            if mod.get("is_separator"):
                # Separador eliminado: descartar
                continue
            else:
                # Mod eliminado: mantener con marca
                mod["deleted_from_disk"] = True
                mod["missing"] = True
                mod["active"] = False
                updated_mods.append(mod)

        # Ordenar por prioridad
        updated_mods.sort(key=lambda m: m["priority"])
        db["mods"] = updated_mods
        # Guardar _forgotten actualizado (puede haber cambiado si algun mod fue reinstalado)
        if "_forgotten" in db or forgotten:
            db["_forgotten"] = sorted(forgotten)
        self._save_database(db)
        return db

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    def _is_separator(self, name, meta=None):
        """Detecta si un mod es un separador de MO2.

        MO2 marca los separadores con el sufijo '_separator' en el nombre.
        Esto es definitivo: si el nombre termina asi, ES un separador.

        El parametro meta se mantiene por compatibilidad con llamadas
        existentes pero ya no se usa — la deteccion es 100% por nombre.

        IMPORTANTE: el prefijo '_' NO es indicador de separador. Hay mods
        normales como '_Fuse00_ArmorRagnar_Vanilla' que empiezan con '_' pero
        no son separadores. Solo el sufijo '_separator' indica separador.
        """
        return name.lower().endswith("_separator")

    def _read_categories(self):
        """Lee categories.dat de MO2 y devuelve {id: name}.

        El archivo tiene formato: ID|Name|0 (una linea por categoria)
        Se busca en: <MO2_base>/categories.dat

        Si no se encuentra el archivo, se usa un mapa predefinido con las
        categorias de Skyrim Special Edition obtenidas de:
        https://www.nexusmods.com/skyrimspecialedition/mods/98116

        Cachea por (mtime, size) del categories.dat para evitar releerlo
        en cada llamada (se llama en read_modlist, _sync_with_modlist_txt,
        refresh_from_mo2, etc.).
        """
        cat_path = self.base_path / "categories.dat"
        if cat_path.exists():
            try:
                st = cat_path.stat()
                cache = getattr(self, "_cats_cache", None)
                if cache is None:
                    cache = {}
                    self._cats_cache = cache
                cached = cache.get(str(cat_path))
                if cached and cached[0] == st.st_mtime and cached[1] == st.st_size:
                    return cached[2]

                cats = {}
                for line in cat_path.read_text(encoding="utf-8", errors="replace").splitlines():
                    line = line.strip()
                    if not line or "|" not in line:
                        continue
                    parts = line.split("|")
                    if len(parts) >= 2:
                        cat_id = parts[0].strip()
                        cat_name = parts[1].strip()
                        if cat_id and cat_name:
                            cats[cat_id] = cat_name
                if cats:
                    cache[str(cat_path)] = (st.st_mtime, st.st_size, cats)
                    return cats
            except Exception:
                pass
        # Fallback: categorias predefinidas de Skyrim Special Edition
        # Fuente: https://www.nexusmods.com/skyrimspecialedition/mods/98116
        return {
            "1": "Skyrim Special Edition", "2": "Buildings", "3": "Gameplay",
            "4": "Guilds/Factions", "5": "Body, Face, and Hair",
            "6": "Items and Objects - Player", "7": "Miscellaneous",
            "8": "Models and Textures", "9": "NPC",
            "10": "Races, Classes, and Birthsigns", "11": "Quests and Adventures",
            "12": "Weapons and Armour", "13": "Utilities", "14": "Cheats and God items",
            "15": "User Interface", "16": "Save Games", "17": "Animation",
            "18": "Cities, Towns, Villages, and Hamlets", "19": "Armour",
            "20": "Weapons", "21": "Clothing and Accessories",
            "22": "Visuals and Graphics", "23": "Followers & Companions - Creatures",
            "24": "Player homes", "25": "Skills and Leveling", "26": "Environmental",
            "27": "Magic - Spells & Enchantments", "28": "Stealth", "29": "Combat",
            "30": "Immersion", "31": "Overhauls", "32": "Modders Resources",
            "33": "Creatures and Mounts", "34": "Patches",
            "35": "Items and Objects - World", "36": "Dungeons",
            "37": "Locations -  New", "38": "Locations - Vanilla",
            "39": "Collectables, Treasure Hunts, and Puzzles", "40": "Magic - Gameplay",
            "41": "Alchemy", "42": "Bug Fixes", "43": "Followers & Companions",
            "44": "Presets - ENB and ReShade", "45": "Crafting",
            "46": "Armour - Shields", "47": "Shouts", "48": "VR", "49": "Audio",
            "-1": "",
        }

    def _resolve_category(self, cat_value, cats_map):
        """Convierte un ID de categoria a su nombre.

        meta.ini guarda el category como un numero con comillas y coma:
        category="15," o category=42. o category="-1,"
        categories.dat lo mapea: 15|User Interface|0
        Tambien limpia comillas dobles, comas y puntos finales.
        """
        if not cat_value:
            return ""
        # Limpiar: quitar comillas dobles, comas finales, puntos finales, espacios
        cat_clean = cat_value.strip()
        cat_clean = cat_clean.strip('"').strip("'").strip()
        cat_clean = cat_clean.rstrip(",").rstrip(".").strip()
        cat_clean = cat_clean.strip('"').strip("'").strip()
        if not cat_clean:
            return ""
        # Si ya es texto (no numero), devolverlo tal cual
        if not cat_clean.lstrip("-").isdigit():
            return cat_clean
        # Buscar en el mapa de categorias
        return cats_map.get(cat_clean, cat_value)

    def _read_meta_ini(self, mod_dir):
        """Lee meta.ini de un mod y devuelve dict con los campos relevantes.

        Cachea por (mtime, size) para evitar releer el mismo archivo cuando
        se llama multiples veces en la misma sesion (por ejemplo, en
        _enrich_comments_from_meta que lee comments y luego version).
        El cache se invalida automaticamente si el archivo cambia en disco.

        NOTA sobre comillas: MO2 guarda los valores de meta.ini con comillas
        dobles externas cuando contienen espacios o caracteres especiales:
          comments=ya instale parches              (sin comillas)
          comments="ultima version para 1.6.1170"  (con comillas)
        configparser NO quita estas comillas automaticamente, asi que
        las quitamos manualmente con _strip_meta_quotes().
        """
        meta_path = mod_dir / "meta.ini"
        if not meta_path.exists():
            return {}
        try:
            st = meta_path.stat()
        except Exception:
            return {}

        # Cache hit: si el archivo no cambio, devolver cache
        cache_key = str(meta_path)
        cache = getattr(self, "_meta_cache", None)
        if cache is None:
            cache = {}
            self._meta_cache = cache
        cached = cache.get(cache_key)
        if cached and cached[0] == st.st_mtime and cached[1] == st.st_size:
            return cached[2]

        try:
            cp = configparser.ConfigParser(interpolation=None, strict=False)
            # utf-8-sig: tolera el BOM UTF-8 que algunos editores dejan
            # (sin el, \ufeff[General] no se detecta como seccion)
            cp.read(meta_path, encoding="utf-8-sig")
        except Exception:
            return {}
        out = {}
        if cp.has_section("General"):
            for k in ("modid","name","version","installation","category",
                      "comments","tags","nexusFileStatus","notes","priority","url"):
                if cp.has_option("General", k):
                    if k == "comments":
                        # v6.3.0: desescapar igual que el lector de QSettings
                        # de MO2, para que \n, \xNN (acentos) y comillas se
                        # muestren como texto real y no como escapes literales.
                        raw = cp.get("General", k, fallback="")
                        out[k] = _try_utf8_fixup(qt_ini_unescape_string(raw.strip()))
                    elif k == "notes":
                        # v6.3.0: notes= es el "comentario personal" y MO2 lo
                        # guarda como HTML de QTextEdit. Se desescapa como
                        # QSettings y se extrae SOLO el texto visible. La clave
                        # existe en out aunque el texto sea vacio (permite
                        # distinguir "nota vacia" de "sin clave notes").
                        raw = cp.get("General", k, fallback="")
                        out[k] = _try_utf8_fixup(qt_notes_to_text(
                            qt_ini_unescape_string(raw.strip())))
                    else:
                        # .strip() quita espacios externos, _strip_meta_quotes
                        # quita comillas dobles externas que MO2 anade cuando
                        # el valor contiene espacios o caracteres especiales.
                        raw = cp.get("General", k, fallback="").strip()
                        out[k] = self._strip_meta_quotes(raw)
        # Leer la seccion [installedFiles] para obtener el file_id
        # Estructura tipica:
        #   [installedFiles]
        #   size=1
        #   1\modid=131938
        #   1\fileid=731810
        # Un mod puede tener varios archivos instalados (size=2, 3, ...)
        file_ids = []
        if cp.has_section("installedFiles"):
            try:
                size = cp.getint("installedFiles", "size", fallback=0)
            except Exception:
                size = 0
            for i in range(1, size + 1):
                fid = cp.get("installedFiles", f"{i}\\fileid", fallback="").strip()
                if fid and fid != "0":
                    file_ids.append(fid)
        if file_ids:
            out["file_ids"] = file_ids
            out["file_id"] = file_ids[0]  # primer file_id para compatibilidad
        # Guardar en cache
        cache[cache_key] = (st.st_mtime, st.st_size, out)
        return out

    @staticmethod
    def _strip_meta_quotes(value):
        """Quita comillas dobles externas de un valor de meta.ini.

        MO2 guarda algunos valores con comillas dobles cuando contienen
        espacios o caracteres especiales (ej: comments="texto con espacios").
        configparser NO las quita, asi que lo hacemos manualmente.

        Solo quita comillas EXTERNAS (la primera y ultima si ambas son '"').
        No toca comillas internas (ej: si el comentario tiene "texto" en medio).
        """
        if not value or len(value) < 2:
            return value
        if value[0] == '"' and value[-1] == '"':
            return value[1:-1]
        return value

    def _invalidate_meta_cache(self, mod_dir=None):
        """Invalida el cache de meta.ini.
        Si se pasa mod_dir, solo invalida ese mod. Si no, invalida todo."""
        cache = getattr(self, "_meta_cache", None)
        if cache is None:
            return
        if mod_dir is None:
            cache.clear()
        else:
            cache.pop(str(mod_dir / "meta.ini"), None)

    def _enrich_comments_from_meta(self, db):
        """Carga comentarios desde meta.ini de cada mod (mods Y separadores).

        v6.3.0: meta.ini es SIEMPRE la fuente de la verdad para:
        - comments= (Comentario MO2) -> mod["comment"]
        - notes= (Comentario Personal, texto visible del HTML de MO2)
          -> mod["comment2"] + flag _notes_meta
        Se elimino el flag _comment_user_edited: los cambios hechos en MO2
        deben verse en el plugin tras actualizar/sincronizar. El flag
        _notes_meta indica que el meta.ini TIENE la clave notes, para que el
        override heredado de memory.json no tape la nota real de MO2.

        Ademas: limpia el flag _pending_meta_sync de todos los mods procesados
        (este flag lo setea _sync_order_only cuando anade mods nuevos como stub).
        """
        mods = db.get("mods", [])
        for mod in mods:
            pending_meta_sync = mod.pop("_pending_meta_sync", None)
            mod_dir = self.mods_dir / mod["name"]
            if not mod_dir.exists():
                # Sin carpeta en disco (mod eliminado / respaldo): mantener
                # los datos guardados en la DB
                continue
            meta = self._read_meta_ini(mod_dir)
            # Comentario MO2 (comments=): siempre sincronizado con meta.ini
            mod["comment"] = (meta.get("comments", "") or "").strip()
            # Comentario personal (notes=): la nota de MO2 manda sobre el
            # valor heredado (memory.json) cuando la clave existe
            if "notes" in meta:
                mod["comment2"] = meta["notes"]
                mod["_notes_meta"] = True
            else:
                mod.pop("_notes_meta", None)
            if mod.get("is_separator"):
                # Separadores: comentarios y notas ya sincronizados arriba
                continue
            # Tambien enriquecer la version si esta vacia (usar el mismo meta)
            if not mod.get("version") and meta.get("version"):
                mod["version"] = meta["version"]
            # Si el mod era un stub (anadido por light sync sin datos),
            # poblar tambien nexus_id, link, display_name, file_ids, etc.
            if pending_meta_sync:
                nexus_id = self._normalize_nexus_id(meta.get("modid", ""))
                mod["nexus_id"] = nexus_id
                mod["link"] = self._build_nexus_link(nexus_id, meta.get("url", ""))
                mod["display_name"] = meta.get("name", mod["name"])
                mod["installation"] = meta.get("installation", "")
                file_ids = meta.get("file_ids", [])
                mod["file_ids"] = file_ids
                mod["version_links"] = self._build_version_links(nexus_id, file_ids)
                # Categoria
                if not mod.get("category"):
                    mod["category"] = self._resolve_category(meta.get("category", ""), self._read_categories())

    def _filter_dlcs(self, mods):
        """Oculta DLCs del juego (Skyrim.esm, Dawnguard, Creation Club, etc.).

        MO2 marca los DLCs en modlist.txt con el prefijo '*'. Ese flag se
        propaga a cada mod como is_dlc=True al leer modlist.txt.

        Esta funcion SOLO filtra por el flag is_dlc. No usa heuristicas de
        nombre (como "skyrim" o "anniversary" en el nombre) porque causaban
        falsos positivos: "All in one Address Library (Anniversary Edition)"
        y "Unofficial Skyrim Creation Club Content Patches" son mods normales
        que casualmente contienen esas palabras.

        Si un mod no tiene el flag is_dlc (ej: importado desde CSV), se
        mantiene visible. El usuario puede ocultarlo manualmente si lo desea.
        """
        return [m for m in mods if not m.get("is_dlc")]

    def _calc_stats(self, mods):
        active = sum(1 for m in mods if m.get("active") and not m.get("is_separator"))
        missing = sum(1 for m in mods if m.get("missing"))
        seps = sum(1 for m in mods if m.get("is_separator"))
        total = len(mods) - seps
        return {"total": len(mods), "active": active, "inactive": total-active,
                "separators": seps, "missing": missing}


# ==================== Separators helpers ====================

def is_separator(mod):
    return bool(mod.get("is_separator", False))

def group_by_separators(mods):
    sections = []
    current = {"separator": None, "mods": [], "collapsed": False}
    for mod in mods:
        if is_separator(mod):
            sections.append(current)
            current = {"separator": mod, "mods": [], "collapsed": False}
        else:
            current["mods"].append(mod)
    sections.append(current)
    return sections

def apply_collapse_state(sections, state):
    for sec in sections:
        sep = sec.get("separator")
        if sep is None:
            continue
        if sep["name"] in state:
            sec["collapsed"] = bool(state[sep["name"]])
    return sections

def renumber_priority(mods):
    for mod in mods:
        if mod.get("deleted_from_disk") or mod.get("is_separator"):
            mod["order_number"] = None
        else:
            mod["order_number"] = mod.get("priority", 0)
    return mods


# ==================== Nemesis detector ====================

class NemesisDetector:
    ENGINE_NEMESIS = "nemesis"
    ENGINE_PANDORA = "pandora"
    ENGINE_FNIS = "fnis"

    def __init__(self, base_path, profile_dir, mods_dir):
        self.base_path = Path(base_path)
        self.profile_dir = Path(profile_dir)
        self.mods_dir = Path(mods_dir)
        self.overwrite_dir = self.base_path / "overwrite"

    def detect_animation_mods(self):
        return {
            "engines": {
                "nemesis": self._scan(self.ENGINE_NEMESIS),
                "pandora": self._scan(self.ENGINE_PANDORA),
                "custom": [],  # Custom: no auto-deteccion, solo manual
            },
            "last_run": {
                "nemesis": self._last_run(self.ENGINE_NEMESIS),
                "pandora": self._last_run(self.ENGINE_PANDORA),
                "custom": None,  # Custom: sin ultima ejecucion
            },
        }

    def _scan(self, engine):
        results = []
        if not self.mods_dir.exists():
            return results
        for mod_dir in self.mods_dir.iterdir():
            if not mod_dir.is_dir() or mod_dir.name.startswith("_"):
                continue
            anim = self._find_anim_folder(mod_dir, engine)
            if anim:
                try:
                    rel = anim.relative_to(self.base_path)
                    folder = str(rel)
                except ValueError:
                    folder = str(anim)
                results.append({"modname": mod_dir.name, "folder": folder, "has_output": True})
        return results

    def _find_anim_folder(self, mod_dir, engine):
        candidates = []
        if engine == self.ENGINE_NEMESIS:
            candidates = [mod_dir/"Nemesis_Engine", mod_dir/"Meshes"/"actors"/"character"/"animations"/"Nemesis"]
        elif engine == self.ENGINE_PANDORA:
            candidates = [mod_dir/"Pandora_Engine", mod_dir/"Pandora"]
        # Custom: no auto-deteccion
        for c in candidates:
            if c.exists():
                return c
        return None

    def _last_run(self, engine):
        markers = []
        if engine == self.ENGINE_NEMESIS:
            markers = [self.overwrite_dir/"Nemesis_Engine"/"updater.txt", self.overwrite_dir/"Nemesis_Engine"]
        elif engine == self.ENGINE_PANDORA:
            markers = [self.overwrite_dir/"Pandora_Engine", self.overwrite_dir/"Pandora_Output"]
        # Custom: sin ultima ejecucion
        for m in markers:
            if m.exists():
                try:
                    return datetime.datetime.fromtimestamp(m.stat().st_mtime).isoformat()
                except Exception:
                    return None
        return None


# ==================== LoadOrderLibrary ====================

class LoadOrderLibrary:
    def export_modlist_text(self, mods):
        lines = []
        for mod in mods:
            prefix = "+" if mod.get("active") else "-"
            name = mod["name"]
            if mod.get("is_separator"):
                display = mod.get("display_name") or name.lstrip("_")
                # Limpiar sufijo _separator si quedo
                if display.lower().endswith("_separator"):
                    display = display[:-len("_separator")]
                if display.startswith("_"):
                    display = display.lstrip("_")
                lines.append(f"=== {display} ===")
            else:
                lines.append(f"{prefix}{name}")
        return "\n".join(lines) + "\n"

    def export_modlist_csv(self, mods):
        buf = io.StringIO()
        w = csv.writer(buf, quoting=csv.QUOTE_MINIMAL)
        w.writerow(["order","active","mod_name","display_name","category","version","comment","comment2","link","is_separator"])
        order = 0
        for mod in mods:
            if mod.get("is_separator"):
                w.writerow(["","","",mod.get("display_name",""),"","","","","","1"])
                continue
            if mod.get("deleted_from_disk"):
                continue
            order += 1
            w.writerow([order, "x" if mod.get("active") else "o", mod["name"],
                        mod.get("display_name",""), mod.get("category_override") or mod.get("category",""),
                        mod.get("version",""), mod.get("comment",""), mod.get("comment2",""),
                        mod.get("link_override") or mod.get("link",""), "0"])
        return buf.getvalue()

    def import_modlist_text(self, text):
        mods = []
        priority = 0
        for raw in text.splitlines():
            line = raw.rstrip("\r\n")
            if not line.strip():
                continue
            if line.startswith("===") and line.endswith("==="):
                display = line.strip("= ").strip()
                priority += 1
                mods.append({"name":f"_{display}","display_name":display,"active":True,
                             "priority":priority,"is_separator":True,"missing":False,
                             "deleted_from_disk":False,"version":"","category":"",
                             "comment":"","comment2":"","link":"","tags":[]})
                continue
            if line[0] in ("+","-"):
                active = line[0] == "+"
                name = line[1:].strip()
            else:
                active = True
                name = line.strip()
            priority += 1
            mods.append({"name":name,"display_name":name,"active":active,"priority":priority,
                         "is_separator":False,"missing":False,"deleted_from_disk":False,
                         "version":"","category":"","comment":"","comment2":"","link":"","tags":[]})
        return mods

    def import_from_loll_url(self, url):
        url = url.strip().rstrip("/")
        if "/download/" not in url:
            url = url + "/download/text"
        req = urllib.request.Request(url, headers={"User-Agent":"ModlistManager/2.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
        return self.import_modlist_text(raw)


# ==================== Snapshot manager ====================

class SnapshotManager:
    MAX_SNAPSHOTS = 2

    def __init__(self, store_dir):
        self.snap_dir = Path(store_dir) / "snapshots"
        self.snap_dir.mkdir(parents=True, exist_ok=True)

    def list_snapshots(self):
        files = sorted(self.snap_dir.glob("snapshot_*.json"), reverse=True)
        out = []
        for f in files:
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
                out.append({"file": f.name, "created_at": data.get("created_at"),
                            "profile": data.get("profile"), "stats": data.get("stats",{}), "path": str(f)})
            except Exception:
                continue
        return out

    def create_snapshot(self, modlist_data):
        ts = datetime.datetime.now().isoformat(timespec="milliseconds")
        safe_ts = ts.replace(":","-").replace(" ","_").replace(".","-")
        filename = f"snapshot_{safe_ts}.json"
        path = self.snap_dir / filename
        c = 1
        while path.exists():
            filename = f"snapshot_{safe_ts}_{c}.json"
            path = self.snap_dir / filename
            c += 1
        snapshot = {"created_at": ts, "profile": modlist_data.get("profile",""),
                    "stats": modlist_data.get("stats",{}), "mods": modlist_data.get("mods",[])}
        path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")
        self._rotate()
        return {"file": filename, "created_at": ts, "path": str(path)}

    def get_snapshot(self, filename):
        path = self.snap_dir / filename
        if not path.exists():
            raise FileNotFoundError(f"Snapshot no encontrado: {filename}")
        return json.loads(path.read_text(encoding="utf-8"))

    def delete_snapshot(self, filename):
        path = self.snap_dir / filename
        if path.exists():
            path.unlink()
            return True
        return False

    def _rotate(self):
        files = sorted(self.snap_dir.glob("snapshot_*.json"))
        while len(files) > self.MAX_SNAPSHOTS:
            try:
                files.pop(0).unlink()
            except Exception:
                pass


# ==================== Store ====================

class Store:
    DEFAULT_MEMORY = {"mods": {}, "deleted": []}

    def __init__(self, store_dir):
        self.store_dir = Path(store_dir)
        self.store_dir.mkdir(parents=True, exist_ok=True)
        (self.store_dir / "snapshots").mkdir(exist_ok=True)
        (self.store_dir / "images").mkdir(exist_ok=True)
        self._lock = threading.Lock()
        self._memory_cache = None

    def memory_path(self): return self.store_dir / "memory.json"
    def load_memory(self):
        with self._lock:
            if self._memory_cache is not None:
                return self._memory_cache
            path = self.memory_path()
            if not path.exists():
                self._memory_cache = dict(self.DEFAULT_MEMORY)
                return self._memory_cache
            try:
                self._memory_cache = json.loads(path.read_text(encoding="utf-8"))
                if "mods" not in self._memory_cache: self._memory_cache["mods"] = {}
                if "deleted" not in self._memory_cache: self._memory_cache["deleted"] = []
            except Exception:
                self._memory_cache = dict(self.DEFAULT_MEMORY)
            return self._memory_cache

    def save_memory(self, memory):
        with self._lock:
            self._memory_cache = memory
            self._atomic_write(self.memory_path(), memory)

    def update_mod_overrides(self, modname, overrides):
        memory = self.load_memory()
        mods = memory.setdefault("mods", {})
        current = mods.get(modname, {})
        current.update(overrides)
        mods[modname] = current
        self.save_memory(memory)
        return current

    def mark_mod_deleted(self, modname, display_name=""):
        memory = self.load_memory()
        deleted = memory.setdefault("deleted", [])
        if modname not in deleted:
            deleted.append(modname)
        mods = memory.setdefault("mods", {})
        if modname not in mods:
            mods[modname] = {"display_name": display_name}
        self.save_memory(memory)

    def forget_mod(self, modname):
        """Elimina un mod completamente de la memoria (mods, deleted, seen_mods)."""
        memory = self.load_memory()
        memory.get("mods", {}).pop(modname, None)
        if modname in memory.get("deleted", []):
            memory["deleted"].remove(modname)
        # Tambien eliminar de seen_mods para que no vuelva a aparecer
        memory.get("seen_mods", {}).pop(modname, None)
        self.save_memory(memory)

    def collapse_path(self): return self.store_dir / "collapse_state.json"
    def load_collapse_state(self):
        path = self.collapse_path()
        if not path.exists(): return {}
        try: return json.loads(path.read_text(encoding="utf-8"))
        except Exception: return {}
    def save_collapse_state(self, state): self._atomic_write(self.collapse_path(), state)
    def set_collapse(self, sep_name, collapsed):
        state = self.load_collapse_state()
        state[sep_name] = bool(collapsed)
        self.save_collapse_state(state)

    def nemesis_path(self): return self.store_dir / "nemesis.json"
    def load_nemesis(self):
        path = self.nemesis_path()
        if not path.exists(): return {"engines": {}, "images": []}
        try: return json.loads(path.read_text(encoding="utf-8"))
        except Exception: return {"engines": {}, "images": []}
    def save_nemesis(self, data): self._atomic_write(self.nemesis_path(), data)

    # v6.3.0: registro de significados de colores (leyenda personal del
    # usuario: azul = traducido, rojo = necesita traduccion, ...).
    # Formato: {"#rrggbb": "significado"}; solo se guardan significados no
    # vacios. Se incluye en los respaldos junto con los colores de los mods.
    def color_meanings_path(self): return self.store_dir / "color_meanings.json"
    def load_color_meanings(self):
        path = self.color_meanings_path()
        if not path.exists(): return {}
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}
    def save_color_meanings(self, meanings):
        clean = {}
        if isinstance(meanings, dict):
            for k, v in meanings.items():
                if not isinstance(k, str) or not isinstance(v, str):
                    continue
                kk = k.strip().lower()
                if not kk.startswith("#"):
                    kk = "#" + kk
                if len(kk) == 7 and v.strip():
                    clean[kk] = v.strip()
        self._atomic_write(self.color_meanings_path(), clean)
        return clean

    def images_dir(self): return self.store_dir / "images"
    def save_image(self, filename, data):
        safe = "".join(c for c in filename if c.isalnum() or c in "._-")
        if not safe: safe = "capture.png"
        path = self.images_dir() / safe
        path.write_bytes(data)
        return path

    def list_images(self):
        out = []
        for p in sorted(self.images_dir().iterdir()):
            if p.is_file() and p.suffix.lower() in (".png",".jpg",".jpeg",".webp",".gif"):
                out.append({"filename": p.name, "size": p.stat().st_size,
                            "modified": datetime.datetime.fromtimestamp(p.stat().st_mtime).isoformat(),
                            "path": str(p)})
        return out

    def delete_image(self, filename):
        path = self.images_dir() / filename
        if path.exists() and path.is_file():
            path.unlink()
            return True
        return False

    def settings_path(self): return self.store_dir / "settings.json"
    def load_settings(self):
        path = self.settings_path()
        if not path.exists(): return {}
        try: return json.loads(path.read_text(encoding="utf-8"))
        except Exception: return {}
    def save_settings(self, settings): self._atomic_write(self.settings_path(), settings)

    # ------------------------------------------------------------------ #
    # Custom versions (lista personalizada de enlaces de version)
    # ------------------------------------------------------------------ #
    def custom_versions_path(self): return self.store_dir / "custom_versions.json"
    def load_custom_versions(self):
        path = self.custom_versions_path()
        if not path.exists(): return []
        try: return json.loads(path.read_text(encoding="utf-8"))
        except Exception: return []
    def save_custom_versions(self, entries):
        self._atomic_write(self.custom_versions_path(), entries)

    # ------------------------------------------------------------------ #
    # Version comments (comentarios editables en la sub-pestaña Mods)
    # ------------------------------------------------------------------ #
    def version_comments_path(self): return self.store_dir / "version_comments.json"
    def load_version_comments(self):
        path = self.version_comments_path()
        if not path.exists(): return {}
        try: return json.loads(path.read_text(encoding="utf-8"))
        except Exception: return {}
    def save_version_comments(self, comments):
        self._atomic_write(self.version_comments_path(), comments)
    def set_version_comment(self, mod_name, comment):
        comments = self.load_version_comments()
        if comment:
            comments[mod_name] = comment
        else:
            comments.pop(mod_name, None)
        self.save_version_comments(comments)

    # ------------------------------------------------------------------ #
    # Version backups (respaldos de lista de mods y lista personalizada)
    # ------------------------------------------------------------------ #
    def version_backups_dir(self): return self.store_dir / "version_backups"
    def list_version_backups(self):
        d = self.version_backups_dir()
        if not d.exists(): return []
        result = []
        for f in sorted(d.glob("*.json"), reverse=True):
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
                result.append({
                    "filename": f.name,
                    "type": data.get("type", "unknown"),
                    "entries": len(data.get("entries", [])),
                    "created_at": data.get("created_at", ""),
                    "label": data.get("label", f.stem),
                })
            except Exception:
                pass
        return result
    def save_version_backup(self, backup_type, entries, label=""):
        import datetime as _dt
        d = self.version_backups_dir()
        d.mkdir(parents=True, exist_ok=True)
        ts = _dt.datetime.now().strftime("%Y%m%d_%H%M%S")
        fname = f"{backup_type}_{ts}.json"
        data = {
            "type": backup_type,
            "label": label or f"{backup_type}_{ts}",
            "created_at": _dt.datetime.now().isoformat(timespec="seconds"),
            "entries": entries,
        }
        (d / fname).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return fname
    def load_version_backup(self, filename):
        if "/" in filename or "\\" in filename or ".." in filename:
            return None
        path = self.version_backups_dir() / filename
        if not path.exists(): return None
        try: return json.loads(path.read_text(encoding="utf-8"))
        except Exception: return None
    def delete_version_backup(self, filename):
        if "/" in filename or "\\" in filename or ".." in filename:
            return False
        path = self.version_backups_dir() / filename
        if path.exists():
            path.unlink()
            return True
        return False

    def _atomic_write(self, path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(str(tmp), str(path))


# ==================== API ====================

class Api:
    def __init__(self, reader, store, profile_dir, base_path, translations_dir=None, organizer=None, logger=None, plugin=None):
        self.reader = reader
        self.store = store
        self.profile_dir = Path(profile_dir)
        self.base_path = Path(base_path)
        self.translations_dir = Path(translations_dir) if translations_dir else None
        self.organizer = organizer
        self.logger = logger
        # BUG 2 fix: usar organizer.modsPath() si esta disponible
        nemesis_mods_dir = None
        if organizer is not None:
            try:
                mp = Path(organizer.modsPath())
                if mp.exists():
                    nemesis_mods_dir = mp
            except Exception:
                pass
        if nemesis_mods_dir is None:
            nemesis_mods_dir = self.base_path / "mods"
        self.nemesis_detector = NemesisDetector(base_path, profile_dir, nemesis_mods_dir)
        self.loll = LoadOrderLibrary()
        self.snapshots = SnapshotManager(store.store_dir)
        self._extension = None  # Referencia a la extension cargada (la asigna ModlistManager)
        self.plugin = plugin  # Referencia al ModlistManager (para /api/profiles y /api/switch_profile)

    def handle(self, method, path, body, query):
        try:
            if path == "/api/state" and method == "GET":
                return self._get_state()
            if path == "/api/plugins" and method == "GET":
                return self._get_plugins()
            # v6.2.0: pestana Duplicados
            if path == "/api/scan_duplicates" and method == "GET":
                return self._dup_scan_duplicates()
            if path == "/api/dup_open_location" and method == "POST":
                return self._dup_open_location(body)
            if path == "/api/refresh_from_csv" and method == "POST":
                return self._refresh_from_csv()
            if path == "/api/refresh_from_mo2" and method == "POST":
                return self._refresh_from_mo2()
            if path == "/api/generate_csv" and method == "POST":
                return self._generate_csv()
            if path == "/api/reorder" and method == "POST":
                return self._reorder_mods(body)
            if path.startswith("/api/mods/") and path.endswith("/priority") and method == "POST":
                return self._update_priority(path, body)
            if path == "/api/mods" and method == "GET":
                return self._get_mods()
            if path.startswith("/api/mods/") and path.endswith("/forget") and method == "POST":
                return self._forget_mod(path)
            if path == "/api/mods/forget_all" and method == "POST":
                return self._forget_all_mods(body)
            if path.startswith("/api/open_mod_folder/") and method == "POST":
                import subprocess as _subprocess
                import sys as _sys
                modname = urllib.parse.unquote(path[len("/api/open_mod_folder/"):])
                # v6.1.1: path traversal check (mismo patron que los backup handlers)
                # Sin esto, un request craftado podria abrir Explorer en una carpeta
                # arbitraria fuera de mods_dir.
                if "/" in modname or "\\" in modname or ".." in modname or modname == "":
                    return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "nombre de mod invalido"})
                mod_dir = self.reader.mods_dir / modname
                # v6.1.1: verificar que mod_dir esta realmente dentro de mods_dir
                # (defensa en profundidad contra symlinks o paths maliciosos)
                try:
                    real_mod_dir = mod_dir.resolve()
                    real_mods_dir = self.reader.mods_dir.resolve()
                    if not str(real_mod_dir).startswith(str(real_mods_dir)):
                        return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "carpeta fuera de mods_dir"})
                except Exception:
                    return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "no se pudo resolver la ruta"})
                if not mod_dir.exists():
                    return (HTTPStatus.NOT_FOUND, {"ok": False, "error": "Carpeta no encontrada"})
                try:
                    if _sys.platform == "win32":
                        _subprocess.Popen(["explorer", str(mod_dir)])
                    elif _sys.platform == "darwin":
                        _subprocess.Popen(["open", str(mod_dir)])
                    else:
                        _subprocess.Popen(["xdg-open", str(mod_dir)])
                    return (HTTPStatus.OK, {"ok": True})
                except Exception as e:
                    return (HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(e)})
            # v6.3.0: meta.ini del mod (comentario y color MO2)
            if path == "/api/mod_colors" and method == "GET":
                return self._get_mod_colors()
            if path.startswith("/api/mod_meta/") and path.endswith("/color") and method == "POST":
                return self._set_mod_meta_color(path, body)
            # v6.3.0: registro de significados de colores + edicion global
            # de un color (propaga el cambio a todos los mods que lo usan)
            if path == "/api/color_meanings" and method == "GET":
                return self._get_color_meanings()
            if path == "/api/color_meanings" and method == "POST":
                return self._set_color_meaning(body)
            if path == "/api/color_edit" and method == "POST":
                return self._edit_color(body)
            if path.startswith("/api/mod_meta/") and method == "GET":
                return self._get_mod_meta(path)
            if path.startswith("/api/mods/") and method == "POST":
                return self._update_mod(path, body)
            if path.startswith("/api/collapse/") and method == "POST":
                return self._set_collapse(path, body)
            # Batch collapse: guardar todos los estados de colapso de una vez.
            # Evita la race condition de disparar N llamadas /api/collapse/
            # concurrentes (cada una lee-modifica-escribe collapse_state.json
            # y se pisan entre si, perdiendo todos menos el ultimo).
            if path == "/api/collapse_batch" and method == "POST":
                try:
                    payload = json.loads(body.decode("utf-8")) if body else {}
                except Exception:
                    return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "JSON invalido"})
                states = payload.get("states", {})
                if not isinstance(states, dict):
                    return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "states debe ser un objeto {name: bool}"})
                # Reemplazar todo el estado de colapso de una sola vez
                # (lectura-escritura atomica, sin race condition)
                clean_states = {str(k): bool(v) for k, v in states.items()}
                self.store.save_collapse_state(clean_states)
                return (HTTPStatus.OK, {"ok": True, "data": {"count": len(clean_states)}})
            # Backups (separados: modlist y nemesis)
            if path == "/api/backups" and method == "GET":
                return self._list_backups(query)
            if path == "/api/backups" and method == "POST":
                return self._create_backup(body, query)
            if path.startswith("/api/backups/") and method == "GET":
                return self._get_backup(path)
            if path.startswith("/api/backups/") and method == "POST":
                return self._restore_backup(path, body)
            if path.startswith("/api/backups/") and method == "DELETE":
                return self._delete_backup(path)
            if path == "/api/restore_json" and method == "POST":
                return self._restore_from_json(body)
            if path == "/api/export" and method == "GET":
                return self._export(query)
            if path == "/api/import" and method == "POST":
                return self._import_text(body)
            if path == "/api/import/url" and method == "POST":
                return self._import_url(body)
            if path == "/api/nemesis" and method == "GET":
                return self._get_nemesis()
            if path == "/api/nemesis" and method == "POST":
                try: payload = json.loads(body.decode("utf-8")) if body else {}
                except Exception: payload = {}
                self.store.save_nemesis(payload)
                return (HTTPStatus.OK, {"ok": True})
            if path == "/api/nemesis/image" and method == "GET":
                return (HTTPStatus.OK, {"ok": True, "data": self.store.list_images()})
            if path == "/api/nemesis/image" and method == "POST":
                return self._upload_nemesis_image(body)
            if path.startswith("/api/nemesis/image/") and method == "GET":
                return self._serve_nemesis_image(path)
            if path.startswith("/api/nemesis/image/") and method == "DELETE":
                filename = urllib.parse.unquote(path[len("/api/nemesis/image/"):])
                if "/" in filename or "\\" in filename or ".." in filename:
                    return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "filename invalido"})
                return (HTTPStatus.OK, {"ok": self.store.delete_image(filename)})
            if path == "/api/settings" and method == "GET":
                return (HTTPStatus.OK, {"ok": True, "data": self.store.load_settings()})
            if path == "/api/memory" and method == "GET":
                return (HTTPStatus.OK, {"ok": True, "data": self.store.load_memory()})
            if path == "/api/settings" and method == "POST":
                try: payload = json.loads(body.decode("utf-8")) if body else {}
                except Exception: return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "JSON invalido"})
                cur = self.store.load_settings()
                cur.update(payload)
                self.store.save_settings(cur)
                return (HTTPStatus.OK, {"ok": True, "data": cur})
            # Custom versions (lista personalizada)
            if path == "/api/custom_versions" and method == "GET":
                return (HTTPStatus.OK, {"ok": True, "data": self.store.load_custom_versions()})
            if path == "/api/custom_versions" and method == "POST":
                try: payload = json.loads(body.decode("utf-8")) if body else {}
                except Exception: return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "JSON invalido"})
                entries = self.store.load_custom_versions()
                # Agregar nueva entrada
                mod_id = str(payload.get("mod_id", "")).strip()
                file_id = str(payload.get("file_id", "")).strip()
                new_entry = {
                    "mod_name": payload.get("mod_name", ""),
                    "mod_id": mod_id,
                    "file_id": file_id,
                    "version": payload.get("version", ""),
                    "comment": payload.get("comment", ""),
                    "link": f"https://www.nexusmods.com/skyrimspecialedition/mods/{mod_id}?tab=files&file_id={file_id}" if mod_id and file_id else "",
                }
                entries.append(new_entry)
                self.store.save_custom_versions(entries)
                return (HTTPStatus.OK, {"ok": True, "data": new_entry})
            if path.startswith("/api/custom_versions/") and method == "DELETE":
                idx = int(urllib.parse.unquote(path[len("/api/custom_versions/"):]))
                entries = self.store.load_custom_versions()
                if 0 <= idx < len(entries):
                    entries.pop(idx)
                    self.store.save_custom_versions(entries)
                    return (HTTPStatus.OK, {"ok": True})
                return (HTTPStatus.NOT_FOUND, {"ok": False, "error": "Indice no encontrado"})
            if path.startswith("/api/custom_versions/") and method == "POST":
                # Actualizar entrada existente (para editar comentarios)
                try: payload = json.loads(body.decode("utf-8")) if body else {}
                except Exception: return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "JSON invalido"})
                idx = int(urllib.parse.unquote(path[len("/api/custom_versions/"):]))
                entries = self.store.load_custom_versions()
                if 0 <= idx < len(entries):
                    if "comment" in payload:
                        entries[idx]["comment"] = payload["comment"]
                    if "version" in payload:
                        entries[idx]["version"] = payload["version"]
                    if "file_id" in payload:
                        entries[idx]["file_id"] = str(payload["file_id"]).strip()
                        mod_id = entries[idx].get("mod_id", "")
                        if mod_id and entries[idx]["file_id"]:
                            entries[idx]["link"] = f"https://www.nexusmods.com/skyrimspecialedition/mods/{mod_id}?tab=files&file_id={entries[idx]['file_id']}"
                    self.store.save_custom_versions(entries)
                    return (HTTPStatus.OK, {"ok": True, "data": entries[idx]})
                return (HTTPStatus.NOT_FOUND, {"ok": False, "error": "Indice no encontrado"})
            # Version comments (comentarios editables en la sub-pestaña Mods)
            if path == "/api/version_comments" and method == "GET":
                return (HTTPStatus.OK, {"ok": True, "data": self.store.load_version_comments()})
            if path == "/api/version_comments" and method == "POST":
                try: payload = json.loads(body.decode("utf-8")) if body else {}
                except Exception: return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "JSON invalido"})
                mod_name = payload.get("mod_name", "")
                comment = payload.get("comment", "")
                if not mod_name:
                    return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "mod_name requerido"})
                self.store.set_version_comment(mod_name, comment)
                return (HTTPStatus.OK, {"ok": True, "data": {"mod_name": mod_name, "comment": comment}})
            # Version backups
            if path == "/api/version_backups" and method == "GET":
                return (HTTPStatus.OK, {"ok": True, "data": self.store.list_version_backups()})
            if path == "/api/version_backups" and method == "POST":
                try: payload = json.loads(body.decode("utf-8")) if body else {}
                except Exception: return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "JSON invalido"})
                backup_type = payload.get("type", "mods")
                label = payload.get("label", "")
                if backup_type == "mods":
                    # Respaldar lista de mods con version_links
                    # light_sync=True: solo lee modlist.txt para orden/activos,
                    # no lee meta.ini (la DB ya tiene los datos del ultimo sync manual)
                    memory = self.store.load_memory()
                    data = self.reader.read_modlist_with_memory(memory, light_sync=True)
                    entries = []
                    for m in data.get("mods", []):
                        if m.get("is_separator"): continue
                        if m.get("deleted_from_disk"): continue
                        entries.append({
                            "name": m.get("display_name", m.get("name", "")),
                            "mod_name": m.get("name", ""),
                            "nexus_id": m.get("nexus_id", ""),
                            "file_ids": m.get("file_ids", []),
                            "version_links": m.get("version_links", []),
                            "version": m.get("version", ""),
                        })
                elif backup_type == "custom":
                    entries = self.store.load_custom_versions()
                else:
                    return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "Tipo invalido"})
                fname = self.store.save_version_backup(backup_type, entries, label)
                return (HTTPStatus.OK, {"ok": True, "data": {"filename": fname, "entries": len(entries)}})
            if path.startswith("/api/version_backups/") and method == "GET":
                filename = urllib.parse.unquote(path[len("/api/version_backups/"):])
                data = self.store.load_version_backup(filename)
                if data is None:
                    return (HTTPStatus.NOT_FOUND, {"ok": False, "error": "Respaldo no encontrado"})
                return (HTTPStatus.OK, {"ok": True, "data": data})
            if path.startswith("/api/version_backups/") and method == "POST":
                filename = urllib.parse.unquote(path[len("/api/version_backups/"):])
                data = self.store.load_version_backup(filename)
                if data is None:
                    return (HTTPStatus.NOT_FOUND, {"ok": False, "error": "Respaldo no encontrado"})
                try: payload = json.loads(body.decode("utf-8")) if body else {}
                except Exception: payload = {}
                restore = payload.get("restore", False)
                if restore and data.get("type") == "custom":
                    self.store.save_custom_versions(data.get("entries", []))
                return (HTTPStatus.OK, {"ok": True, "data": data})
            if path.startswith("/api/version_backups/") and method == "DELETE":
                filename = urllib.parse.unquote(path[len("/api/version_backups/"):])
                ok = self.store.delete_version_backup(filename)
                if not ok:
                    return (HTTPStatus.NOT_FOUND, {"ok": False, "error": "Respaldo no encontrado"})
                return (HTTPStatus.OK, {"ok": True})
            # Version diff: compara la DB actual contra un backup del modlist
            # y devuelve los mods cuya version ha cambiado. Tambien devuelve
            # la lista de backups disponibles (manuales + auto) para el dropdown.
            if path == "/api/version_diff" and method == "GET":
                return self._version_diff(query)
            # Listar backups del modlist (manuales + auto-backups) con info
            # para el dropdown de la sub-pestaña "Actualizadas".
            if path == "/api/list_modlist_backups" and method == "GET":
                return self._list_modlist_backups()
            # Extension API: rutas que empiezan con /api/translation/ se delegan
            # al modulo de extension si esta cargado
            if path.startswith("/api/translation/"):
                if self._extension is not None:
                    try:
                        ext_path = path[len("/api/translation/"):]
                        result = self._extension.handle_api(ext_path, method, body, {
                            "store_dir": str(self.store.store_dir),
                            "mods_dir": str(self.reader.mods_dir),
                            "reader": self.reader,
                            "organizer": self.organizer,
                        })
                        if result is not None:
                            return result
                    except Exception as e:
                        if self.logger: self.logger.exception("Extension API error: %s", e)
                        return (HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(e)})
                return (HTTPStatus.NOT_FOUND, {"ok": False, "error": "Extension no disponible"})
            # Profile management
            if path == "/api/profiles" and method == "GET":
                if self.plugin is None:
                    return (HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": "plugin no disponible"})
                profiles = self.plugin._list_profiles()
                return (HTTPStatus.OK, {"ok": True, "data": profiles})
            if path == "/api/switch_profile" and method == "POST":
                try:
                    payload = json.loads(body.decode("utf-8")) if body else {}
                except Exception:
                    return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "JSON invalido"})
                profile_name = payload.get("name", "")
                if not profile_name:
                    return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "name requerido"})
                if self.plugin is None:
                    return (HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": "plugin no disponible"})
                ok, msg = self.plugin._switch_profile(profile_name)
                if ok:
                    return (HTTPStatus.OK, {"ok": True, "data": {"message": msg}})
                return (HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": msg})
            if path == "/api/set_data_source" and method == "POST":
                try:
                    payload = json.loads(body.decode("utf-8")) if body else {}
                except Exception:
                    return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "JSON invalido"})
                source = payload.get("source", "")
                if source not in ("csv", "modlist"):
                    return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "source debe ser 'csv' o 'modlist'"})
                try:
                    if self.organizer is not None:
                        self.organizer.setPluginSetting("Modlist Manager", "data_source", source)
                    # Borrar database.json para que el nuevo modo se aplique desde cero
                    # en la siguiente lectura. memory.json se preserva (es del usuario).
                    try:
                        if self.reader.db_path.exists():
                            self.reader.db_path.unlink()
                        # Invalidar caches para que la proxima lectura lea fresco
                        self.reader._invalidate_meta_cache()
                        if hasattr(self.reader, '_cats_cache'):
                            self.reader._cats_cache.clear()
                    except Exception:
                        pass
                    # Actualizar self.reader.data_source para que _get_state lo refleje
                    self.reader.data_source = source
                    return (HTTPStatus.OK, {"ok": True, "data": {"source": source}})
                except Exception as e:
                    return (HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(e)})
            # v6.1.0: selector de idioma en caliente.
            if path == "/api/available_languages" and method == "GET":
                try:
                    langs = self.plugin._list_available_languages() if self.plugin else []
                    current_override = (self.plugin._language_override or "auto") if self.plugin else "auto"
                    effective = (self.plugin._language if self.plugin else "en")
                    return (HTTPStatus.OK, {"ok": True, "data": {
                        "languages": [{"code": c, "name": n} for c, n in langs],
                        "current": current_override,
                        "effective": effective,
                    }})
                except Exception as e:
                    return (HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(e)})
            if path == "/api/set_language" and method == "POST":
                try:
                    payload = json.loads(body.decode("utf-8")) if body else {}
                except Exception:
                    return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "JSON invalido"})
                lang = (payload.get("lang") or "auto").strip().lower()
                if self.plugin is None:
                    return (HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": "Plugin not initialized"})
                ok = self.plugin._set_language_override(lang)
                if not ok:
                    return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "Codigo de idioma invalido"})
                # Construir merged strings (igual que /i18n.json) para que el JS
                # pueda actualizar el diccionario en caliente sin refetch.
                merged_strings = dict(self.plugin._translations)
                if self.plugin._extension is not None:
                    try:
                        ext_strings = self.plugin._extension.get_translations(self.plugin._language, self.plugin._organizer)
                        if isinstance(ext_strings, dict):
                            merged_strings.update(ext_strings)
                    except Exception:
                        pass
                return (HTTPStatus.OK, {"ok": True, "data": {
                    "language": self.plugin._language,
                    "override": self.plugin._language_override or "auto",
                    "strings": merged_strings,
                }})
            return (HTTPStatus.NOT_FOUND, {"ok": False, "error": "Ruta no encontrada"})
        except Exception as e:
            if self.logger: self.logger.exception("API error %s %s: %s", method, path, e)
            return (HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(e)})

    def _get_state(self):
        memory = self.store.load_memory()
        # light_sync=True: modo optimizado para polling. Solo lee modlist.txt,
        # NO lee meta.ini de cada mod. Los comentarios/datos se actualizan via
        # los botones manuales "Sincronizar desde MO2" o "Actualizar desde CSV".
        data = self.reader.read_modlist_with_memory(memory, light_sync=True)
        data["mods"] = renumber_priority(data["mods"])
        sections = group_by_separators(data["mods"])
        sections = apply_collapse_state(sections, self.store.load_collapse_state())
        data["sections"] = sections
        data["store_dir"] = str(self.store.store_dir)
        data["base_path"] = str(self.base_path)
        # Exponer data_source actual para que la UI pueda mostrarlo/cambiarlo
        data["data_source"] = self.reader.data_source or ""
        return (HTTPStatus.OK, {"ok": True, "data": data})

    def _get_plugins(self):
        """Lee plugins.txt del perfil y mapea plugins a mods instalados.

        Detecta .esp marcados como ESL leyendo el header binario del archivo
        (TES4 record header, flag ESL = bit 9 = 0x00000200). Estos archivos,
        conocidos como ESPFE, ocupan un slot de light plugin (ESL) en lugar de
        un slot estandar de los 255.
        Incluye plugins del juego base (DLCs, Creation Club).
        """
        try:
            import struct
            import os as _os

            # Leer plugins.txt para saber que plugins estan activos
            lo_path = self.profile_dir / "plugins.txt"
            lo_plugins = {}  # {plugin_name_lower: active_bool}
            if lo_path.exists():
                for line in lo_path.read_text(encoding="utf-8", errors="replace").splitlines():
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    active = line.startswith("*")
                    name = line.lstrip("*").strip()
                    if name:
                        lo_plugins[name.lower()] = active

            # Banderas de cabecera TES4 (Record Flags, uint32 little-endian en offset 8)
            ESM_FLAG_BIT = 0x00000001   # Bit 0: Master (Archivo Maestro)
            ESL_FLAG_BIT = 0x00000200   # Bit 9: Light Plugin (ESL / ESPFE)

            # Funcion para leer los flags del header TES4 de un plugin
            # Devuelve (tiene_esm, tiene_esl) o (False, False) si no se pudo leer
            def read_plugin_flags(filepath):
                """Lee el header del plugin y devuelve (esm_flag, esl_flag)."""
                try:
                    with open(str(filepath), "rb") as f:
                        # Cabecera TES4: 4 bytes firma + 4 bytes Data Size + 4 bytes Record Flags
                        header = f.read(24)
                        if len(header) < 12:
                            return (False, False)
                        firma = header[:4]
                        if firma != b'TES4':
                            # Algunos plugins pueden tener cabecera TES5/F4SE/etc; aceptamos TES4
                            return (False, False)
                        # Los flags estan en el byte 8-11 (little-endian uint32)
                        flags = struct.unpack_from("<I", header, 8)[0]
                        return (bool(flags & ESM_FLAG_BIT), bool(flags & ESL_FLAG_BIT))
                except Exception:
                    return (False, False)

            # Funcion para clasificar un plugin segun su extension y flags
            def classify_plugin(filepath, filename):
                """Devuelve 'esm', 'esp', 'esl', o 'esl_flagged' (ESPFE).

                Reglas:
                - .esl nativo -> 'esl' (Light por defecto)
                - .esm con flag ESL -> 'esl_flagged' (ESM maestro ligero, raro)
                - .esm estandar -> 'esm'
                - .esp con flag ESL -> 'esl_flagged' (ESPFE / plugin ligero)
                - .esp estandar -> 'esp' (ocupa slot de los 255)
                """
                _, ext = _os.path.splitext(filename.lower())
                if ext == ".esl":
                    return "esl"
                elif ext == ".esm":
                    _, tiene_esl = read_plugin_flags(filepath)
                    if tiene_esl:
                        return "esl_flagged"
                    return "esm"
                elif ext == ".esp":
                    _, tiene_esl = read_plugin_flags(filepath)
                    if tiene_esl:
                        return "esl_flagged"
                    return "esp"
                return "other"

            # Leer la database
            db = self.reader._load_database()
            db_mods = (db or {}).get("mods", [])
            mods_dir = self.base_path / "mods"

            # Tambien escanear la carpeta Data del juego para plugins base
            game_plugins = []
            try:
                if self.organizer:
                    game_path = Path(self.organizer.managedGame().dataDirectory().canonicalPath())
                else:
                    game_path = self.base_path / "data"
                if game_path.exists():
                    for f in game_path.iterdir():
                        if f.is_file() and f.suffix.lower() in (".esp", ".esm", ".esl"):
                            game_plugins.append(f)
            except Exception:
                pass

            mods_result = []
            # Contadores: esp_normal, esl_native, esl_flagged (esp marcado como esl), esm
            count_esp = 0
            count_esl = 0  # incluye .esl nativos + .esp marcados como esl
            count_esm = 0
            mods_with = 0
            mods_without = 0

            for mod in db_mods:
                if mod.get("is_separator") or mod.get("deleted_from_disk"):
                    continue
                mod_name = mod["name"]
                mod_dir = mods_dir / mod_name
                found_files = []
                mod_type = "None"

                if mod_dir.exists():
                    for f in mod_dir.rglob("*"):
                        if f.is_file() and f.suffix.lower() in (".esp", ".esm", ".esl"):
                            ptype = classify_plugin(f, f.name)
                            found_files.append({"name": f.name, "type": ptype})
                            if lo_plugins.get(f.name.lower(), False):
                                if ptype == "esm":
                                    count_esm += 1
                                elif ptype in ("esl", "esl_flagged"):
                                    count_esl += 1
                                else:
                                    count_esp += 1

                if found_files:
                    mods_with += 1
                    types = set(f["type"] for f in found_files)
                    has_native_esl = "esl" in types          # .esl nativo
                    has_espfe = "esl_flagged" in types        # .esp/.esm marcado como ESL (ESPFE)
                    has_standard = "esp" in types or "esm" in types
                    if has_standard and (has_native_esl or has_espfe):
                        mod_type = "Mixed"
                    elif has_espfe and has_native_esl:
                        mod_type = "ESPFE + Light"
                    elif has_espfe:
                        mod_type = "ESPFE"
                    elif has_native_esl:
                        mod_type = "Light"
                    else:
                        mod_type = "Standard"
                else:
                    mods_without += 1

                active_count = sum(1 for f in found_files if lo_plugins.get(f["name"].lower(), False))

                mods_result.append({
                    "name": mod_name,
                    "display_name": mod.get("display_name", mod_name),
                    "priority": mod.get("priority", 0),
                    "active": mod.get("active", False),
                    "files": [{"name": f["name"], "type": f["type"]} for f in found_files],
                    "count": active_count,
                    "type": mod_type if found_files else "None",
                })

            # Procesar plugins del juego base (DLCs, Creation Club)
            base_plugin_names = set()
            for gp in game_plugins:
                pname = gp.name.lower()
                base_plugin_names.add(pname)
                ptype = classify_plugin(gp, gp.name)
                is_active = lo_plugins.get(pname, False)
                if is_active:
                    if ptype == "esm":
                        count_esm += 1
                    elif ptype in ("esl", "esl_flagged"):
                        count_esl += 1
                    else:
                        count_esp += 1
                # Agregar como entrada en la lista si esta activo
                if is_active:
                    mods_result.append({
                        "name": gp.name,
                        "display_name": gp.name + " (Base Game)",
                        "priority": -1,
                        "active": True,
                        "files": [{"name": gp.name, "type": ptype}],
                        "count": 1,
                        "type": "Base Game",
                    })

            mods_result.sort(key=lambda m: m["priority"])

            total_active = count_esp + count_esl + count_esm
            total_slots = count_esp + count_esm  # ESP + ESM cuentan para 255

            return (HTTPStatus.OK, {"ok": True, "data": {
                "stats": {
                    "total_esp": count_esp,
                    "total_esl": count_esl,
                    "total_esm": count_esm,
                    "total_active": total_active,
                    "total_slots": total_slots,
                    "total_light": count_esl,
                    "remaining": max(0, 255 - total_slots),
                    "mods_with": mods_with,
                    "mods_without": mods_without,
                    "max_slots": 255,
                    "max_light": 4096,
                },
                "mods": mods_result,
            }})
        except Exception as e:
            if self.logger:
                self.logger.exception("Error en _get_plugins: %s" % e)
            return (HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(e)})

    # ==================== Pestana Duplicados (v6.2.0) ====================
    # Escanea los mods ACTIVOS buscando archivos duplicados: la misma ruta
    # relativa presente en 2+ mods. En el VFS de MO2 el juego SOLO lee la
    # copia del mod con MAYOR prioridad (el mas abajo en la lista); el
    # resto quedan "sombreadas" (existen en disco pero el juego nunca las
    # lee). El escaneo es manual (boton Escanear) porque recorrer todas
    # las carpetas de mods puede tardar en listas grandes.

    def _dup_scan_duplicates(self):
        """Escanea archivos duplicados entre los mods activos.

        Flujo:
        1. Lee modlist.txt (via reader._read_ordered_mods) y filtra solo
           mods ACTIVOS, excluyendo separadores.
        2. Ordena por prioridad ASCENDENTE (el ganador queda al final).
        3. Anade la carpeta Overwrite al final (prioridad maxima: gana
           todos los conflictos).
        4. Recorre (rglob) cada carpeta de mod indexando cada archivo por
           su ruta relativa normalizada (minusculas, /).
        5. Agrupa las rutas presentes en 2+ mods; el ganador es la ULTIMA
           copia en orden ascendente (mayor prioridad).
        6. Cachea el inventario en self._dup_files (lo valida el endpoint
           de "abrir ubicacion") y devuelve grupos + estadisticas.
        """
        import time as _time
        t0 = _time.time()
        try:
            # --- 1. Mods activos con prioridad, orden ASCENDENTE (ganador ultimo) ---
            ordered = self.reader._read_ordered_mods()
            if not ordered:
                self._dup_files = []
                return (HTTPStatus.OK, {"ok": True, "data": {
                    "groups": [],
                    "stats": {"files": 0, "shadowed": 0, "mods": 0,
                              "scanned_mods": 0, "total_files": 0, "elapsed": 0},
                }})
            # Solo activos, sin separadores. La prioridad de modlist.txt ya viene
            # calculada (primera linea = prioridad mas alta = gana conflictos).
            active = [(name, prio) for (name, act, prio, _dlc) in ordered
                      if act and not name.lower().endswith("_separator")]
            active.sort(key=lambda x: x[1])  # ascendente: menor prioridad primero

            # --- 2. Prioridades reales de MO2 (numero de la columna izquierda) ---
            # La API del perfil da el numero exacto que MO2 muestra en su UI
            # (puede tener huecos por mods desinstalados). Fallback: la
            # prioridad derivada de modlist.txt (contigua, mismo orden relativo).
            mo2_prio = {}
            prof = None
            try:
                prof = self.organizer.profile() if self.organizer else None
            except Exception:
                prof = None
            for name, prio in active:
                p = None
                if prof is not None:
                    try:
                        v = prof.modPriority(name)
                        if isinstance(v, int) and v >= 0:
                            p = v
                    except Exception:
                        p = None
                mo2_prio[name] = p if p is not None else prio

            # --- 3. Carpeta Overwrite: prioridad maxima, gana todos los conflictos ---
            ow_path = None
            try:
                if self.organizer is not None:
                    ow_path = Path(self.organizer.overwritePath())
                else:
                    ow_path = self.base_path / "overwrite"
            except Exception:
                ow_path = self.base_path / "overwrite"
            if not (ow_path and ow_path.exists() and ow_path.is_dir()):
                ow_path = None

            # --- 4. Indexar archivos por ruta relativa normalizada ---
            # rn = relative path normalizada (minusculas, /) para agrupar
            # (Windows es case-insensitive). Se excluyen .mohidden (MO2 los
            # oculta del VFS: el juego nunca los ve, no participan en
            # conflictos) y el meta.ini de la raiz de cada mod (metadato de
            # MO2, no un archivo de juego).
            mods_dir = self.reader.mods_dir
            all_copies = {}   # rn -> [(mod, prio_mo2, prio_orden, abs, rel)]
            scanned_mods = 0
            total_files = 0

            def _index_dir(mod_name, dir_path, prio_mo2, prio_orden):
                nonlocal total_files
                if not dir_path.exists() or not dir_path.is_dir():
                    return
                for f in dir_path.rglob("*"):
                    try:
                        if not f.is_file():
                            continue
                        rel = f.relative_to(dir_path)
                        rn = rel.as_posix().lower()
                        if rn.endswith(".mohidden"):
                            continue
                        # v7.0.0: excluir el meta.ini de la RAIZ de cada mod.
                        # TODOS los mods tienen uno, asi que aparecian 1000+
                        # "duplicados" que no son archivos de juego. Un
                        # meta.ini dentro de una subcarpeta SI se escanea (es
                        # un archivo del mod, no metadato de MO2).
                        if rn == "meta.ini":
                            continue
                        total_files += 1
                        all_copies.setdefault(rn, []).append(
                            (mod_name, prio_mo2, prio_orden, str(f), rel.as_posix()))
                    except Exception:
                        continue

            for mod_name, prio in active:
                mod_dir = mods_dir / mod_name
                if not mod_dir.exists():
                    continue
                scanned_mods += 1
                _index_dir(mod_name, mod_dir, mo2_prio.get(mod_name, prio), prio)
            # Overwrite al final: su "prioridad de orden" es mayor que cualquier
            # mod (un numero enorme), asi que siempre queda como ganador si tiene
            # el archivo.
            if ow_path is not None:
                scanned_mods += 1
                _index_dir("Overwrite", ow_path, None, 10 ** 9)

            # --- 5. Grupos: rutas presentes en 2+ mods activos ---
            dup_paths = {rn: lst for rn, lst in all_copies.items() if len(lst) >= 2}
            groups = []
            shadowed_total = 0
            mods_involved = set()
            for rn, lst in dup_paths.items():
                rows = []
                for (mod_name, prio_mo2, _prio_orden, abs_p, _rel_p) in lst:
                    try:
                        size = os.path.getsize(abs_p)
                    except Exception:
                        size = 0
                    rows.append({
                        "mod": mod_name,
                        "priority": prio_mo2,   # None = Overwrite ("Maxima" en la UI)
                        "path": abs_p,          # ruta absoluta de ESTA copia
                        "size": size,
                        "winner": False,
                    })
                # Ganador = la ULTIMA copia del recorrido (mayor prioridad de orden)
                rows[-1]["winner"] = True
                shadowed_total += len(rows) - 1
                for r in rows:
                    mods_involved.add(r["mod"])
                # Mostrar ganadora primero: reverse
                rows.reverse()
                groups.append({
                    "path": lst[-1][4],       # ruta relativa original (casing del ganador)
                    "copies": len(lst),
                    "rows": rows,
                })
            # Las mas repetidas primero; a igualdad, alfabetico
            groups.sort(key=lambda g: (-g["copies"], g["path"].lower()))

            elapsed = _time.time() - t0
            # Cache del inventario: el endpoint /api/dup_open_location valida
            # contra esta lista (nunca acepta rutas arbitrarias).
            self._dup_files = groups
            try:
                self.plugin._debug_log(
                    f"[DUP] Escaneo: {scanned_mods} mods activos, {total_files} archivos, "
                    f"{len(groups)} duplicados, {shadowed_total} sombreados ({elapsed:.2f}s)")
            except Exception:
                pass
            return (HTTPStatus.OK, {"ok": True, "data": {
                "groups": groups,
                "stats": {
                    "files": len(groups),
                    "shadowed": shadowed_total,
                    "mods": len(mods_involved),
                    "scanned_mods": scanned_mods,
                    "total_files": total_files,
                    "elapsed": round(elapsed, 2),
                },
            }})
        except Exception as e:
            if self.logger:
                self.logger.exception("Error en _dup_scan_duplicates: %s" % e)
            return (HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(e)})

    def _dup_open_location(self, body):
        """Abre el explorador mostrando UNA copia concreta de un duplicado
        (la ganadora o cualquiera de las sombreadas; cada copia vive en la
        carpeta de su propio mod).

        SEGURIDAD: solo acepta rutas presentes en el inventario de
        duplicados del ultimo escaneo (comparacion normalizada normpath +
        normcase en Windows). Nunca acepta rutas arbitrarias."""
        try:
            payload = json.loads(body.decode("utf-8")) if body else {}
        except Exception:
            return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "JSON invalido"})
        want = payload.get("path")
        if not isinstance(want, str) or not want:
            return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "Ruta invalida"})

        def _norm(p):
            p = os.path.normpath(os.path.abspath(p))
            return os.path.normcase(p) if sys.platform == "win32" else p

        known = set()
        for g in getattr(self, "_dup_files", None) or []:
            for r in g.get("rows", []):
                p = r.get("path")
                if isinstance(p, str) and p:
                    known.add(_norm(p))
        if _norm(want) not in known:
            return (HTTPStatus.NOT_FOUND, {"ok": False, "error": "Ruta no encontrada en el inventario de duplicados"})
        return self._dup_reveal_file(want)

    def _dup_reveal_file(self, path):
        """Abre el explorador del sistema mostrando `path` seleccionado
        (Windows: Explorer con /select; macOS: Finder -R; Linux: xdg-open)."""
        try:
            if sys.platform == "win32":
                path = os.path.normpath(os.path.abspath(path))
                if os.path.isfile(path):
                    if not self._dup_reveal_in_explorer(path):
                        return (HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": "No se pudo abrir el Explorador"})
                else:
                    folder = os.path.dirname(path) or path
                    if os.path.isdir(folder):
                        os.startfile(folder)
                    else:
                        return (HTTPStatus.NOT_FOUND, {"ok": False, "error": "Archivo no encontrado"})
            elif sys.platform == "darwin":
                subprocess.Popen(["open", "-R", path])
            else:
                folder = os.path.dirname(path) or path
                if not os.path.isdir(folder):
                    return (HTTPStatus.NOT_FOUND, {"ok": False, "error": "Carpeta no encontrada"})
                subprocess.Popen(["xdg-open", folder])
            return (HTTPStatus.OK, {"ok": True})
        except Exception as e:
            return (HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(e)})

    @staticmethod
    def _dup_reveal_in_explorer(path):
        """Abre el Explorador de Windows con `path` seleccionado.

        Estrategia en cascada (bug clasico: pasar '/select,' y la ruta como
        argumentos SEPARADOS de una lista genera 'explorer /select, "C:\\ruta
        con espacios"' — el espacio tras la coma hace que Explorer ignore la
        ruta y abra la carpeta por defecto):
          1) API oficial del shell (SHOpenFolderAndSelectItems).
          2) Linea de comando UNICA con '/select,' pegado a la ruta entre
             comillas:  explorer /select,"C:\\ruta con espacios\\archivo"
          3) Ultimo recurso: abrir la carpeta contenedora sin seleccionar.
        Devuelve True si alguna estrategia se ejecuto."""
        # 1) API oficial del shell.
        try:
            import ctypes
            from ctypes import wintypes
            shell32 = ctypes.WinDLL("shell32")
            ole32 = ctypes.WinDLL("ole32")
            shell32.ILCreateFromPathW.restype = ctypes.c_void_p
            shell32.ILCreateFromPathW.argtypes = (wintypes.LPCWSTR,)
            shell32.SHOpenFolderAndSelectItems.restype = ctypes.HRESULT
            shell32.SHOpenFolderAndSelectItems.argtypes = (
                ctypes.c_void_p, wintypes.UINT, ctypes.c_void_p, wintypes.DWORD)
            shell32.ILFree.restype = None
            shell32.ILFree.argtypes = (ctypes.c_void_p,)
            try:
                ole32.CoInitializeEx(None, 0x2)  # COINIT_APARTMENTTHREADED
            except Exception:
                pass  # COM ya inicializado en otro modo: continuar igualmente
            pidl = shell32.ILCreateFromPathW(str(path))
            if pidl:
                try:
                    hr = shell32.SHOpenFolderAndSelectItems(pidl, 0, None, 0)
                    if hr == 0:
                        return True
                finally:
                    shell32.ILFree(pidl)
        except Exception:
            pass
        # 2) Comando clasico con '/select,' PEGADO a la ruta entre comillas y
        #    como cadena unica (sin lista => sin espacio tras la coma).
        try:
            explorer = os.path.join(os.environ.get("WINDIR", r"C:\Windows"),
                                    "explorer.exe")
            subprocess.Popen('"{0}" /select,"{1}"'.format(explorer, path))
            return True
        except Exception:
            pass
        # 3) Abrir al menos la carpeta contenedora.
        try:
            folder = os.path.dirname(path) or path
            os.startfile(folder)
            return True
        except Exception:
            return False

    def _refresh_from_csv(self):
        """Re-importa TODOS los datos desde el CSV de MO2.

        Esto recarga prioridad, categoria, version, comentario MO2, link y estado
        activo desde el CSV. Se reemplaza la informacion actual del modlist.
        Solo se mantienen los comentarios 2 (editables por el usuario).

        NO lee meta.ini de cada mod, por lo que es mucho mas rapido para listas
        grandes (3000+ mods).

        Si no hay CSV, devuelve error indicando que debe exportarse primero.
        """
        try:
            csv_mods = self.reader._read_csv_mods()
            if csv_mods is None:
                return (HTTPStatus.NOT_FOUND, {"ok": False, "error": "csv_not_found"})
            # Hay CSV: usar el flujo normal de importacion desde CSV
            def norm(n):
                return n[:-len("_separator")] if n.lower().endswith("_separator") else n
            csv_names = set()
            csv_names_norm = set()
            for m in csv_mods:
                csv_names.add(m["name"])
                csv_names_norm.add(norm(m["name"]))

            # Limpiar memory.json: quitar overrides y eliminar mods no en CSV
            memory = self.store.load_memory()
            mem_mods = memory.get("mods", {})
            for modname in list(mem_mods.keys()):
                name_norm = norm(modname)
                if modname not in csv_names and name_norm not in csv_names_norm:
                    del mem_mods[modname]
                else:
                    mem_mods[modname].pop("category", None)
                    mem_mods[modname].pop("link_override", None)
            self.store.save_memory(memory)

            data = self.reader.read_modlist(force_csv_import=True)
            data["mods"] = renumber_priority(data["mods"])
            return (HTTPStatus.OK, {"ok": True, "data": {"updated": len(data["mods"]), "stats": data["stats"]}})
        except Exception as e:
            return (HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(e)})

    def _refresh_from_mo2(self):
        """Lee meta.ini de todos los mods y actualiza database.json.

        Esto es equivalente a exportar CSV desde MO2 e importarlo, pero sin
        necesidad de hacerlo manualmente. Lee directamente los meta.ini.
        """
        try:
            db = self.reader.refresh_from_mo2()
            mods = db.get("mods", [])
            memory = self.store.load_memory()
            # light_sync=True: refresh_from_mo2 ya leyo todos los meta.ini,
            # aqui solo aplicamos memory overrides sin volver a leer meta.ini.
            data = self.reader.read_modlist_with_memory(memory, light_sync=True)
            data["mods"] = renumber_priority(data["mods"])
            return (HTTPStatus.OK, {"ok": True, "data": {"updated": len(mods), "stats": data["stats"]}})
        except Exception as e:
            if self.logger:
                self.logger.exception("Error refresh_from_mo2: %s" % e)
            return (HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(e)})

    def _generate_csv(self):
        """Genera un CSV desde la base de datos actual y lo guarda en el perfil.

        El CSV se guarda en <profile>/ModlistManager/modlist.csv con todas las
        columnas que MO2 usa al exportar. Esto permite al usuario "actualizar
        desde CSV" sin tener que exportar manualmente desde MO2.
        """
        try:
            memory = self.store.load_memory()
            # light_sync=True: generamos CSV desde el estado actual de la DB,
            # no necesitamos leer meta.ini (los datos ya estan en la DB).
            # Si el usuario quiere datos frescos, debe usar "Sincronizar desde
            # MO2" o "Actualizar desde CSV" primero.
            data = self.reader.read_modlist_with_memory(memory, light_sync=True)
            mods = data["mods"]
            # Generar CSV con las mismas columnas que MO2
            buf = io.StringIO()
            w = csv.writer(buf)
            w.writerow(["Mod_Prioridad","Mod_Nombre","Mod_Estado","Columna_Notas",
                        "Categoria_Primaria","Nexus_ID","Mod_Nexus_URL","Mod_Version",
                        "Fecha_Instalacion","Descargar_Nombre_Archivo"])
            for mod in mods:
                if mod.get("deleted_from_disk"):
                    continue  # no incluir eliminados en el CSV
                priority = mod.get("priority", 0)
                name = mod.get("name", "")
                state = "activo" if mod.get("active") else "inactivo"
                notes = mod.get("comment", "")
                if mod.get("is_separator"):
                    notes = "separator"
                category = mod.get("category_override") or mod.get("category", "")
                nexus_id = mod.get("nexus_id", "")
                link = mod.get("link_override") or mod.get("link", "")
                version = mod.get("version", "")
                install_date = mod.get("installation", "")
                w.writerow([priority, name, state, notes, category, nexus_id, link, version, install_date, ""])
            csv_content = buf.getvalue()
            # Guardar en el directorio del store (perfil)
            csv_path = self.store.store_dir / "modlist.csv"
            csv_path.write_text(csv_content, encoding="utf-8")
            return (HTTPStatus.OK, {"ok": True, "data": {"path": str(csv_path), "mods": len(mods)}})
        except Exception as e:
            return (HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(e)})

    # ==================== v6.3.2: aplicar orden en modlist.txt ====================

    @staticmethod
    def _norm_sep_name(n):
        """Quita el sufijo _separator (mismo criterio norm() de _sync_order_only)."""
        return n[:-len("_separator")] if n.lower().endswith("_separator") else n

    def _apply_modlist_txt_order(self, ordered_names):
        """v6.3.2: reescribe modlist.txt aplicando el nuevo orden de la lista.

        MO2 guarda modlist.txt en orden INVERSO a la lista: la PRIMERA linea
        del archivo es el mod con MAYOR prioridad (abajo en MO2) y la ultima
        es el de prioridad 0 (arriba). Para que un movimiento hecho en la
        lista del plugin se refleje en MO2 basta con reordenar las lineas
        correspondientes del archivo; MO2 relee el perfil al refrescar (F5).

        - ordered_names: nombres de mods (de la DB interna) en orden de
          prioridad ASCENDENTE, tal cual se muestran en la lista del plugin
          (arriba = prioridad menor).
        - Se conservan intactos: las lineas de comentario (#) y vacias en su
          posicion, el prefijo +/-/* de cada mod, el nombre exacto de cada
          linea, el BOM y el estilo de salto de linea (CRLF/LF) original.
        - Las lineas cuyo mod NO esta en ordered_names (DLCs marcados con *,
          mods que ya no existen en la DB, etc.) conservan su posicion
          relativa dentro del archivo.

        Returns:
            (True, None) si el archivo fue reescrito (o no habia nada que
            reordenar) y (False, motivo) si no se pudo escribir.
        """
        try:
            path = self.reader.profile_dir / "modlist.txt"
            if not path.exists():
                return False, "modlist.txt no existe"
            raw = path.read_bytes()
            bom = raw.startswith(b"\xef\xbb\xbf")
            # surrogateescape: round-trip sin perdidas ante bytes raros
            text = raw.decode("utf-8", errors="surrogateescape")
            if bom:
                # quitar el BOM decodificado del texto para que la primera
                # linea se reconozca como mod y no se duplique al escribir
                text = text[1:]
            nl = "\r\n" if "\r\n" in text else "\n"
            trailing = text.endswith("\n")
            body = text.replace("\r\n", "\n")
            if body.endswith("\n"):
                body = body[:-1]
            lines = body.split("\n")

            # Lineas que son mods (+/-/*) con su nombre
            entries = []  # [(line_index, name)] en orden de archivo
            for i, ln in enumerate(lines):
                s = ln.strip()
                if s and s[0] in ("+", "-", "*"):
                    nm = s[1:].strip()
                    if nm:
                        entries.append((i, nm))

            # Matching linea <-> nombre DB (sufijo _separator opcional en
            # cualquiera de los dos lados, como hace _sync_order_only)
            pos = {}
            for idx, nm in enumerate(ordered_names):
                pos.setdefault(nm, idx)
                pos.setdefault(self._norm_sep_name(nm), idx)
            entry_slot = {}  # line_index -> posicion en ordered_names
            used = set()
            for li, fname in entries:
                slot = None
                if fname in pos and pos[fname] not in used:
                    slot = pos[fname]
                else:
                    fn = self._norm_sep_name(fname)
                    if fn in pos and pos[fn] not in used:
                        slot = pos[fn]
                if slot is not None:
                    entry_slot[li] = slot
                    used.add(slot)

            if not entry_slot:
                return True, None  # nada que reordenar en el archivo

            # Nueva secuencia para las posiciones matcheadas: el archivo va
            # de MAYOR prioridad (arriba del archivo) a menor, y ordered_names
            # esta en prioridad ascendente -> se recorre al reves, dejando
            # fuera los nombres sin linea en el archivo (mods eliminados).
            slot_line = {slot: lines[li] for li, slot in entry_slot.items()}
            new_seq = []
            for slot in range(len(ordered_names) - 1, -1, -1):
                if slot in used and slot in slot_line:
                    new_seq.append(slot_line[slot])

            out = list(lines)
            it = iter(new_seq)
            for li in entry_slot:  # insertion order = orden de archivo
                try:
                    out[li] = next(it)
                except StopIteration:
                    break

            data = (b"\xef\xbb\xbf" if bom else b"") + nl.join(out).encode(
                "utf-8", errors="surrogateescape") + (nl.encode("ascii") if trailing else b"")
            tmp = path.with_name(path.name + ".tmp")
            tmp.write_bytes(data)
            tmp.replace(path)
            return True, None
        except Exception as e:
            return False, str(e)

    def _reorder_mods(self, body):
        """Reordena los mods segun la lista de nombres proporcionada.

        Recibe: {"names": ["mod1", "mod2", ...]}
        Reasigna prioridades secuencialmente segun el orden de la lista,
        PRESERVANDO las prioridades de los mods que no estan en la lista
        (DLCs, mods eliminados, etc.) para que no aparezcan mezclados.

        La prioridad base se calcula como la prioridad MINIMA de los mods
        en la lista, asi los mods reordenados mantienen su rango de prioridades
        y no colisionan con los DLCs.
        """
        try:
            payload = json.loads(body.decode("utf-8")) if body else {}
            names = payload.get("names", [])
            if not names:
                return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "Falta lista de nombres"})
            db = self.reader._load_database()
            if db is None:
                return (HTTPStatus.NOT_FOUND, {"ok": False, "error": "No hay database"})
            db_mods = db.get("mods", [])

            # Separar mods en la lista de los que no estan
            names_set = set(names)
            in_list = [m for m in db_mods if m["name"] in names_set]
            not_in_list = [m for m in db_mods if m["name"] not in names_set]

            # La prioridad base es la del primer mod en la lista (el de menor prioridad)
            # asi preservamos el rango original y no pisamos a los DLCs
            if in_list:
                base_priority = min(m.get("priority", 0) for m in in_list)
            else:
                base_priority = 0

            # Reordenar in_list segun el orden de names
            by_name = {m["name"]: m for m in in_list}
            new_priority = base_priority
            for name in names:
                if name in by_name:
                    by_name[name]["priority"] = new_priority
                    by_name[name]["raw_index"] = new_priority
                    new_priority += 1

            # Combinar y reordenar
            all_mods = not_in_list + in_list
            all_mods.sort(key=lambda m: m.get("priority", 0))
            db["mods"] = all_mods
            self.reader._save_database(db)
            # v6.3.2: aplicar el nuevo orden tambien al modlist.txt del perfil
            # para que MO2 lo refleje al refrescar (F5). "names" viene en el
            # mismo orden de la lista (prioridad ascendente).
            ml_ok, ml_err = self._apply_modlist_txt_order(names)
            return (HTTPStatus.OK, {"ok": True, "data": {
                "reordered": len(names),
                "modlist_txt_updated": ml_ok,
                "modlist_txt_error": ml_err,
            }})
        except Exception as e:
            return (HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(e)})

    def _update_priority(self, path, body):
        """Actualiza la prioridad de un solo mod y reordena."""
        rest = path[len("/api/mods/"):-len("/priority")]
        modname = urllib.parse.unquote(rest)
        try:
            payload = json.loads(body.decode("utf-8")) if body else {}
        except Exception:
            payload = {}
        try:
            new_priority = int(payload.get("priority", 0))
        except (ValueError, TypeError):
            return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "Prioridad invalida"})
        db = self.reader._load_database()
        if db is None:
            return (HTTPStatus.NOT_FOUND, {"ok": False, "error": "No hay database"})
        db_mods = db.get("mods", [])
        # Actualizar prioridad del mod
        for mod in db_mods:
            if mod["name"] == modname:
                mod["priority"] = new_priority
                mod["raw_index"] = new_priority
                break
        # Re-ordenar
        db_mods.sort(key=lambda m: m["priority"])
        db["mods"] = db_mods
        self.reader._save_database(db)
        # v6.3.2: aplicar el nuevo orden completo al modlist.txt del perfil
        # (la lista ordenada por prioridad es la nueva secuencia del archivo)
        # para que MO2 refleje el cambio al refrescar (F5).
        ml_ok, ml_err = self._apply_modlist_txt_order(
            [m["name"] for m in db_mods])
        return (HTTPStatus.OK, {"ok": True, "data": {
            "priority": new_priority,
            "modlist_txt_updated": ml_ok,
            "modlist_txt_error": ml_err,
        }})

    def _get_mods(self):
        memory = self.store.load_memory()
        # light_sync=True: solo devuelve el estado actual de la DB, no lee meta.ini
        data = self.reader.read_modlist_with_memory(memory, light_sync=True)
        data["mods"] = renumber_priority(data["mods"])
        return (HTTPStatus.OK, {"ok": True, "data": data["mods"]})

    # ==================== v6.3.0: meta.ini (comentarios y color MO2) ====================

    def _resolve_mod_dir_safe(self, modname):
        """Resuelve la carpeta de un mod dentro de mods_dir con los mismos
        guards de path traversal que open_mod_folder (v6.1.1).
        Devuelve (mod_dir, error). Si error no es None, mod_dir es None."""
        if "/" in modname or "\\" in modname or ".." in modname or modname == "":
            return None, "nombre de mod invalido"
        mod_dir = self.reader.mods_dir / modname
        try:
            real_mod_dir = mod_dir.resolve()
            real_mods_dir = self.reader.mods_dir.resolve()
            if not str(real_mod_dir).startswith(str(real_mods_dir)):
                return None, "carpeta fuera de mods_dir"
        except Exception:
            return None, "no se pudo resolver la ruta"
        return mod_dir, None

    def _get_mod_meta(self, path):
        """GET /api/mod_meta/<name>: lee comments=, notes= y color= del meta.ini
        del mod tal como los muestra MO2. Se usa al abrir el modal de edicion
        para partir siempre del contenido REAL de meta.ini (la DB interna
        puede estar desactualizada con light_sync).
        notes es None cuando el meta.ini NO tiene la clave notes (en ese caso
        el modal conserva el valor heredado del plugin); si la clave existe,
        notes es el texto visible del HTML de QTextEdit (aunque sea "")."""
        rest = path[len("/api/mod_meta/"):]
        modname = urllib.parse.unquote(rest)
        mod_dir, err = self._resolve_mod_dir_safe(modname)
        if err:
            return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": err})
        data = {"has_meta": False, "comments": "", "notes": None, "color": None}
        if mod_dir.is_dir():
            mp = mod_dir / "meta.ini"
            data["has_meta"] = mp.exists()
            if data["has_meta"]:
                comments = meta_ini_read_comment(mod_dir)
                data["comments"] = comments if comments is not None else ""
                # v6.3.0: nota de MO2 (comentario personal)
                data["notes"] = meta_ini_read_notes(mod_dir)
                raw_color = meta_ini_get_value(mod_dir, "color")
                rgb = qt_parse_color_variant(raw_color) if raw_color else None
                if rgb:
                    data["color"] = "#%02x%02x%02x" % rgb
        return (HTTPStatus.OK, {"ok": True, "data": data})

    def _collect_mod_colors(self):
        """Devuelve {nombre_mod: "#rrggbb"} para todos los mods que tienen un
        color MO2 valido en su meta.ini (incluye separadores), leyendo color=
        de cada meta.ini con cache por (mtime, size). Usado por /api/mod_colors,
        por la edicion global de colores y por los respaldos."""
        cache = getattr(self, "_mod_color_cache", None)
        if not isinstance(cache, dict):
            cache = {}
        colors = {}
        try:
            names = sorted(os.listdir(self.reader.mods_dir))
        except Exception:
            self._mod_color_cache = cache
            return {}
        for name in names:
            try:
                mod_dir = self.reader.mods_dir / name
                if not mod_dir.is_dir():
                    continue
                mp = mod_dir / "meta.ini"
                if not mp.exists():
                    continue
                st = mp.stat()
                cached = cache.get(name)
                if not cached or cached[0] != st.st_mtime or cached[1] != st.st_size:
                    hexv = None
                    try:
                        raw_color = meta_ini_get_value(mod_dir, "color")
                        if raw_color:
                            rgb = qt_parse_color_variant(raw_color)
                            if rgb:
                                hexv = "#%02x%02x%02x" % rgb
                    except Exception:
                        hexv = None
                    cached = (st.st_mtime, st.st_size, hexv)
                    cache[name] = cached
                if cached[2]:
                    colors[name] = cached[2]
            except Exception:
                continue
        self._mod_color_cache = cache
        return colors

    @staticmethod
    def _norm_hex_color(value):
        """Normaliza un color a "#rrggbb" en minusculas, o None si es invalido."""
        if not isinstance(value, str):
            return None
        c = value.strip().lower()
        if not c.startswith("#"):
            c = "#" + c
        if not re.fullmatch(r"#[0-9a-f]{6}", c):
            return None
        return c

    def _get_mod_colors(self):
        """GET /api/mod_colors: devuelve {nombre_mod: "#rrggbb"} para todos
        los mods que tienen un color MO2 valido en su meta.ini (incluye
        separadores)."""
        return (HTTPStatus.OK, {"ok": True, "data": self._collect_mod_colors()})

    def _get_color_meanings(self):
        """GET /api/color_meanings: devuelve el registro de significados
        {"#rrggbb": "significado"} guardado por el usuario."""
        return (HTTPStatus.OK, {"ok": True, "data": {
            "meanings": self.store.load_color_meanings()}})

    def _set_color_meaning(self, body):
        """POST /api/color_meanings: fija (o quita, si viene vacio) el
        significado de UN color. Body: {"color": "#rrggbb", "meaning": str}."""
        try:
            payload = json.loads(body.decode("utf-8")) if body else {}
        except Exception:
            return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "JSON invalido"})
        color = self._norm_hex_color(payload.get("color"))
        if not color:
            return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "color invalido (formato #rrggbb)"})
        meaning = payload.get("meaning", "")
        if not isinstance(meaning, str):
            return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "meaning debe ser texto"})
        meanings = self.store.load_color_meanings()
        if meaning.strip():
            meanings[color] = meaning.strip()
        else:
            meanings.pop(color, None)
        meanings = self.store.save_color_meanings(meanings)
        return (HTTPStatus.OK, {"ok": True, "data": {"meanings": meanings}})

    def _edit_color(self, body):
        """POST /api/color_edit: cambia un color en TODOS los mods que lo
        usan (excepto separadores, cuyos colores son visuales por seccion).
        Body: {"old_color": "#rrggbb", "new_color": "#rrggbb", "meaning": str?}
        Reescribe color= en el meta.ini de cada mod con el color antiguo y
        actualiza el registro de significados (el significado pasa al color
        nuevo; meaning vacio lo quita; meaning omitido lo conserva).
        Devuelve {"updated": N, "errors": M, "meanings": {...}}."""
        try:
            payload = json.loads(body.decode("utf-8")) if body else {}
        except Exception:
            return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "JSON invalido"})
        old_color = self._norm_hex_color(payload.get("old_color"))
        new_color = self._norm_hex_color(payload.get("new_color"))
        if not old_color or not new_color:
            return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "color invalido (formato #rrggbb)"})
        meaning = payload.get("meaning")
        if meaning is not None and not isinstance(meaning, str):
            return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "meaning debe ser texto"})
        # Nombres de separadores (de la DB actual) para excluirlos del cambio
        sep_names = set()
        try:
            db = self.reader._load_database()
            if isinstance(db, dict):
                for m in db.get("mods", []):
                    if isinstance(m, dict) and m.get("is_separator") and m.get("name"):
                        sep_names.add(m["name"])
        except Exception:
            sep_names = set()
        updated = 0
        errors = 0
        if old_color != new_color:
            colors = self._collect_mod_colors()
            rgb = tuple(int(new_color[i:i + 2], 16) for i in (1, 3, 5))
            new_value = qt_color_variant_value(rgb)
            for name, hexv in colors.items():
                if hexv != old_color or name in sep_names:
                    continue
                try:
                    mod_dir = self.reader.mods_dir / name
                    if not mod_dir.is_dir():
                        continue
                    meta_ini_set_value(mod_dir, "color", new_value)
                    try:
                        self.reader._invalidate_meta_cache(mod_dir)
                    except Exception:
                        pass
                    if isinstance(getattr(self, "_mod_color_cache", None), dict):
                        self._mod_color_cache.pop(name, None)
                    updated += 1
                except Exception:
                    errors += 1
        # Registro de significados: mover el significado al color nuevo
        meanings = self.store.load_color_meanings()
        old_meaning = meanings.pop(old_color, None)
        if meaning is None:
            if old_meaning:
                meanings[new_color] = old_meaning
        elif meaning.strip():
            meanings[new_color] = meaning.strip()
        # meaning vacio -> no registrar (el usuario quito el significado)
        meanings = self.store.save_color_meanings(meanings)
        return (HTTPStatus.OK, {"ok": True, "data": {
            "updated": updated, "errors": errors, "meanings": meanings}})

    def _restore_colors_data(self, backup):
        """Restaura los colores MO2 y sus significados desde un respaldo
        (o desde un JSON importado). Los colores se reescriben en el
        meta.ini de cada mod existente; los mods con color actual que NO
        aparecen en el respaldo se quedan SIN color (restauracion completa).
        Devuelve (mods_actualizados, cantidad_significados)."""
        colors = backup.get("colors")
        if not isinstance(colors, dict):
            colors = {}
        # Normalizar colores del respaldo y descartar entradas invalidas
        wanted = {}
        for name, hexv in colors.items():
            if not isinstance(name, str) or len(name) > 300:
                continue
            c = self._norm_hex_color(hexv)
            if c:
                wanted[name] = c
        # Estado actual: mods que ya tienen color (para limpiar los que no
        # estaban coloreados en el respaldo)
        current = self._collect_mod_colors()
        targets = dict(wanted)
        for name in current:
            if name not in targets:
                targets[name] = None  # quitar color actual que no estaba en el respaldo
        updated = 0
        for name, target in targets.items():
            try:
                mod_dir, err = self._resolve_mod_dir_safe(name)
                if err or not mod_dir or not mod_dir.is_dir():
                    continue
                new_value = qt_color_variant_value(
                    tuple(int(target[i:i + 2], 16) for i in (1, 3, 5)) if target else None)
                old_raw = meta_ini_get_value(mod_dir, "color")
                if old_raw != new_value:
                    meta_ini_set_value(mod_dir, "color", new_value)
                    try:
                        self.reader._invalidate_meta_cache(mod_dir)
                    except Exception:
                        pass
                    if isinstance(getattr(self, "_mod_color_cache", None), dict):
                        self._mod_color_cache.pop(name, None)
                updated += 1
            except Exception:
                continue
        # Significados: reemplazar el registro completo con el del respaldo
        meanings = backup.get("color_meanings")
        meanings_saved = 0
        if isinstance(meanings, dict):
            cleaned = self.store.save_color_meanings(meanings)
            meanings_saved = len(cleaned)
        return (updated, meanings_saved)

    def _restore_meta_texts(self, backup, with_notes=True):
        """v6.3.1: al restaurar un respaldo, reescribe comments= y notes= en
        el meta.ini de cada mod para que MO2 muestre el comentario y las notas
        DEL RESPALDO (antes solo se actualizaba la vista del plugin y el
        siguiente "Sincronizar desde MO2" los revertia a los del meta.ini).

        - Solo se tocan mods cuya carpeta exista en disco; los mods
          eliminados (sin carpeta) se saltan sin aplicar nada.
        - Solo se escribe si el valor actual del meta.ini difiere del del
          respaldo (deteccion de cambios, evita reescrituras inutiles).
        - comments= se toma del database del respaldo; notes= del override
          de memory (o del propio database si el mod ya usaba notes=, igual
          que la fusion que hace la lista del plugin).
        Devuelve la cantidad de meta.ini modificados."""
        db = backup.get("database") if isinstance(backup, dict) else None
        if db is None and isinstance(backup, dict) and isinstance(backup.get("mods"), list):
            db = backup  # JSON con la DB cruda (sin clave "database")
        mods = db.get("mods", []) if isinstance(db, dict) else []
        memory = backup.get("memory") if isinstance(backup, dict) else None
        mem_mods = memory.get("mods", {}) if isinstance(memory, dict) else {}
        touched = 0
        for mod in mods:
            try:
                if not isinstance(mod, dict):
                    continue
                name = mod.get("name")
                if not name or not isinstance(name, str) or len(name) > 300:
                    continue
                mod_dir, err = self._resolve_mod_dir_safe(name)
                if err or not mod_dir or not mod_dir.is_dir():
                    continue  # carpeta del mod inexistente: no aplicar nada
                changed = False
                # Comentario MO2 (comments=): valor del respaldo
                new_comment = str(mod.get("comment") or "")
                cur_comment = meta_ini_read_comment(mod_dir)
                # cur_comment None = el meta.ini no tiene la clave comments:
                # solo crearla si el respaldo si tenia comentario que restaurar
                if (cur_comment is not None or new_comment != "") and cur_comment != new_comment:
                    meta_ini_set_value(mod_dir, "comments",
                                       qt_ini_escape_string(new_comment))
                    changed = True
                # Notas MO2 (notes=): mismo criterio de precedencia que usa
                # la lista (meta.ini manda cuando el mod ya tenia notes=)
                if with_notes:
                    if mod.get("_notes_meta"):
                        new_note = str(mod.get("comment2") or "")
                    else:
                        new_note = str((mem_mods.get(name) or {}).get("comment2") or "")
                    cur_note = meta_ini_read_notes(mod_dir)
                    # cur_note None = el meta.ini no tiene la clave notes:
                    # solo crearla si el respaldo si tenia nota que restaurar
                    if (cur_note is not None or new_note != "") and cur_note != new_note:
                        meta_ini_set_value(mod_dir, "notes",
                                           qt_ini_escape_string(
                                               qt_text_to_notes_html(new_note)))
                        changed = True
                if changed:
                    touched += 1
                    try:
                        self.reader._invalidate_meta_cache(mod_dir)
                    except Exception:
                        pass
                    if isinstance(getattr(self, "_mod_color_cache", None), dict):
                        self._mod_color_cache.pop(name, None)
            except Exception:
                continue
        return touched

    def _set_mod_meta_color(self, path, body):
        """POST /api/mod_meta/<name>/color: escribe color= en el meta.ini del
        mod con el formato @Variant(...) exacto de Qt5/MO2.
        Body: {"rgb": [r, g, b]} para fijar color o {"clear": true} para
        quitarlo (escribe el QColor invalido, igual que hace MO2)."""
        rest = path[len("/api/mod_meta/"):-len("/color")]
        modname = urllib.parse.unquote(rest)
        mod_dir, err = self._resolve_mod_dir_safe(modname)
        if err:
            return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": err})
        if not mod_dir.is_dir():
            return (HTTPStatus.NOT_FOUND, {"ok": False, "error": "Carpeta no encontrada"})
        try:
            payload = json.loads(body.decode("utf-8")) if body else {}
        except Exception:
            return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "JSON invalido"})
        rgb = None
        if not payload.get("clear"):
            raw_rgb = payload.get("rgb")
            if not (isinstance(raw_rgb, (list, tuple)) and len(raw_rgb) == 3):
                return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "rgb debe ser [r, g, b]"})
            try:
                rgb = tuple(max(0, min(255, int(round(float(v))))) for v in raw_rgb)
            except (TypeError, ValueError):
                return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "rgb invalido"})
        try:
            new_value = qt_color_variant_value(rgb)
            old_raw = meta_ini_get_value(mod_dir, "color")
            changed = old_raw != new_value
            if changed:
                meta_ini_set_value(mod_dir, "color", new_value)
                # invalidar caches (meta del reader y cache de colores)
                try:
                    self.reader._invalidate_meta_cache(mod_dir)
                except Exception:
                    pass
                if isinstance(getattr(self, "_mod_color_cache", None), dict):
                    self._mod_color_cache.pop(modname, None)
        except Exception as e:
            return (HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(e)})
        return (HTTPStatus.OK, {"ok": True, "data": {
            "color": ("#%02x%02x%02x" % rgb) if rgb else None,
            "changed": changed, "meta_saved": changed}})

    def _update_mod(self, path, body):
        rest = path[len("/api/mods/"):]
        modname = urllib.parse.unquote(rest)
        try: payload = json.loads(body.decode("utf-8")) if body else {}
        except Exception: payload = {}
        # Campos que se guardan directamente en database.json
        db_fields = ("comment", "display_name")
        # Campos que se guardan como overrides en memory.json
        override_fields = ("category", "comment2", "link_override", "tags", "marked_deleted")

        # Actualizar database.json si hay campos directos
        db_updated = False
        if any(k in payload for k in db_fields):
            db = self.reader._load_database()
            if db is not None:
                for mod in db.get("mods", []):
                    if mod["name"] == modname:
                        for k in db_fields:
                            if k in payload:
                                # Comparar: solo guardar si cambio
                                old_val = mod.get(k, "")
                                new_val = payload[k]
                                if old_val != new_val:
                                    mod[k] = new_val
                        db_updated = True
                        break
                if db_updated:
                    self.reader._save_database(db)

        # Actualizar overrides en memory.json
        overrides = {k: payload[k] for k in override_fields if k in payload}
        if overrides:
            saved = self.store.update_mod_overrides(modname, overrides)
        else:
            saved = {}

        # v6.3.0: el comentario MO2 se escribe TAMBIEN en el meta.ini del mod
        # (campo comments=, con el escapado exacto de Qt5), para que MO2 lo
        # muestre en su pestana Comments. Solo se escribe si difiere del valor
        # actual de meta.ini (evita reescrituras y notificaciones inutiles).
        if "comment" in payload:
            mod_dir, err = self._resolve_mod_dir_safe(modname)
            if err or mod_dir is None or not mod_dir.is_dir():
                # mod eliminado del disco o nombre invalido: solo quedo en la DB
                saved["meta_saved"] = False
            else:
                new_comment = str(payload["comment"] or "")
                current = meta_ini_read_comment(mod_dir)
                if current == new_comment:
                    saved["meta_saved"] = False
                else:
                    try:
                        meta_ini_set_value(mod_dir, "comments",
                                           qt_ini_escape_string(new_comment))
                        saved["meta_saved"] = True
                        # invalidar el cache de meta.ini del reader
                        try:
                            self.reader._invalidate_meta_cache(mod_dir)
                        except Exception:
                            pass
                    except Exception as e:
                        saved["meta_saved"] = False
                        saved["meta_error"] = str(e)

        # v6.3.0: el Comentario Personal se escribe en notes= del meta.ini
        # (la nota de MO2), envuelto en el mismo HTML de QTextEdit que usa
        # MO2. Solo se escribe si difiere del texto visible actual del
        # meta.ini (evita reescrituras y notificaciones inutiles). El
        # override de memory.json tambien se guarda arriba: sirve de valor
        # heredado si el mod desaparece del disco y para instalaciones viejas.
        if "comment2" in payload:
            mod_dir2, err2 = self._resolve_mod_dir_safe(modname)
            if err2 or mod_dir2 is None or not mod_dir2.is_dir():
                # mod eliminado del disco o nombre invalido: solo quedo el
                # override del plugin
                saved["meta2_saved"] = False
            else:
                new_note = str(payload["comment2"] or "")
                current = meta_ini_read_notes(mod_dir2)
                if current == new_note:
                    saved["meta2_saved"] = False
                else:
                    try:
                        meta_ini_set_value(mod_dir2, "notes",
                                           qt_ini_escape_string(
                                               qt_text_to_notes_html(new_note)))
                        saved["meta2_saved"] = True
                        # invalidar el cache de meta.ini del reader
                        try:
                            self.reader._invalidate_meta_cache(mod_dir2)
                        except Exception:
                            pass
                        # v6.3.1: sincronizar TAMBIEN el campo comment2 de la
                        # DB (y su flag _notes_meta). Sin esto, la lista seguia
                        # mostrando la nota vieja hasta la proxima sincronizacion
                        # completa, porque en light_sync el estado sale de la DB
                        # cuando el mod ya tiene notes= en su meta.ini.
                        try:
                            db2 = self.reader._load_database()
                            if db2 is not None:
                                for mod in db2.get("mods", []):
                                    if isinstance(mod, dict) and mod.get("name") == modname:
                                        mod["comment2"] = new_note
                                        mod["_notes_meta"] = True
                                        break
                                self.reader._save_database(db2)
                        except Exception:
                            pass
                    except Exception as e:
                        saved["meta2_saved"] = False
                        saved["meta2_error"] = str(e)
        if db_updated:
            saved["db_updated"] = True
        return (HTTPStatus.OK, {"ok": True, "data": saved})

    def _forget_mod(self, path):
        rest = path[len("/api/mods/"):-len("/forget")]
        modname = urllib.parse.unquote(rest)
        # 1. Eliminar de memory.json (overrides)
        self.store.forget_mod(modname)
        # 2. Eliminar de database.json y agregar a _forgotten para que el sync
        #    no lo vuelva a agregar desde modlist.txt
        db = self.reader._load_database()
        if db is not None:
            db_mods = db.get("mods", [])
            db["mods"] = [m for m in db_mods if m["name"] != modname]
            forgotten = set(db.get("_forgotten", []))
            forgotten.add(modname)
            db["_forgotten"] = sorted(forgotten)
            self.reader._save_database(db)
        return (HTTPStatus.OK, {"ok": True})

    def _forget_all_mods(self, body):
        """Olvida (elimina de la base de datos) multiples mods a la vez.

        Espera un body JSON: {"names": ["mod1", "mod2", ...]}
        Devuelve {"ok": True, "data": {"forgotten": N, "not_found": [...]}}

        Ademas de eliminar los mods de database.json y memory.json, los agrega
        a db["_forgotten"] para que _sync_with_modlist_txt no los vuelva a
        agregar desde modlist.txt en el proximo refresh.
        """
        try:
            payload = json.loads(body.decode("utf-8")) if body else {}
        except Exception:
            return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "JSON invalido"})
        names = payload.get("names", [])
        if not isinstance(names, list) or not names:
            return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "Se requiere una lista de nombres"})
        # Normalizar a strings
        names = [str(n) for n in names if n]
        names_set = set(names)
        forgotten_count = 0
        not_found = []
        # 1. Eliminar de memory.json (overrides, deleted, seen_mods)
        memory = self.store.load_memory()
        changed_mem = False
        for n in list(memory.get("mods", {}).keys()):
            if n in names_set:
                memory["mods"].pop(n, None)
                changed_mem = True
        if memory.get("deleted"):
            memory["deleted"] = [n for n in memory["deleted"] if n not in names_set]
            changed_mem = True
        if memory.get("seen_mods"):
            for n in list(memory["seen_mods"].keys()):
                if n in names_set:
                    memory["seen_mods"].pop(n, None)
                    changed_mem = True
        if changed_mem:
            self.store.save_memory(memory)
        # 2. Eliminar de database.json y agregar a _forgotten
        db = self.reader._load_database()
        if db is not None:
            db_mods = db.get("mods", [])
            before = len(db_mods)
            db["mods"] = [m for m in db_mods if m["name"] not in names_set]
            after = len(db["mods"])
            forgotten_count = before - after
            # Agregar todos los nombres a _forgotten (incluso los que no estaban
            # en la DB, por si acaso aparecen despues desde modlist.txt)
            forgotten = set(db.get("_forgotten", []))
            forgotten.update(names_set)
            db["_forgotten"] = sorted(forgotten)
            # Detectar cuales no se encontraron
            existing_names = {m["name"] for m in db_mods}
            not_found = [n for n in names if n not in existing_names]
            if forgotten_count > 0 or not_found:
                self.reader._save_database(db)
        return (HTTPStatus.OK, {"ok": True, "data": {"forgotten": forgotten_count, "not_found": not_found}})

    def _set_collapse(self, path, body):
        sep_name = urllib.parse.unquote(path[len("/api/collapse/"):])
        try: payload = json.loads(body.decode("utf-8")) if body else {}
        except Exception: payload = {}
        collapsed = bool(payload.get("collapsed", False))
        self.store.set_collapse(sep_name, collapsed)
        return (HTTPStatus.OK, {"ok": True, "data": {"collapsed": collapsed}})

    def _create_snapshot(self):
        memory = self.store.load_memory()
        # light_sync=True: snapshot del estado actual de la DB, no lee meta.ini
        data = self.reader.read_modlist_with_memory(memory, light_sync=True)
        snap = self.snapshots.create_snapshot(data)
        return snap

    # ==================== Backups (database + nemesis) ====================
    def _backups_dir(self):
        d = self.store.store_dir / "backups"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _list_backups(self, query=None):
        """Lista respaldos. type=modlist o type=nemesis para filtrar."""
        btype = (query or {}).get("type", "modlist")
        prefix = f"backup_{btype}_"
        backups_dir = self._backups_dir()
        out = []
        for f in sorted(backups_dir.glob(f"{prefix}*.json"), reverse=True):
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
                out.append({
                    "file": f.name,
                    "type": btype,
                    "created_at": data.get("created_at", ""),
                    "profile": data.get("profile", ""),
                    "stats": data.get("stats", {}),
                    "mods_count": data.get("mods_count", 0),
                    "size": f.stat().st_size,
                })
            except Exception:
                continue
        return (HTTPStatus.OK, {"ok": True, "data": out})

    def _create_backup(self, body=None, query=None):
        """Crea un respaldo. type=modlist o type=nemesis.
        Para modlist, incluye tambien memory.json (comentarios 2, categorias editadas, etc)."""
        btype = (query or {}).get("type", "modlist")
        try:
            ts = datetime.datetime.now().isoformat(timespec="seconds")
            # Formato legible: 2026-08-07_17-27-47
            safe_ts = ts.replace("T", " ").replace(":", "-")
            filename = f"backup_{btype}_{safe_ts}.json"
            path = self._backups_dir() / filename
            c = 1
            while path.exists():
                filename = f"backup_{btype}_{safe_ts}_{c}.json"
                path = self._backups_dir() / filename
                c += 1
            if btype == "nemesis":
                nemesis = self.store.load_nemesis()
                backup = {
                    "created_at": ts,
                    "profile": self.profile_dir.name,
                    "type": "nemesis",
                    "nemesis": nemesis,
                }
            else:
                db = self.reader._load_database() or {"mods": []}
                memory = self.store.load_memory()
                mods = db.get("mods", [])
                active = sum(1 for m in mods if m.get("active") and not m.get("is_separator"))
                seps = sum(1 for m in mods if m.get("is_separator"))
                # v6.3.0: colores MO2 de todos los mods (color= del meta.ini)
                # y el registro de significados del usuario
                colors = self._collect_mod_colors()
                color_meanings = self.store.load_color_meanings()
                backup = {
                    "created_at": ts,
                    "profile": self.profile_dir.name,
                    "type": "modlist",
                    "database": db,
                    "memory": memory,
                    "colors": colors,
                    "color_meanings": color_meanings,
                    "mods_count": len(mods) - seps,
                    "stats": {"total": len(mods), "active": active, "separators": seps,
                              "colors": len(colors), "color_meanings": len(color_meanings)},
                }
            path.write_text(json.dumps(backup, ensure_ascii=False, indent=2), encoding="utf-8")
            return (HTTPStatus.OK, {"ok": True, "data": {"file": filename, "created_at": ts, "type": btype, "path": str(path)}})
        except Exception as e:
            return (HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(e)})

    def _get_backup(self, path):
        filename = urllib.parse.unquote(path[len("/api/backups/"):])
        if "/" in filename or "\\" in filename or ".." in filename:
            return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "filename invalido"})
        backup_path = self._backups_dir() / filename
        if not backup_path.exists():
            return (HTTPStatus.NOT_FOUND, {"ok": False, "error": "backup no encontrado"})
        try:
            data = json.loads(backup_path.read_text(encoding="utf-8"))
            return (HTTPStatus.OK, {"ok": True, "data": data})
        except Exception as e:
            return (HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(e)})

    def _restore_backup(self, path, body=None):
        filename = urllib.parse.unquote(path[len("/api/backups/"):])
        if "/" in filename or "\\" in filename or ".." in filename:
            return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "filename invalido"})
        backup_path = self._backups_dir() / filename
        if not backup_path.exists():
            return (HTTPStatus.NOT_FOUND, {"ok": False, "error": "backup no encontrado"})
        try:
            backup = json.loads(backup_path.read_text(encoding="utf-8"))
            btype = backup.get("type", "modlist")
            # Parsear opciones del body
            restore_memory = True
            restore_database = True
            restore_colors = True
            if body:
                try:
                    opts = json.loads(body.decode("utf-8"))
                    restore_memory = opts.get("restore_memory", True)
                    restore_database = opts.get("restore_database", True)
                    restore_colors = opts.get("restore_colors", True)
                except Exception:
                    pass
            colors_updated = 0
            meta_touched = 0
            if btype == "nemesis":
                nemesis = backup.get("nemesis", {})
                self.store.save_nemesis(nemesis)
            else:
                if restore_database:
                    db = backup.get("database", {})
                    self.reader._save_database(db)
                if restore_memory and backup.get("memory"):
                    self.store.save_memory(backup["memory"])
                # v6.3.1: restaurar TAMBIEN comments= y notes= en el meta.ini
                # de cada mod existente (si difieren) para que la restauracion
                # sobreviva al siguiente "Sincronizar desde MO2". Los mods sin
                # carpeta en disco se saltan.
                meta_touched = 0
                if restore_database:
                    meta_touched = self._restore_meta_texts(
                        backup, with_notes=restore_memory)
                # v6.3.0: restaurar colores MO2 (color= del meta.ini) y el
                # registro de significados. Puede reescribir cientos de
                # meta.ini, por eso la UI pide confirmacion antes.
                if restore_colors and (backup.get("colors") or backup.get("color_meanings")):
                    colors_updated, _meanings = self._restore_colors_data(backup)
            return (HTTPStatus.OK, {"ok": True, "data": {
                "restored": filename, "type": btype, "colors_updated": colors_updated,
                "meta_touched": meta_touched}})
        except Exception as e:
            return (HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(e)})

    def _delete_backup(self, path):
        filename = urllib.parse.unquote(path[len("/api/backups/"):])
        if "/" in filename or "\\" in filename or ".." in filename:
            return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "filename invalido"})
        backup_path = self._backups_dir() / filename
        if backup_path.exists():
            backup_path.unlink()
            return (HTTPStatus.OK, {"ok": True})
        return (HTTPStatus.NOT_FOUND, {"ok": False, "error": "backup no encontrado"})

    def _list_modlist_backups(self):
        """Lista todos los backups del modlist (manuales y auto-backups).

        Devuelve una lista con: filename, label, date (created_at), entries (nº de mods),
        y auto (bool) para distinguir auto-backups de los manuales.
        Usado por el dropdown de la sub-pestaña "Actualizadas".
        """
        try:
            backups_dir = self._backups_dir()
            out = []
            # backups manuales: backup_modlist_*.json
            # auto-backup: auto_backup.json (archivo unico, sin timestamp)
            # auto-backup antiguos: auto_backup_*.json (se limpian automaticamente)
            for pattern in ("backup_modlist_*.json", "auto_backup.json", "auto_backup_*.json"):
                if not backups_dir.exists():
                    continue
                for f in sorted(backups_dir.glob(pattern), reverse=True):
                    try:
                        data = json.loads(f.read_text(encoding="utf-8"))
                    except Exception:
                        continue
                    mods = []
                    db = data.get("database", {})
                    if isinstance(db, dict):
                        mods = db.get("mods", [])
                    is_auto = f.name.startswith("auto_backup_")
                    out.append({
                        "filename": f.name,
                        "label": data.get("label", ("Auto-backup" if is_auto else f.stem)),
                        "date": data.get("created_at", ""),
                        "created_at": data.get("created_at", ""),
                        "entries": len(mods),
                        "auto": is_auto,
                        "type": data.get("type", "modlist"),
                    })
            # Ordenar por fecha descendente (mas recientes primero)
            out.sort(key=lambda b: b.get("date", "") or "", reverse=True)
            return (HTTPStatus.OK, {"ok": True, "data": out})
        except Exception as e:
            return (HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(e)})

    def _version_diff(self, query):
        """Compara la DB actual contra un backup y devuelve los mods con version cambiada.

        Query param: backup = filename del backup a comparar (en backups_dir).
        Devuelve: {updates: [...], backups: [...]}
        Cada update tiene: name, display_name, active, priority, is_separator, is_dlc,
        old_version, current_version, nexus_id, link, old_file_ids, current_file_ids,
        old_version_links, current_version_links, _sepName (separador del padre en la DB actual).
        Tambien devuelve la lista de backups disponibles (manuales + auto) para el dropdown.
        """
        try:
            backup_filename = (query or {}).get("backup", "").strip()
            # Lista de backups para el dropdown (siempre se devuelve)
            backups_list_status, backups_list_payload = self._list_modlist_backups()
            backups_list = backups_list_payload.get("data", []) if backups_list_payload else []
            if not backup_filename:
                return (HTTPStatus.OK, {"ok": True, "data": {"updates": [], "backups": backups_list}})
            if "/" in backup_filename or "\\" in backup_filename or ".." in backup_filename:
                return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "filename invalido"})
            backup_path = self._backups_dir() / backup_filename
            if not backup_path.exists():
                return (HTTPStatus.NOT_FOUND, {"ok": False, "error": "backup no encontrado"})
            try:
                backup_data = json.loads(backup_path.read_text(encoding="utf-8"))
            except Exception as e:
                return (HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": f"backup corrupto: {e}"})
            backup_db = backup_data.get("database", {})
            if not isinstance(backup_db, dict):
                backup_db = {"mods": []}
            backup_mods = backup_db.get("mods", [])
            # Indexar mods del backup por name (clave unica: nombre de carpeta del mod)
            backup_by_name = {}
            for m in backup_mods:
                if not isinstance(m, dict):
                    continue
                mname = m.get("name", "")
                if mname:
                    backup_by_name[mname] = m
            # Cargar DB actual
            current_db = self.reader._load_database() or {"mods": []}
            current_mods = current_db.get("mods", [])
            # Construir el mapeo separador->mods en la DB actual: recorrer mods
            # ordenados por priority; cuando encontramos un separador, actualizamos
            # el "current_sep"; los mods posteriores se asocian a ese separador.
            # MO2 usa prioridades mas bajas = mas arriba en la lista.
            try:
                sorted_mods = sorted(current_mods, key=lambda m: m.get("priority", 0) if isinstance(m, dict) else 0)
            except Exception:
                sorted_mods = current_mods
            current_sep_name = ""
            sep_map = {}  # name -> sepName
            for m in sorted_mods:
                if not isinstance(m, dict):
                    continue
                if m.get("is_separator"):
                    current_sep_name = m.get("display_name", "") or m.get("name", "")
                else:
                    sep_map[m.get("name", "")] = current_sep_name
            # Comparar versiones.
            # Los separadores se incluyen como filas de encabezado cuando
            # hay mods actualizados debajo de ellos. Si un separador no tiene
            # ningun mod actualizado en su seccion, no se muestra.
            updates = []
            # Primero: ordenar mods actuales por prioridad
            try:
                sorted_current = sorted(current_mods, key=lambda m: m.get("priority", 0) if isinstance(m, dict) else 0)
            except Exception:
                sorted_current = current_mods
            current_sep = None  # separador actual (dict temporal)
            current_sep_has_updates = False  # si la seccion actual tiene mods actualizados
            for m in sorted_current:
                if not isinstance(m, dict):
                    continue
                mname = m.get("name", "")
                if m.get("is_separator"):
                    # Si la seccion anterior tuvo actualizaciones y tenia un separador,
                    # ya fue anadido. Ahora empezamos una nueva seccion.
                    current_sep = m
                    current_sep_has_updates = False
                    continue
                if not mname:
                    continue
                old = backup_by_name.get(mname)
                if old is None:
                    continue  # no estaba en el backup -> no se compara
                old_version = (old.get("version", "") or "").strip()
                cur_version = (m.get("version", "") or "").strip()
                # Solo reportar si la version cambio (y al menos una no vacia)
                if old_version == cur_version:
                    continue
                if not old_version and not cur_version:
                    continue
                # Si es el primer mod actualizado de esta seccion, anadir el separador primero
                if current_sep is not None and not current_sep_has_updates:
                    current_sep_has_updates = True
                    updates.append({
                        "name": current_sep.get("name", ""),
                        "display_name": current_sep.get("display_name", current_sep.get("name", "")),
                        "active": bool(current_sep.get("active", False)),
                        "priority": current_sep.get("priority", 0),
                        "is_separator": True,
                        "is_dlc": False,
                        "old_version": "",
                        "current_version": "",
                        "nexus_id": "",
                        "link": "",
                        "old_file_ids": [],
                        "current_file_ids": [],
                        "old_version_links": [],
                        "current_version_links": [],
                        "_sepName": "",
                    })
                # Link del mod (link general de nexus, no el de version especifica)
                mod_link = m.get("link", "") or ""
                nexus_id = m.get("nexus_id", "") or ""
                if not mod_link and nexus_id and nexus_id != "0":
                    mod_link = f"https://www.nexusmods.com/skyrimspecialedition/mods/{nexus_id}"
                updates.append({
                    "name": mname,
                    "display_name": m.get("display_name", mname),
                    "active": bool(m.get("active", False)),
                    "priority": m.get("priority", 0),
                    "is_separator": False,
                    "is_dlc": bool(m.get("is_dlc", False)),
                    "old_version": old_version,
                    "current_version": cur_version,
                    "nexus_id": nexus_id,
                    "link": mod_link,
                    "old_file_ids": old.get("file_ids", []) or [],
                    "current_file_ids": m.get("file_ids", []) or [],
                    "old_version_links": old.get("version_links", []) or [],
                    "current_version_links": m.get("version_links", []) or [],
                    "_sepName": sep_map.get(mname, ""),
                })
            # Ordenar por prioridad (orden de carga) para que la tabla sea coherente
            try:
                updates.sort(key=lambda u: u.get("priority", 0))
            except Exception:
                pass
            return (HTTPStatus.OK, {"ok": True, "data": {
                "updates": updates,
                "backups": backups_list,
                "backup_file": backup_filename,
                "backup_date": backup_data.get("created_at", ""),
            }})
        except Exception as e:
            return (HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(e)})

    def _restore_from_json(self, body):
        """Restaura database.json (y opcionalmente memory.json y los colores
        MO2 + significados) desde un JSON externo."""
        try:
            payload = json.loads(body.decode("utf-8")) if body else {}
            db = payload.get("database", payload)
            if not db.get("mods"):
                return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "JSON invalido: falta mods"})
            restore_memory = payload.get("restore_memory", True)
            restore_colors = payload.get("restore_colors", True)
            db["updated_at"] = datetime.datetime.now().isoformat(timespec="seconds")
            self.reader._save_database(db)
            if restore_memory and payload.get("memory"):
                self.store.save_memory(payload["memory"])
            # v6.3.1: escribir tambien comments=/notes= en el meta.ini de
            # los mods existentes (si difieren) para que la importacion
            # sobreviva al siguiente "Sincronizar desde MO2"
            meta_touched = 0
            if payload.get("restore_meta_texts", True):
                meta_touched = self._restore_meta_texts(
                    payload, with_notes=restore_memory)
            # v6.3.0: colores MO2 + significados en el JSON importado
            colors_updated = 0
            if restore_colors and (payload.get("colors") or payload.get("color_meanings")):
                colors_updated, _meanings = self._restore_colors_data(payload)
            return (HTTPStatus.OK, {"ok": True, "data": {
                "mods": len(db["mods"]), "colors_updated": colors_updated,
                "meta_touched": meta_touched}})
        except Exception as e:
            return (HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(e)})

    def _export(self, query):
        fmt = query.get("format", "text")
        memory = self.store.load_memory()
        # light_sync=True: exporta el estado actual de la DB, no lee meta.ini
        data = self.reader.read_modlist_with_memory(memory, light_sync=True)
        if fmt == "csv":
            return (HTTPStatus.OK, {"ok": True, "data": self.loll.export_modlist_csv(data["mods"]), "format": "csv"})
        return (HTTPStatus.OK, {"ok": True, "data": self.loll.export_modlist_text(data["mods"]), "format": "text"})

    def _import_text(self, body):
        try: payload = json.loads(body.decode("utf-8")) if body else {}
        except Exception: return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "JSON invalido"})
        mods = self.loll.import_modlist_text(payload.get("text",""))
        return (HTTPStatus.OK, {"ok": True, "data": mods})

    def _import_url(self, body):
        try: payload = json.loads(body.decode("utf-8")) if body else {}
        except Exception: return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "JSON invalido"})
        url = payload.get("url","").strip()
        if not url:
            return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "Falta url"})
        # v6.1.1: restringir scheme a http/https solamente y prohibir localhost/LAN
        # para evitar SSRF aunque el servidor sea localhost-only.
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            scheme = (parsed.scheme or "").lower()
            host = (parsed.hostname or "").lower()
            if scheme not in ("http", "https"):
                return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "Solo se permiten URLs http/https"})
            if not host:
                return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "URL sin host"})
            # Bloquear localhost, 127.x, 0.0.0.0, ::1 y redes privadas (SSRF hardening)
            import ipaddress
            try:
                ip = ipaddress.ip_address(host)
                if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                    return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "Host no permitido"})
            except ValueError:
                # No es una IP literal (es un hostname como loadorderlibrary.com) — OK.
                if host in ("localhost",):
                    return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "Host no permitido"})
        except Exception as e:
            return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": f"URL invalida: {e}"})
        try:
            mods = self.loll.import_from_loll_url(url)
            return (HTTPStatus.OK, {"ok": True, "data": mods})
        except Exception as e:
            return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(e)})

    def _get_nemesis(self):
        detected = self.nemesis_detector.detect_animation_mods()
        stored = self.store.load_nemesis()
        return (HTTPStatus.OK, {"ok": True, "data": {"detected": detected, "stored": stored, "images": self.store.list_images()}})

    def _upload_nemesis_image(self, body):
        try: payload = json.loads(body.decode("utf-8")) if body else {}
        except Exception: return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "JSON invalido"})
        filename = payload.get("filename", "capture.png")
        b64 = payload.get("data_base64", "")
        if not b64:
            return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "Falta data_base64"})
        try: data = base64.b64decode(b64)
        except Exception: return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "base64 invalido"})
        path = self.store.save_image(filename, data)
        return (HTTPStatus.OK, {"ok": True, "data": {"filename": path.name, "path": str(path)}})

    def _serve_nemesis_image(self, path):
        filename = urllib.parse.unquote(path[len("/api/nemesis/image/"):])
        if "/" in filename or "\\" in filename or ".." in filename:
            return (HTTPStatus.BAD_REQUEST, {"ok": False, "error": "filename invalido"})
        img_path = self.store.images_dir() / filename
        if not img_path.exists():
            return (HTTPStatus.NOT_FOUND, {"ok": False, "error": "imagen no encontrada"})
        data = img_path.read_bytes()
        ext = img_path.suffix.lower()
        ctype = {".png":"image/png",".jpg":"image/jpeg",".jpeg":"image/jpeg",
                 ".webp":"image/webp",".gif":"image/gif"}.get(ext, "application/octet-stream")
        return (HTTPStatus.OK, {"_binary": data, "_content_type": ctype})


# ==================== Plugin principal ====================

class ModlistManager(mobase.IPluginTool if mobase else object):
    """Plugin tool que abre una interfaz web para gestionar la lista de mods."""

    def __init__(self):
        mobase.IPluginTool.__init__(self)
        self._organizer = None
        self._server = None
        self._server_thread = None
        self._logger = None
        self._translations = {}
        self._language = "en"
        # v6.1.0: override de idioma seleccionable desde la UI web.
        # None = seguir el idioma de MO2 (comportamiento por defecto).
        # "en"/"es"/"ru"/... = forzar ese idioma independientemente de MO2.
        self._language_override = None
        self._server_port = None
        self._debug_log_path = None
        self._debug_log_date = None
        # Heartbeat para auto-shutdown
        self._last_heartbeat = None
        self._heartbeat_monitor_thread = None
        self._heartbeat_stop = threading.Event()
        # v6.2.0: comprobador de actualizaciones contra Nexus (NO modal).
        # Se inicializa a None aqui; se crea y arranca en init() si procede.
        self._update_checker = None

    # ==================== Settings helpers ====================
    def _get_setting(self, key, default=None):
        if self._organizer is None:
            return default
        try:
            val = self._organizer.pluginSetting(self.name(), key)
            return val if val is not None else default
        except Exception:
            return default

    def _get_bool_setting(self, key, default=False):
        val = self._get_setting(key, default)
        if isinstance(val, bool): return val
        if isinstance(val, str): return val.strip().lower() in ('true','1','yes','on')
        if isinstance(val, (int, float)): return bool(val)
        return default

    def _get_int_setting(self, key, default=0):
        val = self._get_setting(key, default)
        try: return int(val)
        except (ValueError, TypeError): return default

    def _get_string_setting(self, key, default=''):
        val = self._get_setting(key, default)
        return str(val) if val is not None else default

    # ==================== Debug log ====================
    def _debug_log(self, message):
        if not self._get_bool_setting('debug_enabled', False):
            # Debug desactivado: limpiar archivo residual si existe y esta vacio
            if self._debug_log_path is None and self._organizer is not None:
                try:
                    p = Path(self._organizer.basePath()) / "modlist_manager_debug.txt"
                    if p.exists() and p.stat().st_size == 0:
                        p.unlink()
                except Exception:
                    pass
            return
        try:
            if self._debug_log_path is None:
                if self._organizer is not None:
                    self._debug_log_path = Path(self._organizer.basePath()) / "modlist_manager_debug.txt"
                else:
                    return
            # Un solo archivo. Al iniciar MO2 (primera llamada de la sesion),
            # limpiar el archivo y empezar desde cero. Tambien limpiar archivos
            # de rotacion diaria antiguos si existen (de versiones anteriores).
            if self._debug_log_date is None:
                # Limpiar el archivo principal (empezar fresh)
                try:
                    self._debug_log_path.write_text("", encoding="utf-8")
                except Exception:
                    pass
                # Limpiar archivos de rotacion diaria antiguos
                try:
                    for old in self._debug_log_path.parent.glob("modlist_manager_debug_*.txt"):
                        old.unlink()
                except Exception:
                    pass
                self._debug_log_date = 'session-active'
            ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
            with open(self._debug_log_path, 'a', encoding='utf-8') as f:
                f.write(f"[{ts}] {message}\n")
        except Exception:
            pass

    # ==================== Lifecycle ====================
    def init(self, organizer):
        self._organizer = organizer
        self._extension = None  # Extension opcional (modlist_manager_traduction.py)
        self._current_api = None
        self._current_reader = None
        self._current_store = None
        self._current_profile = None
        self._current_profile_dir = None
        self._debug_log("=" * 60)
        self._debug_log("[INIT] Modlist Manager init() llamado")
        self._debug_log(f"[INIT] basePath() = {organizer.basePath() if organizer else 'None'}")
        self._debug_log(f"[INIT] cwd() = {Path.cwd()}")
        # v6.1.0: cargar override de idioma persistido (si el usuario lo eligio
        # en la UI web y cerro MO2). "auto" o vacio = seguir MO2.
        try:
            persisted = self._get_string_setting("ui_language_override", "")
            if persisted and persisted.lower() != "auto":
                self._language_override = persisted.lower()[:2]
                self._debug_log(f"[INIT] Language override from settings: {self._language_override}")
        except Exception:
            pass
        self._load_translations()
        self._debug_log(f"[INIT] Language: {self._language} ({len(self._translations)} translations)")
        # Cargar extension opcional si existe
        self._load_extension()
        # El auto-backup se crea en _start_server() (no aqui) porque durante init()
        # MO2 puede no haber cargado el perfil correcto, causando que el backup
        # se guarde en el perfil "Default" en lugar del perfil actual.
        # Por defecto el servidor NO arranca al iniciar MO2.
        # Solo arranca cuando el usuario abre el plugin (display).
        # Si start_on_mo2_startup esta activado, arrancar el servidor ahora.
        if self._get_bool_setting('start_on_mo2_startup', False):
            self._debug_log("[INIT] start_on_mo2_startup=True — starting server")
            self._start_server()
            self._start_heartbeat_monitor()
            if self._get_bool_setting('auto_open_browser', False):
                import time
                time.sleep(0.5)
                if self._server_port:
                    try: webbrowser.open(f"http://127.0.0.1:{self._server_port}")
                    except Exception: pass
        else:
            self._debug_log("[INIT] start_on_mo2_startup=False — server will start on-demand when plugin is opened")
        # v6.2.0: arrancar el comprobador de actualizaciones de Nexus.
        # Tolerante a fallos: si no hay mobase, no hay organizer o NEXUS_MOD_ID
        # es 0, no hace nada. Cualquier excepcion se traga (MO2 nunca se rompe).
        try:
            if mobase is not None and organizer is not None and NEXUS_MOD_ID:
                self._update_checker = _UpdateChecker(self, organizer)
                self._update_checker.start()
        except Exception:
            pass
        return True

    def _create_auto_backup_if_needed(self):
        """Crea un auto-backup del modlist una vez por sesion de MO2.

        Usa un SOLO archivo (auto_backup.json) que se sobrescribe cada vez que
        se inicia MO2. No genera multiples archivos con timestamps — para eso
        estan los backups manuales del usuario.

        Contiene: database (con todos los mods) y memory.
        """
        if getattr(self, "_auto_backup_done", False):
            return
        self._auto_backup_done = True
        if self._organizer is None:
            return
        try:
            profile_dir = self._profile_dir()
            store_dir = profile_dir / "ModlistManager"
            backups_dir = store_dir / "backups"
            backups_dir.mkdir(parents=True, exist_ok=True)
            db_path = store_dir / "database.json"
            if not db_path.exists():
                self._debug_log("[AUTO-BACKUP] database.json does not exist — se omite auto-backup")
                return
            try:
                db = json.loads(db_path.read_text(encoding="utf-8"))
            except Exception as e:
                self._debug_log(f"[AUTO-BACKUP] Error reading database.json: {e}")
                return
            if not isinstance(db, dict):
                db = {"mods": []}
            # memory.json (comentarios personales, categorias editadas, etc.)
            memory = {}
            memory_path = store_dir / "memory.json"
            if memory_path.exists():
                try:
                    memory = json.loads(memory_path.read_text(encoding="utf-8"))
                except Exception:
                    memory = {}
            ts = datetime.datetime.now().isoformat(timespec="seconds")
            # Un SOLO archivo: auto_backup.json (se sobrescribe cada vez)
            filename = "auto_backup.json"
            path = backups_dir / filename
            mods = db.get("mods", [])
            active = sum(1 for m in mods if m.get("active") and not m.get("is_separator"))
            seps = sum(1 for m in mods if m.get("is_separator"))
            # v6.3.0: colores MO2 de los mods (color= del meta.ini) y el
            # registro de significados, igual que en los backups manuales
            colors = {}
            try:
                if getattr(self, "_current_api", None) is not None:
                    colors = self._current_api._collect_mod_colors()
            except Exception:
                colors = {}
            color_meanings = {}
            try:
                if getattr(self, "_current_store", None) is not None:
                    color_meanings = self._current_store.load_color_meanings()
            except Exception:
                color_meanings = {}
            backup = {
                "created_at": ts,
                "profile": profile_dir.name,
                "type": "modlist",
                "database": db,
                "memory": memory,
                "colors": colors,
                "color_meanings": color_meanings,
                "mods_count": len(mods) - seps,
                "stats": {"total": len(mods), "active": active, "separators": seps,
                          "colors": len(colors), "color_meanings": len(color_meanings)},
                "label": "Auto-backup",
                "auto": True,
            }
            path.write_text(json.dumps(backup, ensure_ascii=False, indent=2), encoding="utf-8")
            self._debug_log(f"[AUTO-BACKUP] Overwritten: {filename} ({len(mods)} mods)")
            # Limpiar archivos auto_backup antiguos con timestamp (de versiones anteriores)
            try:
                for old in backups_dir.glob("auto_backup_*.json"):
                    old.unlink()
            except Exception:
                pass
        except Exception as e:
            try: self._debug_log(f"[AUTO-BACKUP] Error creating auto-backup: {e}")
            except Exception: pass

    def _load_extension(self):
        """Detecta y carga la extension modlist_manager_traduction.py si existe.

        Busca en:
        1. La misma carpeta que este plugin (directorio de plugins de MO2)
        2. El directorio base de MO2 / plugins

        Si encuentra el archivo, lo importa y almacena el modulo en
        self._extension. Si no existe, self._extension queda en None y el
        plugin funciona exactamente igual que sin extension.
        """
        import importlib.util
        candidates = []
        # Buscar en el mismo directorio que este archivo
        try:
            this_dir = Path(__file__).parent
            candidates.append(this_dir / "modlist_manager_traduction.py")
        except Exception:
            pass
        # Buscar en <MO2>/plugins/
        if self._organizer is not None:
            try:
                plugins_dir = Path(self._organizer.basePath()) / "plugins"
                candidates.append(plugins_dir / "modlist_manager_traduction.py")
            except Exception:
                pass
        for ext_path in candidates:
            if ext_path.exists() and ext_path.is_file():
                try:
                    self._debug_log(f"[EXT] Loading extension: {ext_path}")
                    spec = importlib.util.spec_from_file_location("modlist_manager_traduction", str(ext_path))
                    mod = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(mod)
                    self._extension = mod
                    self._debug_log("[EXT] Extension loaded successfully")
                    return
                except Exception as e:
                    self._debug_log(f"[EXT] Error loading extension: {e}")
                    self._extension = None
                    return
        self._debug_log("[EXT] No se encontro modlist_manager_traduction.py — funcionando sin extension")
        self._extension = None

    def _start_heartbeat_monitor(self):
        """Inicia un hilo que monitorea el heartbeat y apaga el servidor tras 5 minutos (300s) sin actividad."""
        if self._heartbeat_monitor_thread is not None:
            return  # ya corriendo
        self._heartbeat_stop.clear()
        self._last_heartbeat = datetime.datetime.now()
        def monitor():
            timeout = 300  # 5 minutos sin actividad
            check_interval = 10  # verificar cada 10 segundos
            while not self._heartbeat_stop.is_set():
                self._heartbeat_stop.wait(check_interval)
                if self._heartbeat_stop.is_set():
                    break
                if self._last_heartbeat is None:
                    continue
                elapsed = (datetime.datetime.now() - self._last_heartbeat).total_seconds()
                if elapsed > timeout:
                    self._debug_log(f"[HEARTBEAT] No heartbeat for {elapsed:.0f}s — shutting down server")
                    self._shutdown_server()
                    break
            self._debug_log("[HEARTBEAT] Monitor thread exiting")
        t = threading.Thread(target=monitor, daemon=True, name="ModlistManager-Heartbeat")
        t.start()
        self._heartbeat_monitor_thread = t

    def _shutdown_server(self):
        """Apaga el servidor web."""
        if self._server is not None:
            try:
                self._server.shutdown()
                self._server.server_close()
            except Exception as e:
                self._debug_log(f"[SERVER] Error during shutdown: {e}")
            self._server = None
            self._server_port = None
            self._debug_log("[SERVER] Servidor apagado por inactividad")

    def name(self):
        return "Modlist Manager"

    def localizedName(self):
        return self._tr("Modlist Manager")

    def author(self):
        return "Krou705"

    def description(self):
        return self._tr("Web UI to manage the MO2 mod list: priorities, separators, categories, comments, links. Import/Export from loadorderlibrary.com, list editor, Nemesis/Pandora/Custom panel, multi-language, snapshots.")

    def version(self):
        return mobase.VersionInfo(7, 0, 0)

    def isActive(self):
        return self._organizer is not None

    def settings(self):
        try:
            return [
                mobase.PluginSetting("auto_open_browser",
                    self._tr("Automatically open the browser when the plugin starts"), True),
                mobase.PluginSetting("start_on_mo2_startup",
                    self._tr("Start the web server when MO2 starts (if false, server starts on-demand when you open the plugin)"), False),
                mobase.PluginSetting("web_server_port",
                    self._tr("Web server port (0 = auto-select from 8765-8775)"), 0),
                mobase.PluginSetting("data_source",
                    self._tr("Data source: 'csv' = use MO2 exported CSV (faster for large modlists, requires manual CSV export) | 'modlist' = read modlist.txt + meta.ini directly (no CSV needed, slower for 3000+ mods) | '' = ask on first launch"), ""),
                mobase.PluginSetting("ui_language_override",
                    self._tr("Web UI language override ('auto' = follow MO2's interface language, or 'en'/'es'/'ru'/... to force a specific language). Can also be changed at runtime from the web plugin's settings gear."), "auto"),
                mobase.PluginSetting("debug_enabled",
                    self._tr("Enable debug logging to modlist_manager_debug.txt (cleared on each MO2 restart)"), False),
            ]
        except Exception:
            return []

    # ==================== IPluginTool ====================
    def displayName(self):
        return self._tr("Modlist Manager")

    def tooltip(self):
        return self._tr("Open the web mod list manager")

    def icon(self):
        """
        Icono vectorial generado en runtime (sin archivos externos).
        Compatible PyQt5 y PyQt6.
        Para personalizar: cambiar ICON_TEXT e ICON_BG_COLOR abajo.
        """
        # === Configuracion del icono (edita estas 2 lineas) ===
        ICON_TEXT = " M "          # texto a mostrar
        ICON_BG_COLOR = "#0982f3" # color de fondo en hex (marron)
        # ========================================================

        try:
            from PyQt5.QtGui import QPixmap, QPainter, QColor, QIcon, QFont
            from PyQt5.QtCore import QRect, Qt
            _Antialiasing = QPainter.Antialiasing
            _NoPen        = Qt.NoPen
            _AlignCenter  = Qt.AlignCenter
        except ImportError:
            try:
                from PyQt6.QtGui import QPixmap, QPainter, QColor, QIcon, QFont
                from PyQt6.QtCore import QRect, Qt
                _Antialiasing = QPainter.RenderHint.Antialiasing
                _NoPen        = Qt.PenStyle.NoPen
                _AlignCenter  = Qt.AlignmentFlag.AlignCenter
            except ImportError:
                return None

        pix = QPixmap(32, 32)
        pix.fill(QColor(0, 0, 0, 0))
        p = QPainter(pix)
        p.setRenderHint(_Antialiasing)
        p.setBrush(QColor(ICON_BG_COLOR))
        p.setPen(_NoPen)
        p.drawRoundedRect(2, 2, 28, 28, 6, 6)
        p.setPen(QColor("#ffffff"))
        f = QFont()
        f.setBold(True)
        f.setPointSize(11)
        p.setFont(f)
        p.drawText(QRect(2, 2, 28, 28), _AlignCenter, ICON_TEXT)
        p.end()
        return QIcon(pix)

    def setParentWidget(self, widget):
        pass

    def display(self):
        self._debug_log("[DISPLAY] display() called")
        try:
            if self._server is None:
                self._start_server()
                self._start_heartbeat_monitor()
            # Reset heartbeat para dar tiempo al navegador a cargar
            self._last_heartbeat = datetime.datetime.now()
            if self._server_port is not None:
                url = f"http://127.0.0.1:{self._server_port}/"
                self._debug_log(f"[DISPLAY] Opening browser: {url}")
                try: webbrowser.open(url)
                except Exception as e:
                    self._debug_log(f"[DISPLAY] Could not open browser: {e}")
            else:
                self._debug_log("[DISPLAY] No se pudo arrancar el servidor")
        except Exception as e:
            self._debug_log(f"[DISPLAY] EXCEPTION: {e}")
            import traceback
            self._debug_log(traceback.format_exc())

    def run(self):
        self.display()

    def stop(self):
        # Detener monitor de heartbeat
        self._heartbeat_stop.set()
        if self._server is not None:
            try:
                self._server.shutdown()
                self._server.server_close()
            except Exception:
                pass
            self._server = None

    # ==================== i18n ====================
    def _tr(self, text):
        # BUG 3 fix: MO2 llama a settings() ANTES de init(), por lo que
        # _translations puede estar vacio cuando se construyen los tooltips
        # de los settings. Lazy-load las traducciones en la primera llamada a _tr().
        if not self._translations and not getattr(self, '_tr_lazy_done', False):
            self._tr_lazy_done = True
            try:
                self._load_translations()
            except Exception:
                pass
        if self._translations and text in self._translations:
            return self._translations[text]
        return text

    def _detect_language(self):
        # v6.1.0: si el usuario forzo un idioma desde la UI web, usarlo.
        if self._language_override:
            return self._language_override
        if self._organizer is not None:
            for sn in ['language','locale','Settings\\language']:
                try:
                    val = self._organizer.setting(sn)
                    if val and isinstance(val, str):
                        lang = val.lower()[:2]
                        if len(lang) == 2 and lang.isalpha():
                            return lang
                except Exception:
                    continue
        try:
            if self._organizer is not None:
                ini_path = Path(self._organizer.basePath()) / "ModOrganizer.ini"
                if ini_path.exists():
                    cfg = configparser.ConfigParser()
                    cfg.read(ini_path, encoding='utf-8')
                    for sec in ['Settings','General']:
                        if sec in cfg:
                            for k in ['language','locale']:
                                if k in cfg[sec]:
                                    lang = cfg[sec][k].strip().lower()[:2]
                                    if len(lang) == 2 and lang.isalpha():
                                        return lang
        except Exception:
            pass
        try:
            # v6.2.0: locale.getdefaultlocale() esta DEPRECADO desde Python 3.11
            # y se eliminara en 3.15; MO2 2.5.x escribe un DeprecationWarning
            # al log cada vez que se llama (visible en el log de MO2).
            # Sustituido por:
            #   - Windows: GetUserDefaultLocaleName (kernel32) via ctypes.
            #   - Wine/Linux: variables de entorno LC_ALL > LC_MESSAGES > LANG.
            if os.name == 'nt':
                import ctypes
                buf = ctypes.create_unicode_buffer(85)
                n = ctypes.windll.kernel32.GetUserDefaultLocaleName(buf, 85)
                loc = buf.value if n else ''
            else:
                loc = (os.environ.get('LC_ALL')
                       or os.environ.get('LC_MESSAGES')
                       or os.environ.get('LANG')
                       or '')
            if loc:
                lang = loc.split('_')[0].lower().lstrip('c.')
                if len(lang) == 2 and lang.isalpha():
                    return lang
        except Exception:
            pass
        # Fallback final (NO deprecado): locale.getlocale().
        try:
            import locale as _locale_mod
            loc = _locale_mod.getlocale()[0] or ''
            if loc:
                lang = loc.split('_')[0].lower()
                if len(lang) == 2 and lang.isalpha():
                    return lang
        except Exception:
            pass
        return "en"

    def _find_translation_file(self, lang):
        filename = f"modlist_manager_{lang}.json"
        candidates = []
        try: candidates.append(Path.cwd() / "translations" / filename)
        except Exception: pass
        try:
            if self._organizer: candidates.append(Path(self._organizer.basePath()) / "translations" / filename)
        except Exception: pass
        try: candidates.append(Path(__file__).resolve().parent / "translations" / filename)
        except Exception: pass
        try: candidates.append(Path(__file__).resolve().parent.parent / "translations" / filename)
        except Exception: pass
        for c in candidates:
            try:
                if c.exists() and c.stat().st_size > 2:
                    return c
            except Exception:
                continue
        return None

    def _load_translations(self):
        lang = self._detect_language()
        tr_file = self._find_translation_file(lang)
        if tr_file is None and lang != "en":
            tr_file = self._find_translation_file("en")
        if tr_file is None:
            self._translations = self._builtin_strings()
            self._language = "en"
            return
        try:
            with open(tr_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if isinstance(data, dict):
                merged = self._builtin_strings()
                merged.update(data)
                self._translations = merged
                self._language = lang
        except Exception:
            self._translations = self._builtin_strings()
            self._language = "en"

    # v6.1.0: selector de idioma en caliente desde la UI web.
    _LANGUAGE_NAMES = {
        "en": "English", "es": "Español", "ru": "Русский",
        "de": "Deutsch", "fr": "Français", "it": "Italiano",
        "pt": "Português", "pl": "Polski", "ja": "日本語",
        "zh": "中文", "ko": "한국어", "uk": "Українська",
        "cs": "Čeština", "nl": "Nederlands", "sv": "Svenska",
        "tr": "Türkçe", "fi": "Suomi", "da": "Dansk",
        "nb": "Norsk", "hu": "Magyar", "ro": "Română",
        "bg": "Български", "el": "Ελληνικά",
    }

    def _list_available_languages(self):
        """Escanea las carpetas de traducciones y devuelve una lista
        ordenada de tuplas (code, name) con los idiomas disponibles
        que tengan un archivo modlist_manager_<code>.json valido."""
        seen = {}
        search_dirs = []
        try: search_dirs.append(Path.cwd() / "translations")
        except Exception: pass
        try:
            if self._organizer: search_dirs.append(Path(self._organizer.basePath()) / "translations")
        except Exception: pass
        try: search_dirs.append(Path(__file__).resolve().parent / "translations")
        except Exception: pass
        try: search_dirs.append(Path(__file__).resolve().parent.parent / "translations")
        except Exception: pass
        for d in search_dirs:
            try:
                if not d.exists(): continue
                for f in d.iterdir():
                    if not f.is_file(): continue
                    name = f.name
                    if not name.startswith("modlist_manager_"): continue
                    if not name.endswith(".json"): continue
                    code = name[len("modlist_manager_"):-len(".json")].lower()
                    if len(code) != 2 or not code.isalpha(): continue
                    if code in seen: continue
                    if f.stat().st_size <= 2: continue
                    seen[code] = self._LANGUAGE_NAMES.get(code, code.upper())
            except Exception:
                continue
        return sorted(seen.items())

    def _set_language_override(self, lang):
        """Establece el override de idioma. 'auto' o '' = seguir MO2.
        Devuelve True si se aplico correctamente, False si el codigo es invalido."""
        if not lang or lang.lower() == "auto":
            self._language_override = None
            to_persist = "auto"
        else:
            lang = lang.lower().strip()[:2]
            if len(lang) != 2 or not lang.isalpha():
                return False
            self._language_override = lang
            to_persist = lang
        # Persistir para que sobreviva a reinicios de MO2.
        try:
            if self._organizer is not None:
                self._organizer.setPluginSetting(self.name(), "ui_language_override", to_persist)
        except Exception:
            pass
        # Recargar traducciones con el nuevo idioma efectivo.
        self._load_translations()
        self._debug_log(f"[LANG] Override set to: {to_persist} (effective: {self._language}, "
                        f"{len(self._translations)} translations)")
        return True

    @staticmethod
    def _builtin_strings():
        return {
            "Modlist Manager": "Modlist Manager",
            "Open the web mod list manager": "Open the web mod list manager",
            # v6.3.0: fallback en ingles de las claves nuevas de meta.ini.
            # _load_translations() parte de este dict, asi que cualquier
            # idioma cuyo JSON aun no tenga estas claves (p.ej. ru) mostrara
            # el ingles en lugar de la clave cruda.
            "modal.mo2_color": "MO2 color",
            "modal.mo2_color_none": "No color",
            "modal.mo2_color_hint": "The MO2 comment, the MO2 notes and the color are written directly to the mod's meta.ini. Restart MO2 to see the changes in its list.",
            "modal.restart_mo2": "Saved to meta.ini — restart MO2 to see the changes.",
            "modlist.mo2_color": "MO2 color",
            "modlist.sep_color_hint": "The color is saved to the separator's meta.ini, same as MO2. Restart MO2 to see the change there.",
            # v6.3.0: columna dedicada del punto de color MO2
            "modlist.col_mo2color": "🎨",
            "modlist.col_mo2color_title": "MO2 color",
            # v6.3.0: tarjeta de colores y significados
            "modlist.colors_card_title": "Colors and meaning",
            "modlist.colors_more": "More ({n})",
            "modlist.colors_less": "Show less",
            "modlist.color_used_by": "Used by {n} mods",
            "modlist.color_edit_title": "Edit color and meaning",
            "modlist.color_current": "Current",
            "modlist.color_new": "New color",
            "modlist.color_meaning": "Meaning of the color",
            "modlist.color_meaning_placeholder": "e.g. Translated by me",
            "modlist.color_edit_hint": "Changing the color rewrites color= in the meta.ini of every mod using this color (separators keep their own color).",
            "modlist.color_edit_count_hint": "This color is used by {n} mods. Saving will rewrite their meta.ini.",
            "modlist.colors_editing_meta": "Editing colors in mods' meta.ini...",
            "modlist.colors_updated": "Color updated in {n} mods",
            "modlist.modcolor_title": "MO2 color",
            "modlist.modcolor_pick": "Pick a color",
            "modlist.modcolor_presets": "Preset colors",
            "modlist.modcolor_meaning": "Meaning",
            "modlist.modcolor_no_meaning": "No meaning set",
            "modlist.modcolor_table": "Colors in use (click a row to assign it to the mod)",
            "modlist.modcolor_table_edit": "Edit color and meaning",
            "modlist.modcolor_clear": "Remove color",
            "modlist.modcolor_hint": "The color is saved to the mod's meta.ini, same as MO2. Restart MO2 to see the change there.",
            "backups.what_colors": "MO2 colors of mods and their meanings",
            "backups.restore_colors": "Also restore the MO2 colors of the mods and their meanings? (their meta.ini files will be rewritten)",
            "backups.colors_restored": "Colors restored in {n} mods — restart MO2 to see them.",
            "io.what_colors": "MO2 colors of mods and their meanings",
            "io.restore_colors": "Also restore the MO2 colors and their meanings from this file?",
            # v6.3.1: retoques (tooltip con nombre del color, restauracion de
            # comentarios/notas en meta.ini, overlay al restaurar)
            "modlist.color_no_name": "Not defined",
            "backups.restoring_meta": "Restoring backup (editing mods' meta.ini)...",
            "backups.meta_texts_restored": "Comment and notes restored to the meta.ini of {n} mods — restart MO2 to see them.",
            # v6.3.2: aplicar orden en modlist.txt + columnas redimensionables
            "modlist.reordered": "List reordered — refresh MO2 (F5) to see it there",
            "modlist.priority_updated": "Priority updated — refresh MO2 (F5)",
            "modlist.modlist_txt_error": "Could not update MO2's modlist.txt ({error}) — MO2 won't reflect the change after refreshing",
            # v7.0.0: filtro por extension en la pestana Duplicados
            "dup.ext_filter": "All extensions",
            "dup.ext_none": "(no extension)",
        }

    # ==================== Server ====================
    def _profiles_root(self):
        """Obtiene el directorio raiz donde estan los perfiles de MO2.

        MO2 permite al usuario reubicar el directorio de perfiles
        (Settings -> Paths). Usar basePath()/profiles asume la ubicacion
        por defecto y falla cuando el usuario tiene una instalacion
        personalizada.

        Orden de prioridad:
        1. organizer.profile().absolutePath().parent (ubicacion real del perfil)
        2. _current_profile_dir.parent (si el usuario cambio de perfil)
        3. basePath()/profiles (fallback para instalaciones estandar)
        """
        # Intentar obtener la raiz de perfiles desde MO2
        try:
            if self._organizer is not None:
                prof = self._organizer.profile()
                if prof is not None:
                    return Path(prof.absolutePath()).parent
        except Exception:
            pass
        # Si el usuario cambio de perfil manualmente, usar ese
        cur = getattr(self, '_current_profile_dir', None)
        if cur:
            return Path(cur).parent
        # Fallback: basePath()/profiles (instalacion estandar)
        try:
            base = Path(self._organizer.basePath()) if self._organizer else Path.cwd()
        except Exception:
            base = Path.cwd()
        return base / "profiles"

    def _profile_dir(self):
        """Obtiene el directorio del perfil actual.
        
        Orden de prioridad:
        1. Si _current_profile_dir fue establecido (por switch_profile manual
           o por auto-follow), usar ese.
        2. Si no, preguntar a MO2 cual es el perfil actual.
        3. Si no hay MO2, usar _profiles_root()/Default.
        """
        # Si el usuario cambio de perfil desde el plugin (o auto-follow lo cambio)
        if hasattr(self, '_current_profile_dir') and self._current_profile_dir:
            return self._current_profile_dir
        # Si no, preguntar a MO2 cual es el perfil actual
        try:
            if self._organizer is not None:
                prof = self._organizer.profile()
                if prof is not None:
                    return Path(prof.absolutePath())
        except Exception:
            pass
        # Fallback: usar _profiles_root()/Default
        return self._profiles_root() / "Default"

    def _list_profiles(self):
        """Lista los perfiles disponibles en MO2.
        
        Usa _profiles_root() para encontrar el directorio correcto de perfiles,
        respetando la configuracion de Paths de MO2 (no asume basePath()/profiles).
        """
        try:
            profiles_dir = self._profiles_root()
            if not profiles_dir.exists():
                return []
            # Cache: (dir_mtime, profiles_list)
            try:
                dir_mtime = profiles_dir.stat().st_mtime
            except Exception:
                dir_mtime = 0
            cache = getattr(self, "_profiles_cache", None)
            if cache is None:
                cache = (0, [])
                self._profiles_cache = cache
            cached_mtime, cached_profiles = cache
            if dir_mtime == cached_mtime and cached_profiles:
                # Cache hit: solo actualizar el campo "current" (que indica el
                # perfil activo en MO2, no el que el plugin esta viendo).
                mo2_current = ""
                try:
                    if self._organizer is not None:
                        prof = self._organizer.profile()
                        if prof is not None:
                            mo2_current = Path(prof.absolutePath()).name
                except Exception:
                    pass
                if not mo2_current:
                    mo2_current = self._profile_dir().name
                # cached_profiles es una lista de nombres (strings)
                return [{"name": n, "current": n == mo2_current} for n in cached_profiles]
            # Cache miss: re-escanear directorio
            profiles = []
            for p in sorted(profiles_dir.iterdir()):
                if p.is_dir() and (p / "modlist.txt").exists():
                    profiles.append(p.name)
            # El flag "current" indica el perfil que MO2 tiene activo (no el que
            # el plugin esta viendo). Usar organizer.profile() para obtener el
            # perfil real de MO2, no _profile_dir() que puede ser diferente si
            # el usuario cambio de perfil manualmente en el plugin.
            mo2_current = ""
            try:
                if self._organizer is not None:
                    prof = self._organizer.profile()
                    if prof is not None:
                        mo2_current = Path(prof.absolutePath()).name
            except Exception:
                pass
            if not mo2_current:
                # Fallback: si no podemos obtener el perfil de MO2, usar _profile_dir()
                mo2_current = self._profile_dir().name
            result = [{"name": n, "current": n == mo2_current} for n in profiles]
            # Actualizar cache
            self._profiles_cache = (dir_mtime, profiles)
            # Solo loguear si la lista cambio desde la ultima vez
            cached_names = [p["name"] for p in cached_profiles] if cached_profiles else []
            if [p["name"] for p in result] != cached_names:
                self._debug_log(f"[PROFILE] Profile list updated: {len(result)} perfiles")
                for p in result:
                    self._debug_log(f"[PROFILE]   - {p['name']}{' (actual)' if p['current'] else ''}")
            return result
        except Exception as e:
            self._debug_log(f"[PROFILE] Error listing profiles: {e}")
            return []

    def _switch_profile(self, profile_name, source="manual"):
        """Cambia el perfil activo recreando reader, store y api.
        
        Args:
            profile_name: nombre del perfil a cambiar.
            source: 'manual' (usuario pulso el dropdown) o 'auto-follow'
                    (detectado por _check_mo2_profile_changed). Solo se usa
                    para logging.
        """
        try:
            profiles_root = self._profiles_root()
            new_profile_dir = profiles_root / profile_name
            if not new_profile_dir.exists():
                return False, f"Perfil no encontrado: {profile_name}"
            # Necesitamos base_path para crear el reader. Usar basePath() como
            # fallback (el reader lo usa para mods_dir y categories.dat).
            base = Path(self._organizer.basePath()) if self._organizer else Path.cwd()
            # Si ya estamos en ese perfil, no hacer nada (evita recrear innecesariamente)
            cur = getattr(self, '_current_profile_dir', None)
            if cur is not None and Path(cur).resolve() == Path(new_profile_dir).resolve():
                return True, f"Ya en el perfil: {profile_name}"
            profile_dir = new_profile_dir
            self._debug_log(f"[SERVER] Switching to profile ({source}): {profile_name}")
            self._debug_log(f"[SERVER] New profile_dir: {profile_dir}")
            # Guardar el nuevo perfil para que _profile_dir() lo use
            self._current_profile_dir = Path(profile_dir)
            reader = ModlistReader(base, profile_dir, self._organizer, self._logger)
            store = Store(profile_dir / "ModlistManager")
            api = Api(reader=reader, store=store, profile_dir=profile_dir,
                      base_path=base, translations_dir=None,
                      organizer=self._organizer, logger=self._logger,
                      plugin=self)
            api._extension = self._extension
            # Guardar las nuevas instancias para que el handler las use
            self._current_api = api
            self._current_reader = reader
            self._current_store = store
            self._current_profile = profile_name
            self._debug_log(f"[SERVER] Profile changed to: {profile_name}")
            return True, f"Profile changed to: {profile_name}"
        except Exception as e:
            self._debug_log(f"[SERVER] Error switching profile: {e}")
            return False, str(e)

    def _check_mo2_profile_changed(self):
        """Detecta si MO2 changed profile externamente y sincroniza el plugin.
        
        MO2 no expone un evento de "profile changed" que el plugin pueda escuchar.
        Esta funcion consulta self._organizer.profile() y compara con el perfil
        actual del plugin. Si difieren, llama a _switch_profile('auto-follow').
        
        Retorna True si el perfil cambio (para que el llamador pueda notificar a
        la UI), False en caso contrario.
        
        Es muy liviana: solo llama a MO2.profile() y compara strings. No lee
        archivos ni hace I/O. El overhead es < 1ms por llamada.
        """
        try:
            if self._organizer is None:
                return False
            prof = self._organizer.profile()
            if prof is None:
                return False
            mo2_profile_path = Path(prof.absolutePath())
            current = getattr(self, '_current_profile_dir', None)
            if current is None:
                # Primer arranque: no cambiar nada, _start_server ya lo manejo
                return False
            if Path(current).resolve() == mo2_profile_path.resolve():
                return False  # Mismo perfil, no hacer nada
            # MO2 changed profile: sincronizar
            new_name = mo2_profile_path.name
            self._debug_log(f"[AUTO-FOLLOW] MO2 changed profile: {new_name}")
            ok, msg = self._switch_profile(new_name, source="auto-follow")
            return ok
        except Exception as e:
            try: self._debug_log(f"[AUTO-FOLLOW] Error: {e}")
            except Exception: pass
            return False

    def _start_server(self):
        if self._server is not None:
            self._debug_log("[SERVER] Already running, reusing")
            return
        self._debug_log("[SERVER] _start_server() started")
        try:
            base_path = Path(self._organizer.basePath()) if self._organizer else Path.cwd()
        except Exception:
            base_path = Path.cwd()
        profile_dir = self._profile_dir()
        self._debug_log(f"[SERVER] base_path = {base_path}")
        self._debug_log(f"[SERVER] profile_dir = {profile_dir}")

        try:
            reader = ModlistReader(base_path, profile_dir, self._organizer, self._logger)
            store = Store(profile_dir / "ModlistManager")
        except Exception as e:
            self._debug_log(f"[SERVER] Error creating reader/store: {e}")
            import traceback
            self._debug_log(traceback.format_exc())
            return

        try:
            api = Api(reader=reader, store=store, profile_dir=profile_dir,
                      base_path=base_path, translations_dir=None,
                      organizer=self._organizer, logger=self._logger,
                      plugin=self)
            # Pasar referencia de la extension al API si esta cargada
            api._extension = self._extension
        except Exception as e:
            self._debug_log(f"[SERVER] Error creating API: {e}")
            import traceback
            self._debug_log(traceback.format_exc())
            return

        plugin_self = self
        # Guardar instancias actuales para que el handler las use dinamicamente
        plugin_self._current_api = api
        plugin_self._current_reader = reader
        plugin_self._current_store = store
        plugin_self._current_profile = profile_dir.name

        # Auto-backup del modlist una vez por sesion de MO2.
        # Se hace AQUI (en _start_server) y no en init() porque durante init()
        # MO2 puede no haber cargado el perfil correcto, causando que el backup
        # se guarde en el perfil "Default" en lugar del perfil actual.
        # _start_server se llama cuando el usuario abre el plugin (display()),
        # momento en el que MO2 ya tiene el perfil correcto cargado.
        try:
            self._create_auto_backup_if_needed()
        except Exception as e:
            try: self._debug_log(f"[SERVER] Error in auto-backup: {e}")
            except Exception: pass

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, fmt, *args): pass

            def do_GET(self): self._handle("GET")
            def do_POST(self): self._handle("POST")
            def do_DELETE(self): self._handle("DELETE")

            def do_OPTIONS(self):
                self.send_response(204)
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")
                self.end_headers()

            def _handle(self, method):
                # Actualizar heartbeat en cada request
                if hasattr(plugin_self, '_last_heartbeat'):
                    plugin_self._last_heartbeat = datetime.datetime.now()
                try:
                    parsed = urllib.parse.urlparse(self.path)
                    path = urllib.parse.unquote(parsed.path)
                    query = dict(urllib.parse.parse_qsl(parsed.query))
                    length = int(self.headers.get("Content-Length", 0) or 0)
                    body = self.rfile.read(length) if length > 0 else b""

                    if path in ("/", "/index.html", "") and method == "GET":
                        self.send_response(200)
                        self.send_header("Content-type", "text/html; charset=utf-8")
                        self.send_header("Cache-Control", "no-store")
                        self.end_headers()
                        html = HTML_CONTENT.replace("__LANG__", plugin_self._language or "en")
                        # Inyectar contenido de la extension si existe
                        plugin_self._debug_log(f"[EXT] Serving HTML, _extension is None: {plugin_self._extension is None}")
                        if plugin_self._extension is not None:
                            try:
                                ext = plugin_self._extension
                                plugin_self._debug_log(f"[EXT] get_tab_html: {hasattr(ext, 'get_tab_html')}")
                                plugin_self._debug_log(f"[EXT] get_panel_html: {hasattr(ext, 'get_panel_html')}")
                                plugin_self._debug_log(f"[EXT] get_css: {hasattr(ext, 'get_css')}")
                                plugin_self._debug_log(f"[EXT] get_js: {hasattr(ext, 'get_js')}")
                                if hasattr(ext, 'get_tab_html'):
                                    tab_html = ext.get_tab_html()
                                    html = html.replace("<!--EXTENSION_TAB-->", tab_html)
                                    plugin_self._debug_log(f"[EXT] Tab HTML injected ({len(tab_html)} chars)")
                                if hasattr(ext, 'get_panel_html'):
                                    panel_html = ext.get_panel_html()
                                    html = html.replace("<!--EXTENSION_PANEL-->", panel_html)
                                    plugin_self._debug_log(f"[EXT] Panel HTML injected ({len(panel_html)} chars)")
                                if hasattr(ext, 'get_css'):
                                    css = ext.get_css()
                                    html = html.replace("/*EXTENSION_CSS*/", css)
                                    plugin_self._debug_log(f"[EXT] CSS injected ({len(css)} chars)")
                                if hasattr(ext, 'get_js'):
                                    js = ext.get_js()
                                    html = html.replace("//EXTENSION_JS", js)
                                    plugin_self._debug_log(f"[EXT] JS injected ({len(js)} chars)")
                                # Verificar que los marcadores fueron reemplazados
                                remaining = []
                                if "<!--EXTENSION_TAB-->" in html: remaining.append("TAB")
                                if "<!--EXTENSION_PANEL-->" in html: remaining.append("PANEL")
                                if "/*EXTENSION_CSS*/" in html: remaining.append("CSS")
                                if "//EXTENSION_JS" in html: remaining.append("JS")
                                if remaining:
                                    plugin_self._debug_log(f"[EXT] WARNING: Markers not replaced: {remaining}")
                                else:
                                    plugin_self._debug_log("[EXT] All markers replaced correctly")
                            except Exception as e:
                                plugin_self._debug_log(f"[EXT] Error injecting HTML: {e}")
                                import traceback
                                plugin_self._debug_log(traceback.format_exc())
                        self.wfile.write(html.encode("utf-8"))
                        plugin_self._debug_log(f"[EXT] HTML served ({len(html)} bytes)")
                        return

                    if path == "/i18n.json" and method == "GET":
                        self.send_response(200)
                        self.send_header("Content-type", "application/json; charset=utf-8")
                        self.send_header("Cache-Control", "no-store")
                        self.end_headers()
                        # Fusionar traducciones del plugin principal con las de la extension
                        merged_strings = dict(plugin_self._translations)
                        if plugin_self._extension is not None:
                            try:
                                ext_strings = plugin_self._extension.get_translations(plugin_self._language, plugin_self._organizer)
                                if isinstance(ext_strings, dict):
                                    merged_strings.update(ext_strings)
                            except Exception as e:
                                plugin_self._debug_log(f"[EXT] Error loading translations: {e}")
                        self.wfile.write(json.dumps({"language": plugin_self._language,
                            "strings": merged_strings}, ensure_ascii=False).encode("utf-8"))
                        return

                    if path.startswith("/api/"):
                        # Auto-follow DESACTIVADO en el polling (v5.1.1).
                        # Antes (v5.0) se verificaba si MO2 changed profile en cada
                        # polling, pero esto causaba que al cambiar manualmente de perfil
                        # en el plugin, el auto-follow lo revertia al instante (porque
                        # MO2 seguia en el perfil anterior).
                        # Ahora: el plugin detecta el perfil de MO2 al iniciar, pero
                        # despues deja al usuario cambiar libremente de perfil en el plugin.
                        current_api = plugin_self._current_api or api
                        status, payload = current_api.handle(method, path, body, query)
                        if isinstance(payload, dict) and "_binary" in payload:
                            data = payload["_binary"]
                            ctype = payload.get("_content_type", "application/octet-stream")
                            self.send_response(status)
                            self.send_header("Content-Type", ctype)
                            self.send_header("Content-Length", str(len(data)))
                            self.send_header("Access-Control-Allow-Origin", "*")
                            self.end_headers()
                            self.wfile.write(data)
                            return
                        body_out = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                        self.send_response(status)
                        self.send_header("Content-Type", "application/json; charset=utf-8")
                        self.send_header("Content-Length", str(len(body_out)))
                        self.send_header("Access-Control-Allow-Origin", "*")
                        self.end_headers()
                        self.wfile.write(body_out)
                        return

                    self.send_response(404)
                    self.send_header("Content-type", "text/html")
                    self.end_headers()
                    self.wfile.write(b"404 Not Found")
                except BrokenPipeError:
                    pass
                except ConnectionError:
                    pass  # conexion cerrada por el cliente, normal
                except Exception as e:
                    # Silenciar errores de conexion (WinError 10053, etc)
                    err_str = str(e)
                    if "10053" in err_str or "10054" in err_str or "Connection" in err_str:
                        pass
                    else:
                        try: plugin_self._debug_log(f"[HTTP] Error: {e}")
                        except Exception: pass
                    try:
                        self.send_response(500)
                        self.send_header("Content-type", "application/json")
                        self.end_headers()
                        self.wfile.write(json.dumps({"ok": False, "error": str(e)}).encode("utf-8"))
                    except Exception:
                        pass

        # Puerto: 0 = auto (8765-8775)
        configured_port = self._get_int_setting('web_server_port', 0)
        chosen_port = None
        if configured_port and 1 <= configured_port <= 65535:
            try:
                class RS(socketserver.ThreadingTCPServer):
                    allow_reuse_address = True
                    daemon_threads = True
                httpd = RS(("127.0.0.1", configured_port), Handler)
                chosen_port = configured_port
                self._debug_log(f"[SERVER] Using configured port {configured_port}")
            except OSError as e:
                self._debug_log(f"[SERVER] Puerto configurado {configured_port} ocupado: {e}")
        if chosen_port is None:
            for port in range(8765, 8776):
                try:
                    class RS(socketserver.ThreadingTCPServer):
                        allow_reuse_address = True
                        daemon_threads = True
                    httpd = RS(("127.0.0.1", port), Handler)
                    chosen_port = port
                    break
                except OSError as e:
                    continue
        if chosen_port is None:
            self._debug_log("[SERVER] ERROR: No se encontro puerto libre 8765-8775")
            return

        self._server = httpd
        self._server_port = chosen_port

        def run_server():
            try: httpd.serve_forever()
            except Exception as e: plugin_self._debug_log(f"[SERVER] serve_forever exception: {e}")

        t = threading.Thread(target=run_server, daemon=True)
        t.start()
        self._server_thread = t
        self._debug_log(f"[SERVER] Server started OK on port {chosen_port}")
        self._debug_log(f"[SERVER] URL: http://127.0.0.1:{chosen_port}/")


# ==================== ACTUALIZACIONES DESDE NEXUS (reutilizable) ====================
#
# Comprueba en la pagina de Nexus del plugin si hay una version mas nueva y,
# si la hay, muestra un aviso NO modal con tres botones:
#   - "Get it on Nexus"   -> abre la pestana Files del mod en el navegador.
#   - "Skip this version" -> no vuelve a avisar de ESA version concreta.
#   - "Later"             -> cierra y no hace nada.
#
# Usa el NexusBridge de MO2 (organizer.createNexusBridge()), o sea la sesion
# de Nexus con la que el usuario ya esta logueado en MO2: no hace falta
# ninguna clave de API propia.
#
# TODO ESTA ESCRITO EN MODO DEFENSIVO: cualquier fallo (sin login de Nexus,
# sin red, PyQt distinto...) solo deja rastro en el debug log. MO2 nunca se
# interrumpe por esto.

NEXUS_GAME = "SkyrimSE"                    # juego de la pagina de Nexus
NEXUS_DOMAIN = "skyrimspecialedition"      # dominio de la pagina del mod
NEXUS_MOD_ID = 187686                      # ID de ESTE mod (numero final de la URL de Nexus; 0 = desactivado)
NEXUS_URL = f"https://www.nexusmods.com/{NEXUS_DOMAIN}/mods/{NEXUS_MOD_ID}"
NEXUS_FILES_URL = NEXUS_URL + "?tab=files"
UPDATE_START_DELAY_MS = 5000               # espera tras cargar el plugin

# Qt tolerante: MO2 2.5.x usa PyQt6; MO2 2.4 usaba PyQt5. Si no hay Qt
# (pruebas fuera de MO2), el comprobador queda desactivado sin errores.
try:
    from PyQt6.QtCore import QTimer, QUrl
    from PyQt6.QtGui import QDesktopServices
    from PyQt6.QtWidgets import QApplication, QMessageBox
    _UPD_QT = True
    _UPD_ICON_INFO = QMessageBox.Icon.Information
    _UPD_ROLE_ACCEPT = QMessageBox.ButtonRole.AcceptRole
    _UPD_ROLE_SKIP = QMessageBox.ButtonRole.DestructiveRole
    _UPD_ROLE_LATER = QMessageBox.ButtonRole.RejectRole
except ImportError:
    try:
        from PyQt5.QtCore import QTimer, QUrl
        from PyQt5.QtGui import QDesktopServices
        from PyQt5.QtWidgets import QApplication, QMessageBox
        _UPD_QT = True
        _UPD_ICON_INFO = QMessageBox.Information
        _UPD_ROLE_ACCEPT = QMessageBox.AcceptRole
        _UPD_ROLE_SKIP = QMessageBox.DestructiveRole
        _UPD_ROLE_LATER = QMessageBox.RejectRole
    except ImportError:
        QTimer = QUrl = QDesktopServices = QApplication = QMessageBox = None
        _UPD_QT = False
        _UPD_ICON_INFO = _UPD_ROLE_ACCEPT = _UPD_ROLE_SKIP = _UPD_ROLE_LATER = None


class _UpdateChecker:
    """Comprueba en Nexus si hay una version mas nueva del plugin.

    Requisitos sobre el plugin anfitrion (todos tolerantes a fallos):
      - plugin.version()               -> mobase.VersionInfo instalada
      - plugin.name()                  -> para guardar el setting del skip
      - plugin._tr(texto)              -> traducciones (opcional)
      - plugin._debug_log(msg)         -> log (opcional)
      - plugin._config / _save_config  -> si existen, el skip se guarda alli;
        si no, se usa organizer.setPluginSetting (settings de MO2).
    """

    def __init__(self, plugin, organizer):
        self._plugin = plugin
        self._organizer = organizer
        self._bridge = None
        self._box = None          # referencia al cuadro abierto (evita GC)
        self._started = False

    def _dbg(self, msg):
        try:
            self._plugin._debug_log(msg)
        except Exception:
            pass

    # ---------- persistencia del "Skip this version" ----------

    def _get_skip_version(self):
        try:
            cfg = getattr(self._plugin, "_config", None)
            if isinstance(cfg, dict) and "update_skip" in cfg:
                return str(cfg.get("update_skip") or "")
        except Exception:
            pass
        try:
            return str(self._organizer.pluginSetting(
                self._plugin.name(), "update_skip") or "")
        except Exception:
            return ""

    def _set_skip_version(self, version):
        try:
            cfg = getattr(self._plugin, "_config", None)
            if isinstance(cfg, dict):
                cfg["update_skip"] = version
                save = getattr(self._plugin, "_save_config", None)
                if callable(save):
                    save()
                    return
        except Exception:
            pass
        try:
            self._organizer.setPluginSetting(
                self._plugin.name(), "update_skip", version)
        except Exception:
            pass

    # ---------- ciclo de vida ----------

    def start(self):
        """Programa la comprobacion automatica (una sola vez por sesion)."""
        if self._started:
            return
        self._started = True
        if not _UPD_QT or self._organizer is None or not NEXUS_MOD_ID:
            return
        try:
            QTimer.singleShot(UPDATE_START_DELAY_MS, self._request)
        except Exception as e:
            self._dbg(f"[UPDATE] No se pudo programar la comprobacion: {e}")

    def _ensure_bridge(self):
        """Crea (una sola vez) el puente hacia la API de Nexus de MO2."""
        if self._bridge is not None:
            return True
        try:
            self._bridge = self._organizer.createNexusBridge()
            self._bridge.descriptionAvailable.connect(self._on_description)
            self._bridge.requestFailed.connect(self._on_failed)
            return True
        except Exception as e:
            self._dbg(f"[UPDATE] NexusBridge no disponible: {e}")
            self._bridge = None
            return False

    def _request(self):
        try:
            if NEXUS_MOD_ID and self._ensure_bridge():
                self._bridge.requestDescription(NEXUS_GAME, NEXUS_MOD_ID, None)
                self._dbg(f"[UPDATE] Consultando {NEXUS_DOMAIN}/mods/{NEXUS_MOD_ID} ...")
        except Exception as e:
            self._dbg(f"[UPDATE] Error al consultar Nexus: {e}")

    # ---------- respuestas de Nexus ----------

    def _on_failed(self, *args):
        try:
            self._dbg("[UPDATE] Peticion fallida (sin login de Nexus o sin red?): "
                      + ", ".join(str(a) for a in args[-2:] if str(a)))
        except Exception:
            pass

    def _on_description(self, *args):
        try:
            # Senal: (gameName, modID, userData, resultDict, [error, msg])
            if len(args) < 4:
                return
            try:
                if int(args[1]) != NEXUS_MOD_ID:
                    return
            except Exception:
                return
            data = args[3] if isinstance(args[3], dict) else {}
            remote = str(data.get("version") or "").strip()
            if not remote:
                self._dbg("[UPDATE] Nexus no devolvio version; se ignora")
                return
            if not self._is_newer(remote):
                self._dbg(f"[UPDATE] Al dia (instalada {self._installed()}, "
                          f"Nexus {remote})")
                return
            if self._get_skip_version() == remote:
                self._dbg(f"[UPDATE] Version {remote} disponible, "
                          f"omitida por el usuario")
                return
            self._dbg(f"[UPDATE] Version {remote} disponible "
                      f"(instalada {self._installed()})")
            self._notify(remote)
        except Exception as e:
            self._dbg(f"[UPDATE] Error procesando la respuesta: {e}")

    # ---------- versiones ----------

    def _installed(self):
        try:
            v = self._plugin.version()
            try:
                return v.displayString()
            except Exception:
                try:
                    return v.displayString(4)
                except Exception:
                    return str(v)
        except Exception:
            return "?"

    @staticmethod
    def _version_parts(value):
        import re as _re
        nums = _re.findall(r"\d+", str(value))[:3]
        nums += ["0"] * (3 - len(nums))
        return tuple(int(n) for n in nums)

    def _is_newer(self, remote):
        # Preferir el comparador de versiones de mobase; si la firma de
        # VersionInfo no aceptara una cadena, respaldo numerico propio.
        try:
            latest = mobase.VersionInfo(remote)
            if latest.isValid():
                return self._plugin.version() < latest
        except Exception:
            pass
        try:
            return self._version_parts(remote) > self._version_parts(self._installed())
        except Exception:
            return False

    # ---------- dialogo ----------

    def _notify(self, remote):
        if not _UPD_QT:
            return
        try:
            def _tr(text):
                try:
                    return self._plugin._tr(text)
                except Exception:
                    return text

            def _fmt(template, **kw):
                try:
                    return template.format(**kw)
                except Exception:
                    return template

            try:
                plugin_name = self._plugin.name()
            except Exception:
                plugin_name = "Plugin"

            parent = None
            try:
                parent = QApplication.activeModalWidget() or QApplication.activeWindow()
            except Exception:
                parent = None
            box = QMessageBox(parent) if parent is not None else QMessageBox()
            box.setIcon(_UPD_ICON_INFO)
            box.setWindowTitle(_fmt(_tr("{plugin} update"), plugin=plugin_name))
            box.setText(_fmt(_tr("{plugin} {version} is available."),
                             plugin=plugin_name, version=remote))
            box.setInformativeText(_fmt(_tr("You have {version}."),
                                        version=self._installed()))
            main_btn = box.addButton(_tr("Get it on Nexus"), _UPD_ROLE_ACCEPT)
            skip_btn = box.addButton(_tr("Skip this version"), _UPD_ROLE_SKIP)
            box.addButton(_tr("Later"), _UPD_ROLE_LATER)
            box.setDefaultButton(main_btn)
            box.setModal(False)

            def _done(_result):
                self._box = None
                try:
                    clicked = box.clickedButton()
                    if clicked is main_btn:
                        QDesktopServices.openUrl(QUrl(NEXUS_FILES_URL))
                    elif clicked is skip_btn:
                        self._set_skip_version(remote)
                except Exception:
                    pass

            box.finished.connect(_done)
            self._box = box
            box.show()
        except Exception as e:
            self._dbg(f"[UPDATE] No se pudo mostrar el aviso: {e}")


def createPlugin():
    return ModlistManager()
