const VALID_SHIFT_TYPES = ['morning', 'afternoon', 'evening', 'night'];

// Accepts the date values that survive the parser:
//   - YYYY-MM-DD string (parser already converted everything it could)
//   - null (parser couldn't convert → we reject it here with a clear message)
//   - Anything else (treated as unparseable)
const toDateString = (val) => {
  if (!val && val !== 0) return null;

  // Parser output — should already be YYYY-MM-DD or null
  if (typeof val === 'string') {
    // Confirm it's a valid YYYY-MM-DD string
    if (/^\d{4}-\d{2}-\d{2}$/.test(val)) {
      const d = new Date(val);
      return isNaN(d.getTime()) ? null : val;
    }

    // DD-MM-YYYY / DD/MM/YYYY defensive fallback (in case parser didn't convert)
    const dmyMatch = val.match(/^(\d{1,2})[-\/](\d{1,2})[-\/](\d{4})$/);
    if (dmyMatch) {
      const [, day, month, year] = dmyMatch;
      const iso = `${year}-${month.padStart(2, '0')}-${day.padStart(2, '0')}`;
      const d = new Date(iso);
      return isNaN(d.getTime()) ? null : iso;
    }

    // Last resort
    const parsed = new Date(val);
    return isNaN(parsed.getTime()) ? null : parsed.toISOString().split('T')[0];
  }

  if (val instanceof Date) {
    return isNaN(val.getTime()) ? null : val.toISOString().split('T')[0];
  }

  return null;
};

const validateShifts = (shiftsArray) => {
  const valid = [];
  const invalid = [];

  shiftsArray.forEach((shift, index) => {
    const errors = [];
    const excelRow = index + 2; // +1 for 0-based index, +1 for header row

    // ── Date ──────────────────────────────────────────────────────────────────
    const dateStr = toDateString(shift.date);
    if (!shift.date && shift.date !== 0) {
      errors.push('Missing date');
    } else if (!dateStr) {
      errors.push('Invalid date — expected YYYY-MM-DD or DD-MM-YYYY format');
    }

    // ── Shift type ────────────────────────────────────────────────────────────
    const shiftType =
      typeof shift.shift_type === 'string'
        ? shift.shift_type.trim().toLowerCase()
        : null;

    if (!shiftType) {
      errors.push('Missing shift_type');
    } else if (!VALID_SHIFT_TYPES.includes(shiftType)) {
      errors.push(
        `Invalid shift_type "${shiftType}". Must be one of: ${VALID_SHIFT_TYPES.join(', ')}`
      );
    }

    // ── Required count ────────────────────────────────────────────────────────
    const count = Number(shift.required_count);
    if (shift.required_count === '' || shift.required_count === undefined || shift.required_count === null) {
      errors.push('Missing required_count');
    } else if (isNaN(count) || !Number.isInteger(count) || count < 1) {
      errors.push('required_count must be a positive integer (≥ 1)');
    }

    if (errors.length > 0) {
      invalid.push({ excelRow, row: shift, errors });
    } else {
      valid.push({
        excelRow,
        date: dateStr,
        shift_type: shiftType,
        required_count: count,
      });
    }
  });

  return { valid, invalid };
};

module.exports = { validateShifts };
