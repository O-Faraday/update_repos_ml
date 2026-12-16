-- Changes to demo.churn.churn_predictions, from the agent's findings 3a4e6e99, 3ed4a694, 10329d2a.
-- Run once after the merge, by someone allowed to. Replace every <...> first.

COMMENT ON TABLE demo.churn.churn_predictions IS '<what a row is, who uses the table>';

ALTER TABLE demo.churn.churn_predictions OWNER TO `<owner group>`;

CREATE FUNCTION IF NOT EXISTS demo.churn.mask_personal(value STRING) RETURNS STRING
  RETURN CASE WHEN is_account_group_member('<group allowed to see personal data>') THEN value ELSE '***' END;

ALTER TABLE demo.churn.churn_predictions ALTER COLUMN email SET MASK demo.churn.mask_personal;
ALTER TABLE demo.churn.churn_predictions ALTER COLUMN first_name SET MASK demo.churn.mask_personal;
ALTER TABLE demo.churn.churn_predictions ALTER COLUMN last_name SET MASK demo.churn.mask_personal;
