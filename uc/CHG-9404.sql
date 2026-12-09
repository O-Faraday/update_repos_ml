-- CHG-9404: Unity Catalog changes proposed by dbx_modernizer.
-- Complete the values in angle brackets, then run this file once after the merge (a SQL task of the
-- bundle, or a person with the grants). Syntax: docs.databricks.com, column masks, COMMENT ON,
-- ALTER TABLE ... SET OWNER TO.

CREATE FUNCTION IF NOT EXISTS demo.churn.mask_personal(value STRING)
  RETURN CASE WHEN is_account_group_member('<group allowed to read personal data>') THEN value ELSE '***' END;

ALTER TABLE demo.churn.churn_predictions ALTER COLUMN email SET MASK demo.churn.mask_personal;
ALTER TABLE demo.churn.churn_predictions ALTER COLUMN first_name SET MASK demo.churn.mask_personal;
ALTER TABLE demo.churn.churn_predictions ALTER COLUMN last_name SET MASK demo.churn.mask_personal;
