const express = require('express');
const helmet = require('helmet');
const cors = require('cors');

const authRoutes    = require('./routes/authRoutes');
const uploadRoutes  = require('./routes/uploadRoutes');
const shiftRoutes   = require('./routes/shiftRoutes');
const rosterRoutes  = require('./routes/rosterRoutes');
const summaryRoutes = require('./routes/summaryRoutes');
const chatRoutes    = require('./routes/chatRoutes');
const testRoute     = require('./routes/testRoute');

const app = express();

app.use(helmet());
app.use(cors());
app.use(express.json());

// ── Routes ────────────────────────────────────────────────────────────
app.use('/api/auth',          authRoutes);   console.log('✅ /api/auth        mounted');
app.use('/api/upload',        uploadRoutes); console.log('✅ /api/upload      mounted');
app.use('/api/upload/shifts', shiftRoutes);  console.log('✅ /api/upload/shifts mounted');
app.use('/api/roster',        rosterRoutes); console.log('✅ /api/roster      mounted');
app.use('/api/summary',       summaryRoutes);console.log('✅ /api/summary     mounted');
app.use('/api/chat',          chatRoutes);   console.log('✅ /api/chat        mounted');
app.use('/api/test',          testRoute);    console.log('✅ /api/test        mounted');

app.get('/', (_req, res) => {
  res.json({ status: 'ok', message: 'HiveNet HRBot API is running' });
});

// Quick health-check — use this to verify auth routing is live:
// curl http://localhost:5000/api/auth/health
app.get('/api/auth/health', (_req, res) => {
  res.json({ status: 'ok', route: '/api/auth', endpoints: ['POST /login', 'POST /change-password'] });
});

// 404 — always JSON
app.use((req, res) => {
  res.status(404).json({ error: `Route ${req.method} ${req.path} not found` });
});

// Unhandled errors — always JSON
// eslint-disable-next-line no-unused-vars
app.use((err, req, res, _next) => {
  console.error('[express error]', err);
  res.status(err.status || 500).json({ error: err.message || 'Internal server error' });
});

module.exports = app;
