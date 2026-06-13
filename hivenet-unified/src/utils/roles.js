/**
 * Centralized bot access control.
 * All role checks in the app import from here — never duplicate this logic.
 *
 * To grant/revoke access, edit BOT_PERMISSIONS only.
 *   null  → every authenticated user may access this bot
 *   array → only the listed roles may access this bot
 */
const BOT_PERMISSIONS = {
  finbot: ['manager'],  // managers only
  logbot: null,         // all roles
  hrbot:  null,         // all roles
};

/** Returns true when the given role is allowed to use botId. */
export function canAccessBot(role, botId) {
  const allowed = BOT_PERMISSIONS[botId];
  if (!allowed) return true;
  return allowed.includes(role);
}

/** Returns the ordered list of bot IDs accessible to the given role. */
export function getAllowedBotIds(role) {
  return Object.keys(BOT_PERMISSIONS).filter(id => canAccessBot(role, id));
}

/** Returns the first bot the role is allowed to land on after login. */
export function getDefaultBot(role) {
  return getAllowedBotIds(role)[0] ?? 'logbot';
}
