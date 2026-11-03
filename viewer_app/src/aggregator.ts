/**
 * Analytics and Data Aggregator.
 * Computes attribute sums, defect metrics, category pivot groups,
 * and exports to Excel (.xlsx) and CSV with Russian Excel BOM.
 */
import * as XLSX from 'xlsx';
import { IFCElementData, AttributeSummary, CategoryStat, ModelMetadata } from './types';

export class Aggregator {
  public static calculateSummary(
    elements: Map<number, IFCElementData>,
    attributePath: string
  ): AttributeSummary {
    const totalElements = elements.size;
    let presentCount = 0;
    let numericCount = 0;
    let numericSum = 0;
    let minVal = Infinity;
    let maxVal = -Infinity;

    const byCategory: Record<string, CategoryStat> = {};
    const missingGuids = new Set<string>();
    const presentGuids = new Set<string>();

    for (const elem of elements.values()) {
      const cls = elem.ifcClass || 'Неизвестно';
      if (!byCategory[cls]) {
        byCategory[cls] = {
          ifcClass: cls,
          total: 0,
          present: 0,
          missing: 0,
          sum: null,
          values: [],
        };
      }
      byCategory[cls].total++;

      // Check if attribute exists
      let val = elem.attributes[attributePath];

      // Try fuzzy match in psets if direct lookup misses
      if (val === undefined) {
        for (const pset of Object.values(elem.psets)) {
          if (pset[attributePath] !== undefined) {
            val = pset[attributePath];
            break;
          }
        }
      }

      if (val !== undefined && val !== null && val !== '') {
        presentCount++;
        presentGuids.add(elem.guid);
        byCategory[cls].present++;
        byCategory[cls].values.push(val);

        const num = typeof val === 'number' ? val : parseFloat(String(val).replace(',', '.'));
        if (!isNaN(num) && isFinite(num)) {
          numericCount++;
          numericSum += num;
          if (num < minVal) minVal = num;
          if (num > maxVal) maxVal = num;

          byCategory[cls].sum = (byCategory[cls].sum ?? 0) + num;
        }
      } else {
        missingGuids.add(elem.guid);
        byCategory[cls].missing++;
      }
    }

    const missingCount = totalElements - presentCount;
    const presentPercent = totalElements > 0 ? (presentCount / totalElements) * 100 : 0;
    const missingPercent = totalElements > 0 ? (missingCount / totalElements) * 100 : 0;

    return {
      path: attributePath,
      totalElements,
      presentCount,
      presentPercent: Math.round(presentPercent * 10) / 10,
      missingCount,
      missingPercent: Math.round(missingPercent * 10) / 10,
      numericCount,
      sum: numericCount > 0 ? Math.round(numericSum * 1000) / 1000 : null,
      mean: numericCount > 0 ? Math.round((numericSum / numericCount) * 1000) / 1000 : null,
      min: isFinite(minVal) ? minVal : null,
      max: isFinite(maxVal) ? maxVal : null,
      byCategory,
      missingGuids,
      presentGuids,
    };
  }

  public static exportToExcel(
    summary: AttributeSummary,
    elements: Map<number, IFCElementData>,
    modelMeta: ModelMetadata
  ) {
    const wb = XLSX.utils.book_new();

    // 1. Pivot Sheet
    const pivotRows: any[] = [];
    pivotRows.push({
      Категория: 'Всего по модели',
      'Всего элементов': summary.totalElements,
      'С атрибутом': summary.presentCount,
      'С атрибутом %': `${summary.presentPercent}%`,
      'БЕЗ атрибута (дефекты)': summary.missingCount,
      'БЕЗ атрибута %': `${summary.missingPercent}%`,
      'Сумма значений': summary.sum ?? '—',
    });

    for (const cat of Object.values(summary.byCategory).sort((a, b) => b.total - a.total)) {
      const pPct = cat.total > 0 ? Math.round((cat.present / cat.total) * 1000) / 10 : 0;
      const mPct = cat.total > 0 ? Math.round((cat.missing / cat.total) * 1000) / 10 : 0;
      pivotRows.push({
        Категория: cat.ifcClass,
        'Всего элементов': cat.total,
        'С атрибутом': cat.present,
        'С атрибутом %': `${pPct}%`,
        'БЕЗ атрибута (дефекты)': cat.missing,
        'БЕЗ атрибута %': `${mPct}%`,
        'Сумма значений': cat.sum !== null ? Math.round(cat.sum * 1000) / 1000 : '—',
      });
    }

    const wsPivot = XLSX.utils.json_to_sheet(pivotRows);
    XLSX.utils.book_append_sheet(wb, wsPivot, 'Сводка по категориям');

    // 2. Missing elements sheet
    const missingRows: any[] = [];
    for (const elem of elements.values()) {
      if (summary.missingGuids.has(elem.guid)) {
        missingRows.push({
          GUID: elem.guid,
          Класс: elem.ifcClass,
          Имя: elem.name || '—',
          Тип: elem.type || '—',
        });
      }
    }
    const wsMissing = XLSX.utils.json_to_sheet(missingRows);
    XLSX.utils.book_append_sheet(wb, wsMissing, 'БЕЗ атрибута (Дефекты)');

    const cleanName = summary.path.replace(/[^a-zA-Z0-9а-яА-Я._-]/g, '_');
    const filename = `IFC_Анализ_${cleanName}.xlsx`;
    XLSX.writeFile(wb, filename);
  }

  public static exportToCSV(summary: AttributeSummary) {
    const lines: string[] = [];
    lines.push('Категория;Всего элементов;С атрибутом;С атрибутом %;БЕЗ атрибута;БЕЗ атрибута %;Сумма');

    for (const cat of Object.values(summary.byCategory).sort((a, b) => b.total - a.total)) {
      const pPct = cat.total > 0 ? Math.round((cat.present / cat.total) * 1000) / 10 : 0;
      const mPct = cat.total > 0 ? Math.round((cat.missing / cat.total) * 1000) / 10 : 0;
      const sumStr = cat.sum !== null ? String(cat.sum).replace('.', ',') : '—';
      lines.push(`${cat.ifcClass};${cat.total};${cat.present};${pPct}%;${cat.missing};${mPct}%;${sumStr}`);
    }

    // Add BOM for Russian Excel compatibility
    const csvContent = '\uFEFF' + lines.join('\r\n');
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `IFC_Сводка_${summary.path.replace(/[^a-zA-Z0-9а-яА-Я._-]/g, '_')}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }
}
