-- Compare counts with distinct keys before joining. Primary keys reject collisions.
SELECT 'loan' src,count(*),count(distinct loan_id) FROM loan
UNION ALL SELECT 'customer',count(*),count(distinct customer_id) FROM customer
UNION ALL SELECT 'geo',count(*),count(distinct loan_id) FROM geo
UNION ALL SELECT 'states',count(*),count(distinct state) FROM states
UNION ALL SELECT 'annual',count(*),count(distinct issue_year) FROM annual
UNION ALL SELECT 'purpose_file',count(*),count(distinct issue_year) FROM purpose_file;
SELECT state,count(*) FROM states GROUP BY state HAVING count(*)>1;
-- Full join catches missing years as well as mismatched counts.
SELECT * FROM annual FULL JOIN purpose_file USING(issue_year)
WHERE annual.loan_count IS DISTINCT FROM purpose_file.loan_count;
SELECT type,term,count(*),min(int_rate),max(int_rate),count(*)-count(description) missing_description
FROM loan GROUP BY 1,2 ORDER BY 1,2;
SELECT count(*)-count(nullif(emp_length,'n/a')) missing_tenure,count(*)-count(nullif(emp_title,'n/a')) missing_title,
 count(*)-count(annual_inc_joint) missing_joint,min(annual_inc),max(annual_inc) FROM customer;
-- Missing customer links must not remove loans. Check consistency on matched rows.
SELECT count(*)-count(c.customer_id) unmatched, count(*)-count(g.loan_id) missing_geo,
 count(*) FILTER(WHERE l.state<>c.addr_state) state_conflicts,
 count(*) FILTER(WHERE l.loan_amount<>g.loan_amount) amount_conflicts,
 count(*) FILTER(WHERE funded_amount<>l.loan_amount) funding_differences
FROM loan l LEFT JOIN customer c USING(customer_id) LEFT JOIN geo g USING(loan_id);
