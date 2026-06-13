require('dotenv').config({ path: require('path').resolve(__dirname, '../.env') });

require('./src/config/db');

const app = require('./src/app');

const PORT = process.env.PORT || 5000;

app.listen(PORT, () => {
  console.log('');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log(`  HiveNet HRBot API  →  http://localhost:${PORT}`);
  console.log(`  Auth endpoint      →  POST /api/auth/login`);
  console.log(`  Health check       →  GET  /api/auth/health`);
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('');
});
