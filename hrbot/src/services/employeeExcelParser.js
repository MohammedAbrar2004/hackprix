const xlsx = require('xlsx');

// Maps any reasonable Excel column header variant to a canonical field name.
const KEY_MAP = {
  emp_code:        'emp_code',
  employee_code:   'emp_code',
  employee_id:     'emp_code',
  emp_id:          'emp_code',
  empcode:         'emp_code',
  empid:           'emp_code',

  name:            'name',
  full_name:       'name',
  fullname:        'name',
  employee_name:   'name',
  employeename:    'name',

  first_name:      'first_name',
  firstname:       'first_name',

  last_name:       'last_name',
  lastname:        'last_name',

  email:           'email',
  email_address:   'email',
  emailaddress:    'email',

  department:      'department',
  dept:            'department',
  division:        'department',

  salary:          'salary',
  pay:             'salary',
  wage:            'salary',

  role:            'role',
  position:        'role',
  job_title:       'role',
  jobtitle:        'role',

  password:        'password',
  pass:            'password',
};

const normalizeKey = (raw) => {
  const slug = raw.trim().toLowerCase().replace(/[\s\-]+/g, '_');
  return KEY_MAP[slug] || slug;
};

const parseEmployeeExcel = (fileBuffer) => {
  const workbook = xlsx.read(fileBuffer, { type: 'buffer', cellDates: true });

  const sheetName = workbook.SheetNames[0];
  const sheet = workbook.Sheets[sheetName];

  const rows = xlsx.utils.sheet_to_json(sheet, { defval: '' });

  return rows
    .map((row) => {
      const normalized = {};
      for (const key in row) {
        const canonicalKey = normalizeKey(key);
        const value = row[key];
        normalized[canonicalKey] =
          value instanceof Date
            ? value.toISOString().split('T')[0]
            : typeof value === 'string'
            ? value.trim()
            : value;
      }
      return normalized;
    })
    .filter((row) => Object.values(row).some((val) => val !== ''));
};

module.exports = { parseEmployeeExcel };
