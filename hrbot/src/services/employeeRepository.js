const pool = require('../config/db');
const bcrypt = require('bcryptjs');

const BCRYPT_ROUNDS = 10;

// Roles that exist in the DB enum — anything else defaults to 'staff'
const VALID_ROLES = new Set(['staff', 'manager', 'admin', 'hr']);

const insertEmployees = async (validEmployees) => {
  if (!validEmployees.length) return { inserted: 0, skipped: 0, skippedRows: [] };

  const client = await pool.connect();
  let inserted = 0;
  const skippedRows = [];

  try {
    await client.query('BEGIN');

    for (const emp of validEmployees) {
      // Build the name from whichever column was present in the Excel
      const name = (
        emp.name ||
        [emp.first_name, emp.last_name].filter(Boolean).join(' ')
      ).trim();

      const role =
        emp.role && VALID_ROLES.has(String(emp.role).toLowerCase())
          ? String(emp.role).toLowerCase()
          : 'staff';

      const department = emp.department || null;

      const salary =
        emp.salary !== undefined && emp.salary !== ''
          ? Number(emp.salary)
          : null;

      // Hash password if provided; leave null otherwise (auth system handles no-password case)
      let hashedPassword = null;
      if (emp.password && String(emp.password).trim()) {
        hashedPassword = await bcrypt.hash(String(emp.password).trim(), BCRYPT_ROUNDS);
      }

      // Use a savepoint per row so one conflict doesn't abort the whole batch
      try {
        await client.query('SAVEPOINT row_sp');

        const result = await client.query(
          `INSERT INTO employees (emp_code, name, email, role, department, salary, password)
           VALUES ($1, $2, $3, $4, $5, $6, $7)
           ON CONFLICT (emp_code) DO NOTHING`,
          [emp.emp_code, name, emp.email, role, department, salary, hashedPassword]
        );

        await client.query('RELEASE SAVEPOINT row_sp');

        if (result.rowCount > 0) {
          inserted++;
        } else {
          // emp_code conflict — row silently skipped by ON CONFLICT DO NOTHING
          skippedRows.push({
            excelRow: emp.excelRow,
            emp_code: emp.emp_code,
            reason: `Duplicate emp_code "${emp.emp_code}" — skipped`,
          });
        }
      } catch (rowErr) {
        // Roll back only this row's savepoint so the rest of the batch continues
        await client.query('ROLLBACK TO SAVEPOINT row_sp');
        await client.query('RELEASE SAVEPOINT row_sp');

        if (rowErr.code === '23505') {
          // Unique constraint violation (most likely email)
          skippedRows.push({
            excelRow: emp.excelRow,
            emp_code: emp.emp_code,
            reason: `Duplicate key — ${rowErr.detail || rowErr.message}`,
          });
        } else {
          // Unexpected error (bad enum value, type mismatch, etc.) — skip row with reason
          skippedRows.push({
            excelRow: emp.excelRow,
            emp_code: emp.emp_code,
            reason: `Insert error — ${rowErr.message}`,
          });
        }
      }
    }

    await client.query('COMMIT');
    return { inserted, skipped: skippedRows.length, skippedRows };
  } catch (err) {
    await client.query('ROLLBACK');
    throw err;
  } finally {
    client.release();
  }
};

module.exports = { insertEmployees };
