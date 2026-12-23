-- Each row is an issuance, never an application decision.
CREATE TEMP VIEW summary AS
SELECT count(*) loans,sum(funded) funded, avg(loan_amount) mean_amount,
 percentile_cont(.5) WITHIN GROUP(ORDER BY funded) median_amount,
 100*avg(rate) rate_pct,100*sum(rate*funded)/sum(funded) weighted_pct,
 sum(literal_default) defaults,sum(charged) charged,sum(late) late,
 sum(adverse) adverse,100*avg(adverse) adverse_pct,100*avg(late) late_pct,
 100.0*sum(charged)/nullif(sum(closed),0) closed_charge_pct,
 sum(funded*adverse) adverse_original,count(*) FILTER(WHERE matched) matched FROM book;
\copy (SELECT * FROM summary) TO 'outputs/reports/summary.csv' CSV HEADER
CREATE TEMP VIEW statuses AS
SELECT loan_status,count(*) loans,CASE WHEN count(*)>=30 THEN sum(funded) END funded,
 100.0*count(*)/(SELECT count(*) FROM book) share_pct
FROM book GROUP BY 1 ORDER BY 2 DESC;
\copy (SELECT * FROM statuses) TO 'outputs/reports/status.csv' CSV HEADER
-- Compare adjacent observed months and expose gaps via the previous date.
CREATE TEMP VIEW monthly AS
WITH m AS (SELECT month_start,count(*) loans,sum(funded) funded FROM book GROUP BY 1)
SELECT *,lag(month_start) OVER w previous_month,lead(loans) OVER w next_count,
 100.0*(loans-lag(loans) OVER w)/lag(loans) OVER w growth_pct
FROM m WINDOW w AS (ORDER BY month_start) ORDER BY 1;
\copy (SELECT * FROM monthly) TO 'outputs/reports/monthly.csv' CSV HEADER
-- Annual controls stay at year grain so they cannot inflate funded totals.
CREATE TEMP VIEW cohorts AS
WITH y AS (SELECT yr,count(*) loans,sum(funded) funded,count(distinct month_start) months,
 sum(adverse) events,100*avg(adverse) adverse_pct,100*avg(closed) closed_pct,
 100*avg(late) late_pct,100*avg(matched::int) linked_pct FROM book GROUP BY 1)
SELECT y.*,a.loan_count reference_loans,a.loan_count=p.loan_count controls_agree,
 100.0*loans/a.loan_count coverage_pct,
 100.0*loans/lag(loans) OVER w-100 count_growth,
 100*funded/lag(funded) OVER w-100 funding_growth,
 100.0*a.loan_count/lag(a.loan_count) OVER w-100 reference_growth
FROM y JOIN annual a ON yr=a.issue_year JOIN purpose_file p ON yr=p.issue_year
WINDOW w AS (ORDER BY yr) ORDER BY yr;
\copy (SELECT * FROM cohorts) TO 'outputs/reports/cohorts.csv' CSV HEADER
