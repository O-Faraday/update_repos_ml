-- CHG-199B: Unity Catalog changes proposed by dbx_modernizer.
-- Complete the values in angle brackets, then run this file once after the merge (a SQL task of the
-- bundle, or a person with the grants). Syntax: docs.databricks.com, column masks, COMMENT ON,
-- ALTER TABLE ... SET OWNER TO.

COMMENT ON TABLE demo.churn.churn_daily_summary IS '<what the table holds, its grain and its source>';
COMMENT ON TABLE demo.churn.churn_predictions IS '<what the table holds, its grain and its source>';
