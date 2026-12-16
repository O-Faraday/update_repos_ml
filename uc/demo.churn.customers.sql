-- Changes to demo.churn.customers, from the agent's findings 1ca32892, 29604aa0, edf6c2b3.
-- Run once after the merge, by someone allowed to. Replace every <...> first.

COMMENT ON TABLE demo.churn.customers IS '<what a row is, who uses the table>';

ALTER TABLE demo.churn.customers OWNER TO `<owner group>`;

CREATE FUNCTION IF NOT EXISTS demo.churn.mask_personal(value STRING) RETURNS STRING
  RETURN CASE WHEN is_account_group_member('<group allowed to see personal data>') THEN value ELSE '***' END;

ALTER TABLE demo.churn.customers ALTER COLUMN email SET MASK demo.churn.mask_personal;
ALTER TABLE demo.churn.customers ALTER COLUMN first_name SET MASK demo.churn.mask_personal;
ALTER TABLE demo.churn.customers ALTER COLUMN last_name SET MASK demo.churn.mask_personal;
