const express = require('express');
const router = express.Router();
const multer = require('multer');
const path = require('path');

const { uploadShiftRequirements } = require('../controllers/shiftController');

const storage = multer.memoryStorage();

const ALLOWED_MIME_TYPES = new Set([
  'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', // .xlsx
  'application/vnd.ms-excel',                                           // .xls
  'text/csv',                                                           // .csv
  'application/csv',
  'text/plain',                                                         // some OSes send CSV as text/plain
]);

const ALLOWED_EXTENSIONS = new Set(['.xlsx', '.xls', '.csv']);

const fileFilter = (_req, file, cb) => {
  const ext = path.extname(file.originalname).toLowerCase();
  if (ALLOWED_MIME_TYPES.has(file.mimetype) || ALLOWED_EXTENSIONS.has(ext)) {
    cb(null, true);
  } else {
    cb(new Error('Only .xlsx, .xls, or .csv files are allowed'), false);
  }
};

const upload = multer({ storage, fileFilter, limits: { fileSize: 5 * 1024 * 1024 } });

router.post('/', upload.single('file'), uploadShiftRequirements);

module.exports = router;
