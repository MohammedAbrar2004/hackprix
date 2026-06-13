const pool = require('../config/db');
const bcrypt = require('bcryptjs');

async function login(req, res) {
  const { identifier, password } = req.body || {};
  console.log('[auth] login attempt — identifier:', identifier ? `"${identifier}"` : '(empty)');

  if (!identifier || !password) {
    return res.status(400).json({ error: 'Identifier and password are required' });
  }

  try {
    const result = await pool.query(
      `SELECT id, emp_code, email, password, role, name
       FROM employees
       WHERE email = $1 OR emp_code = $1
       LIMIT 1`,
      [identifier.trim()]
    );

    console.log('[auth] DB rows matched:', result.rows.length);

    if (result.rows.length === 0) {
      console.log('[auth] no employee found for identifier:', identifier);
      return res.status(401).json({ error: 'Invalid credentials' });
    }

    const emp = result.rows[0];
    console.log('[auth] employee found — id:', emp.id, 'role:', emp.role,
      'has password:', !!emp.password,
      'is bcrypt:', emp.password?.startsWith('$2'));

    if (!emp.password) {
      return res.status(401).json({
        error: 'No password set for this account. Please contact your administrator.',
      });
    }

    // Support bcrypt hashes and plain-text with automatic upgrade
    let match = false;
    if (emp.password.startsWith('$2')) {
      match = await bcrypt.compare(password, emp.password);
    } else {
      match = password === emp.password;
      if (match) {
        const hash = await bcrypt.hash(password, 12);
        await pool.query('UPDATE employees SET password = $1 WHERE id = $2', [hash, emp.id]);
        console.log('[auth] plain-text password auto-upgraded to bcrypt for id:', emp.id);
      }
    }

    console.log('[auth] password match:', match);

    if (!match) {
      return res.status(401).json({ error: 'Invalid credentials' });
    }

    const nameParts = (emp.name || '').trim().split(/\s+/);
    const initials = nameParts
      .map(p => p[0]?.toUpperCase() || '')
      .join('')
      .slice(0, 2) || 'U';

    console.log('[auth] login success — id:', emp.id, 'name:', emp.name);

    res.json({
      id: emp.id,
      emp_code: emp.emp_code,
      email: emp.email,
      role: emp.role || 'employee',
      name: emp.name || emp.email,
      initials,
    });
  } catch (err) {
    console.error('[auth] login error:', err);
    res.status(500).json({ error: 'Server error. Please try again.' });
  }
}

async function changePassword(req, res) {
  const { emp_id, currentPassword, newPassword } = req.body;
  if (!emp_id || !currentPassword || !newPassword) {
    return res.status(400).json({ error: 'All fields are required' });
  }
  if (newPassword.length < 8) {
    return res.status(400).json({ error: 'New password must be at least 8 characters' });
  }

  try {
    const result = await pool.query(
      'SELECT id, password FROM employees WHERE id = $1',
      [emp_id]
    );

    if (result.rows.length === 0) {
      return res.status(404).json({ error: 'Employee not found' });
    }

    const emp = result.rows[0];

    let match = false;
    if (emp.password?.startsWith('$2')) {
      match = await bcrypt.compare(currentPassword, emp.password);
    } else {
      match = currentPassword === emp.password;
    }

    if (!match) {
      return res.status(401).json({ error: 'Current password is incorrect' });
    }

    const hash = await bcrypt.hash(newPassword, 12);
    await pool.query('UPDATE employees SET password = $1 WHERE id = $2', [hash, emp_id]);

    res.json({ message: 'Password updated successfully' });
  } catch (err) {
    console.error('[auth] changePassword error:', err);
    res.status(500).json({ error: 'Server error. Please try again.' });
  }
}

module.exports = { login, changePassword };
