// app.json, and for the copy on the website (npm run site) the folder it is served from.
module.exports = ({ config }) => ({ ...config, experiments: { ...config.experiments, baseUrl: process.env.SHOWME_BASE ?? "" } });
