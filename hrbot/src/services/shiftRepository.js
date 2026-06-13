const pool = require('../config/db');

// Uses ON CONFLICT DO NOTHING so existing (date, shift_type) pairs are preserved.
// RETURNING lets us identify which rows were actually inserted vs. which conflicted,
// giving the controller precise inserted/duplicate counts without extra queries.
const insertShiftRequirements = async (validShifts) => {
  if (!validShifts.length) return { inserted: 0, duplicates: 0, duplicateRows: [] };

  const client = await pool.connect();

  try {
    await client.query('BEGIN');

    const values = [];
    const placeholders = validShifts.map((shift, i) => {
      const offset = i * 3;
      values.push(shift.date, shift.shift_type, shift.required_count);
      return `($${offset + 1}, $${offset + 2}, $${offset + 3})`;
    });

    const result = await client.query(
      `INSERT INTO shift_requirements (date, shift_type, required_count)
       VALUES ${placeholders.join(', ')}
       ON CONFLICT (date, shift_type) DO NOTHING
       RETURNING date, shift_type`,
      values
    );

    await client.query('COMMIT');

    // Build a lookup of what was actually inserted
    const insertedKeys = new Set(
      result.rows.map((r) => `${r.date}|${r.shift_type}`)
    );

    // Everything valid that didn't come back from RETURNING is a duplicate
    const duplicateRows = validShifts
      .filter((s) => !insertedKeys.has(`${s.date}|${s.shift_type}`))
      .map((s) => ({
        excelRow: s.excelRow,
        date: s.date,
        shift_type: s.shift_type,
        reason: `(${s.date}, ${s.shift_type}) already exists in shift_requirements`,
      }));

    return {
      inserted: result.rows.length,
      duplicates: duplicateRows.length,
      duplicateRows,
    };
  } catch (err) {
    await client.query('ROLLBACK');
    throw err;
  } finally {
    client.release();
  }
};

module.exports = { insertShiftRequirements };
