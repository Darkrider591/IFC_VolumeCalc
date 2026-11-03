/**
 * Main application coordinator.
 * Wires up UI, C++ WebAssembly IFC Engine, Three.js 3D Viewport, and Aggregator.
 */
import { IFCEngine } from './ifc-engine';
import { SceneViewer } from './scene-viewer';
import { Aggregator } from './aggregator';
import { IFCElementData, ModelMetadata, AttributeSummary } from './types';

class App {
  private engine: IFCEngine;
  private viewer: SceneViewer;

  private elementsMap = new Map<number, IFCElementData>();
  private elementsByGuid = new Map<string, IFCElementData>();
  private modelMeta: ModelMetadata | null = null;
  private currentSummary: AttributeSummary | null = null;
  private selectedGuid: string | null = null;
  private isDefectsHighlighted = false;
  private isXRay = false;

  // DOM Elements
  private fileInput!: HTMLInputElement;
  private btnOpenFile!: HTMLButtonElement;
  private fileInfoBadge!: HTMLElement;
  private badgeFilename!: HTMLElement;
  private badgeFilesize!: HTMLElement;
  private badgeElements!: HTMLElement;

  private btnExportExcel!: HTMLButtonElement;
  private btnExportCsv!: HTMLButtonElement;

  private kpiTotal!: HTMLElement;
  private kpiPresent!: HTMLElement;
  private kpiPresentPct!: HTMLElement;
  private kpiMissing!: HTMLElement;
  private kpiMissingPct!: HTMLElement;
  private kpiSum!: HTMLElement;

  private attrSearchInput!: HTMLInputElement;
  private attrListContainer!: HTMLElement;
  private attrCountLabel!: HTMLElement;

  private inspectorBody!: HTMLElement;
  private btnFocusSelected!: HTMLButtonElement;

  private tabPivotBtn!: HTMLButtonElement;
  private tabDefectsBtn!: HTMLButtonElement;
  private tabPivotContent!: HTMLElement;
  private tabDefectsContent!: HTMLElement;
  private tbodyPivot!: HTMLElement;
  private tbodyDefects!: HTMLElement;

  private toolIso!: HTMLButtonElement;
  private toolTop!: HTMLButtonElement;
  private toolFront!: HTMLButtonElement;
  private toolReset!: HTMLButtonElement;
  private toolXray!: HTMLButtonElement;
  private toolDefects!: HTMLButtonElement;
  private toolShowAll!: HTMLButtonElement;

  private dropzone!: HTMLElement;
  private progressModal!: HTMLElement;
  private progressFill!: HTMLElement;
  private progressText!: HTMLElement;

  constructor() {
    this.engine = new IFCEngine();

    const canvasContainer = document.getElementById('three-canvas-container')!;
    this.viewer = new SceneViewer(canvasContainer);

    this.bindDom();
    this.initEvents();

    // Pre-initialize Wasm in background
    this.engine.init().catch(console.error);
  }

  private bindDom() {
    this.fileInput = document.getElementById('file-input') as HTMLInputElement;
    this.btnOpenFile = document.getElementById('btn-open-file') as HTMLButtonElement;
    this.fileInfoBadge = document.getElementById('file-info-badge')!;
    this.badgeFilename = document.getElementById('badge-filename')!;
    this.badgeFilesize = document.getElementById('badge-filesize')!;
    this.badgeElements = document.getElementById('badge-elements')!;

    this.btnExportExcel = document.getElementById('btn-export-excel') as HTMLButtonElement;
    this.btnExportCsv = document.getElementById('btn-export-csv') as HTMLButtonElement;

    this.kpiTotal = document.getElementById('kpi-total')!;
    this.kpiPresent = document.getElementById('kpi-present')!;
    this.kpiPresentPct = document.getElementById('kpi-present-pct')!;
    this.kpiMissing = document.getElementById('kpi-missing')!;
    this.kpiMissingPct = document.getElementById('kpi-missing-pct')!;
    this.kpiSum = document.getElementById('kpi-sum')!;

    this.attrSearchInput = document.getElementById('attr-search') as HTMLInputElement;
    this.attrListContainer = document.getElementById('attr-list-container')!;
    this.attrCountLabel = document.getElementById('attr-count-label')!;

    this.inspectorBody = document.getElementById('inspector-body')!;
    this.btnFocusSelected = document.getElementById('btn-focus-selected') as HTMLButtonElement;

    this.tabPivotBtn = document.getElementById('tab-pivot-btn') as HTMLButtonElement;
    this.tabDefectsBtn = document.getElementById('tab-defects-btn') as HTMLButtonElement;
    this.tabPivotContent = document.getElementById('tab-pivot-content')!;
    this.tabDefectsContent = document.getElementById('tab-defects-content')!;
    this.tbodyPivot = document.getElementById('tbody-pivot')!;
    this.tbodyDefects = document.getElementById('tbody-defects')!;

    this.toolIso = document.getElementById('tool-iso') as HTMLButtonElement;
    this.toolTop = document.getElementById('tool-top') as HTMLButtonElement;
    this.toolFront = document.getElementById('tool-front') as HTMLButtonElement;
    this.toolReset = document.getElementById('tool-reset') as HTMLButtonElement;
    this.toolXray = document.getElementById('tool-xray') as HTMLButtonElement;
    this.toolDefects = document.getElementById('tool-defects') as HTMLButtonElement;
    this.toolShowAll = document.getElementById('tool-show-all') as HTMLButtonElement;

    this.dropzone = document.getElementById('dropzone')!;
    this.progressModal = document.getElementById('progress-modal')!;
    this.progressFill = document.getElementById('progress-fill')!;
    this.progressText = document.getElementById('progress-text')!;
  }

  private initEvents() {
    // File open
    this.btnOpenFile.addEventListener('click', () => this.fileInput.click());
    this.fileInput.addEventListener('change', (e) => {
      const file = (e.target as HTMLInputElement).files?.[0];
      if (file) this.loadFile(file);
    });

    // Drag and drop
    window.addEventListener('dragover', (e) => {
      e.preventDefault();
      this.dropzone.classList.add('active');
    });

    this.dropzone.addEventListener('dragleave', (e) => {
      e.preventDefault();
      this.dropzone.classList.remove('active');
    });

    this.dropzone.addEventListener('drop', (e) => {
      e.preventDefault();
      this.dropzone.classList.remove('active');
      const file = e.dataTransfer?.files?.[0];
      if (file && file.name.toLowerCase().endsWith('.ifc')) {
        this.loadFile(file);
      }
    });

    // Viewport presets
    this.toolIso.addEventListener('click', () => this.viewer.viewIsometric());
    this.toolTop.addEventListener('click', () => this.viewer.viewTop());
    this.toolFront.addEventListener('click', () => this.viewer.viewFront());
    this.toolReset.addEventListener('click', () => this.viewer.fitCameraToModel());

    this.toolXray.addEventListener('click', () => {
      this.isXRay = !this.isXRay;
      this.toolXray.classList.toggle('active', this.isXRay);
      this.viewer.toggleXRay(this.isXRay);
    });

    this.toolDefects.addEventListener('click', () => {
      this.toggleDefectsHighlight();
    });

    this.toolShowAll.addEventListener('click', () => {
      this.viewer.showAll();
    });

    // 3D Selection callbacks
    this.viewer.onElementSelected = (guid) => {
      this.selectedGuid = guid;
      this.renderInspector(guid);
      this.btnFocusSelected.disabled = false;
    };

    this.viewer.onElementDeselected = () => {
      this.selectedGuid = null;
      this.inspectorBody.innerHTML = `
        <div style="padding: 24px; text-align: center; color: var(--text-muted); font-size: 12px;">
          Кликните по любому элементу в 3D сцене для просмотра его свойств и Pset'ов
        </div>
      `;
      this.btnFocusSelected.disabled = true;
    };

    this.btnFocusSelected.addEventListener('click', () => {
      if (this.selectedGuid) {
        this.viewer.selectByGuid(this.selectedGuid, true);
      }
    });

    // Tabs
    this.tabPivotBtn.addEventListener('click', () => {
      this.tabPivotBtn.classList.add('active');
      this.tabDefectsBtn.classList.remove('active');
      this.tabPivotContent.style.display = 'block';
      this.tabDefectsContent.style.display = 'none';
    });

    this.tabDefectsBtn.addEventListener('click', () => {
      this.tabDefectsBtn.classList.add('active');
      this.tabPivotBtn.classList.remove('active');
      this.tabDefectsContent.style.display = 'block';
      this.tabPivotContent.style.display = 'none';
    });

    // Export
    this.btnExportExcel.addEventListener('click', () => {
      if (this.currentSummary && this.modelMeta) {
        Aggregator.exportToExcel(this.currentSummary, this.elementsMap, this.modelMeta);
      }
    });

    this.btnExportCsv.addEventListener('click', () => {
      if (this.currentSummary) {
        Aggregator.exportToCSV(this.currentSummary);
      }
    });

    // Attribute search
    this.attrSearchInput.addEventListener('input', (e) => {
      const q = (e.target as HTMLInputElement).value.toLowerCase().trim();
      this.filterAttributeList(q);
    });
  }

  private showProgress(show: boolean, percent = 0, text = '') {
    this.progressModal.style.display = show ? 'flex' : 'none';
    this.progressFill.style.width = `${percent}%`;
    this.progressText.textContent = text;
  }

  private async loadFile(file: File) {
    try {
      this.showProgress(true, 5, 'Чтение файла в память...');

      const arrayBuffer = await file.arrayBuffer();
      const uint8 = new Uint8Array(arrayBuffer);

      const result = await this.engine.loadModel(uint8, file.name, (percent, msg) => {
        this.showProgress(true, percent, msg);
      });

      this.elementsMap = result.elementsMap;
      this.elementsByGuid.clear();
      for (const elem of this.elementsMap.values()) {
        this.elementsByGuid.set(elem.guid, elem);
      }

      this.modelMeta = result.metadata;

      // Update 3D scene
      this.viewer.setModel(result.modelGroup, result.meshMap);

      // Update badge
      this.fileInfoBadge.style.display = 'flex';
      this.badgeFilename.textContent = file.name;
      this.badgeFilesize.textContent = `${result.metadata.fileSizeMB} МБ`;
      this.badgeElements.textContent = `${result.metadata.totalElements.toLocaleString()} эл.`;

      // Update attributes list
      this.populateAttributesList();

      this.showProgress(false);
    } catch (err: any) {
      console.error(err);
      this.showProgress(false);
      alert('Ошибка разбора модели IFC:\n' + (err.message || String(err)));
    }
  }

  private populateAttributesList() {
    const attrCounts = new Map<string, number>();

    for (const elem of this.elementsMap.values()) {
      for (const [k, v] of Object.entries(elem.attributes)) {
        if (v !== undefined && v !== null && v !== '') {
          attrCounts.set(k, (attrCounts.get(k) || 0) + 1);
        }
      }
    }

    // Sort attributes by frequency
    const sortedAttrs = Array.from(attrCounts.entries()).sort((a, b) => {
      // Prioritize common geometric/volume attributes
      const isPriorityA = /объем|площадь|длина|масса|вес|volume|area|length|weight|qto/i.test(a[0]);
      const isPriorityB = /объем|площадь|длина|масса|вес|volume|area|length|weight|qto/i.test(b[0]);
      if (isPriorityA && !isPriorityB) return -1;
      if (!isPriorityA && isPriorityB) return 1;
      return b[1] - a[1];
    });

    this.attrCountLabel.textContent = `${sortedAttrs.length} доступно`;
    this.attrListContainer.innerHTML = '';

    if (sortedAttrs.length === 0) {
      this.attrListContainer.innerHTML = `
        <div style="padding: 16px; text-align: center; color: var(--text-muted); font-size: 12px;">
          Атрибуты не найдены в свойствах модели
        </div>
      `;
      return;
    }

    let defaultAttr = sortedAttrs[0][0];

    sortedAttrs.forEach(([attrName, count], idx) => {
      const item = document.createElement('div');
      item.className = 'attr-item';
      item.dataset.attr = attrName;
      if (idx === 0) item.classList.add('active');

      item.innerHTML = `
        <span style="overflow: hidden; text-overflow: ellipsis; white-space: nowrap;" title="${attrName}">${attrName}</span>
        <span class="attr-badge">${count}</span>
      `;

      item.addEventListener('click', () => {
        document.querySelectorAll('.attr-item').forEach((el) => el.classList.remove('active'));
        item.classList.add('active');
        this.selectAttribute(attrName);
      });

      this.attrListContainer.appendChild(item);
    });

    // Auto calculate initial attribute
    this.selectAttribute(defaultAttr);
  }

  private filterAttributeList(query: string) {
    const items = this.attrListContainer.querySelectorAll('.attr-item') as NodeListOf<HTMLElement>;
    let visibleCount = 0;
    items.forEach((item) => {
      const name = item.dataset.attr?.toLowerCase() || '';
      const matches = name.includes(query);
      item.style.display = matches ? 'flex' : 'none';
      if (matches) visibleCount++;
    });
    this.attrCountLabel.textContent = `${visibleCount} найдено`;
  }

  private selectAttribute(attrName: string) {
    this.currentSummary = Aggregator.calculateSummary(this.elementsMap, attrName);

    // Update KPI cards
    this.kpiTotal.textContent = `${this.currentSummary.totalElements.toLocaleString()} шт.`;
    this.kpiPresent.textContent = `${this.currentSummary.presentCount.toLocaleString()} шт.`;
    this.kpiPresentPct.textContent = `${this.currentSummary.presentPercent}%`;
    this.kpiMissing.textContent = `${this.currentSummary.missingCount.toLocaleString()} шт.`;
    this.kpiMissingPct.textContent = `${this.currentSummary.missingPercent}%`;

    if (this.currentSummary.sum !== null) {
      this.kpiSum.textContent = this.currentSummary.sum.toLocaleString('ru-RU', {
        maximumFractionDigits: 3,
      });
    } else {
      this.kpiSum.textContent = '— (нечисловой)';
    }

    // Enable export buttons
    this.btnExportExcel.disabled = false;
    this.btnExportCsv.disabled = false;

    // Render Pivot Table
    this.renderPivotTable(this.currentSummary);

    // Render Defects Table
    this.renderDefectsTable(this.currentSummary);

    // Update 3D defect colors if enabled
    if (this.isDefectsHighlighted) {
      this.viewer.highlightDefects(this.currentSummary.missingGuids, this.currentSummary.presentGuids);
    }
  }

  private toggleDefectsHighlight() {
    this.isDefectsHighlighted = !this.isDefectsHighlighted;
    this.toolDefects.classList.toggle('active', this.isDefectsHighlighted);

    if (this.isDefectsHighlighted && this.currentSummary) {
      this.viewer.highlightDefects(this.currentSummary.missingGuids, this.currentSummary.presentGuids);
    } else {
      this.viewer.resetColors();
    }
  }

  private renderPivotTable(summary: AttributeSummary) {
    this.tbodyPivot.innerHTML = '';

    const categories = Object.values(summary.byCategory).sort((a, b) => b.total - a.total);

    for (const cat of categories) {
      const pPct = cat.total > 0 ? Math.round((cat.present / cat.total) * 1000) / 10 : 0;
      const mPct = cat.total > 0 ? Math.round((cat.missing / cat.total) * 1000) / 10 : 0;
      const sumStr = cat.sum !== null ? cat.sum.toLocaleString('ru-RU', { maximumFractionDigits: 3 }) : '—';

      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td style="font-weight: 600;">${cat.ifcClass}</td>
        <td>${cat.total}</td>
        <td style="color: #10b981; font-weight: 600;">${cat.present}</td>
        <td>${pPct}%</td>
        <td style="color: ${cat.missing > 0 ? '#ef4444' : 'inherit'}; font-weight: 600;">${cat.missing}</td>
        <td>${mPct}%</td>
        <td style="color: #38bdf8; font-weight: 700;">${sumStr}</td>
      `;
      this.tbodyPivot.appendChild(tr);
    }
  }

  private renderDefectsTable(summary: AttributeSummary) {
    this.tbodyDefects.innerHTML = '';

    const missingGuids = Array.from(summary.missingGuids);
    if (missingGuids.length === 0) {
      this.tbodyDefects.innerHTML = `
        <tr>
          <td colspan="5" style="text-align: center; color: #10b981; padding: 20px; font-weight: 600;">
            ✅ Все элементы модели содержат атрибут "${summary.path}"! Дефектов нет.
          </td>
        </tr>
      `;
      return;
    }

    // Limit displayed defect rows to first 200 for instantaneous DOM performance
    const displayList = missingGuids.slice(0, 200);

    for (const guid of displayList) {
      const elem = this.elementsByGuid.get(guid);
      const cls = elem?.ifcClass || '—';
      const name = elem?.name || 'Без имени';
      const type = elem?.type || '—';

      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td style="font-family: monospace; font-size: 11px;">${guid}</td>
        <td>${cls}</td>
        <td>${name}</td>
        <td>${type}</td>
        <td>
          <button class="btn" style="padding: 2px 8px; font-size: 11px;" data-guid="${guid}">🔍 Найти в 3D</button>
        </td>
      `;

      tr.querySelector('button')?.addEventListener('click', () => {
        this.viewer.selectByGuid(guid, true);
        this.selectedGuid = guid;
        this.renderInspector(guid);
        this.btnFocusSelected.disabled = false;
      });

      this.tbodyDefects.appendChild(tr);
    }

    if (missingGuids.length > 200) {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td colspan="5" style="text-align: center; color: var(--text-muted); padding: 8px;">
          Показано 200 из ${missingGuids.length} дефектов. Полный реестр доступен при экспорте в Excel.
        </td>
      `;
      this.tbodyDefects.appendChild(tr);
    }
  }

  private renderInspector(guid: string) {
    const elem = this.elementsByGuid.get(guid);
    if (!elem) return;

    let psetsHtml = '';
    for (const [psetName, props] of Object.entries(elem.psets)) {
      let rowsHtml = '';
      for (const [k, v] of Object.entries(props)) {
        rowsHtml += `
          <div class="prop-row">
            <span class="prop-label">${k}</span>
            <span class="prop-val">${String(v)}</span>
          </div>
        `;
      }

      psetsHtml += `
        <div class="prop-card">
          <div class="prop-card-title">${psetName}</div>
          ${rowsHtml || '<div style="color: var(--text-muted); font-size: 11px;">(Пустой набор)</div>'}
        </div>
      `;
    }

    this.inspectorBody.innerHTML = `
      <div class="prop-card">
        <div class="prop-card-title">ОСНОВНЫЕ ДАННЫЕ</div>
        <div class="prop-row">
          <span class="prop-label">Класс IFC</span>
          <span class="prop-val" style="color: #38bdf8;">${elem.ifcClass}</span>
        </div>
        <div class="prop-row">
          <span class="prop-label">Имя</span>
          <span class="prop-val">${elem.name || '—'}</span>
        </div>
        <div class="prop-row">
          <span class="prop-label">Тип</span>
          <span class="prop-val">${elem.type || '—'}</span>
        </div>
        <div class="prop-row">
          <span class="prop-label">GUID</span>
          <span class="prop-val" style="font-family: monospace; font-size: 11px;">${elem.guid}</span>
        </div>
      </div>

      ${psetsHtml || '<div style="color: var(--text-muted); font-size: 12px; text-align: center;">Нет пользовательских Pset</div>'}
    `;
  }
}

// Start app
window.addEventListener('DOMContentLoaded', () => {
  new App();
});
