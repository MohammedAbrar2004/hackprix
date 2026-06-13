const { parseShiftExcel } = require('../services/shiftExcelParser');
const { validateShifts } = require('../services/shiftValidator');
const { insertShiftRequirements } = require('../services/shiftRepository');

const uploadShiftRequirements = async (req, res) => {
  if (!req.file) {
    return res.status(400).json({ message: 'No file uploaded' });
  }

  try {
    const parsed = parseShiftExcel(req.file.buffer);

    if (!parsed.length) {
      return res.status(422).json({ message: 'File is empty or has no readable rows' });
    }

    const { valid, invalid } = validateShifts(parsed);

    if (invalid.length > 0) {
      console.warn(`[Shift Upload] ${invalid.length} row(s) failed validation:`);
      invalid.forEach(({ excelRow, errors }) => {
        console.warn(`  Row ${excelRow}: ${errors.join(', ')}`);
      });
    }

    let inserted = 0;
    let duplicates = 0;
    let duplicateRows = [];

    if (valid.length > 0) {
      ({ inserted, duplicates, duplicateRows } = await insertShiftRequirements(valid));
    }

    console.log(
      `[Shift Upload] total=${parsed.length} inserted=${inserted} ` +
      `duplicates=${duplicates} validationFailed=${invalid.length}`
    );

    res.json({
      type: 'shift_requirements',
      message: 'Shift requirements processed successfully',
      total: parsed.length,
      inserted,
      duplicates,
      failed: invalid.length,
      duplicateRows,
      invalidRows: invalid.map(({ excelRow, row, errors }) => ({ excelRow, row, errors })),
    });
  } catch (err) {
    console.error('[Shift Upload] pipeline error:', err.message);
    res.status(500).json({ message: 'Internal server error', error: err.message });
  }
};

module.exports = { uploadShiftRequirements };
