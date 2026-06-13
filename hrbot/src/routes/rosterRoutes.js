const express = require('express');
const router = express.Router();

const { generateRosterForDate, getRosterByDate, getShiftRequirementsForDate } = require('../controllers/rosterController');

// /requirements/:date must be registered before /:date to avoid route conflict
router.get('/requirements/:date', getShiftRequirementsForDate);
router.get('/generate/:date', generateRosterForDate);
router.get('/:date', getRosterByDate);

module.exports = router;
