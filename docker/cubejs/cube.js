module.exports = {
  queryRewrite: async (query, { securityContext }) => {
    // Custom query rewrite logic if needed
    return query;
  },
  contextToAppId: ({ securityContext }) => {
    // Return app ID based on security context
    return 'schemafusion';
  },
  preAggregationsSchema: 'pre_aggregations',
  scheduledRefreshTimeZones: ['UTC'],
};






