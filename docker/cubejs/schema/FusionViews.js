// Cube.js schema for SchemaFusion fusion views
// This schema dynamically exposes fusion views created in Trino

cube(`FusionViews`, {
  sql: `
    SELECT 
      table_name as view_name,
      table_schema as schema_name
    FROM information_schema.tables
    WHERE table_schema = 'default'
      AND table_type = 'VIEW'
      AND table_name LIKE '%fusion%'
  `,

  measures: {
    count: {
      type: `count`,
    },
  },

  dimensions: {
    viewName: {
      sql: `view_name`,
      type: `string`,
    },
    schemaName: {
      sql: `schema_name`,
      type: `string`,
    },
  },
});

// Example: Dynamic cube for a specific fusion view
// This would be generated automatically based on fusion views
cube(`GlobalCustomers`, {
  sql: `SELECT * FROM memory.default.global_customers_fusion`,

  measures: {
    count: {
      type: `count`,
    },
  },

  dimensions: {
    id: {
      sql: `id`,
      type: `string`,
    },
    email: {
      sql: `email`,
      type: `string`,
    },
    name: {
      sql: `name`,
      type: `string`,
    },
  },
});






