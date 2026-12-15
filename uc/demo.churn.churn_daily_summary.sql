-- Changes to demo.churn.churn_daily_summary, from the agent's findings 3845885d, 69c09506.
-- Run once after the merge, by someone allowed to. Replace every <...> first.

COMMENT ON TABLE demo.churn.churn_daily_summary IS '<what a row is, who uses the table>';

ALTER TABLE demo.churn.churn_daily_summary OWNER TO `<owner group>`;
