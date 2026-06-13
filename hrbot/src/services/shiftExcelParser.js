const xlsx = require('xlsx');

// ── Date normalisation ─────────────────────────────────────────────────────────
// Handles all date shapes that can arrive from an Excel/CSV file:
//   • JS Date object  (xlsx cellDates:true converts serial numbers automatically)
//   • DD-MM-YYYY / DD/MM/YYYY strings  (common in manual spreadsheets)
//   • YYYY-MM-DD strings               (ISO, pass through unchanged)
//   • Anything else → null             (validator will reject it with a clear message)
const parseDateValue = (value) => {
  if (!value && value !== 0) return null;

  // Excel gave us a proper Date object
  if (value instanceof Date) {
    return isNaN(value.getTime()) ? null : value.toISOString().split('T')[0];
  }

  const str = String(value).trim();
  if (!str) return null;

  // DD-MM-YYYY  or  DD/MM/YYYY
  const dmyMatch = str.match(/^(\d{1,2})[-\/](\d{1,2})[-\/](\d{4})$/);
  if (dmyMatch) {
    const [, day, month, year] = dmyMatch;
    return `${year}-${month.padStart(2, '0')}-${day.padStart(2, '0')}`;
  }

  // Already ISO YYYY-MM-DD
  if (/^\d{4}-\d{2}-\d{2}$/.test(str)) return str;

  // Last resort: let the runtime try (handles "May 18 2026" etc.)
  const parsed = new Date(str);
  return isNaN(parsed.getTime()) ? null : parsed.toISOString().split('T')[0];
};

// ── Column header normalisation ────────────────────────────────────────────────
// Maps any reasonable Excel/CSV header variant to a canonical field name.
const KEY_MAP = {
  date:           'date',
  shift_date:     'date',
  work_date:      'date',
  schedule_date:  'date',
  day:            'date',

  shift_type:     'shift_type',
  shift:          'shift_type',
  type:           'shift_type',
  shift_name:     'shift_type',
  shifttype:      'shift_type',

  required_count: 'required_count',
  required:       'required_count',
  count:          'required_count',
  staff_count:    'required_count',
  headcount:      'required_count',
  staff_required: 'required_count',
  needed:         'required_count',
  no_of_staff:    'required_count',
};

const normalizeKey = (raw) => {
  const slug = raw.trim().toLowerCase().replace(/[\s\-]+/g, '_');
  return KEY_MAP[slug] || slug;
};

// ── Main parser ────────────────────────────────────────────────────────────────
const parseShiftExcel = (fileBuffer) => {
  const workbook = xlsx.read(fileBuffer, { type: 'buffer', cellDates: true });

  const sheetName = workbook.SheetNames[0];
  const sheet = workbook.Sheets[sheetName];

  const rows = xlsx.utils.sheet_to_json(sheet, { defval: '' });

  return rows
    .map((row) => {
      const normalized = {};

      for (const key in row) {
        const canonical = normalizeKey(key);
        const value = row[key];

        if (canonical === 'date') {
          normalized.date = parseDateValue(value);
        } else if (canonical === 'shift_type') {
          normalized.shift_type = String(value).trim().toLowerCase();
        } else if (canonical === 'required_count') {
          normalized.required_count = Number(value);
        } else {
          // Keep unknown columns for debugging visibility
          normalized[canonical] = value;
        }
      }

      return normalized;
    })
    .filter((row) =>
      // Drop rows where all mapped fields are empty/null
      row.date && row.shift_type && Number.isFinite(row.required_count)
    );
};

module.exports = { parseShiftExcel };
