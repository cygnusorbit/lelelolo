// Reads app.json and adds the notification plugin only when ENABLE_PUSH=1 (set it after the paid Apple Developer Program and Firebase file exist).
// The plugin adds Apple's push entitlement, which a free Apple account cannot sign, so a normal build leaves it out.
module.exports = ({ config }) => ({
  ...config,
  plugins: [...(config.plugins ?? []), ...(process.env.ENABLE_PUSH === '1' ? ['expo-notifications'] : [])],
});
