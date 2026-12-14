// Excel importer - imports cash entries
// Ref: C-5

import { Entry, EntryType } from '../types';

export class ExcelImporter {
  static importCashEntries(file: File): Promise<Entry[]> {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = (e) => {
        try {
          const content = e.target?.result as string;
          const entries = this.parseCsv(content);
          resolve(entries);
        } catch (error) {
          reject(error);
        }
      };
      reader.readAsText(file);
    });
  }

  private static parseCsv(content: string): Entry[] {
    const lines = content.split('\n').filter(line => line.trim());
    const entries: Entry[] = [];

    for (let i = 1; i < lines.length; i++) {
      const cells = lines[i].split(',');
      if (cells.length < 3) continue;

      entries.push({
        id: `import-${Date.now()}-${i}`,
        type: cells[0].trim() as EntryType,
        accountId: cells[1].trim() || undefined,
        amount: parseFloat(cells[2].trim()),
        ts: new Date().toISOString(),
        note: cells[3]?.trim(),
      });
    }

    return entries;
  }
}
